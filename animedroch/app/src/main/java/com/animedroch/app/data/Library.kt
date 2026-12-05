package com.animedroch.app.data

import android.content.Context
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import org.json.JSONArray
import org.json.JSONObject

enum class ListStatus(val title: String) {
    WATCHING("Смотрю"),
    PLANNED("В планах"),
    COMPLETED("Просмотрено"),
    ON_HOLD("Отложено"),
    DROPPED("Брошено"),
}

data class LibraryEntry(
    val anime: Anime,
    val status: ListStatus?,
    val favorite: Boolean,
    val updatedAt: Long,
    /** Когда добавлен в «Любимое» — порядок мест №1…№10. */
    val favoritedAt: Long = 0L,
)

/** Пользовательская подборка аниме (например «Любимые сёнены»). Хранится в аккаунте вместе со списками. */
data class AnimeCollection(
    val id: String,
    val name: String,
    val items: List<Anime>,
    val updatedAt: Long,
)

/** Списки пользователя (смотрю, в планах, просмотрено…) и «любимое» (до 10 тайтлов). Хранится в SharedPreferences. */
class Library(context: Context) {
    companion object {
        const val MAX_FAVORITES = 10
    }

    private val prefs = context.getSharedPreferences("library", Context.MODE_PRIVATE)
    val entries = mutableStateMapOf<Int, LibraryEntry>()

    /** Подборки пользователя. */
    val collections = mutableStateListOf<AnimeCollection>()

    /** Удалённые из списков тайтлы: ID -> время удаления (чтобы синхронизация не вернула их обратно). */
    private val removed = HashMap<Int, Long>()

    /** Удалённые подборки: id -> время удаления. */
    private val colRemoved = HashMap<String, Long>()

    /** Вызывается после каждого изменения (синхронизация с аккаунтом). */
    var onChange: (() -> Unit)? = null

    init {
        prefs.getString("removed", null)?.let { raw ->
            runCatching {
                val o = JSONObject(raw)
                o.keys().forEach { k -> k.toIntOrNull()?.let { removed[it] = o.optLong(k) } }
            }
        }
        prefs.getString("entries", null)?.let { raw ->
            runCatching {
                val arr = JSONArray(raw)
                for (i in 0 until arr.length()) {
                    val e = fromJson(arr.getJSONObject(i))
                    entries[e.anime.id] = e
                }
            }
        }
        prefs.getString("collections", null)?.let { raw -> runCatching { loadCollections(JSONArray(raw)) } }
        prefs.getString("colRemoved", null)?.let { raw ->
            runCatching {
                val o = JSONObject(raw)
                o.keys().forEach { k -> colRemoved[k] = o.optLong(k) }
            }
        }
        migrateOldFavorites(context)
    }

    // ---------- Подборки ----------

    fun createCollection(name: String): AnimeCollection {
        val c = AnimeCollection("c${System.currentTimeMillis()}_${(0..9999).random()}", name.trim().ifBlank { "Подборка" }, emptyList(), System.currentTimeMillis())
        collections.add(0, c)
        save(); onChange?.invoke()
        return c
    }

    fun renameCollection(id: String, name: String) = updateCollection(id) { it.copy(name = name.trim().ifBlank { it.name }) }

    fun deleteCollection(id: String) {
        collections.removeAll { it.id == id }
        colRemoved[id] = System.currentTimeMillis()
        save(); onChange?.invoke()
    }

    fun inCollection(id: String, animeId: Int): Boolean = collections.firstOrNull { it.id == id }?.items?.any { it.id == animeId } == true

    fun toggleInCollection(id: String, anime: Anime) = updateCollection(id) { c ->
        val items = if (c.items.any { it.id == anime.id }) c.items.filter { it.id != anime.id } else c.items + anime
        c.copy(items = items)
    }

    fun collection(id: String): AnimeCollection? = collections.firstOrNull { it.id == id }

    private fun updateCollection(id: String, block: (AnimeCollection) -> AnimeCollection) {
        val i = collections.indexOfFirst { it.id == id }
        if (i < 0) return
        collections[i] = block(collections[i]).copy(updatedAt = System.currentTimeMillis())
        save(); onChange?.invoke()
    }

    fun entry(id: Int): LibraryEntry? = entries[id]

    fun setStatus(anime: Anime, status: ListStatus?) {
        val old = entries[anime.id]
        update(anime, status, old?.favorite ?: false, old?.favoritedAt ?: 0L)
    }

    /** Добавить в «Любимое» или убрать. false — уже занято 10 мест. */
    fun toggleFavorite(anime: Anime): Boolean {
        val old = entries[anime.id]
        val fav = old?.favorite ?: false
        if (!fav && favoriteCount() >= MAX_FAVORITES) return false
        update(anime, old?.status, !fav, if (fav) 0L else System.currentTimeMillis())
        return true
    }

    fun list(status: ListStatus?): List<LibraryEntry> =
        entries.values.filter { if (status == null) it.status != null || it.favorite else it.status == status }
            .sortedByDescending { it.updatedAt }

    /** «Любимое» по местам: №1 — добавленный первым. */
    fun favorites(): List<LibraryEntry> = entries.values.filter { it.favorite }.sortedBy { if (it.favoritedAt > 0) it.favoritedAt else it.updatedAt }

    fun count(status: ListStatus): Int = entries.values.count { it.status == status }

    fun favoriteCount(): Int = entries.values.count { it.favorite }

    private fun update(anime: Anime, status: ListStatus?, favorite: Boolean, favoritedAt: Long) {
        val now = System.currentTimeMillis()
        if (status == null && !favorite) {
            entries.remove(anime.id)
            removed[anime.id] = now
        } else {
            entries[anime.id] = LibraryEntry(anime, status, favorite, now, if (favorite) favoritedAt.takeIf { it > 0 } ?: now else 0L)
            removed.remove(anime.id)
        }
        save()
        onChange?.invoke()
    }

