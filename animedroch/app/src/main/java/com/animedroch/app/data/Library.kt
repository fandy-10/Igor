package com.animedroch.app.data

import android.content.Context
import androidx.compose.runtime.mutableStateMapOf
import org.json.JSONArray
import org.json.JSONObject

enum class ListStatus(val title: String, val emoji: String) {
    WATCHING("Смотрю", "👀"),
    PLANNED("В планах", "📌"),
    COMPLETED("Просмотрено", "✅"),
    ON_HOLD("Отложено", "⏸️"),
    DROPPED("Брошено", "💔"),
}

data class LibraryEntry(
    val anime: Anime,
    val status: ListStatus?,
    val favorite: Boolean,
    val updatedAt: Long,
)

/** Списки пользователя (смотрю, в планах, просмотрено…) и «любимое». Хранится в SharedPreferences. */
class Library(context: Context) {
    private val prefs = context.getSharedPreferences("library", Context.MODE_PRIVATE)
    val entries = mutableStateMapOf<Int, LibraryEntry>()

    init {
        prefs.getString("entries", null)?.let { raw ->
            runCatching {
                val arr = JSONArray(raw)
                for (i in 0 until arr.length()) {
                    val e = fromJson(arr.getJSONObject(i))
                    entries[e.anime.id] = e
                }
            }
        }
        migrateOldFavorites(context)
    }

    fun entry(id: Int): LibraryEntry? = entries[id]

    fun setStatus(anime: Anime, status: ListStatus?) {
        val old = entries[anime.id]
        update(anime, status, old?.favorite ?: false)
    }

    fun toggleFavorite(anime: Anime) {
        val old = entries[anime.id]
        update(anime, old?.status, !(old?.favorite ?: false))
    }

    fun list(status: ListStatus?): List<LibraryEntry> =
        entries.values.filter { if (status == null) it.status != null || it.favorite else it.status == status }
            .sortedByDescending { it.updatedAt }

    fun favorites(): List<LibraryEntry> = entries.values.filter { it.favorite }.sortedByDescending { it.updatedAt }

    fun count(status: ListStatus): Int = entries.values.count { it.status == status }

    fun favoriteCount(): Int = entries.values.count { it.favorite }

    private fun update(anime: Anime, status: ListStatus?, favorite: Boolean) {
        if (status == null && !favorite) entries.remove(anime.id)
        else entries[anime.id] = LibraryEntry(anime, status, favorite, System.currentTimeMillis())
        save()
    }

    private fun save() {
        val arr = JSONArray()
        entries.values.forEach { arr.put(toJson(it)) }
        prefs.edit().putString("entries", arr.toString()).apply()
    }

    private fun migrateOldFavorites(context: Context) {
        val old = context.getSharedPreferences("favorites", Context.MODE_PRIVATE)
        val raw = old.getString("items", null) ?: return
        runCatching {
            val arr = JSONArray(raw)
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val id = o.getInt("id")
                if (entries[id] == null) {
                    val anime = Catalog.get(id) ?: Anime(
                        id = id, title = o.optString("title"), altTitle = null,
                        imageUrl = o.optString("image").ifBlank { null },
                        score = o.optDouble("score", 0.0).takeIf { it > 0 },
                        episodes = o.optInt("episodes").takeIf { it > 0 },
                        type = o.optString("type").ifBlank { null },
                        year = o.optInt("year").takeIf { it > 0 },
                        status = null, synopsis = null, genres = emptyList(),
                    )
                    entries[id] = LibraryEntry(anime, null, true, System.currentTimeMillis())
                }
            }
        }
        old.edit().clear().apply()
        save()
    }

    private fun toJson(e: LibraryEntry) = JSONObject().apply {
        val a = e.anime
        put("id", a.id)
        put("title", a.title)
        put("alt", a.altTitle ?: "")
        put("image", a.imageUrl ?: "")
        put("score", a.score ?: 0.0)
        put("type", a.type ?: "")
        put("year", a.year ?: 0)
        put("episodes", a.episodes ?: 0)
        put("genres", JSONArray(a.genres))
        put("status", e.status?.name ?: "")
        put("favorite", e.favorite)
        put("updatedAt", e.updatedAt)
    }

    private fun fromJson(o: JSONObject): LibraryEntry {
        val id = o.getInt("id")
        val g = o.optJSONArray("genres")
        val anime = Catalog.get(id) ?: Anime(
            id = id,
            title = o.optString("title"),
            altTitle = o.optString("alt").ifBlank { null },
            imageUrl = o.optString("image").ifBlank { null },
            score = o.optDouble("score", 0.0).takeIf { it > 0 },
            episodes = o.optInt("episodes").takeIf { it > 0 },
            type = o.optString("type").ifBlank { null },
            year = o.optInt("year").takeIf { it > 0 },
            status = null,
            synopsis = null,
            genres = if (g == null) emptyList() else (0 until g.length()).map { g.optString(it) },
        )
        val status = o.optString("status").ifBlank { null }?.let { s -> ListStatus.entries.firstOrNull { it.name == s } }
        return LibraryEntry(anime, status, o.optBoolean("favorite"), o.optLong("updatedAt"))
    }
}
