package com.animedroch.app.data

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.io.File

/** Вкладки нижнего меню. Порядок пользователь может менять. */
enum class AppTab(val title: String) {
    Home("Главная"),
    Catalog("Каталог"),
    Lists("Списки"),
    Profile("Профиль"),
}

class Settings(private val context: Context) {
    private val prefs = context.getSharedPreferences("settings", Context.MODE_PRIVATE)

    val tabOrder = mutableStateListOf<AppTab>().apply { addAll(loadOrder()) }
    var nickname by mutableStateOf(prefs.getString("nickname", null) ?: "Отаку")
        private set
    var bio by mutableStateOf(prefs.getString("bio", null) ?: "Смотрю аниме и не стыжусь")
        private set
    /** Аватарка и баннер аккаунта: адрес файла в хранилище, «preset:…» или null. */
    var avatarUrl by mutableStateOf(prefs.getString("avatar_url", null))
        private set
    var bannerUrl by mutableStateOf(prefs.getString("banner_url", null))
        private set
    var notifications by mutableStateOf(prefs.getBoolean("notifications", true))
        private set

    private fun loadOrder(): List<AppTab> {
        val saved = prefs.getString("tabOrder", null)?.split(",")
            ?.mapNotNull { n -> AppTab.entries.firstOrNull { it.name == n } }
            ?.distinct() ?: emptyList()
        return saved + AppTab.entries.filter { it !in saved }
    }

    fun move(tab: AppTab, delta: Int) {
        val i = tabOrder.indexOf(tab)
        val j = i + delta
        if (i < 0 || j !in tabOrder.indices) return
        tabOrder.removeAt(i)
        tabOrder.add(j, tab)
        saveOrder()
    }

    fun resetOrder() {
        tabOrder.clear()
        tabOrder.addAll(AppTab.entries)
        saveOrder()
    }

    private fun saveOrder() {
        prefs.edit().putString("tabOrder", tabOrder.joinToString(",") { it.name }).apply()
    }

    /** Вызывается при смене имени или статуса (синхронизация с аккаунтом). */
    var onProfileChange: (() -> Unit)? = null

    fun updateProfile(name: String, about: String) {
        applyProfile(name, about)
        onProfileChange?.invoke()
    }

    /** Имя и статус из аккаунта — без повторной отправки на сервер. */
    fun applyProfile(name: String, about: String) {
        nickname = name.trim().ifBlank { "Отаку" }.take(30)
        bio = about.trim().take(80)
        prefs.edit().putString("nickname", nickname).putString("bio", bio).apply()
    }

    fun updateNotifications(on: Boolean) {
        notifications = on
        prefs.edit().putBoolean("notifications", on).apply()
    }

    fun applyMedia(avatar: String?, banner: String?) {
        avatarUrl = avatar
        bannerUrl = banner
        prefs.edit().putString("avatar_url", avatar).putString("banner_url", banner).apply()
    }

    /** Смена аккаунта / выход: профиль следующего аккаунта придёт с сервера. */
    fun resetProfile() {
        nickname = "Отаку"
        bio = ""
        avatarUrl = null
        bannerUrl = null
        prefs.edit().remove("nickname").remove("bio").remove("avatar_url").remove("banner_url").apply()
    }

    init {
        // До 5.3 картинки хранились только на телефоне — убираем старые файлы.
        listOf("banner", "avatar").forEach { k ->
            prefs.getString(k, null)?.let { runCatching { File(it).delete() } }
        }
        prefs.edit().remove("banner").remove("avatar").apply()
    }
}
