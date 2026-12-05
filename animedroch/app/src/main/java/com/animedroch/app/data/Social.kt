package com.animedroch.app.data

import android.content.Context
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject

enum class FriendStatus { Friend, Outgoing, Incoming }

/** Публичный профиль другого пользователя (поиск, друзья). */
data class PublicProfile(
    val userId: String,
    val publicId: Long?,
    val username: String?,
    val nickname: String?,
    val avatarUrl: String?,
    val bannerUrl: String?,
    val bio: String?,
    val level: Int,
    val title: String?,
    val frame: String?,
    val badge: String?,
    val status: FriendStatus? = null,
    /** В сети: заходил в приложение в последние 3 минуты (считает сервер). */
    val online: Boolean = false,
    val lastSeen: Long? = null,
    /** Что смотрит прямо сейчас (только пока в сети). */
    val watching: WatchingNow? = null,
    val stats: PublicStats? = null,
    /** Дата регистрации. */
    val joined: Long? = null,
    /** Когда отправлена заявка (или когда её приняли). */
    val since: Long? = null,
    /** Заявку в друзья отправил я. */
    val iRequested: Boolean = false,
    /** Активен премиум (SQL 5.5). */
    val premium: Boolean = false,
) {
    val displayName: String get() = nickname ?: username ?: "Без ника"
}

data class WatchingNow(val id: Int, val title: String, val image: String?, val episode: Int?) {
    fun toJson(): JSONObject = JSONObject().put("id", id).put("title", title).put("image", image ?: JSONObject.NULL).put("episode", episode ?: JSONObject.NULL)

    companion object {
        fun from(o: JSONObject?): WatchingNow? {
            if (o == null) return null
            val id = o.optInt("id")
            val title = o.optString("title").takeIf { it.isNotBlank() } ?: return null
            return WatchingNow(id, title, o.optString("image").takeIf { !o.isNull("image") && it.isNotBlank() }, o.optInt("episode").takeIf { it > 0 })
        }
    }
}

data class FavItem(val id: Int, val title: String, val image: String?, val score: Double?)

/** Статистика профиля, которую видят другие (обновляется при синхронизации). */
data class PublicStats(
    val watchSeconds: Long,
    val episodes: Int,
    val watching: Int,
    val planned: Int,
    val completed: Int,
    val onHold: Int,
    val dropped: Int,
    val favorites: List<FavItem>,
    val streak: Int,
    val achievements: Int,
    val coins: Int,
) {
    val listed: Int get() = watching + planned + completed + onHold + dropped

    fun toJson(): JSONObject {
        val fav = JSONArray()
        favorites.forEach { f -> fav.put(JSONObject().put("id", f.id).put("title", f.title).put("image", f.image ?: JSONObject.NULL).put("score", f.score ?: 0.0)) }
        return JSONObject()
            .put("watchSeconds", watchSeconds).put("episodes", episodes)
            .put("watching", watching).put("planned", planned).put("completed", completed).put("onHold", onHold).put("dropped", dropped)
            .put("favorites", fav).put("streak", streak).put("achievements", achievements).put("coins", coins)
    }

    companion object {
        fun local(library: Library): PublicStats = PublicStats(
            watchSeconds = Game.watchSeconds,
            episodes = Game.episodes,
            watching = library.count(ListStatus.WATCHING),
            planned = library.count(ListStatus.PLANNED),
            completed = library.count(ListStatus.COMPLETED),
            onHold = library.count(ListStatus.ON_HOLD),
            dropped = library.count(ListStatus.DROPPED),
            favorites = library.favorites().map { FavItem(it.anime.id, it.anime.title, it.anime.imageUrl, it.anime.score) },
            streak = Game.dailyStreak,
            achievements = Game.unlockedCount,
            coins = Game.coins,
        )

        fun from(o: JSONObject?): PublicStats? {
            if (o == null) return null
            val fav = o.optJSONArray("favorites")
            val list = if (fav == null) emptyList() else (0 until fav.length()).mapNotNull { i ->
                val f = fav.optJSONObject(i) ?: return@mapNotNull null
                FavItem(
                    f.optInt("id"), f.optString("title"),
                    f.optString("image").takeIf { !f.isNull("image") && it.isNotBlank() },
                    f.optDouble("score", 0.0).takeIf { it > 0 },
                )
            }
            return PublicStats(
                o.optLong("watchSeconds"), o.optInt("episodes"), o.optInt("watching"), o.optInt("planned"), o.optInt("completed"),
                o.optInt("onHold"), o.optInt("dropped"), list, o.optInt("streak"), o.optInt("achievements"), o.optInt("coins"),
            )
        }
    }
}

