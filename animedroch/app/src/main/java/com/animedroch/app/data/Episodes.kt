package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateMapOf
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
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
    /** HLS-потоки по качеству (1080 / 720 / 480), если источник отдаёт несколько. */
    val hls: Map<Int, String> = emptyMap(),
    val previewUrl: String? = null,
    /** Опенинг / эндинг в секундах — для кнопки «Пропустить». */
    val openingSec: IntRange? = null,
    val endingSec: IntRange? = null,
)

data class EpisodeSource(
    val source: String,
    val playlist: String?,
    val episodes: List<Episode>,
    /** true — официальный канал правообладателя; false — сторонний источник (AniLibria). */
    val official: Boolean = true,
)

/**
 * Серии берутся из assets/episodes.json, а при запуске приложение пробует скачать свежую версию
 * этого файла из репозитория на GitHub — так новые серии появляются без пересборки APK.
 */
object Episodes {
    private const val REMOTE =
        "https://raw.githubusercontent.com/fandy-10/Igor/main/animedroch/app/src/main/assets/episodes.json"

    private var prefs: SharedPreferences? = null
    val sources = mutableStateMapOf<Int, EpisodeSource>()

    /** Ручная привязка тайтла к релизу AniLibria: "id": {"anilibria": 10294} в episodes.json. */
    private val anilibriaIds = HashMap<Int, Int>()

    fun anilibriaId(animeId: Int): Int? = anilibriaIds[animeId]

    fun load(context: Context) {
        prefs = context.getSharedPreferences("episodes", Context.MODE_PRIVATE)
        val cached = prefs?.getString("json", null)
        val bundled = context.assets.open("episodes.json").bufferedReader().use { it.readText() }
        val text = if (cached != null && runCatching { parse(cached) }.isSuccess) cached else bundled
        apply(parse(text))
        readAnilibriaIds(text)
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
        readAnilibriaIds(text)
        prefs?.edit()?.putString("json", text)?.apply()
    }

    /** Официальный источник из episodes.json, иначе серии AniLibria (если уже загружены). */
    fun get(animeId: Int): EpisodeSource? = sources[animeId] ?: AniLibria.get(animeId)

    private fun apply(map: Map<Int, EpisodeSource>) {
        sources.clear()
        sources.putAll(map)
    }

    private fun readAnilibriaIds(text: String) {
        val root = runCatching { JSONObject(text).getJSONObject("anime") }.getOrNull() ?: return
        anilibriaIds.clear()
        root.keys().forEach { key ->
            val id = key.toIntOrNull() ?: return@forEach
            root.optJSONObject(key)?.optInt("anilibria")?.takeIf { it > 0 }?.let { anilibriaIds[id] = it }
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
