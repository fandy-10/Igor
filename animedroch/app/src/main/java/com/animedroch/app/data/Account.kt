package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import com.animedroch.app.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/**
 * Аккаунт Animedroch на сервере Supabase (REST: /auth/v1 — вход и регистрация, /rest/v1 — данные,
 * /storage/v1 — аватарки и баннеры).
 *
 * Юзернейм — уникальный логин (по нему можно входить вместо почты), задаётся один раз.
 * Ник — отображаемое имя, не уникален, при регистрации выдаётся случайный, меняется раз в 7 дней.
 * Пароль отправляется только на сервер по HTTPS и на телефоне не хранится. Хранятся токены
 * сессий (access + refresh) — для текущего и для сохранённых аккаунтов (переключение без пароля).
 */
object Account {
    private val URL_BASE = BuildConfig.SUPABASE_URL
    private val ANON_KEY = BuildConfig.SUPABASE_ANON_KEY

    /** Сервер прописан в сборке (секреты SUPABASE_URL / SUPABASE_ANON_KEY в GitHub). */
    val configured: Boolean get() = URL_BASE.startsWith("https://") && ANON_KEY.isNotBlank()

    data class User(val id: String, val email: String, val username: String?, val nickname: String?)

    /** Аккаунт, сохранённый на телефоне для быстрого переключения. */
    data class SavedAccount(val id: String, val email: String, val username: String?, val nickname: String?, val avatarUrl: String?)

    var user by mutableStateOf<User?>(null)
        private set

    val loggedIn: Boolean get() = user != null

    /** Значок аккаунта из user_data.badge (выдаётся только на сервере), например "developer". */
    var badge by mutableStateOf<String?>(null)
        private set

    /** Публичный номер профиля (ID для поиска друзей). */
    var publicId by mutableStateOf<Long?>(null)
        private set

    /** Когда ник меняли последний раз (мс) — ник можно менять раз в 7 дней. */
    var nicknameChangedAt by mutableStateOf<Long?>(null)
        private set

    val accounts = mutableStateListOf<SavedAccount>()

    private var prefs: SharedPreferences? = null
    private var accessToken: String? = null
    private var refreshToken: String? = null
    private var expiresAt: Long = 0L
    private val refreshLock = Mutex()

    class AuthException(message: String) : Exception(message)

    sealed class SignUpResult {
        /** Аккаунт создан, вход выполнен. */
        object LoggedIn : SignUpResult()

        /** На сервере включено подтверждение почты: нужно перейти по ссылке из письма и войти. */
        data class ConfirmEmail(val email: String) : SignUpResult()
    }

    fun init(context: Context) {
        val p = context.getSharedPreferences("account", Context.MODE_PRIVATE)
        prefs = p
        loadSaved()
        val id = p.getString("id", null)
        val refresh = p.getString("refresh", null)
        if (configured && id != null && refresh != null) {
            accessToken = p.getString("access", null)
            refreshToken = refresh
            expiresAt = p.getLong("expires", 0L)
            user = User(id, p.getString("email", null).orEmpty(), p.getString("username", null), p.getString("nickname", null))
            badge = p.getString("badge", null)
            publicId = p.getLong("public_id", -1L).takeIf { it > 0 }
            nicknameChangedAt = p.getLong("nick_changed", -1L).takeIf { it > 0 }
        }
    }

    // ---------- Вход и регистрация ----------

    /** Вход по почте или юзернейму. */
    suspend fun signIn(login: String, password: String) {
        val l = login.trim()
        val email = if ('@' in l) l else emailForUsername(l, password)
        val res = call("POST", "/auth/v1/token?grant_type=password", JSONObject().put("email", email).put("password", password), auth = false)
        saveSession(res.json as? JSONObject ?: throw AuthException("Пустой ответ сервера"))
    }

    /** Почта аккаунта по юзернейму — сервер отдаёт её только при верном пароле (функция login_email). */
    private suspend fun emailForUsername(username: String, password: String): String {
        val res = call("POST", "/rest/v1/rpc/login_email", JSONObject().put("login", username).put("password", password), auth = false)
        val email = res.text.trim().removeSurrounding("\"")
        if (email.isBlank() || email == "null") throw AuthException("Неверный юзернейм или пароль")
        return email
    }

