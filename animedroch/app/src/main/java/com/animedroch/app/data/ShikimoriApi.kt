package com.animedroch.app.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/**
 * Клиент открытого API Shikimori (https://shikimori.io/api, ключ не нужен).
 *
 * ID тайтлов Shikimori совпадают с ID MyAnimeList, поэтому каталог, списки, прогресс и поиск серий
 * AniLibria работают с ними без пересчёта. Данные русские: названия, описания, жанры.
 * Правила API: обязательный User-Agent с названием приложения, не больше 5 запросов в секунду.
 * Поля приводятся к тем же строкам, что отдаёт Jikan ("TV", "Currently Airing", "PG-13 - ..."),
 * чтобы экраны не зависели от источника.
 */
object ShikimoriApi {
    const val SITE = "https://shikimori.io"
    private const val API = "$SITE/api"
    private const val USER_AGENT = "Animedroch"
    private const val KINDS = "tv,movie,ova,ona,special,tv_special"

    private val gate = Mutex()
    private var lastRequestAt = 0L
    private val cache = HashMap<String, List<Anime>>()
    private val detailsCache = HashMap<Int, Anime>()

    suspend fun seasonNow() = list("/animes?status=ongoing&order=popularity&limit=20&censored=true&kind=$KINDS")
    suspend fun upcoming() = list("/animes?status=anons&order=popularity&limit=20&censored=true&kind=$KINDS")
    suspend fun topAllTime() = list("/animes?order=ranked&limit=20&censored=true&kind=$KINDS")
    suspend fun popular() = list("/animes?order=popularity&limit=20&censored=true&kind=$KINDS")

    /** Поиск понимает и русские, и оригинальные названия. */
    suspend fun search(query: String): List<Anime> =
        list("/animes?limit=24&censored=true&order=popularity&search=" + URLEncoder.encode(query.trim(), "UTF-8"))

    /**
     * Страница каталога: [order] — popularity / ranked / aired_on / name, [status] — ongoing / anons / released,
     * [genre] — ID жанра (совпадает с MyAnimeList). Нумерация страниц с 1.
     */
    suspend fun page(page: Int, order: String, status: String?, genre: Int?, limit: Int = 30): List<Anime> {
        val q = StringBuilder("/animes?page=$page&limit=$limit&censored=true&kind=$KINDS&order=$order")
        if (status != null) q.append("&status=").append(status)
        if (genre != null) q.append("&genre=").append(genre)
        return list(q.toString())
    }

    suspend fun details(id: Int): Anime {
        detailsCache[id]?.let { return it }
        var anime = parseAnime(JSONObject(get("/animes/$id")))
        if (anime.imageUrl == null) {
            posters(listOf(id))[id]?.let { anime = anime.copy(imageUrl = it) }
        }
        detailsCache[id] = anime
        return anime
    }

    private suspend fun list(path: String): List<Anime> {
        cache[path]?.let { return it }
        val arr = JSONArray(get(path))
        val seen = HashSet<Int>()
        var result = ArrayList<Anime>()
        for (i in 0 until arr.length()) {
            val a = parseAnime(arr.getJSONObject(i))
            if (a.id > 0 && seen.add(a.id)) result.add(a)
        }
        // REST API отдаёт заглушку вместо постера у тайтлов, чьи обложки переехали в новое хранилище:
        // берём их одним запросом из GraphQL.
        val noImage = result.filter { it.imageUrl == null }.map { it.id }
        if (noImage.isNotEmpty()) {
            val found = posters(noImage)
            if (found.isNotEmpty()) result = ArrayList(result.map { a -> found[a.id]?.let { a.copy(imageUrl = it) } ?: a })
        }
        cache[path] = result
        return result
    }

    /** Постеры по ID через GraphQL Shikimori (poster.originalUrl / mainUrl). Ошибки — пустой результат. */
    suspend fun posters(ids: List<Int>): Map<Int, String> {
        if (ids.isEmpty()) return emptyMap()
        val query = "{ animes(ids: \"${ids.joinToString(",")}\", limit: ${ids.size.coerceAtMost(50)}) { id poster { originalUrl mainUrl } } }"
        return try {
            val body = gate.withLock {
                val wait = 250L - (System.currentTimeMillis() - lastRequestAt)
                if (wait > 0) delay(wait)
                lastRequestAt = System.currentTimeMillis()
                withContext(Dispatchers.IO) { request("$API/graphql", JSONObject().put("query", query).toString()) }
            }
            if (body.first != 200) return emptyMap()
            val arr = JSONObject(body.second).optJSONObject("data")?.optJSONArray("animes") ?: return emptyMap()
            buildMap {
                for (i in 0 until arr.length()) {
                    val o = arr.optJSONObject(i) ?: continue
                    val id = o.optString("id").toIntOrNull() ?: continue
                    val p = o.optJSONObject("poster") ?: continue
                    val url = p.optStringOrNull("originalUrl") ?: p.optStringOrNull("mainUrl") ?: continue
                    if (!url.contains("missing_")) put(id, absolute(url))
                }
            }
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Exception) {
            emptyMap()
        }
    }

