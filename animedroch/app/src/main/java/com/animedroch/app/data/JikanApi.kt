package com.animedroch.app.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/**
 * Клиент открытого API Jikan (неофициальный API MyAnimeList, ключ не нужен).
 * Лимит API ~3 запроса в секунду, поэтому запросы идут по очереди с паузой.
 */
object JikanApi {
    private const val BASE = "https://api.jikan.moe/v4"
    private val gate = Mutex()
    private var lastRequestAt = 0L
    private val cache = HashMap<String, List<Anime>>()
    private val detailsCache = HashMap<Int, Anime>()

    suspend fun topAiring() = list("/top/anime?filter=airing&limit=10&sfw=true")
    suspend fun topAllTime() = list("/top/anime?limit=20&sfw=true")
    suspend fun seasonNow() = list("/seasons/now?limit=20&sfw=true")
    suspend fun upcoming() = list("/seasons/upcoming?limit=20&sfw=true")
    suspend fun popular() = list("/top/anime?filter=bypopularity&limit=20&sfw=true")

    suspend fun search(query: String): List<Anime> =
        list("/anime?limit=24&sfw=true&order_by=members&sort=desc&q=" + URLEncoder.encode(query.trim(), "UTF-8"))

    suspend fun page(page: Int, sort: CatalogOrder, genre: Int?): List<Anime> {
        val q = StringBuilder("/anime?page=$page&limit=25&sfw=true")
        when (sort) {
            CatalogOrder.Popular -> q.append("&order_by=popularity&sort=asc")
            CatalogOrder.Top -> q.append("&order_by=score&sort=desc")
            CatalogOrder.Ongoing -> q.append("&status=airing&order_by=popularity&sort=asc")
            CatalogOrder.Fresh -> q.append("&status=complete&order_by=start_date&sort=desc")
            CatalogOrder.Anons -> q.append("&status=upcoming&order_by=popularity&sort=asc")
        }
        if (genre != null) q.append("&genres=").append(genre)
        return list(q.toString())
    }

    suspend fun details(id: Int): Anime {
        detailsCache[id]?.let { return it }
        val json = get("/anime/$id/full")
        val anime = parseAnime(json.getJSONObject("data"))
        detailsCache[id] = anime
        return anime
    }

    private suspend fun list(path: String): List<Anime> {
        cache[path]?.let { return it }
        val json = get(path)
        val data = json.optJSONArray("data") ?: JSONArray()
        val seen = HashSet<Int>()
        val result = ArrayList<Anime>()
        for (i in 0 until data.length()) {
            val a = parseAnime(data.getJSONObject(i))
            if (seen.add(a.id)) result.add(a)
        }
        cache[path] = result
        return result
    }

    private suspend fun get(path: String): JSONObject = gate.withLock { fetchWithRetry(path) }

    private suspend fun fetchWithRetry(path: String): JSONObject {
        var attempt = 0
        while (true) {
            val wait = 400L - (System.currentTimeMillis() - lastRequestAt)
            if (wait > 0) delay(wait)
            lastRequestAt = System.currentTimeMillis()
            val (code, body) = withContext(Dispatchers.IO) { request(BASE + path) }
            if (code == 200) return JSONObject(body)
            attempt++
            if ((code == 429 || code >= 500) && attempt < 4) {
                delay(1200L * attempt)
                continue
            }
            throw RuntimeException("Сервер ответил $code")
        }
    }

    private fun request(url: String): Pair<Int, String> {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 15_000
        conn.readTimeout = 20_000
        conn.setRequestProperty("Accept", "application/json")
        return try {
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val text = stream?.bufferedReader()?.use { it.readText() } ?: ""
            code to text
        } finally {
            conn.disconnect()
        }
    }

    private fun parseAnime(o: JSONObject): Anime {
        val images = o.optJSONObject("images")
        val webp = images?.optJSONObject("webp")
        val jpg = images?.optJSONObject("jpg")
        val image = webp?.optStringOrNull("large_image_url")
            ?: jpg?.optStringOrNull("large_image_url")
            ?: jpg?.optStringOrNull("image_url")
        val english = o.optStringOrNull("title_english")
        val romaji = o.optStringOrNull("title")
        val title = english ?: romaji ?: "Без названия"
        val year = o.optIntOrNull("year")
            ?: o.optJSONObject("aired")?.optJSONObject("prop")?.optJSONObject("from")?.optIntOrNull("year")

        return Anime(
            id = o.optInt("mal_id"),
            title = title,
            altTitle = romaji?.takeIf { it != title },
            imageUrl = image,
            score = if (o.isNull("score")) null else o.optDouble("score").takeIf { !it.isNaN() && it > 0 },
            episodes = o.optIntOrNull("episodes"),
            type = o.optStringOrNull("type"),
            year = year,
            status = o.optStringOrNull("status"),
            synopsis = o.optStringOrNull("synopsis")
                ?.replace("[Written by MAL Rewrite]", "")
                ?.trim(),
            genres = names(o.optJSONArray("genres")) + names(o.optJSONArray("themes")),
            studios = names(o.optJSONArray("studios")),
            rank = o.optIntOrNull("rank"),
            members = o.optIntOrNull("members"),
            duration = o.optStringOrNull("duration"),
            rating = o.optStringOrNull("rating"),
            url = o.optStringOrNull("url"),
            trailerUrl = o.optJSONObject("trailer")?.optStringOrNull("url"),
        )
    }

    private fun names(arr: JSONArray?): List<String> {
        if (arr == null) return emptyList()
        return (0 until arr.length()).mapNotNull { arr.optJSONObject(it)?.optStringOrNull("name") }
    }

    private fun JSONObject.optStringOrNull(key: String): String? =
        if (isNull(key)) null else optString(key).takeIf { it.isNotBlank() && it != "null" }

    private fun JSONObject.optIntOrNull(key: String): Int? =
        if (isNull(key) || !has(key)) null else optInt(key)
}