    suspend fun signUp(email: String, username: String, password: String): SignUpResult {
        val u = username.trim()
        usernameProblem(u)?.let { throw AuthException(it) }
        if (!usernameAvailable(u)) throw AuthException("Юзернейм «$u» уже занят")
        val body = JSONObject()
            .put("email", email.trim())
            .put("password", password)
            .put("data", JSONObject().put("username", u).put("nickname", Nicknames.random()))
        // Ссылка из письма подтверждения вернёт в приложение (animedroch://auth#access_token=…).
        val path = "/auth/v1/signup?redirect_to=" + URLEncoder.encode(REDIRECT_URL, "UTF-8")
        val o = call("POST", path, body, auth = false).json as? JSONObject ?: throw AuthException("Пустой ответ сервера")
        if (o.has("access_token")) {
            saveSession(o)
            return SignUpResult.LoggedIn
        }
        return SignUpResult.ConfirmEmail(email.trim())
    }

    /** Выход: отзываем сессию на сервере (если есть сеть) и убираем аккаунт с телефона. */
    suspend fun signOut() {
        val id = user?.id
        if (loggedIn) runCatching { call("POST", "/auth/v1/logout?scope=local", null) }
        clearCurrent()
        if (id != null) removeSaved(id)
    }

    /** Удаление аккаунта и всех его данных на сервере (функция delete_my_account, см. README). */
    suspend fun deleteAccount() {
        val id = user?.id
        call("POST", "/rest/v1/rpc/delete_my_account", JSONObject())
        clearCurrent()
        if (id != null) removeSaved(id)
    }

    // ---------- Несколько аккаунтов ----------

    /** Переключиться на сохранённый аккаунт (по его refresh-токену, без пароля). */
    suspend fun switchTo(id: String) {
        if (id == user?.id) return
        val p = prefs ?: throw AuthException("Аккаунт не найден")
        val refresh = p.getString("acc_refresh_$id", null) ?: throw AuthException("Войдите в этот аккаунт заново")
        val res = request("POST", "/auth/v1/token?grant_type=refresh_token", JSONObject().put("refresh_token", refresh), null, null)
        if (res.code == 400 || res.code == 401 || res.code == 403) {
            removeSaved(id)
            throw AuthException("Сессия этого аккаунта истекла — войдите заново")
        }
        if (res.code !in 200..299) throw AuthException(errorMessage(res))
        val o = res.json as? JSONObject ?: throw AuthException("Пустой ответ сервера")
        badge = null
        publicId = null
        nicknameChangedAt = null
        saveSession(o)
    }

    fun removeSaved(id: String) {
        accounts.removeAll { it.id == id }
        prefs?.edit()?.remove("acc_refresh_$id")?.apply()
        storeSaved()
    }

    private fun rememberCurrent(avatarUrl: String? = accounts.firstOrNull { it.id == user?.id }?.avatarUrl) {
        val u = user ?: return
        val entry = SavedAccount(u.id, u.email, u.username, u.nickname, avatarUrl)
        val i = accounts.indexOfFirst { it.id == u.id }
        if (i >= 0) accounts[i] = entry else accounts += entry
        prefs?.edit()?.putString("acc_refresh_${u.id}", refreshToken)?.apply()
        storeSaved()
    }

    fun updateSavedAvatar(url: String?) = rememberCurrent(url)

    private fun loadSaved() {
        accounts.clear()
        val raw = prefs?.getString("accounts", null) ?: return
        runCatching {
            val a = JSONArray(raw)
            for (i in 0 until a.length()) {
                val o = a.getJSONObject(i)
                accounts += SavedAccount(
                    o.getString("id"), o.optString("email"),
                    o.optString("username").ifBlank { null }, o.optString("nickname").ifBlank { null },
                    o.optString("avatar").ifBlank { null },
                )
            }
        }
    }

