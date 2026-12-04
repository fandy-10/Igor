package com.animedroch.app.data

import android.content.Context
import androidx.compose.runtime.mutableStateListOf
import org.json.JSONArray
import org.json.JSONObject

/** Избранное: хранится в SharedPreferences, наружу отдаётся как наблюдаемый список. */
class Favorites(context: Context) {
    private val prefs = context.getSharedPreferences("favorites", Context.MODE_PRIVATE)
    val items = mutableStateListOf<Anime>()

    init {
        val raw = prefs.getString("items", null)
        if (raw != null) {
            runCatching {
                val arr = JSONArray(raw)
                for (i in 0 until arr.length()) items.add(fromJson(arr.getJSONObject(i)))
            }
        }
    }

    fun contains(id: Int) = items.any { it.id == id }

    fun toggle(anime: Anime) {
        val idx = items.indexOfFirst { it.id == anime.id }
        if (idx >= 0) items.removeAt(idx) else items.add(0, anime)
        save()
    }

    private fun save() {
        val arr = JSONArray()
        items.forEach { arr.put(toJson(it)) }
        prefs.edit().putString("items", arr.toString()).apply()
    }

    private fun toJson(a: Anime) = JSONObject().apply {
        put("id", a.id)
        put("title", a.title)
        put("image", a.imageUrl ?: "")
        put("score", a.score ?: 0.0)
        put("type", a.type ?: "")
        put("year", a.year ?: 0)
        put("episodes", a.episodes ?: 0)
        put("genres", JSONArray(a.genres))
    }

    private fun fromJson(o: JSONObject): Anime {
        val g = o.optJSONArray("genres")
        return Anime(
            id = o.getInt("id"),
            title = o.optString("title"),
            titleJapanese = null,
            imageUrl = o.optString("image").ifBlank { null },
            bannerUrl = null,
            score = o.optDouble("score", 0.0).takeIf { it > 0 },
            episodes = o.optInt("episodes").takeIf { it > 0 },
            type = o.optString("type").ifBlank { null },
            year = o.optInt("year").takeIf { it > 0 },
            status = null,
            synopsis = null,
            genres = if (g == null) emptyList() else (0 until g.length()).map { g.optString(it) },
            studios = emptyList(),
            rank = null,
            members = null,
            duration = null,
            rating = null,
        )
    }
}
