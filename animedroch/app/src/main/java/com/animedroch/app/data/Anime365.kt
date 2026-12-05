package com.animedroch.app.data

import android.webkit.CookieManager
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject

/**
 * Озвучки Anime365 (smotret-anime.com, API /api).
 *
 * Вход выполняется на странице сайта внутри приложения (WebView, см. Anime365LoginScreen):
 * логин и пароль вводятся только на smotret-anime.com, приложение их не видит и не хранит.
 * Сессия — cookie сайта в CookieManager; ими подписываются запросы к API.
 *
 * Тайтл находится точно по ID MyAnimeList (/api/series?myAnimeListId=), русские озвучки — одним
 * запросом /api/translations?seriesId=&type=voiceRu. Каждая студия — отдельный источник в
 * переключателе «Озвучка». Поток серии (/api/translations/embed/{id}) запрашивается при запуске
 * и доступен только после входа.
 */
object Anime365 {
    const val SITE = "https://smotret-anime.com"
    const val LOGIN_URL = "$SITE/users/login"
    private const val API = "$SITE/api"
    private const val SUFFIX = " · 365"
    private const val MAX_STUDIOS = 6

    data class Account(val loggedIn: Boolean, val name: String?, val premium: Boolean)

    var account by mutableStateOf(Account(loggedIn = false, name = null, premium = false))
        private set

    /** Источники-студии по ID MyAnimeList (в памяти на время запуска). */
    private val sources = mutableStateMapOf<Int, List<EpisodeSource>>()

    val loading = mutableStateMapOf<Int, Boolean>()

    /** Потоки по ID перевода: качество -> ссылка. */
    val streams = mutableStateMapOf<Int, Map<Int, String>>()

    private val missing = HashSet<Int>()

    fun get(malId: Int): List<EpisodeSource> = if (account.loggedIn) sources[malId].orEmpty() else emptyList()

    fun isAnime365(source: EpisodeSource): Boolean = source.source.endsWith(SUFFIX)

    private fun cookieHeader(): Map<String, String> {
        val cookie = CookieManager.getInstance().getCookie(SITE)
        return if (cookie.isNullOrBlank()) emptyMap() else mapOf("Cookie" to cookie)
    }

    /** Проверяет сессию через /api/me. */
    suspend fun refreshAccount() {
        val data = runCatching { (Http.getJson("$API/me", cookieHeader()) as? JSONObject)?.optJSONObject("data") }.getOrNull() ?: return
        val loggedIn = data.optBoolean("isLogined")
        account = Account(
            loggedIn = loggedIn,
            name = data.optString("name").takeIf { loggedIn && it.isNotBlank() },
            premium = data.optBoolean("isPremium"),
        )
        if (!loggedIn) {
            sources.clear()
            streams.clear()
        }
        missing.clear()
    }

    /** Выход: удаляем cookie сайта и сбрасываем кэш. */
    fun logout() {
        val cm = CookieManager.getInstance()
        val cookie = cm.getCookie(SITE).orEmpty()
        cookie.split(';').map { it.substringBefore('=').trim() }.filter { it.isNotEmpty() }.forEach { name ->
            cm.setCookie(SITE, "$name=; Max-Age=0; Path=/")
            cm.setCookie(".smotret-anime.com", "$name=; Max-Age=0; Path=/")
        }
        cm.flush()
        account = Account(loggedIn = false, name = null, premium = false)
        sources.clear()
        streams.clear()
        missing.clear()
    }

