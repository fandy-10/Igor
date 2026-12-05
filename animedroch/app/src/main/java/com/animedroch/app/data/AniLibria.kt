package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateMapOf
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder

/**
 * Озвучка AniLibria (API v1, https://anilibria.top/api/v1).
 *
 * Тайтлы каталога идентифицируются ID MyAnimeList. Релиз AniLibria находится поиском по названию:
 * берётся результат, у которого `mal.id` совпадает с ID тайтла. Найденный ID релиза и список серий
 * кэшируются на телефоне, поэтому «Продолжить просмотр» работает и после перезапуска.
 * Если у релиза на AniLibria неверный mal.id, привязку можно задать вручную в episodes.json:
 * "11061": {"anilibria": 10294}.
 */
object AniLibria {
    const val SOURCE_NAME = "AniLibria"
    private const val API = "https://anilibria.top/api/v1"
    private const val SITE = "https://anilibria.top"
    private val QUALITIES = listOf(1080, 720, 480)

    private var prefs: SharedPreferences? = null

    /** Серии по ID MyAnimeList. */
    val sources = mutableStateMapOf<Int, EpisodeSource>()

    /** Тайтлы, для которых сейчас идёт поиск (для индикатора на странице тайтла). */
    val loading = mutableStateMapOf<Int, Boolean>()

    /** Тайтлы, которых нет на AniLibria (в рамках текущего запуска). */
    private val missing = HashSet<Int>()

    fun init(context: Context) {
        val p = context.getSharedPreferences("anilibria", Context.MODE_PRIVATE)
        prefs = p
        p.all.forEach { (key, value) ->
            if (!key.startsWith("src_") || value !is String) return@forEach
            val malId = key.removePrefix("src_").toIntOrNull() ?: return@forEach
            runCatching { EpisodeCache.fromJson(value, SOURCE_NAME) }.getOrNull()?.let { sources[malId] = it }
        }
    }

    fun get(malId: Int): EpisodeSource? = sources[malId]

    /** Ищет релиз и обновляет список серий. Безопасно вызывать повторно. */
    suspend fun load(anime: Anime, force: Boolean = false) {
        val malId = anime.id
        if (force) missing.remove(malId)
        if (malId <= 0 || malId in missing || loading[malId] == true) return
        loading[malId] = true
        try {
            val releaseId = Episodes.anilibriaId(malId)
                ?: prefs?.getInt("rel_$malId", 0)?.takeIf { it > 0 }
                ?: findRelease(anime)
            if (releaseId == null) {
                if (sources[malId] == null) missing += malId
                return
            }
            prefs?.edit()?.putInt("rel_$malId", releaseId)?.apply()
            val release = Http.getJson("$API/anime/releases/$releaseId?exclude=torrents,members,sponsors") as? JSONObject ?: return
            val episodes = parseEpisodes(release.optJSONArray("episodes"))
            if (episodes.isEmpty()) {
                // Релиз заблокирован или серий ещё нет — убираем устаревший кэш.
                sources.remove(malId)
                prefs?.edit()?.remove("src_$malId")?.apply()
                missing += malId
                return
            }
            val source = EpisodeSource(SOURCE_NAME, null, episodes, official = false)
            sources[malId] = source
            prefs?.edit()?.putString("src_$malId", EpisodeCache.toJson(source))?.apply()
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Exception) {
            // Нет сети / API недоступен — остаёмся на кэше.
        } finally {
            loading.remove(malId)
        }
    }