    private fun storeSaved() {
        val a = JSONArray()
        accounts.forEach {
            a.put(
                JSONObject().put("id", it.id).put("email", it.email).put("username", it.username ?: "")
                    .put("nickname", it.nickname ?: "").put("avatar", it.avatarUrl ?: ""),
            )
        }
        prefs?.edit()?.putString("accounts", a.toString())?.apply()
    }

    // ---------- Юзернейм и ник ----------

    const val USER_MIN = 5
    const val USER_MAX = 20
    const val NICK_MIN = 2
    const val NICK_MAX = 24
    const val NICK_COOLDOWN_MS = 7L * 24 * 3600 * 1000
    private val USER_RE = Regex("^[A-Za-z0-9_.]+$")

    /** Текст ошибки для юзернейма или null, если он подходит. */
    fun usernameProblem(name: String): String? {
        val n = name.trim()
        return when {
            n.length < USER_MIN -> "Юзернейм — минимум $USER_MIN символов"
            n.length > USER_MAX -> "Юзернейм — максимум $USER_MAX символов"
            !USER_RE.matches(n) -> "В юзернейме — только латинские буквы, цифры, _ и ."
            else -> null
        }
    }

    fun nicknameProblem(name: String): String? {
        val n = name.trim()
        return when {
            n.length < NICK_MIN -> "Ник — минимум $NICK_MIN символа"
            n.length > NICK_MAX -> "Ник — максимум $NICK_MAX символа"
            else -> null
        }
    }

    /** Сколько миллисекунд осталось до следующей смены ника (0 — можно менять). */
    fun nicknameCooldownLeft(): Long {
        val at = nicknameChangedAt ?: return 0L
        return (at + NICK_COOLDOWN_MS - System.currentTimeMillis()).coerceAtLeast(0L)
    }

    /** Свободен ли юзернейм (без учёта регистра). Функция username_available на сервере. */
    suspend fun usernameAvailable(name: String): Boolean {
        val res = call("POST", "/rest/v1/rpc/username_available", JSONObject().put("name", name.trim()), auth = false)
        return res.text.trim() != "false"
    }

    /** Юзернейм задаётся один раз (вход через Google или старый аккаунт). */
    suspend fun setUsername(name: String) {
        val u = user ?: throw AuthException("Войдите в аккаунт")
        val n = name.trim()
        usernameProblem(n)?.let { throw AuthException(it) }
        if (!usernameAvailable(n)) throw AuthException("Юзернейм «$n» уже занят")
        patchMyRow(JSONObject().put("username", n))
        applyUsername(n)
        if (u.nickname == null) setNickname(Nicknames.random(), initial = true)
    }

    /** Смена ника: любой текст, раз в 7 дней (проверяется и на сервере). */
    suspend fun setNickname(name: String, initial: Boolean = false) {
        if (user == null) throw AuthException("Войдите в аккаунт")
        val n = name.trim()
        nicknameProblem(n)?.let { throw AuthException(it) }
        if (!initial && nicknameCooldownLeft() > 0) throw AuthException(cooldownText())
        patchMyRow(JSONObject().put("nickname", n))
        applyNickname(n)
        if (!initial) applyNicknameChangedAt(System.currentTimeMillis())
    }

    fun cooldownText(): String {
        val days = (nicknameCooldownLeft() + 24L * 3600 * 1000 - 1) / (24L * 3600 * 1000)
        return "Ник можно менять раз в 7 дней. Следующая смена — через $days дн."
    }

    // ---------- Вход через Google (OAuth + PKCE через Supabase) ----------

    /** Адрес возврата в приложение после входа (intent-filter в AndroidManifest). */
    const val REDIRECT_URL = "animedroch://auth"

    /** Ошибка последней попытки входа через Google (показывается на экране входа). */
    var oauthError by mutableStateOf<String?>(null)

