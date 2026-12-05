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

    suspend fun details(id: Int): Anime {
        detailsCache[id]?.let { return it }
        val anime = parseAnime(JSONObject(get("/animes/$id")))
        detailsCache[id] = anime
        return anime
    }

    private suspend fun list(path: String): List<Anime> {
        cache[path]?.let { return it }
        val arr = JSONArray(get(path))
        val seen = HashSet<Int>()
        val result = ArrayList<Anime>()
        for (i in 0 until arr.length()) {
            val a = parseAnime(arr.getJSONObject(i))
            if (a.id > 0 && seen.add(a.id)) result.add(a)
        }
        cache[path] = result
        return result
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

    private fun request(url: String): Pair<Int, String> {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 15_000
        conn.readTimeout = 20_000
        conn.setRequestProperty("Accept", "application/json")
        conn.setRequestProperty("User-Agent", USER_AGENT)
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
