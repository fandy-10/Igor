package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.animedroch.app.BuildConfig
import org.json.JSONObject

/**
 * Проверка обновлений: в описании релиза animedroch-latest сборка пишет «Версия 5.5 (код 19)».
 * Если код больше, чем у установленного APK, — показываем окно и уведомление со ссылкой на Telegram-канал.
 */
object Updates {
    private const val RELEASE = "https://api.github.com/repos/fandy-10/Igor/releases/tags/animedroch-latest"
    private val CODE = Regex("код (\\d+)")
    private val NAME = Regex("Версия ([0-9][0-9.]*)")

    private var prefs: SharedPreferences? = null

    /** Найденная новая версия (null — обновлений нет или окно уже закрыли). */
    var available by mutableStateOf<String?>(null)
        private set
    private var availableCode = 0

    fun init(context: Context) {
        prefs = context.getSharedPreferences("updates", Context.MODE_PRIVATE)
    }

    suspend fun check() {
        val o = runCatching { Http.getJson(RELEASE) as? JSONObject }.getOrNull() ?: return
        val body = o.optString("body")
        val code = CODE.find(body)?.groupValues?.get(1)?.toIntOrNull() ?: return
        if (code <= BuildConfig.VERSION_CODE) return
        val name = NAME.find(body)?.groupValues?.get(1) ?: "новая"
        val p = prefs ?: return
        if (p.getInt("notified", 0) < code) {
            p.edit().putInt("notified", code).apply()
            Notifications.logUpdate(name)
        }
        if (p.getInt("dismissed", 0) < code) {
            availableCode = code
            available = name
        }
    }

    fun dismiss() {
        prefs?.edit()?.putInt("dismissed", availableCode)?.apply()
        available = null
    }
}

/** Ссылки animedroch://u/<ID> — открыть профиль по публичному ID. */
object DeepLinks {
    var profileId by mutableStateOf<Long?>(null)
}
