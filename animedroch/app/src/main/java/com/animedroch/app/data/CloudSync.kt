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
 * Синхронизация «Моих списков», прогресса, уровней и профиля с аккаунтом (таблица user_data).
 *
 * При входе и запуске приложения данные сервера сливаются с локальными (побеждает более позднее
 * изменение), затем общий результат отправляется обратно. Изменения на телефоне отправляются
 * с небольшой задержкой, прогресс просмотра — не чаще раза в 30 секунд.
 * При смене аккаунта и выходе локальные данные очищаются: они принадлежат аккаунту.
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

    /** Для какого аккаунта уже скачаны данные: пока не скачали — ничего не отправляем (иначе затрём сервер пустыми). */
    private var pulledFor: String? = null

    /** На сервере ещё нет колонки stats (не выполнен SQL 5.4). */
    private var statsUnsupported = false

    var syncing by mutableStateOf(false)
        private set

    /** Время последней успешной синхронизации (мс) или null. */
    var lastSync by mutableStateOf<Long?>(null)
        private set

    var error by mutableStateOf<String?>(null)
        private set

    /** У аккаунта ещё нет юзернейма (вход через Google) — нужно его задать. */
    var needsUsername by mutableStateOf(false)
        private set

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
        Game.onChange = { schedule(PROGRESS_MS) }
    }

    /** Задать юзернейм (один раз). Бросает Account.AuthException. */
    suspend fun setUsername(name: String) {
        Account.setUsername(name)
        needsUsername = false
        Account.user?.nickname?.let { settings.applyProfile(it, settings.bio) }
    }

    /** Сменить ник (раз в 7 дней). */
    suspend fun changeNickname(name: String) {
        Account.setNickname(name)
        settings.applyProfile(name.trim(), settings.bio)
    }

    /** Полная синхронизация: скачать, слить, отправить. */
    fun syncNow() {
        if (!Account.loggedIn) return
        scope.launch { runSync(pullRequested = true) }
    }

    /** Обновить вручную (потянуть вниз в профиле) и дождаться. */
    suspend fun refresh() {
        if (Account.loggedIn) runSync(pullRequested = true)
    }

    /** Отправить несохранённые изменения сразу (приложение уходит в фон). */
    fun flush() {
        if (!Account.loggedIn || pushJob?.isActive != true) return
        pushJob?.cancel()
        pushJob = null
        scope.launch { runSync(pullRequested = false) }
    }

    /** Отправить всё прямо сейчас и дождаться (перед сменой аккаунта или выходом). */
    suspend fun pushNow() {
        pushJob?.cancel()
        pushJob = null
        if (Account.loggedIn) runSync(pullRequested = false)
    }

    /** Вход выполнен. Если до этого был другой аккаунт — его данные убираем с телефона. */
    fun afterLogin(previousId: String?) {
        if (previousId != null && previousId != Account.user?.id) clearLocal()
        Presence.reset()
        Game.refresh()
        syncNow()
        Presence.foreground()
    }

    /** Переключиться на сохранённый аккаунт. */
    suspend fun switchAccount(id: String) {
        if (id == Account.user?.id) return
        pushNow()
        val previous = Account.user?.id
        Account.switchTo(id)
        clearLocal()
        if (previous == Account.user?.id) return
        runSync(pullRequested = true)
        Presence.reset()
        Presence.foreground()
    }

    /** Выход из аккаунта: отправляем изменения, затем убираем данные аккаунта с телефона. */
    suspend fun signOut() {
        runCatching { pushNow() }
        Account.signOut()
        clearLocal()
    }

    suspend fun deleteAccount() {
        Account.deleteAccount()
        clearLocal()
    }

    private fun clearLocal() {
        pushJob?.cancel()
        pushJob = null
        pulledFor = null
        lastSync = null
        error = null
        needsUsername = false
        library.clearAll()
        progress.clearAll()
        Game.reset()
        Social.reset()
        Notifications.reset()
        Presence.reset()
        Perks.reset()
        Chat.reset()
        Dm.reset()
        settings.resetProfile()
    }

    private fun schedule(delayMs: Long) {
        if (!Account.loggedIn) return
        val due = System.currentTimeMillis() + delayMs
        if (pushJob?.isActive == true && pushDueAt <= due) return
        pushJob?.cancel()
        pushDueAt = due
        pushJob = scope.launch {
            delay(delayMs)
            runSync(pullRequested = false)
        }
    }

    private fun isoNow(): String =
        java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", java.util.Locale.US)
            .apply { timeZone = java.util.TimeZone.getTimeZone("UTC") }
            .format(java.util.Date())

    internal fun parseIso(s: String?): Long? {
        if (s.isNullOrBlank()) return null
        val clean = s.replace(Regex("\\.\\d+"), "").replace(Regex("([+-]\\d\\d):(\\d\\d)$"), "$1$2").replace("Z", "+0000")
        return runCatching {
            java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssZ", java.util.Locale.US).parse(clean)?.time
        }.getOrNull()
    }

    private suspend fun runSync(pullRequested: Boolean) = lock.withLock {
        if (!Account.loggedIn) return@withLock
        val owner = Account.user?.id
        // Данные аккаунта ещё не скачаны — сначала скачиваем, иначе отправили бы пустые списки.
        val pull = pullRequested || pulledFor != owner
        syncing = true
        try {
            if (pull) {
                val row = Account.loadUserData()
                if (owner != Account.user?.id) return@withLock
                library.mergeJson(row?.optJSONObject("library"))
                Game.mergeJson(row?.optJSONObject("library")?.optJSONObject("game"))
                progress.mergeJson(row?.optJSONArray("progress"))
                fun str(k: String) = row?.takeIf { !it.isNull(k) }?.optString(k)?.trim()?.takeIf { it.isNotEmpty() }
                val username = str("username")
                val nickname = str("nickname")
                Account.applyBadge(str("badge"))
                Account.applyPublicId(row?.takeIf { !it.isNull("public_id") }?.optLong("public_id"))
                Account.applyNicknameChangedAt(parseIso(str("nickname_changed_at")))
                if (username != null) Account.applyUsername(username)
                if (nickname != null) Account.applyNickname(nickname)
                settings.applyProfile(nickname ?: Account.user?.nickname ?: settings.nickname, str("bio") ?: settings.bio)
                settings.applyMedia(str("avatar_url"), str("banner_url"))
                Account.updateSavedAvatar(settings.avatarUrl)
                needsUsername = username == null
                // У старых аккаунтов и входа через Google ника может не быть — выдаём случайный.
                if (username != null && nickname == null) {
                    runCatching { Account.setNickname(Nicknames.random(), initial = true) }
                    Account.user?.nickname?.let { settings.applyProfile(it, settings.bio) }
                }
                pulledFor = owner
                Game.refresh()
            }
            fun row() = JSONObject()
                .put("bio", settings.bio)
                .put("library", library.exportJson().put("game", Game.exportJson()))
                .put("progress", progress.exportJson())
                .put("level", Game.level)
                .put("title", Game.activeTitle ?: JSONObject.NULL)
                .put("frame", Game.activeFrame ?: JSONObject.NULL)
                .put("updated_at", isoNow())
            if (statsUnsupported) {
                Account.saveUserData(row())
            } else {
                try {
                    Account.saveUserData(row().put("stats", PublicStats.local(library).toJson()))
                } catch (e: Account.AuthException) {
                    // Старый сервер без колонки stats: сохраняем остальное.
                    if (e.message?.contains("SQL") != true) throw e
                    statsUnsupported = true
                    Account.saveUserData(row())
                }
            }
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
