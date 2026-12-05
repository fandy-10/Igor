package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateMapOf
import com.animedroch.app.data.kodik.ApiClient
import com.animedroch.app.data.kodik.KodikEpisode
import com.animedroch.app.data.kodik.KodikResult
import com.animedroch.app.data.kodik.groupByStudio
import retrofit2.HttpException
import java.io.IOException
import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.abs

/**
 * Озвучки из Kodik API (https://kodikapi.com/search).
 *
 * Тайтл ищется по shikimori_id (совпадает с ID MyAnimeList), а если Kodik его не знает — по названию
 * с проверкой года. Результаты группируются по студии (translation.title): каждая студия — отдельная
 * озвучка в переключателе. Ссылки серий ведут на веб-плеер Kodik, он открывается во WebView.
 */
object Kodik {
    const val PROVIDER = "Kodik"

    /** Имена собственных источников: студия Kodik с таким же названием получит приписку. */
    private val RESERVED = setOf(AniLibria.SOURCE_NAME, Animevost.SOURCE_NAME)

    private var prefs: SharedPreferences? = null

    /** Студии озвучки по ID MyAnimeList. */
    val sources = mutableStateMapOf<Int, List<EpisodeSource>>()

    val loading = mutableStateMapOf<Int, Boolean>()

    /** Почему у тайтла нет студий Kodik (показывается под списком серий). */
    val status = mutableStateMapOf<Int, String>()

    private val missing = HashSet<Int>()

    val enabled: Boolean get() = ApiClient.TOKEN.isNotBlank()

    fun init(context: Context) {
        val p = context.getSharedPreferences("kodik", Context.MODE_PRIVATE)
        prefs = p
        p.all.forEach { (key, value) ->
            if (!key.startsWith("src_") || value !is String) return@forEach
            val malId = key.removePrefix("src_").toIntOrNull() ?: return@forEach
            // Ссылки старого кэша переводим на новый домен плеера.
            runCatching { fromCache(value.replace("//kodik.info/", "//kodikplayer.com/")) }.getOrNull()?.takeIf { it.isNotEmpty() }?.let { sources[malId] = it }
        }
    }

    fun get(malId: Int): List<EpisodeSource> = sources[malId].orEmpty()

    suspend fun load(anime: Anime, force: Boolean = false) {
        val malId = anime.id
        if (force) missing.remove(malId)
        if (!enabled) {
            status[malId] = "Kodik: токен не задан в сборке"
            return
        }
        if (malId <= 0 || malId in missing || loading[malId] == true) return
        loading[malId] = true
        try {
            val results = search(anime)
            val studios = toSources(groupByStudio(results), isMovie = anime.type == "Movie")
            if (studios.isEmpty()) {
                if (sources[malId] == null) missing += malId
                status[malId] = "Kodik: этого тайтла в базе нет"
                return
            }
            status.remove(malId)
            sources[malId] = studios
            prefs?.edit()?.putString("src_$malId", toCache(studios))?.apply()
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: KodikError) {
            status[malId] = "Kodik: ${e.message}"
        } catch (e: HttpException) {
            val body = runCatching { e.response()?.errorBody()?.string() }.getOrNull()?.take(160).orEmpty()
            status[malId] = "Kodik: HTTP ${e.code()} $body".trim()
        } catch (e: IOException) {
            status[malId] = "Kodik: нет связи с kodik-api.com (${e.javaClass.simpleName})"
        } catch (e: Exception) {
            // Остаёмся на кэше, но показываем причину.
            status[malId] = "Kodik: ошибка ${e.javaClass.simpleName}: ${e.message.orEmpty().take(160)}"
        } finally {
            loading.remove(malId)
        }
    }

    private suspend fun search(anime: Anime): List<KodikResult> {
        val first = ApiClient.call { it.search(ApiClient.TOKEN, shikimoriId = anime.id) }
        first.error?.takeIf { it.isNotBlank() }?.let { throw KodikError(it) }
        val byId = first.results.orEmpty()
        if (byId.isNotEmpty()) return byId
        val wanted = listOfNotNull(anime.title, anime.altTitle).map(::normalize).filter { it.isNotEmpty() }.toSet()
        for (q in listOfNotNull(anime.altTitle, anime.title).map { it.trim() }.filter { it.length >= 2 }.distinct()) {
            val found = ApiClient.call { it.search(ApiClient.TOKEN, title = q) }.results.orEmpty().filter { r ->
                val idOk = r.shikimoriId?.toIntOrNull() == anime.id
                val nameOk = listOfNotNull(r.title, r.titleOrig).any { normalize(it) in wanted }
                val yearOk = anime.year == null || r.year == null || abs(r.year - anime.year) <= 1
                idOk || (nameOk && yearOk)
            }
            if (found.isNotEmpty()) return found
        }
        return emptyList()
    }

    /** Студия -> источник серий. Несколько сезонов нумеруются подряд. */
    private fun toSources(grouped: Map<String, List<KodikEpisode>>, isMovie: Boolean): List<EpisodeSource> =
        grouped.mapNotNull { (studio, eps) ->
            val main = eps.filter { it.season > 0 }.ifEmpty { eps }
            val multiSeason = main.map { it.season }.distinct().size > 1
            val episodes = main.mapIndexed { i, e ->
                Episode(
                    number = if (multiSeason) i + 1 else e.number,
                    title = if (multiSeason) "${e.season} сезон, ${e.number} серия" else null,
                    iframeUrl = e.link,
                )
            }.let { if (isMovie) it.take(1) else it }.distinctBy { it.number }
            if (episodes.isEmpty()) return@mapNotNull null
            val name = if (studio in RESERVED) "$studio · Kodik" else studio
            EpisodeSource(name, null, episodes, official = false, provider = PROVIDER)
        }.distinctBy { it.source }

    private fun toCache(list: List<EpisodeSource>): String {
        val arr = JSONArray()
        list.forEach { arr.put(JSONObject().put("name", it.source).put("data", EpisodeCache.toJson(it))) }
        return arr.toString()
    }

    private fun fromCache(text: String): List<EpisodeSource> {
        val arr = JSONArray(text)
        return (0 until arr.length()).mapNotNull { i ->
            val o = arr.optJSONObject(i) ?: return@mapNotNull null
            EpisodeCache.fromJson(o.getString("data"), o.getString("name"), PROVIDER)
        }
    }

    private class KodikError(message: String) : Exception(message)

    private fun normalize(s: String): String =
        s.lowercase().replace('ё', 'е').replace(NON_ALNUM, "")

    private val NON_ALNUM = Regex("[^0-9a-zа-я]")
}