    // ---------- Сеть ----------

    private suspend fun get(path: String): String = gate.withLock { fetchWithRetry(path) }

    private suspend fun fetchWithRetry(path: String): String {
        var attempt = 0
        while (true) {
            val wait = 250L - (System.currentTimeMillis() - lastRequestAt)
            if (wait > 0) delay(wait)
            lastRequestAt = System.currentTimeMillis()
            val (code, body) = withContext(Dispatchers.IO) { request(API + path) }
            if (code == 200) return body
            attempt++
            if ((code == 429 || code >= 500) && attempt < 4) {
                delay(1000L * attempt)
                continue
            }
            throw RuntimeException("Shikimori ответил $code")
        }
    }

    private fun request(url: String, jsonBody: String? = null): Pair<Int, String> {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 15_000
        conn.readTimeout = 20_000
        conn.setRequestProperty("Accept", "application/json")
        conn.setRequestProperty("User-Agent", USER_AGENT)
        if (jsonBody != null) {
            conn.requestMethod = "POST"
            conn.doOutput = true
            conn.setRequestProperty("Content-Type", "application/json")
            conn.outputStream.use { it.write(jsonBody.toByteArray(Charsets.UTF_8)) }
        }
        return try {
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            code to (stream?.bufferedReader()?.use { it.readText() } ?: "")
        } finally {
            conn.disconnect()
        }
    }

    // ---------- Разбор ----------

    private fun parseAnime(o: JSONObject): Anime {
        val kind = o.optStringOrNull("kind")
        val type = typeFrom(kind)
        val episodes = o.optIntOrNull("episodes")?.takeIf { it > 0 }
            ?: o.optIntOrNull("episodes_aired")?.takeIf { it > 0 }
        val english = o.optJSONArray("english")?.optString(0)?.takeIf { it.isNotBlank() && it != "null" }
        val original = o.optStringOrNull("name")
        return Anime(
            id = o.optInt("id"),
            title = o.optStringOrNull("russian") ?: english ?: original ?: "Без названия",
            altTitle = original ?: english,
            imageUrl = o.optJSONObject("image")?.optStringOrNull("original")
                ?.takeIf { !it.contains("missing_") }
                ?.let(::absolute),
            score = o.optStringOrNull("score")?.toDoubleOrNull()?.takeIf { it > 0 },
            episodes = episodes,
            type = type,
            year = o.optStringOrNull("aired_on")?.take(4)?.toIntOrNull(),
            status = statusFrom(o.optStringOrNull("status")),
            synopsis = o.optStringOrNull("description")?.let(::cleanDescription),
            genres = o.optJSONArray("genres").names("russian", "name"),
            studios = o.optJSONArray("studios").names("filtered_name", "name"),
            members = o.optJSONArray("rates_statuses_stats")?.let { a ->
                (0 until a.length()).sumOf { a.optJSONObject(it)?.optInt("value") ?: 0 }
            }?.takeIf { it > 0 },
            duration = o.optIntOrNull("duration")?.takeIf { it > 0 }?.let { if (type == "Movie") "$it min" else "$it min per ep" },
            rating = ratingFrom(o.optStringOrNull("rating")),
            url = o.optStringOrNull("url")?.let(::absolute),
            trailerUrl = trailerFrom(o.optJSONArray("videos")),
        )
    }

    private fun typeFrom(kind: String?): String? = when (kind) {
        "tv" -> "TV"
        "movie" -> "Movie"
        "ova" -> "OVA"
        "ona" -> "ONA"
        "special" -> "Special"
        "tv_special" -> "TV Special"
        "music" -> "Music"
        null -> null
        else -> kind.uppercase()
    }

    private fun statusFrom(status: String?): String? = when (status) {
        "ongoing" -> "Currently Airing"
        "released" -> "Finished Airing"
        "anons" -> "Not yet aired"
        else -> null
    }

    private fun ratingFrom(rating: String?): String? = when (rating) {
        "g" -> "G - All Ages"
        "pg" -> "PG - Children"
        "pg_13" -> "PG-13 - Teens 13 or older"
        "r" -> "R - 17+"
        "r_plus" -> "R+ - Mild Nudity"
        "rx" -> "Rx - Hentai"
        else -> null
    }

    /** Трейлер: сначала PV / трейлер на YouTube, потом любое видео с YouTube. */
    private fun trailerFrom(videos: JSONArray?): String? {
        if (videos == null) return null
        val list = (0 until videos.length()).mapNotNull { videos.optJSONObject(it) }
            .filter { it.optString("hosting") == "youtube" }
        return (list.firstOrNull { it.optString("kind") == "pv" } ?: list.firstOrNull())?.optStringOrNull("url")
    }

