package com.animedroch.app.data

import android.content.Context
import org.json.JSONObject

data class Section(val key: String, val title: String, val emoji: String)

/**
 * Встроенный каталог: русские названия и описания из assets/catalog.json.
 * Постеры и оценки (assets/posters, assets/catalog_meta.json) добавляются при сборке в CI.
 */
object Catalog {
    var sections: List<Section> = emptyList()
        private set
    var all: List<Anime> = emptyList()
        private set
    private var byId: Map<Int, Anime> = emptyMap()

    /** Подборка для карусели на главной. */
    val editorsPicks = listOf(52991, 5114, 16498, 38000, 40748, 50265, 32281, 9253, 57334, 199)

    val genreEmoji = mapOf(
        "Экшен" to "💥", "Приключения" to "🗺️", "Комедия" to "😂", "Драма" to "🎭",
        "Фэнтези" to "🧙", "Романтика" to "💕", "Фантастика" to "🚀", "Повседневность" to "☕",
        "Ужасы" to "👻", "Детектив" to "🔍", "Триллер" to "🔪", "Спорт" to "⚽",
        "Сверхъестественное" to "🔮", "Исекай" to "🌀", "Музыка" to "🎸", "Психология" to "🧠",
        "Меха" to "🤖", "Школа" to "🏫", "Тайна" to "🗝️",
    )

    val genres: List<String> get() =
        all.flatMap { it.genres }.groupingBy { it }.eachCount().entries.sortedByDescending { it.value }.map { it.key }

    fun load(context: Context) {
        if (all.isNotEmpty()) return
        val json = JSONObject(context.assets.open("catalog.json").bufferedReader().use { it.readText() })
        val meta = runCatching {
            JSONObject(context.assets.open("catalog_meta.json").bufferedReader().use { it.readText() })
        }.getOrNull()
        val posters = runCatching { context.assets.list("posters")?.toSet() }.getOrNull() ?: emptySet()

        val secArr = json.getJSONArray("sections")
        sections = (0 until secArr.length()).map {
            val o = secArr.getJSONObject(it)
            Section(o.getString("key"), o.getString("title"), o.getString("emoji"))
        }

        val arr = json.getJSONArray("anime")
        all = (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            val id = o.getInt("id")
            val m = meta?.optJSONObject(id.toString())
            val image = when {
                "$id.webp" in posters -> "file:///android_asset/posters/$id.webp"
                m != null && !m.isNull("image") -> m.optString("image")
                else -> null
            }
            Anime(
                id = id,
                title = o.getString("title"),
                altTitle = o.optString("original").ifBlank { null },
                imageUrl = image,
                score = m?.let { if (it.isNull("score")) null else it.optDouble("score") }?.takeIf { !it.isNaN() && it > 0 },
                episodes = if (o.isNull("episodes")) null else o.optInt("episodes"),
                type = o.optString("type").ifBlank { null },
                year = o.optInt("year").takeIf { it > 0 },
                status = m?.optString("status")?.ifBlank { null }?.takeIf { it != "null" },
                synopsis = o.optString("description"),
                genres = o.getJSONArray("genres").let { g -> (0 until g.length()).map { g.getString(it) } },
                studios = m?.optJSONArray("studios")?.let { s -> (0 until s.length()).map { s.getString(it) } } ?: emptyList(),
                rank = m?.let { if (it.isNull("rank")) null else it.optInt("rank") },
                members = m?.let { if (it.isNull("members")) null else it.optInt("members") },
                duration = m?.optString("duration")?.takeIf { it.isNotBlank() && it != "null" },
                rating = m?.optString("rating")?.takeIf { it.isNotBlank() && it != "null" },
                url = m?.optString("url")?.takeIf { it.isNotBlank() && it != "null" },
                trailerUrl = m?.optString("trailer")?.takeIf { it.isNotBlank() && it != "null" },
                sections = o.getJSONArray("sections").let { s -> (0 until s.length()).map { s.getString(it) } },
                local = true,
            )
        }
        byId = all.associateBy { it.id }
    }

    fun get(id: Int): Anime? = byId[id]

    fun section(key: String): Section? = sections.firstOrNull { it.key == key }

    fun inSection(key: String): List<Anime> = all.filter { key in it.sections }

    /** Если тайтл есть во встроенном каталоге — берём русскую версию. */
    fun localize(anime: Anime): Anime = byId[anime.id] ?: anime

    fun localize(list: List<Anime>): List<Anime> = list.map { localize(it) }

    /** Подмешивает онлайн-данные (трейлер, студии, оценку) к русской карточке. */
    fun merge(local: Anime, remote: Anime): Anime = local.copy(
        imageUrl = local.imageUrl ?: remote.imageUrl,
        score = local.score ?: remote.score,
        status = local.status ?: remote.status,
        studios = local.studios.ifEmpty { remote.studios },
        rank = local.rank ?: remote.rank,
        members = local.members ?: remote.members,
        duration = local.duration ?: remote.duration,
        rating = local.rating ?: remote.rating,
        url = local.url ?: remote.url,
        trailerUrl = local.trailerUrl ?: remote.trailerUrl,
    )

    fun search(query: String): List<Anime> {
        val q = query.trim().lowercase()
        if (q.isEmpty()) return emptyList()
        return all.filter {
            it.title.lowercase().contains(q) || (it.altTitle?.lowercase()?.contains(q) == true)
        }
    }

    fun byGenre(genre: String): List<Anime> = all.filter { genre in it.genres }

    fun similar(anime: Anime): List<Anime> = all
        .filter { it.id != anime.id }
        .map { it to (it.sections.intersect(anime.sections.toSet()).size * 2 + it.genres.intersect(anime.genres.toSet()).size) }
        .filter { it.second > 1 }
        .sortedByDescending { it.second }
        .take(12)
        .map { it.first }
}