    /** Ссылка на страницу входа Google. code_verifier сохраняется до возврата в приложение. */
    fun googleSignInUrl(): String {
        if (!configured) throw AuthException("Сервер аккаунтов не подключён в этой сборке")
        val bytes = ByteArray(48).also { java.security.SecureRandom().nextBytes(it) }
        val verifier = b64url(bytes)
        val challenge = b64url(java.security.MessageDigest.getInstance("SHA-256").digest(verifier.toByteArray(Charsets.US_ASCII)))
        prefs?.edit()?.putString("pkce_verifier", verifier)?.apply()
        oauthError = null
        return "$URL_BASE/auth/v1/authorize?provider=google" +
            "&redirect_to=" + URLEncoder.encode(REDIRECT_URL, "UTF-8") +
            "&code_challenge=$challenge&code_challenge_method=s256&prompt=select_account"
    }

    /** Обработка возврата animedroch://auth?code=… (или ?error=…). true — вход выполнен. */
    suspend fun handleOAuthRedirect(uri: android.net.Uri): Boolean {
        val error = uri.getQueryParameter("error_description") ?: uri.getQueryParameter("error")
            ?: uri.fragment?.let { android.net.Uri.parse("x://x?$it").getQueryParameter("error_description") }
        if (error != null) {
            oauthError = "Google: " + error.replace('+', ' ')
            return false
        }
        val fragment = uri.fragment?.let { android.net.Uri.parse("x://x?$it") }
        val implicitToken = fragment?.getQueryParameter("access_token")
        if (implicitToken != null) return signInWithTokens(implicitToken, fragment)
        val code = uri.getQueryParameter("code") ?: run {
            oauthError = "Вход не завершён, попробуйте ещё раз"
            return false
        }
        val verifier = prefs?.getString("pkce_verifier", null) ?: run {
            oauthError = "Начните вход через Google заново"
            return false
        }
        return try {
            val res = call(
                "POST", "/auth/v1/token?grant_type=pkce",
                JSONObject().put("auth_code", code).put("code_verifier", verifier), auth = false,
            )
            prefs?.edit()?.remove("pkce_verifier")?.apply()
            saveSession(res.json as? JSONObject ?: throw AuthException("Пустой ответ сервера"))
            oauthError = null
            true
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: AuthException) {
            oauthError = e.message
            false
        } catch (_: Exception) {
            oauthError = "Не удалось связаться с сервером. Проверьте интернет."
            false
        }
    }

    /** Ссылка подтверждения почты: токены приходят во фрагменте адреса. */
    private suspend fun signInWithTokens(access: String, fragment: android.net.Uri): Boolean = try {
        val res = request("GET", "/auth/v1/user", null, access, null)
        val u = res.json as? JSONObject
        if (res.code !in 200..299 || u == null) throw AuthException(errorMessage(res))
        saveSession(
            JSONObject()
                .put("access_token", access)
                .put("refresh_token", fragment.getQueryParameter("refresh_token").orEmpty())
                .put("expires_in", fragment.getQueryParameter("expires_in")?.toLongOrNull() ?: 3600L)
                .put("user", u),
        )
        oauthError = null
        true
    } catch (e: kotlinx.coroutines.CancellationException) {
        throw e
    } catch (e: AuthException) {
        oauthError = e.message
        false
    } catch (_: Exception) {
        oauthError = "Не удалось связаться с сервером. Проверьте интернет."
        false
    }

    private fun b64url(bytes: ByteArray): String =
        android.util.Base64.encodeToString(bytes, android.util.Base64.URL_SAFE or android.util.Base64.NO_PADDING or android.util.Base64.NO_WRAP)

    // ---------- Данные профиля с сервера ----------

    fun applyUsername(username: String?) {
        val u = user ?: return
        user = u.copy(username = username)
        prefs?.edit()?.putString("username", username)?.apply()
        rememberCurrent()
    }

    fun applyNickname(nickname: String?) {
        val u = user ?: return
        user = u.copy(nickname = nickname)
        prefs?.edit()?.putString("nickname", nickname)?.apply()
        rememberCurrent()
    }

    fun applyNicknameChangedAt(ms: Long?) {
        nicknameChangedAt = ms
        prefs?.edit()?.putLong("nick_changed", ms ?: -1L)?.apply()
    }

    fun applyBadge(value: String?) {
        val v = value?.trim()?.takeIf { it.isNotEmpty() }
        badge = v
        prefs?.edit()?.putString("badge", v)?.apply()
    }

