package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences

/**
 * Запасной путь для постеров каталога: если картинка не попала в APK при сборке,
 * берём ссылку из Shikimori (или Jikan) один раз и запоминаем её на телефоне.
 */
object PosterResolver {
    private var prefs: SharedPreferences? = null
    private val memory = HashMap<Int, String>()

    fun init(context: Context) {
        prefs = context.getSharedPreferences("posters", Context.MODE_PRIVATE)
    }

    fun cached(id: Int): String? = memory[id] ?: prefs?.getString(id.toString(), null)?.also { memory[id] = it }

    suspend fun resolve(id: Int): String? {
        cached(id)?.let { return it }
        val url = runCatching { OnlineCatalog.details(id).imageUrl }.getOrNull() ?: return null
        memory[id] = url
        prefs?.edit()?.putString(id.toString(), url)?.apply()
        return url
    }
}
