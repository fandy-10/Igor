package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateMapOf
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.abs

/**
 * Озвучка AnimeVost (API v1, https://api.animevost.org/v1).
 *
 * У AnimeVost нет ID MyAnimeList, поэтому релиз ищется по названию (POST /search) и принимается,
 * только если совпадает русское или оригинальное название (без учёта регистра и знаков)
 * и год выхода (±1). Серии — POST /playlist: MP4 в 720p (hd) и 480p (std).
 * Если поиск ошибается, привязку можно задать вручную в episodes.json: "5114": {"animevost": 398}.
 */
object Animevost {
    const val SOURCE_NAME = "AnimeVost"
    private const val API = "https://api.animevost.org/v1"

    private var prefs: SharedPreferences? = null

    /** Серии по ID MyAnimeList. */
    val sources = mutableStateMapOf<Int, EpisodeSource>()

    /** Тайтлы, для которых сейчас идёт поиск. */
    val loading = mutableStateMapOf<Int, Boolean>()

    /** Тайтлы, которых нет на AnimeVost (в рамках текущего запуска). */
    private val missing = HashSet<Int>()

    fun init(context: Context) {
        val p = context.getSharedPreferences("animevost", Context.MODE_PRIVATE)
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
            val releaseId = Episodes.animevostId(malId)
                ?: prefs?.getInt("rel_$malId", 0)?.takeIf { it > 0 }
                ?: findRelease(anime)
            if (releaseId == null) {
                if (sources[malId] == null) missing += malId
                return
            }
            prefs?.edit()?.putInt("rel_$malId", releaseId)?.apply()
            val playlist = Http.postJson("$API/playlist", mapOf("id" to releaseId.toString())) as? JSONArray ?: return
            val episodes = parsePlaylist(playlist)
            if (episodes.isEmpty()) {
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

    private suspend fun findRelease(anime: Anime): Int? {
        val ru = normalize(anime.title)
        val original = anime.altTitle?.let(::normalize)
        val queries = listOfNotNull(anime.title, anime.altTitle).map { it.trim() }.filter { it.length >= 2 }.distinct()
        for (q in queries) {
            val data = (Http.postJson("$API/search", mapOf("name" to q)) as? JSONObject)?.optJSONArray("data") ?: continue
            for (i in 0 until data.length()) {
                val r = data.optJSONObject(i) ?: continue
                val (rRu, rEn) = splitTitle(r.optString("title"))
                val nameOk = (ru.isNotEmpty() && normalize(rRu) == ru) || (original != null && original.isNotEmpty() && normalize(rEn) == original)
                val year = r.optString("year").toIntOrNull()
                val yearOk = anime.year == null || year == null || abs(year - anime.year) <= 1
                if (nameOk && yearOk) return r.optString("id").toIntOrNull()
            }
        }
        return null
    }

    private fun parsePlaylist(arr: JSONArray): List<Episode> {
        val items = (0 until arr.length()).mapNotNull { arr.optJSONObject(it) }
        val numbered = items.mapNotNull { o ->
            val n = EPISODE_NUMBER.find(o.optString("name"))?.groupValues?.get(1)?.toIntOrNull() ?: return@mapNotNull null
            n to o
        }
        // Фильм / одиночное видео без номера серии.
        val list = if (numbered.isEmpty() && items.size == 1) listOf(1 to items[0]) else numbered
        return list.mapNotNull { (n, o) ->
            val streams = buildMap<Int, String> {
                o.optUrl("hd")?.let { put(720, it) }
                o.optUrl("std")?.let { put(480, it) }
            }
            if (streams.isEmpty()) return@mapNotNull null
            Episode(
                number = n,
                title = null,
                url = StreamQuality.pick(streams),
                streams = streams,
                previewUrl = o.optUrl("preview"),
            )
        }.sortedBy { it.number }.distinctBy { it.number }
    }

    /** "Русское / English [1-12 из 12] [13 серия - ...]" -> ("Русское", "English"). */
    private fun splitTitle(title: String): Pair<String, String> {
        val clean = title.replace(BRACKETS, "").trim()
        val ru = clean.substringBefore(" / ").trim()
        val en = clean.substringAfter(" / ", "").trim()
        return ru to en
    }

    private fun normalize(s: String): String =
        s.lowercase().replace('ё', 'е').replace(NON_ALNUM, "")

    private fun JSONObject.optUrl(key: String): String? =
        if (isNull(key)) null else optString(key).trim().takeIf { it.startsWith("http") }

    private val EPISODE_NUMBER = Regex("^\\s*(\\d+)\\s*серия", RegexOption.IGNORE_CASE)
    private val BRACKETS = Regex("\\s*\\[[^\\]]*]")
    private val NON_ALNUM = Regex("[^0-9a-zа-я]")
}
