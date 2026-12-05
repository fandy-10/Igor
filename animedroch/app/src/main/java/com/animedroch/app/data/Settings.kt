package com.animedroch.app.data

import android.content.Context
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/** Вкладки нижнего меню. Порядок пользователь может менять. */
enum class AppTab(val title: String) {
    Home("Главная"),
    Catalog("Каталог"),
    Search("Поиск"),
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
    var bannerPath by mutableStateOf(prefs.getString("banner", null)?.takeIf { File(it).exists() })
        private set
    var avatarPath by mutableStateOf(prefs.getString("avatar", null)?.takeIf { File(it).exists() })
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

    /** Копирует выбранную картинку во внутреннее хранилище приложения. kind = "banner" или "avatar". */
    suspend fun saveImage(uri: Uri, kind: String): Boolean {
        val file = withContext(Dispatchers.IO) {
            runCatching {
                val f = File(context.filesDir, "${kind}_${System.currentTimeMillis()}.img")
                context.contentResolver.openInputStream(uri)!!.use { input ->
                    f.outputStream().use { input.copyTo(it) }
                }
                f
            }.getOrNull()
        } ?: return false
        val old = if (kind == "banner") bannerPath else avatarPath
        old?.let { runCatching { File(it).delete() } }
        if (kind == "banner") bannerPath = file.absolutePath else avatarPath = file.absolutePath
        prefs.edit().putString(kind, file.absolutePath).apply()
        return true
    }

    fun removeImage(kind: String) {
        val old = if (kind == "banner") bannerPath else avatarPath
        old?.let { runCatching { File(it).delete() } }
        if (kind == "banner") bannerPath = null else avatarPath = null
        prefs.edit().remove(kind).apply()
    }
}
