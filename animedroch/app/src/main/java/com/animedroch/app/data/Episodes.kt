package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateMapOf
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

/** Одна серия: либо видео YouTube (ID), либо элемент плейлиста, либо прямая ссылка на MP4/HLS. */
data class Episode(
    val number: Int,
    val title: String?,
    val youtubeId: String? = null,
    val playlistId: String? = null,
    val playlistIndex: Int = 0,
    val url: String? = null,
    /** Потоки по качеству (1080 / 720 / 480): HLS или MP4, если источник отдаёт несколько. */
    val streams: Map<Int, String> = emptyMap(),
    val previewUrl: String? = null,
    /** Опенинг / эндинг в секундах — для кнопки «Пропустить». */
    val openingSec: IntRange? = null,
    val endingSec: IntRange? = null,
    /** Ссылка на веб-плеер (iframe Kodik): открывается во WebView, а не в ExoPlayer. */
    val iframeUrl: String? = null,
)

data class EpisodeSource(
    val source: String,
    val playlist: String?,
    val episodes: List<Episode>,
    /** true — официальный канал правообладателя; false — сторонняя озвучка (AniLibria, AnimeVost). */
    val official: Boolean = true,
    /** Откуда озвучка: "" — свой источник, "Kodik" — студия из Kodik API. */
    val provider: String = "",
)

/** Выбор качества для источников с несколькими потоками. Значение хранится на телефоне. */
object StreamQuality {
    val ALL = listOf(1080, 720, 480)
    private var prefs: SharedPreferences? = null

    var preferred: Int = 1080
        set(value) {
            field = value
            prefs?.edit()?.putInt("quality", value)?.apply()
        }

    fun init(context: Context) {
        prefs = context.getSharedPreferences("player", Context.MODE_PRIVATE)
        preferred = prefs?.getInt("quality", 1080) ?: 1080
    }

    /** Поток нужного качества, иначе ближайший доступный (сначала ниже, потом выше). */
    fun pick(streams: Map<Int, String>, quality: Int = preferred): String? {
        streams[quality]?.let { return it }
        return ALL.filter { it < quality }.firstNotNullOfOrNull { streams[it] }
            ?: ALL.reversed().firstNotNullOfOrNull { streams[it] }
            ?: streams.values.firstOrNull()
    }

    /** Качество, которое реально будет играть при выбранном [quality]. */
    fun effective(streams: Map<Int, String>, quality: Int = preferred): Int? {
        val url = pick(streams, quality) ?: return null
        return streams.entries.firstOrNull { it.value == url }?.key
    }
}

/** Кэш списка серий стороннего источника в SharedPreferences (JSON). */
object EpisodeCache {
    fun toJson(source: EpisodeSource): String {
        val arr = JSONArray()
        source.episodes.forEach { e ->
            val streams = JSONObject()
            e.streams.forEach { (q, u) -> streams.put(q.toString(), u) }
            arr.put(
                JSONObject()
                    .put("n", e.number)
                    .put("t", e.title ?: JSONObject.NULL)
                    .put("p", e.previewUrl ?: JSONObject.NULL)
                    .put("s", streams)
                    .put("i", e.iframeUrl ?: JSONObject.NULL)
                    .put("op", e.openingSec?.let { JSONArray().put(it.first).put(it.last) } ?: JSONObject.NULL)
                    .put("ed", e.endingSec?.let { JSONArray().put(it.first).put(it.last) } ?: JSONObject.NULL),
            )
        }
        return JSONObject().put("episodes", arr).toString()
    }

    fun fromJson(text: String, sourceName: String, provider: String = ""): EpisodeSource? {
        val arr = JSONObject(text).getJSONArray("episodes")
        val list = (0 until arr.length()).mapNotNull { i ->
            val o = arr.getJSONObject(i)
            // "hls" — ключ кэша версии 4.1.
            val s = o.optJSONObject("s") ?: o.optJSONObject("hls") ?: JSONObject()
            val streams = buildMap<Int, String> { s.keys().forEach { k -> k.toIntOrNull()?.let { put(it, s.getString(k)) } } }
            val iframe = if (o.isNull("i")) null else o.optString("i").ifBlank { null }
            if (streams.isEmpty() && iframe == null) return@mapNotNull null
            fun range(key: String) = o.optJSONArray(key)?.let { a -> a.optInt(0)..a.optInt(1) }
            Episode(
                number = o.getInt("n"),
                title = if (o.isNull("t")) null else o.optString("t").ifBlank { null },
                url = StreamQuality.pick(streams),
                streams = streams,
                previewUrl = if (o.isNull("p")) null else o.optString("p").ifBlank { null },
                openingSec = range("op"),
                endingSec = range("ed"),
                iframeUrl = iframe,
            )
        }
        return if (list.isEmpty()) null else EpisodeSource(sourceName, null, list, official = false, provider = provider)
    }
}

/**
 * Серии берутся из assets/episodes.json, а при запуске приложение пробует скачать свежую версию
 * этого файла из репозитория на GitHub — так новые серии появляются без пересборки APK.
 */
object Episodes {
    private const val REMOTE =
        "https://raw.githubusercontent.com/fandy-10/Igor/main/animedroch/app/src/main/assets/episodes.json"

    private var prefs: SharedPreferences? = null

    /** Официальные источники из episodes.json. */
    val sources = mutableStateMapOf<Int, EpisodeSource>()

    /** Выбранная пользователем озвучка для тайтла (имя источника). */
    private val selected = mutableStateMapOf<Int, String>()