    fun applyPublicId(id: Long?) {
        publicId = id
        prefs?.edit()?.putLong("public_id", id ?: -1L)?.apply()
    }

    // ---------- Данные (PostgREST) ----------

    /** Строка пользователя из таблицы user_data или null, если её ещё нет. */
    suspend fun loadUserData(): JSONObject? {
        val u = user ?: return null
        return (call("GET", "/rest/v1/user_data?select=*&user_id=eq.${u.id}", null).json as? JSONArray)?.optJSONObject(0)
    }

    suspend fun saveUserData(row: JSONObject) {
        val u = user ?: return
        call("POST", "/rest/v1/user_data", row.put("user_id", u.id), prefer = "resolution=merge-duplicates,return=minimal")
    }

    /** Изменить отдельные поля своей строки (ник, аватар, баннер …). */
    suspend fun patchMyRow(fields: JSONObject) {
        val u = user ?: throw AuthException("Войдите в аккаунт")
        call("POST", "/rest/v1/user_data", fields.put("user_id", u.id), prefer = "resolution=merge-duplicates,return=minimal")
    }

    /** Запрос к REST API от имени текущего пользователя (поиск профилей, друзья). */
    internal suspend fun rest(method: String, path: String, body: Any? = null, prefer: String? = null): Any? =
        call(method, path, body, prefer = prefer).json

    /** Запрос от имени пользователя, а без входа — от гостя (публичные профили). */
    internal suspend fun restAny(method: String, path: String, body: Any? = null): Any? =
        call(method, path, body, auth = loggedIn).json

    // ---------- Файлы (Supabase Storage, бакет media) ----------

    /** Загружает файл в папку пользователя и возвращает его публичный адрес. */
    suspend fun uploadMedia(name: String, bytes: ByteArray, mime: String): String {
        val u = user ?: throw AuthException("Войдите в аккаунт")
        val path = "${u.id}/$name"
        val token = validToken()
        val res = withContext(Dispatchers.IO) {
            val c = URL("$URL_BASE/storage/v1/object/media/$path").openConnection() as HttpURLConnection
            try {
                c.connectTimeout = 15_000
                c.readTimeout = 120_000
                c.requestMethod = "POST"
                c.doOutput = true
                c.setFixedLengthStreamingMode(bytes.size)
                c.setRequestProperty("apikey", ANON_KEY)
                c.setRequestProperty("Authorization", "Bearer $token")
                c.setRequestProperty("Content-Type", mime)
                c.setRequestProperty("x-upsert", "true")
                c.setRequestProperty("cache-control", "3600")
                c.outputStream.use { it.write(bytes) }
                val code = c.responseCode
                val text = (if (code in 200..299) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() }.orEmpty()
                Response(code, runCatching { JSONObject(text) }.getOrNull(), text)
            } finally {
                c.disconnect()
            }
        }
        if (res.code !in 200..299) {
            val lower = res.text.lowercase()
            throw AuthException(
                when {
                    "bucket not found" in lower -> "На сервере нет хранилища media — выполните SQL из README"
                    "payload too large" in lower || res.code == 413 -> "Файл слишком большой (до 50 МБ)"
                    "row-level security" in lower || res.code == 403 -> "Нет доступа к хранилищу — выполните SQL из README"
                    else -> "Не удалось загрузить файл (${res.code})"
                },
            )
        }
        return "$URL_BASE/storage/v1/object/public/media/$path"
    }

    /** Удаляет свой файл по публичному адресу (старая аватарка / баннер). */
    suspend fun deleteMedia(publicUrl: String) {
        val u = user ?: return
        val prefix = "$URL_BASE/storage/v1/object/public/media/"
        if (!publicUrl.startsWith(prefix)) return
        val path = publicUrl.removePrefix(prefix)
        if (!path.startsWith("${u.id}/")) return
        runCatching { call("DELETE", "/storage/v1/object/media/$path", null) }
    }

    // ---------- Сессия ----------