    /** Убирает BBCode Shikimori: [anime=121]Название[/anime] -> Название, [i]...[/i] -> ... */
    private fun cleanDescription(text: String): String? = text
        .replace(Regex("\\[\\[(.+?)]]"), "$1")
        .replace(Regex("\\[(character|anime|manga|ranobe|person|url|b|i|u|s|spoiler|quote|size|color)(=[^\\]]*)?]", RegexOption.IGNORE_CASE), "")
        .replace(Regex("\\[/(character|anime|manga|ranobe|person|url|b|i|u|s|spoiler|quote|size|color)]", RegexOption.IGNORE_CASE), "")
        .replace(Regex("\\[source].*?\\[/source]", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL)), "")
        .replace(Regex("\\[[a-z_]+=?[^\\]]*]", RegexOption.IGNORE_CASE), "")
        .replace(Regex("\n{3,}"), "\n\n")
        .trim()
        .ifBlank { null }

    private fun absolute(path: String): String =
        if (path.startsWith("http")) path else SITE + "/" + path.trimStart('/')

    private fun JSONArray?.names(vararg keys: String): List<String> {
        if (this == null) return emptyList()
        return (0 until length()).mapNotNull { i ->
            val o = optJSONObject(i) ?: return@mapNotNull null
            keys.firstNotNullOfOrNull { o.optStringOrNull(it) }
        }.distinct()
    }

    private fun JSONObject.optStringOrNull(key: String): String? =
        if (isNull(key)) null else optString(key).trim().takeIf { it.isNotBlank() && it != "null" }

    private fun JSONObject.optIntOrNull(key: String): Int? =
        if (isNull(key) || !has(key)) null else optInt(key)
}

/**
 * Онлайн-каталог: Shikimori (русские данные) с запасным вариантом Jikan, если Shikimori недоступен.
 */
object OnlineCatalog {
    suspend fun seasonNow(): List<Anime> = withFallback({ ShikimoriApi.seasonNow() }) { JikanApi.seasonNow() }
    suspend fun upcoming(): List<Anime> = withFallback({ ShikimoriApi.upcoming() }) { JikanApi.upcoming() }
    suspend fun topAllTime(): List<Anime> = withFallback({ ShikimoriApi.topAllTime() }) { JikanApi.topAllTime() }
    suspend fun popular(): List<Anime> = withFallback({ ShikimoriApi.popular() }) { JikanApi.popular() }
    suspend fun search(query: String): List<Anime> = withFallback({ ShikimoriApi.search(query) }) { JikanApi.search(query) }

    /** Страница онлайн-каталога (Shikimori, при ошибке — Jikan). */
    suspend fun page(page: Int, sort: CatalogOrder, genre: Int?): List<Anime> = withFallback(
        { ShikimoriApi.page(page, sort.shikimori, sort.status, genre) },
    ) { JikanApi.page(page, sort, genre) }

    /** Детали с Shikimori; трейлер, если его там нет, берём из Jikan. */
    suspend fun details(id: Int): Anime {
        val shiki = runCatching { ShikimoriApi.details(id) }.getOrNull() ?: return JikanApi.details(id)
        if (shiki.trailerUrl != null) return shiki
        val jikan = runCatching { JikanApi.details(id) }.getOrNull() ?: return shiki
        return shiki.copy(trailerUrl = jikan.trailerUrl, rank = shiki.rank ?: jikan.rank)
    }

    private suspend fun withFallback(primary: suspend () -> List<Anime>, fallback: suspend () -> List<Anime>): List<Anime> =
        try {
            primary().ifEmpty { fallback() }
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            fallback()
        }
}

/** Сортировки онлайн-каталога. */
enum class CatalogOrder(val title: String, val shikimori: String, val status: String?) {
    Popular("Популярные", "popularity", null),
    Top("Лучшие", "ranked", null),
    Ongoing("Онгоинги", "popularity", "ongoing"),
    Fresh("Новые", "aired_on", "released"),
    Anons("Анонсы", "popularity", "anons"),
}

/** Жанры каталога: ID MyAnimeList (Shikimori использует те же). */
object CatalogGenres {
    val all: List<Pair<Int, String>> = listOf(
        1 to "Экшен", 4 to "Комедия", 22 to "Романтика", 10 to "Фэнтези", 2 to "Приключения", 8 to "Драма",
        36 to "Повседневность", 37 to "Сверхъестественное", 24 to "Фантастика", 7 to "Детектив", 23 to "Школа",
        30 to "Спорт", 40 to "Психологическое", 14 to "Ужасы", 18 to "Меха", 41 to "Триллер", 19 to "Музыка",
        62 to "Исекай", 13 to "Исторический", 38 to "Военное", 27 to "Сёнен", 25 to "Сёдзё", 42 to "Сэйнэн",
    )
}