    /** Ручная привязка тайтла к релизам озвучек в episodes.json: "id": {"anilibria": 10294, "animevost": 398}. */
    private val anilibriaIds = HashMap<Int, Int>()
    private val animevostIds = HashMap<Int, Int>()

    fun anilibriaId(animeId: Int): Int? = anilibriaIds[animeId]
    fun animevostId(animeId: Int): Int? = animevostIds[animeId]

    fun load(context: Context) {
        prefs = context.getSharedPreferences("episodes", Context.MODE_PRIVATE)
        prefs?.all?.forEach { (key, value) ->
            val id = key.removePrefix("dub_").takeIf { key.startsWith("dub_") }?.toIntOrNull()
            if (id != null && value is String) selected[id] = value
        }
        val cached = prefs?.getString("json", null)
        val bundled = context.assets.open("episodes.json").bufferedReader().use { it.readText() }
        val text = if (cached != null && runCatching { parse(cached) }.isSuccess) cached else bundled
        apply(parse(text))
        readDubIds(text)
    }

    suspend fun refresh() {
        val text = withContext(Dispatchers.IO) {
            runCatching {
                val c = URL(REMOTE).openConnection() as HttpURLConnection
                c.connectTimeout = 8000
                c.readTimeout = 8000
                try {
                    if (c.responseCode == 200) c.inputStream.bufferedReader().use { it.readText() } else null
                } finally {
                    c.disconnect()
                }
            }.getOrNull()
        } ?: return
        val parsed = runCatching { parse(text) }.getOrNull() ?: return
        apply(parsed)
        readDubIds(text)
        prefs?.edit()?.putString("json", text)?.apply()
    }

    /** Все доступные источники тайтла: официальный, затем AniLibria, AnimeVost и студии Kodik. */
    fun all(animeId: Int): List<EpisodeSource> =
        listOfNotNull(sources[animeId], AniLibria.get(animeId), Animevost.get(animeId)) + Kodik.get(animeId)

    /** Выбранный источник тайтла; по умолчанию — первый доступный (официальный в приоритете). */
    fun get(animeId: Int): EpisodeSource? {
        val list = all(animeId)
        return list.firstOrNull { it.source == selected[animeId] } ?: list.firstOrNull()
    }

    fun select(animeId: Int, sourceName: String) {
        selected[animeId] = sourceName
        prefs?.edit()?.putString("dub_$animeId", sourceName)?.apply()
    }

    /** Свежие списки серий озвучек: ссылки на видео в кэше могут устареть. */
    suspend fun refreshDubs(anime: Anime) = kotlinx.coroutines.coroutineScope {
        launch { AniLibria.load(anime, force = true) }
        launch { Animevost.load(anime, force = true) }
        launch { Kodik.load(anime, force = true) }
    }

    /** Идёт ли поиск серий у сторонних источников. */
    fun isLoading(animeId: Int): Boolean = AniLibria.loading[animeId] == true || Animevost.loading[animeId] == true || Kodik.loading[animeId] == true

    private fun apply(map: Map<Int, EpisodeSource>) {
        sources.clear()
        sources.putAll(map)
    }

    private fun readDubIds(text: String) {
        val root = runCatching { JSONObject(text).getJSONObject("anime") }.getOrNull() ?: return
        anilibriaIds.clear()
        animevostIds.clear()
        root.keys().forEach { key ->
            val id = key.toIntOrNull() ?: return@forEach
            val o = root.optJSONObject(key) ?: return@forEach
            o.optInt("anilibria").takeIf { it > 0 }?.let { anilibriaIds[id] = it }
            o.optInt("animevost").takeIf { it > 0 }?.let { animevostIds[id] = it }
        }
    }

    private fun parse(text: String): Map<Int, EpisodeSource> {
        val root = JSONObject(text).getJSONObject("anime")
        val result = HashMap<Int, EpisodeSource>()
        root.keys().forEach { key ->
            val id = key.toIntOrNull() ?: return@forEach
            val o = root.getJSONObject(key)
            val playlist = o.optString("playlist").ifBlank { null }
            val explicit = o.optJSONArray("episodes")
            val list = if (explicit != null && explicit.length() > 0) {
                (0 until explicit.length()).map { i ->
                    val e = explicit.getJSONObject(i)
                    Episode(
                        number = e.optInt("n", i + 1),
                        title = e.optString("title").ifBlank { null },
                        youtubeId = e.optString("youtube").ifBlank { null }?.let { y -> youtubeIdFrom(y) ?: y.takeIf { it.length == 11 } },
                        url = e.optString("url").ifBlank { null },
                    )
                }
            } else if (playlist != null) {
                val count = o.optInt("count", 12).coerceIn(1, 500)
                (1..count).map { n -> Episode(n, null, playlistId = playlist, playlistIndex = n - 1) }
            } else {
                emptyList()
            }
            if (list.isNotEmpty()) result[id] = EpisodeSource(o.optString("source").ifBlank { "YouTube" }, playlist, list)
        }
        return result
    }
}

/** Вытаскивает ID видео из ссылки YouTube (watch?v=, youtu.be/, embed/). */
fun youtubeIdFrom(url: String?): String? {
    if (url == null) return null
    val patterns = listOf(Regex("[?&]v=([A-Za-z0-9_-]{11})"), Regex("youtu\\.be/([A-Za-z0-9_-]{11})"), Regex("embed/([A-Za-z0-9_-]{11})"))
    return patterns.firstNotNullOfOrNull { it.find(url)?.groupValues?.get(1) }
}