/**
 * Поиск профилей (по нику, юзернейму или ID) и друзья.
 * Серверные функции search_profiles / my_friends и таблица friends — см. README.
 */
object Social {
    val friends = mutableStateListOf<PublicProfile>()
    var loading by mutableStateOf(false)
        private set
    var error by mutableStateOf<String?>(null)
        private set

    val accepted: List<PublicProfile> get() = friends.filter { it.status == FriendStatus.Friend }
    val incoming: List<PublicProfile> get() = friends.filter { it.status == FriendStatus.Incoming }
    val outgoing: List<PublicProfile> get() = friends.filter { it.status == FriendStatus.Outgoing }

    fun statusOf(userId: String): FriendStatus? = friends.firstOrNull { it.userId == userId }?.status

    /** Свой профиль глазами сервера (дата регистрации и т. п.). */
    var me by mutableStateOf<PublicProfile?>(null)
        private set

    suspend fun search(query: String): List<PublicProfile> {
        val q = query.trim()
        if (q.isEmpty()) return emptyList()
        val res = Account.restAny("POST", "/rest/v1/rpc/search_profiles", JSONObject().put("q", q))
        val me = Account.user?.id
        return parse(res as? JSONArray).filter { it.userId != me }
    }

    suspend fun profile(userId: String): PublicProfile? {
        val res = Account.restAny("POST", "/rest/v1/rpc/profile_by_id", JSONObject().put("uid", userId))
        return parse(res as? JSONArray).firstOrNull()
    }

    /** Профиль по публичному ID (ссылка animedroch://u/ID); работает и без входа. */
    suspend fun profileByPublicId(id: Long): PublicProfile? {
        val res = Account.restAny("POST", "/rest/v1/rpc/search_profiles", JSONObject().put("q", "#$id"))
        return parse(res as? JSONArray).firstOrNull { it.publicId == id }
    }

    suspend fun refreshFriends() {
        if (!Account.loggedIn) return
        loading = true
        try {
            val res = Account.rest("POST", "/rest/v1/rpc/my_friends", JSONObject())
            val list = parse(res as? JSONArray)
            friends.clear()
            friends += list
            error = null
            Game.onFriends(accepted.size)
            Account.user?.id?.let { id -> runCatching { profile(id) }.getOrNull()?.let { me = it } }
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            error = e.message ?: "Не удалось загрузить друзей"
        } finally {
            loading = false
        }
    }

    /** Добавить в друзья: если он уже прислал заявку — принимаем её, иначе отправляем свою. */
    suspend fun add(p: PublicProfile) {
        if (statusOf(p.userId) == FriendStatus.Incoming) return accept(p)
        Account.rest("POST", "/rest/v1/friends", JSONObject().put("friend_id", p.userId), prefer = "return=minimal")
        refreshFriends()
    }

    suspend fun accept(p: PublicProfile) {
        val me = Account.user?.id ?: return
        Account.rest("PATCH", "/rest/v1/friends?user_id=eq.${p.userId}&friend_id=eq.$me", JSONObject().put("accepted", true), prefer = "return=minimal")
        refreshFriends()
    }

    /** Удалить из друзей, отклонить или отменить заявку. */
    suspend fun remove(p: PublicProfile) {
        val me = Account.user?.id ?: return
        val x = p.userId
        Account.rest("DELETE", "/rest/v1/friends?or=(and(user_id.eq.$me,friend_id.eq.$x),and(user_id.eq.$x,friend_id.eq.$me))", prefer = "return=minimal")
        refreshFriends()
    }

    fun reset() {
        friends.clear()
        error = null
        me = null
    }