    /** Загружает студии озвучки тайтла. Только после входа: без него видео всё равно недоступно. */
    suspend fun load(anime: Anime) {
        val malId = anime.id
        if (!account.loggedIn || malId <= 0 || malId in missing || loading[malId] == true || sources[malId] != null) return
        loading[malId] = true
        try {
            val series = (Http.getJson("$API/series?myAnimeListId=$malId&fields=id,type,episodes") as? JSONObject)
                ?.optJSONArray("data")?.optJSONObject(0)
            if (series == null) {
                missing += malId
                return
            }
            // ID серии Anime365 -> номер серии. Трейлеры (preview) и неактивные серии пропускаем.
            val numbers = HashMap<Int, Int>()
            val eps = series.optJSONArray("episodes") ?: JSONArray()
            for (i in 0 until eps.length()) {
                val e = eps.optJSONObject(i) ?: continue
                if (e.optString("episodeType") == "preview" || e.optInt("isActive", 1) != 1) continue
                val n = e.optString("episodeInt").toIntOrNull() ?: continue
                if (n > 0) numbers[e.optInt("id")] = n
            }
            val seriesId = series.optInt("id")
            val translations = (Http.getJson(
                "$API/translations?seriesId=$seriesId&type=voiceRu&limit=5000&fields=id,episodeId,authorsSummary,isActive",
            ) as? JSONObject)?.optJSONArray("data") ?: JSONArray()

            // Студия -> (номер серии -> ID перевода)
            val byStudio = LinkedHashMap<String, MutableMap<Int, Int>>()
            for (i in 0 until translations.length()) {
                val t = translations.optJSONObject(i) ?: continue
                if (t.optInt("isActive", 1) != 1) continue
                val n = numbers[t.optInt("episodeId")] ?: continue
                val studio = t.optString("authorsSummary").trim()
                if (studio.isEmpty()) continue
                byStudio.getOrPut(studio) { HashMap() }.putIfAbsent(n, t.optInt("id"))
            }
            val list = byStudio.entries
                .sortedByDescending { it.value.size }
                .take(MAX_STUDIOS)
                .map { (studio, byNumber) ->
                    EpisodeSource(
                        source = shortName(studio) + SUFFIX,
                        playlist = null,
                        episodes = byNumber.entries.sortedBy { it.key }.map { (n, tid) -> Episode(n, null, translationId = tid) },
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

    sealed class StreamResult {
        data class Ok(val streams: Map<Int, String>) : StreamResult()
        object NeedLogin : StreamResult()
        data class Failed(val message: String) : StreamResult()
    }

    /** Запрашивает поток перевода. Ответ API: data.stream[{height, urls[]}] / data.download[{height, url}]. */
    suspend fun resolve(translationId: Int): StreamResult {
        streams[translationId]?.let { return StreamResult.Ok(it) }
        val json = runCatching { Http.getJson("$API/translations/embed/$translationId", cookieHeader()) as? JSONObject }
            .getOrElse { return StreamResult.Failed(it.message ?: "Ошибка сети") }
            ?: return StreamResult.Failed("Перевод не найден")
        json.optJSONObject("error")?.let { err ->
            return if (err.optInt("code") == 403) {
                refreshAccount()
                StreamResult.NeedLogin
            } else {
                StreamResult.Failed(err.optString("message").ifBlank { "Ошибка Anime365" })
            }
        }
        val data = json.optJSONObject("data") ?: return StreamResult.Failed("Пустой ответ Anime365")
        val result = HashMap<Int, String>()
        data.optJSONArray("stream")?.let { arr ->
            for (i in 0 until arr.length()) {
                val s = arr.optJSONObject(i) ?: continue
                val url = s.optJSONArray("urls")?.optString(0)?.takeIf { it.startsWith("http") } ?: continue
                result.putIfAbsent(bucket(s.optInt("height")), url)
            }
        }
        if (result.isEmpty()) data.optJSONArray("download")?.let { arr ->
            for (i in 0 until arr.length()) {
                val d = arr.optJSONObject(i) ?: continue
                val url = d.optString("url").takeIf { it.startsWith("http") } ?: continue
                result.putIfAbsent(bucket(d.optInt("height")), url)
            }
        }
        if (result.isEmpty()) return StreamResult.Failed("Anime365 не отдал видео — возможно, для этой озвучки нужна подписка")
        streams[translationId] = result
        return StreamResult.Ok(result)
    }

    /** Высота кадра -> ближайшее качество из StreamQuality.ALL (360p и ниже — отдельно). */
    private fun bucket(height: Int): Int = when {
        height >= 1000 -> 1080
        height >= 700 -> 720
        height >= 450 -> 480
        else -> 360
    }

    private fun shortName(studio: String): String =
        if (studio.length <= 22) studio else studio.take(21).trimEnd(' ', '&', ',') + "…"
}
