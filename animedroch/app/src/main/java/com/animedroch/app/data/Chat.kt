package com.animedroch.app.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject

/** Сообщение общего чата с данными автора. */
data class ChatMessage(
    val id: Long,
    val userId: String,
    val body: String,
    val time: Long,
    val author: PublicProfile,
)

/**
 * Общий чат (таблица chat_messages и функция chat_feed из SQL 5.5).
 * Пока экран открыт, новые сообщения подтягиваются раз в несколько секунд.
 */
object Chat {
    const val MAX_LENGTH = 500

    val messages = mutableStateListOf<ChatMessage>()
    var error by mutableStateOf<String?>(null)
        private set
    var loading by mutableStateOf(false)
        private set
    var sending by mutableStateOf(false)
        private set
    var hasOlder by mutableStateOf(true)
        private set

    suspend fun loadLatest() {
        if (!Account.loggedIn) return
        loading = messages.isEmpty()
        try {
            val list = feed(null, null)
            messages.clear()
            messages += list
            hasOlder = list.size >= 50
            error = null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            error = e.message ?: "Чат недоступен"
        } finally {
            loading = false
        }
    }

    /** Новые сообщения после последнего. */
    suspend fun poll() {
        if (!Account.loggedIn) return
        val last = messages.lastOrNull()?.id ?: return loadLatest()
        try {
            val fresh = feed(last, null).filter { m -> messages.none { it.id == m.id } }
            messages += fresh
            error = null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            error = e.message ?: "Нет связи с чатом"
        }
    }

    suspend fun older() {
        val first = messages.firstOrNull()?.id ?: return
        if (!hasOlder) return
        try {
            val list = feed(null, first)
            hasOlder = list.size >= 50
            messages.addAll(0, list.filter { m -> messages.none { it.id == m.id } })
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Exception) {
        }
    }

    /** Отправить сообщение. Возвращает текст ошибки или null. */
    suspend fun send(text: String): String? {
        val body = text.trim()
        if (body.isEmpty()) return null
        if (body.length > MAX_LENGTH) return "Сообщение длиннее $MAX_LENGTH символов"
        if (!Account.loggedIn) return "Войди в аккаунт"
        sending = true
        return try {
            Account.rest("POST", "/rest/v1/chat_messages", JSONObject().put("body", body), prefer = "return=minimal")
            Game.onChatMessage()
            poll()
            null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            e.message ?: "Не отправилось"
        } finally {
            sending = false
        }
    }

    suspend fun delete(m: ChatMessage): String? = try {
        Account.rest("DELETE", "/rest/v1/chat_messages?id=eq.${m.id}", prefer = "return=minimal")
        messages.removeAll { it.id == m.id }
        null
    } catch (e: kotlinx.coroutines.CancellationException) {
        throw e
    } catch (e: Exception) {
        e.message ?: "Не удалось удалить"
    }

    fun reset() {
        messages.clear()
        error = null
        hasOlder = true
    }

    private suspend fun feed(after: Long?, before: Long?): List<ChatMessage> {
        val body = JSONObject().put("after_id", after ?: JSONObject.NULL).put("before_id", before ?: JSONObject.NULL)
        val a = Account.rest("POST", "/rest/v1/rpc/chat_feed", body) as? JSONArray ?: return emptyList()
        return (0 until a.length()).mapNotNull { i ->
            val o = a.optJSONObject(i) ?: return@mapNotNull null
            fun str(k: String) = o.takeIf { !it.isNull(k) }?.optString(k)?.takeIf { it.isNotBlank() }
            val uid = o.optString("user_id")
            ChatMessage(
                id = o.optLong("id"),
                userId = uid,
                body = o.optString("body"),
                time = CloudSync.parseIso(str("created_at")) ?: 0L,
                author = PublicProfile(
                    userId = uid,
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
            )
        }.sortedBy { it.id }
    }
}