    private fun parse(a: JSONArray?): List<PublicProfile> {
        if (a == null) return emptyList()
        return (0 until a.length()).mapNotNull { i ->
            val o = a.optJSONObject(i) ?: return@mapNotNull null
            fun str(k: String) = o.takeIf { !it.isNull(k) }?.optString(k)?.takeIf { it.isNotBlank() }
            PublicProfile(
                userId = o.optString("user_id"),
                publicId = o.takeIf { !it.isNull("public_id") }?.optLong("public_id"),
                username = str("username"),
                nickname = str("nickname"),
                avatarUrl = str("avatar_url"),
                bannerUrl = str("banner_url"),
                bio = str("bio"),
                level = o.optInt("level", 1).coerceAtLeast(1),
                title = str("title"),
                frame = str("frame"),
                badge = str("badge"),
                status = when (str("status")) {
                    "friend" -> FriendStatus.Friend
                    "outgoing" -> FriendStatus.Outgoing
                    "incoming" -> FriendStatus.Incoming
                    else -> null
                },
                online = o.optBoolean("online"),
                lastSeen = CloudSync.parseIso(str("last_seen")),
                watching = WatchingNow.from(o.optJSONObject("watching")),
                stats = PublicStats.from(o.optJSONObject("stats")),
                joined = CloudSync.parseIso(str("joined")),
                since = CloudSync.parseIso(str("since")),
                iRequested = o.optBoolean("i_requested"),
                premium = o.optBoolean("premium"),
            )
        }
    }
}

/** Аватарка и баннер: фото, GIF или видео в хранилище аккаунта, либо готовая аватарка из лавки. */
object ProfileMedia {
    const val MAX_BYTES = 50L * 1024 * 1024
    private val VIDEO_EXT = setOf("mp4", "webm", "mov", "3gp", "mkv", "m4v")

    private lateinit var settings: Settings

    var uploading by mutableStateOf<String?>(null)
        private set

    fun attach(settings: Settings) {
        this.settings = settings
    }

    fun isPreset(url: String?): Boolean = url?.startsWith("preset:") == true

    fun presetId(url: String?): String? = url?.takeIf { isPreset(it) }?.removePrefix("preset:")

    fun isVideo(url: String?): Boolean {
        val u = url ?: return false
        val ext = u.substringBefore('?').substringAfterLast('.', "").lowercase()
        return ext in VIDEO_EXT
    }

    /** Загрузить фото / видео с телефона. kind = "avatar" или "banner". */
    suspend fun upload(context: Context, uri: Uri, kind: String) {
        if (!Account.loggedIn) throw Account.AuthException("Войдите в аккаунт")
        uploading = kind
        try {
            val resolver = context.contentResolver
            val mime = resolver.getType(uri) ?: "image/jpeg"
            val bytes = withContext(Dispatchers.IO) {
                resolver.openInputStream(uri)?.use { input ->
                    val out = java.io.ByteArrayOutputStream()
                    val buf = ByteArray(64 * 1024)
                    var total = 0L
                    while (true) {
                        val n = input.read(buf)
                        if (n < 0) break
                        total += n
                        if (total > MAX_BYTES) throw Account.AuthException("Файл больше 50 МБ")
                        out.write(buf, 0, n)
                    }
                    out.toByteArray()
                } ?: throw Account.AuthException("Не удалось прочитать файл")
            }
            val ext = when {
                mime == "image/gif" -> "gif"
                mime == "image/png" -> "png"
                mime == "image/webp" -> "webp"
                mime == "video/webm" -> "webm"
                mime == "video/quicktime" -> "mov"
                mime.startsWith("video/") -> "mp4"
                else -> "jpg"
            }
            val url = Account.uploadMedia("$kind-${System.currentTimeMillis()}.$ext", bytes, mime)
            setUrl(kind, url)
        } finally {
            uploading = null
        }
    }

    /** Поставить готовую аватарку из лавки. */
    suspend fun setPreset(itemId: String) = setUrl("avatar", "preset:$itemId")

    suspend fun remove(kind: String) = setUrl(kind, null)

    private suspend fun setUrl(kind: String, url: String?) {
        val old = if (kind == "avatar") settings.avatarUrl else settings.bannerUrl
        Account.patchMyRow(JSONObject().put("${kind}_url", url ?: JSONObject.NULL))
        if (kind == "avatar") {
            settings.applyMedia(url, settings.bannerUrl)
            Account.updateSavedAvatar(url)
            if (url != null && !isPreset(url)) Game.onAvatarSet()
        } else {
            settings.applyMedia(settings.avatarUrl, url)
        }
        if (old != null && old != url && !isPreset(old)) Account.deleteMedia(old)
    }
}
