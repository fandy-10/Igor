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

    /** У аккаунта ещё нет никнейма (вход через Google или старый аккаунт) — нужно его задать. */
    var needsNickname by mutableStateOf(false)
        private set

    /** Задать / сменить никнейм аккаунта (уникальный, от 5 символов). Бросает Account.AuthException. */
    suspend fun changeNickname(name: String) {
        Account.setNickname(name)
        settings.applyProfile(name.trim(), settings.bio)
        needsNickname = false
    }

    fun attach(library: Library, progress: WatchProgress, settings: Settings) {
        this.library = library
        this.progress = progress
        this.settings = settings
        library.onChange = {
            schedule(QUICK_MS)
            Game.onLibraryChanged()
        }
        settings.onProfileChange = { schedule(QUICK_MS) }
        progress.onChange = { schedule(PROGRESS_MS) }
        progress.onWatch = { delta, completed -> Game.onWatch(delta, completed) }
        Game.onChange = { schedule(PROGRESS_MS) }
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
        needsNickname = false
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
                library.mergeJson(row?.optJSONObject("library"))
                Game.mergeJson(row?.optJSONObject("library")?.optJSONObject("game"))
                progress.mergeJson(row?.optJSONArray("progress"))
                // Никнейм — только с сервера: он уникален и задаётся при регистрации или в окне «Никнейм».
                val name = row?.takeIf { !it.isNull("nickname") }?.optString("nickname")?.trim()?.takeIf { it.isNotEmpty() }
                val bio = row?.takeIf { !it.isNull("bio") }?.optString("bio") ?: settings.bio
                Account.updateBadge(row?.takeIf { !it.isNull("badge") }?.optString("badge"))
                if (name != null && Account.nicknameProblem(name) == null) {
                    settings.applyProfile(name, bio)
                    Account.updateNickname(name)
                    needsNickname = false
                } else {
                    needsNickname = true
                }
            }
            Account.saveUserData(
                JSONObject()
                    .put("bio", settings.bio)
                    .put("library", library.exportJson().put("game", Game.exportJson()))
                    .put("progress", progress.exportJson())
                    .put("updated_at", isoNow()),
            )
            lastSync = System.currentTimeMillis()
            if (pull) Game.refresh()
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
