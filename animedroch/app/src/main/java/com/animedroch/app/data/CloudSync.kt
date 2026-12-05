package com.animedroch.app.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import org.json.JSONObject

/**
 * Синхронизация «Моих списков», прогресса просмотра и профиля с аккаунтом (таблица user_data).
 *
 * При входе и запуске приложения данные сервера сливаются с локальными (побеждает более позднее
 * изменение), затем общий результат отправляется обратно. Изменения на телефоне отправляются
 * с небольшой задержкой, прогресс просмотра — не чаще раза в 30 секунд.
 */
object CloudSync {
    private const val QUICK_MS = 2_000L
    private const val PROGRESS_MS = 30_000L

    private lateinit var library: Library
    private lateinit var progress: WatchProgress
    private lateinit var settings: Settings

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private val lock = Mutex()
    private var pushJob: Job? = null
    private var pushDueAt = 0L

    var syncing by mutableStateOf(false)
        private set

    /** Время последней успешной синхронизации (мс) или null. */
    var lastSync by mutableStateOf<Long?>(null)
        private set

    var error by mutableStateOf<String?>(null)
        private set

    fun attach(library: Library, progress: WatchProgress, settings: Settings) {
        this.library = library
        this.progress = progress
        this.settings = settings
        library.onChange = { schedule(QUICK_MS) }
        settings.onProfileChange = { schedule(QUICK_MS) }
        progress.onChange = { schedule(PROGRESS_MS) }
    }

    /** Полная синхронизация: скачать, слить, отправить. */
    fun syncNow() {
        if (!Account.loggedIn) return
        scope.launch { runSync(pull = true) }
    }

    /** Отправить несохранённые изменения сразу (приложение уходит в фон). */
    fun flush() {
        if (!Account.loggedIn || pushJob?.isActive != true) return
        pushJob?.cancel()
        pushJob = null
        scope.launch { runSync(pull = false) }
    }

    fun reset() {
        pushJob?.cancel()
        pushJob = null
        lastSync = null
        error = null
    }

    private fun schedule(delayMs: Long) {
        if (!Account.loggedIn) return
        val due = System.currentTimeMillis() + delayMs
        if (pushJob?.isActive == true && pushDueAt <= due) return
        pushJob?.cancel()
        pushDueAt = due
        pushJob = scope.launch {
            delay(delayMs)
            runSync(pull = false)
        }
    }

    private fun isoNow(): String =
        java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", java.util.Locale.US)
            .apply { timeZone = java.util.TimeZone.getTimeZone("UTC") }
            .format(java.util.Date())

    private suspend fun runSync(pull: Boolean) = lock.withLock {
        if (!Account.loggedIn) return@withLock
        syncing = true
        try {
            if (pull) {
                val row = Account.loadUserData()
                if (row != null) {
                    library.mergeJson(row.optJSONObject("library"))
                    progress.mergeJson(row.optJSONArray("progress"))
                    val name = row.optString("nickname").takeIf { !row.isNull("nickname") && it.isNotBlank() }
                    if (name != null) {
                        settings.applyProfile(name, if (row.isNull("bio")) settings.bio else row.optString("bio"))
                    }
                } else {
                    // Первый вход: имя из регистрации, если на телефоне стоит стандартное.
                    Account.user?.nickname?.takeIf { settings.nickname == "Отаку" }?.let { settings.applyProfile(it, settings.bio) }
                }
            }
            Account.saveUserData(
                JSONObject()
                    .put("nickname", settings.nickname)
                    .put("bio", settings.bio)
                    .put("library", library.exportJson())
                    .put("progress", progress.exportJson())
                    .put("updated_at", isoNow()),
            )
            Account.updateNickname(settings.nickname)
            lastSync = System.currentTimeMillis()
            error = null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            error = e.message ?: "Ошибка синхронизации"
        } finally {
            syncing = false
        }
    }
}
