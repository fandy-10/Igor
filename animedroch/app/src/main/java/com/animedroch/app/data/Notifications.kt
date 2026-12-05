package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject

/** Пункт во вкладке «Уведомления». */
data class AppNotice(
    val id: String,
    val kind: Kind,
    val title: String,
    val text: String,
    val time: Long,
    val coins: Int = 0,
    val profile: PublicProfile? = null,
) {
    enum class Kind { FriendRequest, FriendAccepted, Level, Achievement, Reward, Item, Update }
}

/**
 * Уведомления: заявки в друзья и принятые заявки (с сервера) и история уровней, достижений,
 * наград и покупок (хранится на телефоне). Непрочитанные — новее момента последнего открытия.
 */
object Notifications {
    private const val MAX = 60
    private const val ACCEPTED_WINDOW_MS = 30L * 24 * 3600 * 1000

    private var prefs: SharedPreferences? = null
    private val history = mutableStateListOf<AppNotice>()

    var lastOpened by mutableStateOf(0L)
        private set

    fun init(context: Context) {
        val p = context.getSharedPreferences("notifications", Context.MODE_PRIVATE)
        prefs = p
        lastOpened = p.getLong("opened", 0L)
        history.clear()
        runCatching {
            val a = JSONArray(p.getString("items", "[]"))
            for (i in 0 until a.length()) {
                val o = a.optJSONObject(i) ?: continue
                val kind = AppNotice.Kind.entries.firstOrNull { it.name == o.optString("k") } ?: continue
                history += AppNotice(o.optString("id"), kind, o.optString("t"), o.optString("x"), o.optLong("time"), o.optInt("c"))
            }
        }
    }

    /** Событие игры (уровень, достижение, награда дня, покупка). */
    fun log(e: GameEvent) {
        val kind = when (e.kind) {
            GameEvent.Kind.Level -> AppNotice.Kind.Level
            GameEvent.Kind.Achievement -> AppNotice.Kind.Achievement
            GameEvent.Kind.Reward -> AppNotice.Kind.Reward
            GameEvent.Kind.Item -> AppNotice.Kind.Item
        }
        history.add(0, AppNotice("g${e.id}", kind, e.title, e.text, e.time, e.coins))
        while (history.size > MAX) history.removeAt(history.lastIndex)
        store()
    }

    /** Вышло обновление приложения. */
    fun logUpdate(version: String) {
        val now = System.currentTimeMillis()
        history.add(0, AppNotice("upd_$version", AppNotice.Kind.Update, "Вышло обновление $version", "Новая версия Animedroch — подробности и APK в нашем Telegram-канале", now))
        while (history.size > MAX) history.removeAt(history.lastIndex)
        store()
    }

    /** Все уведомления, новые сверху. */
    val all: List<AppNotice>
        get() {
            val now = System.currentTimeMillis()
            val friends = Social.incoming.map { p ->
                AppNotice("in_${p.userId}", AppNotice.Kind.FriendRequest, p.displayName, "хочет добавить тебя в друзья", p.since ?: 0L, profile = p)
            } + Social.accepted.filter { it.iRequested && (it.since ?: 0L) > now - ACCEPTED_WINDOW_MS }.map { p ->
                AppNotice("ok_${p.userId}", AppNotice.Kind.FriendAccepted, p.displayName, "принял(а) твою заявку в друзья", p.since ?: 0L, profile = p)
            }
            return (friends + history).sortedByDescending { it.time }
        }

    /** Сколько непрочитанных (заявки в друзья без даты считаются новыми). */
    val unread: Int
        get() = all.count { it.time > lastOpened || (it.kind == AppNotice.Kind.FriendRequest && it.time == 0L) }

    fun markRead() {
        lastOpened = System.currentTimeMillis()
        prefs?.edit()?.putLong("opened", lastOpened)?.apply()
    }

    fun clearHistory() {
        history.clear()
        store()
    }

    /** Смена аккаунта / выход. */
    fun reset() {
        history.clear()
        lastOpened = 0L
        prefs?.edit()?.clear()?.apply()
    }

    private fun store() {
        val a = JSONArray()
        history.forEach { n ->
            a.put(JSONObject().put("id", n.id).put("k", n.kind.name).put("t", n.title).put("x", n.text).put("time", n.time).put("c", n.coins))
        }
        prefs?.edit()?.putString("items", a.toString())?.apply()
    }
}

/**
 * «В сети» и «смотрит сейчас»: пока приложение открыто, раз в минуту сообщаем серверу, что мы здесь
 * (функция touch_presence), а заодно раз в пару минут обновляем друзей и заявки.
 */
object Presence {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    private var loop: Job? = null
    private var watching: WatchingNow? = null

    /** На сервере нет функции (не выполнен SQL 5.4) — не повторяем. */
    private var unsupported = false

    fun foreground() {
        loop?.cancel()
        loop = scope.launch {
            var tick = 0
            while (true) {
                touch()
                if (tick % 2 == 0) Social.refreshFriends()
                if (tick % 3 == 0 && !Dm.unsupported) runCatching { Dm.loadThreads() }
                if (tick % 10 == 0) Perks.refresh()
                tick++
                delay(60_000)
            }
        }
    }

    fun background() {
        loop?.cancel()
        loop = null
        watching = null
        scope.launch { touch() }
    }

    fun setWatching(anime: Anime, episode: Int?) {
        val w = WatchingNow(anime.id, anime.title, anime.imageUrl, episode)
        if (w == watching) return
        watching = w
        scope.launch { touch() }
    }

    fun clearWatching() {
        if (watching == null) return
        watching = null
        scope.launch { touch() }
    }

    /** Новый вход — попробовать снова. */
    fun reset() {
        unsupported = false
        watching = null
    }

    private suspend fun touch() {
        if (!Account.loggedIn || unsupported) return
        try {
            Account.rest("POST", "/rest/v1/rpc/touch_presence", JSONObject().put("w", watching?.toJson() ?: JSONObject.NULL), prefer = "return=minimal")
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            if (e.message?.contains("SQL") == true) unsupported = true
        }
    }
}
