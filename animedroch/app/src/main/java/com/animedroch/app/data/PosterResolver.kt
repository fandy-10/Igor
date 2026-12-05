package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences

/**
 * Запасной путь для постеров: если у тайтла нет картинки или она не загрузилась
 * (Shikimori отдал заглушку, ссылка устарела), ищем обложку на MyAnimeList (Jikan),
 * потом в GraphQL Shikimori. Найденная ссылка запоминается на телефоне.
 */
object PosterResolver {
    private var prefs: SharedPreferences? = null
    private val memory = HashMap<Int, String>()
    private val broken = HashSet<String>()

    fun init(context: Context) {
        prefs = context.getSharedPreferences("posters", Context.MODE_PRIVATE)
    }

    fun cached(id: Int): String? = (memory[id] ?: prefs?.getString(id.toString(), null)?.also { memory[id] = it })
        ?.takeUnless { it in broken }

    fun isBroken(url: String) = url in broken

    /** Картинка не загрузилась — больше её не показываем в этом запуске. */
    fun markBroken(id: Int, url: String) {
        broken += url
        if (memory[id] == url) {
            memory.remove(id)
            prefs?.edit()?.remove(id.toString())?.apply()
        }
    }

    suspend fun resolve(id: Int): String? {
        cached(id)?.let { return it }
        val url = runCatching { JikanApi.details(id).imageUrl }.getOrNull()?.takeUnless { it in broken }
            ?: runCatching { ShikimoriApi.posters(listOf(id))[id] }.getOrNull()?.takeUnless { it in broken }
            ?: return null
        memory[id] = url
        prefs?.edit()?.putString(id.toString(), url)?.apply()
        return url
    }
}
