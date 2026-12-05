package com.animedroch.app.data

import androidx.compose.runtime.mutableStateMapOf
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder

/**
 * Озвучки YummyAnime (открытое API https://api.yani.tv, без входа).
 *
 * Тайтл находится поиском (/search?q=) и принимается только при совпадении
 * `remote_ids.myanimelist_id` с ID тайтла. Серии — /anime/{id}/videos: для каждой серии и озвучки
 * API отдаёт ссылки на встраиваемые плееры (Kodik, Alloha, CVH). Видео играет во встроенном
 * плеере источника (WebView), поэтому прогресс внутри серии не отслеживается.
 * Каждая студия озвучки — отдельный пункт в переключателе «Озвучка».
 */
object YummyAnime {
    private const val API = "https://api.yani.tv"
    private const val SUFFIX = " · Yummy"
    private const val MAX_DUBS = 6

    /** Порядок плееров по умолчанию; в плеере приложения можно переключить вручную. */
    val PLAYER_ORDER = listOf("Kodik", "Alloha", "CVH")

    private val sources = mutableStateMapOf<Int, List<EpisodeSource>>()
    val loading = mutableStateMapOf<Int, Boolean>()
    private val missing = HashSet<Int>()

    private val headers = mapOf("Lang" to "ru")

    fun get(malId: Int): List<EpisodeSource> = sources[malId].orEmpty()

    fun isYummy(source: EpisodeSource): Boolean = source.source.endsWith(SUFFIX)

    suspend fun load(anime: Anime) {
        val malId = anime.id
        if (malId <= 0 || malId in missing || loading[malId] == true || sources[malId] != null) return
        loading[malId] = true
        try {
            val animeId = findAnime(anime)
            if (animeId == null) {
                missing += malId
                return
            }
            val videos = (Http.getJson("$API/anime/$animeId/videos", headers) as? JSONObject)?.optJSONArray("response") ?: JSONArray()
            // Озвучка -> номер серии -> (плеер -> ссылка)
            val byDub = LinkedHashMap<String, MutableMap<Int, MutableMap<String, String>>>()
            for (i in 0 until videos.length()) {
                val v = videos.optJSONObject(i) ?: continue
                val data = v.optJSONObject("data") ?: continue
                val dubbing = data.optString("dubbing").trim()
                if (!dubbing.startsWith("Озвучка")) continue // субтитры пропускаем
                val n = v.optString("number").trim().toIntOrNull()?.takeIf { it > 0 } ?: continue
                val url = v.optString("iframe_url").trim().let { if (it.startsWith("//")) "https:$it" else it }
                if (!url.startsWith("https://")) continue
                val player = data.optString("player").removePrefix("Плеер").trim().ifEmpty { "Плеер" }
                val dub = dubbing.removePrefix("Озвучка").trim().ifEmpty { "Озвучка" }
                byDub.getOrPut(dub) { HashMap() }.getOrPut(n) { LinkedHashMap() }.putIfAbsent(player, url)
            }
            val list = byDub.entries
                .sortedByDescending { it.value.size }
                .take(MAX_DUBS)
                .map { (dub, byNumber) ->
                    EpisodeSource(
                        source = shortName(dub) + SUFFIX,
                        playlist = null,
                        episodes = byNumber.entries.sortedBy { it.key }.map { (n, players) ->
                            Episode(n, null, embeds = orderPlayers(players))
                        },
                        official = false,
                    )
                }
            if (list.isEmpty()) missing += malId else sources[malId] = list
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Exception) {
            // Нет сети / API недоступен.
        } finally {
            loading.remove(malId)
        }
    }

    private suspend fun findAnime(anime: Anime): Int? {
        val queries = listOfNotNull(anime.title, anime.altTitle).map { it.trim() }.filter { it.length >= 2 }.distinct()
        for (q in queries) {
            val arr = (Http.getJson("$API/search?limit=10&q=" + URLEncoder.encode(q, "UTF-8"), headers) as? JSONObject)
                ?.optJSONArray("response") ?: continue
            for (i in 0 until arr.length()) {
                val r = arr.optJSONObject(i) ?: continue
                if (r.optJSONObject("remote_ids")?.optInt("myanimelist_id") == anime.id) return r.optInt("anime_id").takeIf { it > 0 }
            }
        }
        return null
    }

    private fun orderPlayers(players: Map<String, String>): Map<String, String> {
        val ordered = LinkedHashMap<String, String>()
        PLAYER_ORDER.forEach { p -> players[p]?.let { ordered[p] = it } }
        players.forEach { (p, u) -> ordered.putIfAbsent(p, u) }
        return ordered
    }

    private fun shortName(dub: String): String =
        if (dub.length <= 22) dub else dub.take(21).trimEnd(' ', '&', ',') + "…"
}
