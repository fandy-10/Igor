package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateMapOf
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/**
 * Серии с AniLibria (API v1, https://anilibria.top/api/v1).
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
    private const val USER_AGENT = "Animedroch/4.2 (Android)"

    /** Качества HLS в порядке убывания. */
    val QUALITIES = listOf(1080, 720, 480)

    private var prefs: SharedPreferences? = null

    /** Серии по ID MyAnimeList. */
    val sources = mutableStateMapOf<Int, EpisodeSource>()

    /** Тайтлы, для которых сейчас идёт поиск (для индикатора на странице тайтла). */
    val loading = mutableStateMapOf<Int, Boolean>()

    /** Тайтлы, которых нет на AniLibria (в рамках текущего запуска). */
    private val missing = HashSet<Int>()

    var preferredQuality: Int = 1080
        set(value) {
            field = value
            prefs?.edit()?.putInt("quality", value)?.apply()
        }

    fun init(context: Context) {
        val p = context.getSharedPreferences("anilibria", Context.MODE_PRIVATE)
        prefs = p
        preferredQuality = p.getInt("quality", 1080)
        p.all.forEach { (key, value) ->
            if (!key.startsWith("src_") || value !is String) return@forEach
            val malId = key.removePrefix("src_").toIntOrNull() ?: return@forEach
            runCatching { parseCached(value) }.getOrNull()?.let { sources[malId] = it }
        }
    }

    fun get(malId: Int): EpisodeSource? = sources[malId]

    /** Ищет релиз и обновляет список серий. Безопасно вызывать повторно. */
    suspend fun load(anime: Anime) {
        val malId = anime.id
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
            val release = getJson("$API/anime/releases/$releaseId?exclude=torrents,members,sponsors") as? JSONObject ?: return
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
            prefs?.edit()?.putString("src_$malId", serialize(source))?.apply()
        } catch (_: Exception) {
            // Нет сети / API недоступен — остаёмся на кэше.
        } finally {
            loading.remove(malId)
        }
    }

    /** Поиск по оригинальному и русскому названию; совпадение только по ID MyAnimeList. */
    private suspend fun findRelease(anime: Anime): Int? {
        val queries = listOfNotNull(anime.altTitle, anime.title)
            .map { it.trim() }
            .filter { it.length >= 2 }
            .distinct()
        for (q in queries) {
            val arr = getJson("$API/app/search/releases?query=" + URLEncoder.encode(q, "UTF-8")) as? JSONArray ?: continue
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
            val hls = buildMap<Int, String> {
                QUALITIES.forEach { q -> e.optStringOrNull("hls_$q")?.let { put(q, absolute(it)) } }
            }
            if (hls.isEmpty()) return@mapNotNull null
            val name = e.optStringOrNull("name") ?: e.optStringOrNull("name_english")
            val preview = e.optJSONObject("preview")
            Episode(
                number = ordinal.toInt(),
                title = name,
                url = pick(hls, preferredQuality),
                hls = hls,
                previewUrl = (preview?.optJSONObject("optimized")?.optStringOrNull("src") ?: preview?.optStringOrNull("src"))?.let(::absolute),
                openingSec = e.optJSONObject("opening")?.range(),
                endingSec = e.optJSONObject("ending")?.range(),
            )
        }.sortedBy { it.number }.distinctBy { it.number }
    }

    /** Ссылка нужного качества, иначе ближайшего доступного (сначала ниже, потом выше). */
    fun pick(hls: Map<Int, String>, quality: Int): String? {
        hls[quality]?.let { return it }
        return QUALITIES.filter { it < quality }.firstNotNullOfOrNull { hls[it] }
            ?: QUALITIES.reversed().firstNotNullOfOrNull { hls[it] }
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

    // ---------- Кэш на телефоне ----------

    private fun serialize(source: EpisodeSource): String {
        val arr = JSONArray()
        source.episodes.forEach { e ->
            val hls = JSONObject()
            e.hls.forEach { (q, u) -> hls.put(q.toString(), u) }
            arr.put(
                JSONObject()
                    .put("n", e.number)
                    .put("t", e.title ?: JSONObject.NULL)
                    .put("p", e.previewUrl ?: JSONObject.NULL)
                    .put("hls", hls)
                    .put("op", e.openingSec?.let { JSONArray().put(it.first).put(it.last) } ?: JSONObject.NULL)
                    .put("ed", e.endingSec?.let { JSONArray().put(it.first).put(it.last) } ?: JSONObject.NULL),
            )
        }
        return JSONObject().put("episodes", arr).toString()
    }

    private fun parseCached(text: String): EpisodeSource? {
        val arr = JSONObject(text).getJSONArray("episodes")
        val list = (0 until arr.length()).mapNotNull { i ->
            val o = arr.getJSONObject(i)
            val h = o.optJSONObject("hls") ?: return@mapNotNull null
            val hls = buildMap<Int, String> { h.keys().forEach { k -> k.toIntOrNull()?.let { put(it, h.getString(k)) } } }
            if (hls.isEmpty()) return@mapNotNull null
            fun r(key: String) = o.optJSONArray(key)?.let { a -> a.optInt(0)..a.optInt(1) }
            Episode(
                number = o.getInt("n"),
                title = o.optStringOrNull("t"),
                url = pick(hls, preferredQuality),
                hls = hls,
                previewUrl = o.optStringOrNull("p"),
                openingSec = r("op"),
                endingSec = r("ed"),
            )
        }
        return if (list.isEmpty()) null else EpisodeSource(SOURCE_NAME, null, list, official = false)
    }

    // ---------- Сеть ----------

    /** JSONObject / JSONArray при HTTP 200, null при 404; остальные ошибки — исключение. */
    private suspend fun getJson(url: String): Any? = withContext(Dispatchers.IO) {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 10_000
        c.readTimeout = 15_000
        c.setRequestProperty("Accept", "application/json")
        c.setRequestProperty("User-Agent", USER_AGENT)
        try {
            when (val code = c.responseCode) {
                200 -> {
                    val text = c.inputStream.bufferedReader().use { it.readText() }.trim()
                    if (text.startsWith("[")) JSONArray(text) else JSONObject(text)
                }
                404 -> null
                else -> throw java.io.IOException("HTTP $code")
            }
        } finally {
            c.disconnect()
        }
    }
}