    private fun saveSession(o: JSONObject) {
        val u = o.optJSONObject("user") ?: throw AuthException("Пустой ответ сервера")
        accessToken = o.optString("access_token")
        refreshToken = o.optString("refresh_token")
        expiresAt = System.currentTimeMillis() + o.optLong("expires_in", 3600L) * 1000L
        val id = u.optString("id")
        val meta = u.optJSONObject("user_metadata")
        val same = user?.id == id
        // Юзернейм и ник приходят с сервера при синхронизации; до неё — из метаданных регистрации.
        val username = (if (same) user?.username else null) ?: meta?.optString("username")?.takeIf { it.isNotBlank() }
        val nickname = (if (same) user?.nickname else null) ?: meta?.optString("nickname")?.takeIf { it.isNotBlank() }
        user = User(id, u.optString("email"), username, nickname)
        prefs?.edit()
            ?.putString("id", id)
            ?.putString("email", u.optString("email"))
            ?.putString("username", username)
            ?.putString("nickname", nickname)
            ?.putString("access", accessToken)
            ?.putString("refresh", refreshToken)
            ?.putLong("expires", expiresAt)
            ?.apply()
        if (!same) {
            applyBadge(null)
            applyPublicId(null)
            applyNicknameChangedAt(null)
        }
        rememberCurrent()
    }

    private fun clearCurrent() {
        accessToken = null
        refreshToken = null
        expiresAt = 0L
        user = null
        badge = null
        publicId = null
        nicknameChangedAt = null
        prefs?.edit()
            ?.remove("id")?.remove("email")?.remove("username")?.remove("nickname")
            ?.remove("access")?.remove("refresh")?.remove("expires")
            ?.remove("badge")?.remove("public_id")?.remove("nick_changed")
            ?.apply()
    }

    /** Свежий access-токен; обновляет его по refresh-токену за минуту до истечения. */
    private suspend fun validToken(force: Boolean = false): String {
        return refreshLock.withLock { refreshIfNeeded(force) }
    }

    private suspend fun refreshIfNeeded(force: Boolean): String {
        val current = accessToken
        if (!force && current != null && System.currentTimeMillis() < expiresAt - 60_000) return current
        val refresh = refreshToken ?: throw AuthException("Войдите в аккаунт")
        val res = request("POST", "/auth/v1/token?grant_type=refresh_token", JSONObject().put("refresh_token", refresh), null, null)
        if (res.code == 400 || res.code == 401 || res.code == 403) {
            val id = user?.id
            clearCurrent()
            if (id != null) removeSaved(id)
            throw AuthException("Сессия истекла, войдите снова")
        }
        if (res.code !in 200..299) throw IOException("HTTP ${res.code}")
        saveSession(res.json as? JSONObject ?: throw IOException("Пустой ответ сервера"))
        return accessToken ?: throw AuthException("Войдите в аккаунт")
    }

    // ---------- HTTP ----------

    private class Response(val code: Int, val json: Any?, val text: String)

    private suspend fun call(method: String, path: String, body: Any?, auth: Boolean = true, prefer: String? = null): Response {
        if (!configured) throw AuthException("Сервер аккаунтов не подключён в этой сборке")
        var res = request(method, path, body, if (auth) validToken() else null, prefer)
        if (auth && res.code == 401) res = request(method, path, body, validToken(force = true), prefer)
        if (res.code !in 200..299) throw AuthException(errorMessage(res))
        return res
    }

    private suspend fun request(method: String, path: String, body: Any?, token: String?, prefer: String?): Response =
        withContext(Dispatchers.IO) {
            val c = URL(URL_BASE + path).openConnection() as HttpURLConnection
            try {
                c.connectTimeout = 10_000
                c.readTimeout = 15_000
                // На Android HttpURLConnection (OkHttp внутри) поддерживает и PATCH.
                c.requestMethod = method
                c.setRequestProperty("apikey", ANON_KEY)
                // Новый publishable-ключ (sb_publishable_…) передаётся только в apikey;
                // старый anon key (JWT, eyJ…) можно и в Authorization.
                val bearer = token ?: ANON_KEY.takeIf { it.startsWith("eyJ") }
                if (bearer != null) c.setRequestProperty("Authorization", "Bearer $bearer")
                c.setRequestProperty("Accept", "application/json")
                c.setRequestProperty("User-Agent", Http.USER_AGENT)
                if (prefer != null) c.setRequestProperty("Prefer", prefer)
                if (body != null) {
                    c.doOutput = true
                    c.setRequestProperty("Content-Type", "application/json; charset=UTF-8")
                    c.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                }
                val code = c.responseCode
                val stream = if (code in 200..299) c.inputStream else c.errorStream
                val text = stream?.bufferedReader()?.use { it.readText() }?.trim().orEmpty()
                val json = runCatching {
                    when {
                        text.startsWith("[") -> JSONArray(text)
                        text.startsWith("{") -> JSONObject(text)
                        else -> null
                    }
                }.getOrNull()
                Response(code, json, text)
            } finally {
                c.disconnect()
            }
        }

