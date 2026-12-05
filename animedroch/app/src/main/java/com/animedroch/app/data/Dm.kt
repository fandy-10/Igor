package com.animedroch.app.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject

/** Строка списка диалогов: собеседник, последнее сообщение и число непрочитанных. */
data class DmThread(
    val peer: PublicProfile,
    val lastBody: String,
    val lastTime: Long,
    val lastMine: Boolean,
    val unread: Int,
)

/** Сообщение в личной переписке. */
data class DmMessage(
    val id: Long,
    val mine: Boolean,
    val body: String,
    val time: Long,
)

/**
 * Личные сообщения (таблица dm_messages и функции dm_threads / dm_feed / dm_read из SQL 5.6).
 * Список диалогов и открытая переписка подтягиваются, пока открыт экран.
 */
object Dm {
    const val MAX_LENGTH = 1000

    val threads = mutableStateListOf<DmThread>()
    val messages = mutableStateListOf<DmMessage>()

    var peer by mutableStateOf<PublicProfile?>(null)
        private set
    var error by mutableStateOf<String?>(null)
        private set
    var loading by mutableStateOf(false)
        private set
    var sending by mutableStateOf(false)
        private set
    var unsupported by mutableStateOf(false)
        private set

    val unreadTotal: Int get() = threads.sumOf { it.unread }

    suspend fun loadThreads() {
        if (!Account.loggedIn) return
        loading = threads.isEmpty()
        try {
            val a = Account.rest("POST", "/rest/v1/rpc/dm_threads", JSONObject()) as? JSONArray
            threads.clear()
            threads += parseThreads(a)
            error = null
            unsupported = false
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            if (e.message?.contains("SQL") == true) unsupported = true
            error = e.message ?: "Личные сообщения недоступны"
        } finally {
            loading = false
        }
    }

    suspend fun open(p: PublicProfile) {
        peer = p
        messages.clear()
        loadConversation()
    }

    fun close() {
        peer = null
        messages.clear()
        error = null
    }

    suspend fun loadConversation() {
        val id = peer?.userId ?: return
        loading = messages.isEmpty()
        try {
            val list = feed(id, null, null)
            messages.clear()
            messages += list
            error = null
            markRead(id)
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            error = e.message ?: "Не удалось открыть переписку"
        } finally {
            loading = false
        }
    }

    suspend fun pollConversation() {
        val id = peer?.userId ?: return
        val last = messages.lastOrNull()?.id
        try {
            val fresh = feed(id, last, null).filter { m -> messages.none { it.id == m.id } }
            if (fresh.isNotEmpty()) {
                messages += fresh
                if (fresh.any { !it.mine }) markRead(id)
            }
            error = null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Exception) {
        }
    }

    suspend fun send(text: String): String? {
        val body = text.trim()
        if (body.isEmpty()) return null
        if (body.length > MAX_LENGTH) return "Сообщение длиннее $MAX_LENGTH символов"
        val id = peer?.userId ?: return "Нет собеседника"
        if (!Account.loggedIn) return "Войди в аккаунт"
        sending = true
        return try {
            Account.rest("POST", "/rest/v1/dm_messages", JSONObject().put("recipient", id).put("body", body), prefer = "return=minimal")
            pollConversation()
            null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            e.message ?: "Не отправилось"
        } finally {
            sending = false
        }
    }

    private suspend fun markRead(peerId: String) {
        runCatching { Account.rest("POST", "/rest/v1/rpc/dm_read", JSONObject().put("p_peer", peerId), prefer = "return=minimal") }
        val i = threads.indexOfFirst { it.peer.userId == peerId }
        if (i >= 0 && threads[i].unread > 0) threads[i] = threads[i].copy(unread = 0)
    }

    fun reset() {
        threads.clear()
        messages.clear()
        peer = null
        error = null
        unsupported = false
    }

    private suspend fun feed(peerId: String, after: Long?, before: Long?): List<DmMessage> {
        val me = Account.user?.id
        val body = JSONObject().put("p_peer", peerId)
            .put("after_id", after ?: JSONObject.NULL)
            .put("before_id", before ?: JSONObject.NULL)
        val a = Account.rest("POST", "/rest/v1/rpc/dm_feed", body) as? JSONArray ?: return emptyList()
        return (0 until a.length()).mapNotNull { i ->
            val o = a.optJSONObject(i) ?: return@mapNotNull null
            DmMessage(
                id = o.optLong("id"),
                mine = o.optString("sender_id") == me,
                body = o.optString("body"),
                time = CloudSync.parseIso(o.takeIf { !it.isNull("created_at") }?.optString("created_at")) ?: 0L,
            )
        }.sortedBy { it.id }
    }

    private fun parseThreads(a: JSONArray?): List<DmThread> {
        if (a == null) return emptyList()
        return (0 until a.length()).mapNotNull { i ->
            val o = a.optJSONObject(i) ?: return@mapNotNull null
            fun str(k: String) = o.takeIf { !it.isNull(k) }?.optString(k)?.takeIf { it.isNotBlank() }
            val pid = o.optString("peer_id").takeIf { it.isNotBlank() } ?: return@mapNotNull null
            DmThread(
                peer = PublicProfile(
                    userId = pid,
                    publicId = o.takeIf { !it.isNull("public_id") }?.optLong("public_id"),
                    username = str("username"),
                    nickname = str("nickname"),
                    avatarUrl = str("avatar_url"),
                    bannerUrl = null,
                    bio = null,
                    level = o.optInt("level", 1).coerceAtLeast(1),
                    title = str("title"),
                    frame = str("frame"),
                    badge = str("badge"),
                    premium = o.optBoolean("premium"),
                ),
                lastBody = o.optString("last_body"),
                lastTime = CloudSync.parseIso(str("last_time")) ?: 0L,
                lastMine = o.optBoolean("last_mine"),
                unread = o.optInt("unread").coerceAtLeast(0),
            )
        }.sortedByDescending { it.lastTime }
    }
}