    /**
     * Последние обновления AniLibria — тайтлы, у которых точно есть серии в озвучке.
     * ID тайтла = ID MyAnimeList; ID релиза сразу запоминается, чтобы не искать его повторно.
     */
    suspend fun latest(limit: Int = 30): List<Anime> {
        val arr = Http.getJson("$API/anime/releases/latest?limit=$limit") as? JSONArray ?: return emptyList()
        return (0 until arr.length()).mapNotNull { i ->
            val r = arr.optJSONObject(i) ?: return@mapNotNull null
            if (r.optBoolean("is_blocked_by_geo") || r.optBoolean("is_blocked_by_copyrights")) return@mapNotNull null
            val malId = r.optJSONObject("mal")?.optInt("id")?.takeIf { it > 0 } ?: return@mapNotNull null
            val releaseId = r.optInt("id").takeIf { it > 0 } ?: return@mapNotNull null
            if (Episodes.anilibriaId(malId) == null) prefs?.edit()?.putInt("rel_$malId", releaseId)?.apply()
            val name = r.optJSONObject("name")
            val poster = r.optJSONObject("poster")
            val type = r.optJSONObject("type")?.optStringOrNull("value")
            Anime(
                id = malId,
                title = name?.optStringOrNull("main") ?: name?.optStringOrNull("english") ?: return@mapNotNull null,
                altTitle = name?.optStringOrNull("english"),
                imageUrl = (poster?.optJSONObject("optimized")?.optStringOrNull("src") ?: poster?.optStringOrNull("src"))?.let(::absolute),
                score = null,
                episodes = r.optInt("episodes_total").takeIf { it > 0 },
                type = when (type) {
                    "TV" -> "TV"
                    "MOVIE" -> "Movie"
                    "OVA" -> "OVA"
                    "ONA", "WEB" -> "ONA"
                    "SPECIAL" -> "Special"
                    else -> type
                },
                year = r.optInt("year").takeIf { it > 0 },
                status = if (r.optBoolean("is_ongoing")) "Currently Airing" else null,
                synopsis = null,
                genres = emptyList(),
            )
        }.distinctBy { it.id }
    }

    /** Поиск по оригинальному и русскому названию; совпадение только по ID MyAnimeList. */
    private suspend fun findRelease(anime: Anime): Int? {
        val queries = listOfNotNull(anime.altTitle, anime.title)
            .map { it.trim() }
            .filter { it.length >= 2 }
            .distinct()
        for (q in queries) {
            val arr = Http.getJson("$API/app/search/releases?query=" + URLEncoder.encode(q, "UTF-8")) as? JSONArray ?: continue
            for (i in 0 until arr.length()) {
                val r = arr.optJSONObject(i) ?: continue
                if (r.optJSONObject("mal")?.optInt("id") == anime.id) return r.optInt("id").takeIf { it > 0 }
            }
        }
        return null
    }

    private fun parseEpisodes(arr: JSONArray?): List<Episode> {
        if (arr == null) return emptyList()
        return (0 until arr.length()).mapNotNull { i ->
            val e = arr.optJSONObject(i) ?: return@mapNotNull null
            val ordinal = e.optDouble("ordinal", Double.NaN)
            if (ordinal.isNaN() || ordinal % 1.0 != 0.0) return@mapNotNull null // спешлы вида 12.5 пропускаем
            val streams = buildMap<Int, String> {
                QUALITIES.forEach { q -> e.optStringOrNull("hls_$q")?.let { put(q, absolute(it)) } }
            }
            if (streams.isEmpty()) return@mapNotNull null
            val preview = e.optJSONObject("preview")
            Episode(
                number = ordinal.toInt(),
                title = e.optStringOrNull("name") ?: e.optStringOrNull("name_english"),
                url = StreamQuality.pick(streams),
                streams = streams,
                previewUrl = (preview?.optJSONObject("optimized")?.optStringOrNull("src") ?: preview?.optStringOrNull("src"))?.let(::absolute),
                openingSec = e.optJSONObject("opening")?.range(),
                endingSec = e.optJSONObject("ending")?.range(),
            )
        }.sortedBy { it.number }.distinctBy { it.number }
    }

    private fun absolute(path: String): String = when {
        path.startsWith("http://") || path.startsWith("https://") -> path
        path.startsWith("//") -> "https:$path"
        else -> SITE + "/" + path.trimStart('/')
    }

    private fun JSONObject.range(): IntRange? {
        if (isNull("start") || isNull("stop")) return null
        val s = optInt("start", -1)
        val e = optInt("stop", -1)
        return if (s >= 0 && e > s) s..e else null
    }

    private fun JSONObject.optStringOrNull(key: String): String? =
        if (isNull(key)) null else optString(key).trim().ifBlank { null }
}