    /** Ошибки Supabase Auth: {error_code, msg} (новый формат) или {error, error_description} (старый). */
    private fun errorMessage(res: Response): String {
        val o = res.json as? JSONObject
        val code = o?.optString("error_code")?.takeIf { it.isNotBlank() } ?: o?.optString("code")?.takeIf { it.isNotBlank() } ?: o?.optString("error").orEmpty()
        val msg = listOf("msg", "error_description", "message").firstNotNullOfOrNull { k -> o?.optString(k)?.takeIf { it.isNotBlank() } }.orEmpty()
        val lower = (code + " " + msg).lowercase()
        return when {
            "nickname_cooldown" in lower -> "Ник можно менять раз в 7 дней"
            "chat_rate" in lower -> "Не так быстро: подожди пару секунд"
            "chat_muted" in lower -> "Тебе временно нельзя писать в чат"
            "pgrst205" in lower || "42p01" in lower || "could not find the table" in lower -> "На сервере не выполнен SQL из README (обновление 5.5)"
            "username_locked" in lower -> "Юзернейм уже задан и не меняется"
            "too_many_attempts" in lower -> "Слишком много попыток входа, подождите 15 минут"
            "23505" in lower || "duplicate key" in lower || "database error saving new user" in lower -> "Этот юзернейм уже занят"
            "pgrst202" in lower || "could not find the function" in lower -> "На сервере не выполнен SQL из README (обновление 5.5)"
            "pgrst204" in lower || "42703" in lower || "column" in lower && "does not exist" in lower -> "На сервере не выполнен SQL из README (обновление 5.5)"
            "invalid_credentials" in lower || "invalid login credentials" in lower -> "Неверная почта, юзернейм или пароль"
            "email_not_confirmed" in lower || "email not confirmed" in lower -> "Почта не подтверждена: откройте письмо и перейдите по ссылке"
            "user_already_exists" in lower || "already registered" in lower -> "Аккаунт с этой почтой уже есть — войдите"
            "weak_password" in lower || "password should be" in lower -> "Слишком простой пароль: минимум 6 символов"
            "email_address_invalid" in lower || "invalid format" in lower -> "Некорректная почта"
            "rate_limit" in lower || res.code == 429 -> "Слишком много попыток, подождите пару минут"
            "signup_disabled" in lower -> "Регистрация на сервере отключена"
            res.code >= 500 -> "Сервер аккаунтов недоступен, попробуйте позже"
            msg.isNotBlank() -> msg
            else -> "Ошибка сервера (${res.code})"
        }
    }
}

/** Случайный ник для нового аккаунта. */
object Nicknames {
    private val first = listOf(
        "Сонный", "Неоновый", "Хитрый", "Космический", "Тихий", "Дерзкий", "Ленивый", "Ночной",
        "Шустрый", "Загадочный", "Весёлый", "Пушистый", "Стальной", "Лунный", "Огненный", "Мятный",
    )
    private val second = listOf(
        "Енот", "Тануки", "Кицунэ", "Ниндзя", "Самурай", "Отаку", "Сёнен", "Ронин", "Дракон", "Шиноби", "Котик", "Сенсей",
    )

    fun random(): String {
        val r = java.util.Random()
        return "${first[r.nextInt(first.size)]} ${second[r.nextInt(second.size)]} ${1000 + r.nextInt(9000)}"
    }
}