    /** Смена аккаунта / выход: списки принадлежат аккаунту и придут с сервера. */
    fun clearAll() {
        entries.clear()
        removed.clear()
        collections.clear()
        colRemoved.clear()
        save()
    }

    private fun save() {
        val arr = JSONArray()
        entries.values.forEach { arr.put(toJson(it)) }
        val rm = JSONObject()
        removed.forEach { (id, t) -> rm.put(id.toString(), t) }
        val cr = JSONObject()
        colRemoved.forEach { (id, t) -> cr.put(id, t) }
        prefs.edit()
            .putString("entries", arr.toString())
            .putString("removed", rm.toString())
            .putString("collections", collectionsJson().toString())
            .putString("colRemoved", cr.toString())
            .apply()
    }

    private fun collectionsJson(): JSONArray {
        val arr = JSONArray()
        collections.forEach { c ->
            val items = JSONArray()
            c.items.forEach { items.put(animeJson(it)) }
            arr.put(JSONObject().put("id", c.id).put("name", c.name).put("updatedAt", c.updatedAt).put("items", items))
        }
        return arr
    }

    private fun loadCollections(arr: JSONArray) {
        collections.clear()
        for (i in 0 until arr.length()) {
            val o = arr.optJSONObject(i) ?: continue
            val items = o.optJSONArray("items")
            val list = if (items == null) emptyList() else (0 until items.length()).mapNotNull { j -> items.optJSONObject(j)?.let(::animeOf) }
            collections.add(AnimeCollection(o.optString("id"), o.optString("name"), list, o.optLong("updatedAt")))
        }
    }

    // ---------- Синхронизация ----------

    /** Снимок для сервера: {"entries": [...], "removed": {...}, "collections": [...], "colRemoved": {...}}. */
    fun exportJson(): JSONObject {
        val arr = JSONArray()
        entries.values.forEach { arr.put(toJson(it)) }
        val rm = JSONObject()
        removed.forEach { (id, t) -> rm.put(id.toString(), t) }
        val cr = JSONObject()
        colRemoved.forEach { (id, t) -> cr.put(id, t) }
        return JSONObject().put("entries", arr).put("removed", rm).put("collections", collectionsJson()).put("colRemoved", cr)
    }

    /** Слияние с данными сервера: по каждому тайтлу и подборке побеждает более позднее изменение. */
    fun mergeJson(o: JSONObject?) {
        if (o == null) return
        o.optJSONObject("removed")?.let { rm ->
            rm.keys().forEach { k ->
                val id = k.toIntOrNull() ?: return@forEach
                val t = rm.optLong(k)
                if (t > (removed[id] ?: 0L)) removed[id] = t
            }
        }
        o.optJSONArray("entries")?.let { arr ->
            for (i in 0 until arr.length()) {
                val e = runCatching { fromJson(arr.getJSONObject(i)) }.getOrNull() ?: continue
                val local = entries[e.anime.id]
                if (local == null || e.updatedAt > local.updatedAt) entries[e.anime.id] = e
            }
        }
        removed.forEach { (id, t) ->
            val e = entries[id]
            if (e != null && e.updatedAt <= t) entries.remove(id)
        }
        removed.keys.retainAll { id -> entries[id] == null }
        mergeCollections(o)
        save()
    }

    private fun mergeCollections(o: JSONObject) {
        o.optJSONObject("colRemoved")?.let { cr ->
            cr.keys().forEach { k -> if (cr.optLong(k) > (colRemoved[k] ?: 0L)) colRemoved[k] = cr.optLong(k) }
        }
        o.optJSONArray("collections")?.let { arr ->
            for (i in 0 until arr.length()) {
                val co = arr.optJSONObject(i) ?: continue
                val id = co.optString("id")
                if (id.isBlank()) continue
                val updated = co.optLong("updatedAt")
                val items = co.optJSONArray("items")
                val list = if (items == null) emptyList() else (0 until items.length()).mapNotNull { j -> items.optJSONObject(j)?.let(::animeOf) }
                val merged = AnimeCollection(id, co.optString("name"), list, updated)
                val idx = collections.indexOfFirst { it.id == id }
                if (idx < 0) collections.add(merged) else if (updated > collections[idx].updatedAt) collections[idx] = merged
            }
        }
        colRemoved.forEach { (id, t) ->
            val idx = collections.indexOfFirst { it.id == id }
            if (idx >= 0 && collections[idx].updatedAt <= t) collections.removeAt(idx)
        }
        colRemoved.keys.retainAll { id -> collections.none { it.id == id } }
    }

    private fun animeJson(a: Anime) = JSONObject().apply {
        put("id", a.id)
        put("title", a.title)
        put("alt", a.altTitle ?: "")
        put("image", a.imageUrl ?: "")
        put("score", a.score ?: 0.0)
        put("type", a.type ?: "")
        put("year", a.year ?: 0)
        put("episodes", a.episodes ?: 0)
        put("genres", JSONArray(a.genres))
    }

    private fun animeOf(o: JSONObject): Anime {
        val id = o.getInt("id")
        val g = o.optJSONArray("genres")
        return Catalog.get(id) ?: Anime(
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
                    entries[id] = LibraryEntry(anime, null, true, System.currentTimeMillis(), System.currentTimeMillis())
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
        put("favAt", e.favoritedAt)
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
        val fav = o.optBoolean("favorite")
        val updated = o.optLong("updatedAt")
        return LibraryEntry(anime, status, fav, updated, if (fav) o.optLong("favAt").takeIf { it > 0 } ?: updated else 0L)
    }
}
