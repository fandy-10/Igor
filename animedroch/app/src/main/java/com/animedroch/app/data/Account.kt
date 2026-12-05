package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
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

/**
 * Аккаунт Animedroch на сервере Supabase (REST: /auth/v1 — вход и регистрация, /rest/v1 — данные).
 *
 * Пароль отправляется только на сервер по HTTPS и на телефоне не хранится. Хранятся токены
 * сессии (access + refresh); access-токен обновляется автоматически.
 */
object Account {
    private val URL_BASE = BuildConfig.SUPABASE_URL
    private val ANON_KEY = BuildConfig.SUPABASE_ANON_KEY

    /** Сервер прописан в сборке (секреты SUPABASE_URL / SUPABASE_ANON_KEY в GitHub). */
    val configured: Boolean get() = URL_BASE.startsWith("https://") && ANON_KEY.isNotBlank()

    data class User(val id: String, val email: String, val nickname: String?)

    var user by mutableStateOf<User?>(null)
        private set

    val loggedIn: Boolean get() = user != null

    /** Значок аккаунта из user_data.badge (выдаётся только на сервере), например "developer". */
    var badge by mutableStateOf<String?>(null)
        private set

    fun updateBadge(value: String?) {
        val v = value?.trim()?.takeIf { it.isNotEmpty() }
        badge = v
        prefs?.edit()?.putString("badge", v)?.apply()
    }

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
        val id = p.getString("id", null)
        val refresh = p.getString("refresh", null)
        if (configured && id != null && refresh != null) {
            accessToken = p.getString("access", null)
            refreshToken = refresh
            expiresAt = p.getLong("expires", 0L)
            user = User(id, p.getString("email", null).orEmpty(), p.getString("nickname", null))
            badge = p.getString("badge", null)
        }
    }

    suspend fun signIn(email: String, password: String) {
        val res = call("POST", "/auth/v1/token?grant_type=password", JSONObject().put("email", email.trim()).put("password", password), auth = false)
        saveSession(res.json as? JSONObject ?: throw AuthException("Пустой ответ сервера"))
    }

    suspend fun signUp(email: String, password: String, nickname: String): SignUpResult {
        val nick = nickname.trim()
        nicknameProblem(nick)?.let { throw AuthException(it) }
        if (!nicknameAvailable(nick)) throw AuthException("Никнейм «$nick» уже занят")
        val body = JSONObject()
            .put("email", email.trim())
            .put("password", password)
            .put("data", JSONObject().put("nickname", nick))
        // Ссылка из письма подтверждения вернёт в приложение (animedroch://auth#access_token=…).
        val path = "/auth/v1/signup?redirect_to=" + java.net.URLEncoder.encode(REDIRECT_URL, "UTF-8")
        val o = call("POST", path, body, auth = false).json as? JSONObject ?: throw AuthException("Пустой ответ сервера")
        if (o.has("access_token")) {
            saveSession(o)
            return SignUpResult.LoggedIn
        }
        return SignUpResult.ConfirmEmail(email.trim())
    }

    /** Выход: отзываем сессию на сервере (если есть сеть) и стираем токены с телефона. */
    suspend fun signOut() {
        if (loggedIn) runCatching { call("POST", "/auth/v1/logout", null) }
        clear()
    }

    /** Удаление аккаунта и всех его данных на сервере (функция delete_my_account, см. README). */
    suspend fun deleteAccount() {
        call("POST", "/rest/v1/rpc/delete_my_account", JSONObject())
        clear()
    }

    // ---------- Никнейм ----------

    const val NICK_MIN = 5
    const val NICK_MAX = 20
    private val NICK_RE = Regex("^[\\p{L}\\p{N}_.\\-]+$")

    /** Текст ошибки для никнейма или null, если он подходит. */
    fun nicknameProblem(name: String): String? {
        val n = name.trim()
        return when {
            n.length < NICK_MIN -> "Никнейм — минимум $NICK_MIN символов"
            n.length > NICK_MAX -> "Никнейм — максимум $NICK_MAX символов"
            !NICK_RE.matches(n) -> "В никнейме можно использовать только буквы, цифры и _ . -"
            else -> null
        }
    }

    /** Свободен ли никнейм (без учёта регистра). Функция nickname_available на сервере. */
    suspend fun nicknameAvailable(name: String): Boolean {
        val res = call("POST", "/rest/v1/rpc/nickname_available", JSONObject().put("name", name.trim()), auth = false)
        return res.text.trim() != "false"
    }

    /** Смена никнейма аккаунта. Занятый никнейм отклоняется уникальным индексом на сервере. */
    suspend fun setNickname(name: String) {
        val u = user ?: throw AuthException("Войдите в аккаунт")
        val n = name.trim()
        nicknameProblem(n)?.let { throw AuthException(it) }
        if (!n.equals(u.nickname, ignoreCase = true) && !nicknameAvailable(n)) throw AuthException("Никнейм «$n» уже занят")
        call("POST", "/rest/v1/user_data", JSONObject().put("user_id", u.id).put("nickname", n), prefer = "resolution=merge-duplicates,return=minimal")
        updateNickname(n)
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
            "&redirect_to=" + java.net.URLEncoder.encode(REDIRECT_URL, "UTF-8") +
            "&code_challenge=$challenge&code_challenge_method=s256"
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

    fun updateNickname(nickname: String) {
        val u = user ?: return
        user = u.copy(nickname = nickname)
        prefs?.edit()?.putString("nickname", nickname)?.apply()
    }

    // ---------- Данные (PostgREST) ----------

    /** Строка пользователя из таблицы user_data или null, если её ещё нет. */
    suspend fun loadUserData(): JSONObject? =
        (call("GET", "/rest/v1/user_data?select=*", null).json as? JSONArray)?.optJSONObject(0)

    suspend fun saveUserData(row: JSONObject) {
        val u = user ?: return
        call("POST", "/rest/v1/user_data", row.put("user_id", u.id), prefer = "resolution=merge-duplicates,return=minimal")
    }

    // ---------- Сессия ----------

    private fun saveSession(o: JSONObject) {
        val u = o.optJSONObject("user") ?: throw AuthException("Пустой ответ сервера")
        accessToken = o.optString("access_token")
        refreshToken = o.optString("refresh_token")
        expiresAt = System.currentTimeMillis() + o.optLong("expires_in", 3600L) * 1000L
        // Никнейм задаётся при регистрации по почте; у входа через Google его нет — спросим отдельно.
        val nickname = u.optJSONObject("user_metadata")?.optString("nickname")?.takeIf { it.isNotBlank() }
            ?: user?.nickname
        user = User(u.optString("id"), u.optString("email"), nickname)
        prefs?.edit()
            ?.putString("id", u.optString("id"))
            ?.putString("email", u.optString("email"))
            ?.putString("nickname", nickname)
            ?.putString("access", accessToken)
            ?.putString("refresh", refreshToken)
            ?.putLong("expires", expiresAt)
            ?.apply()
    }

    private fun clear() {
        accessToken = null
        refreshToken = null
        expiresAt = 0L
        user = null
        badge = null
        prefs?.edit()?.clear()?.apply()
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
            clear()
            throw AuthException("Сессия истекла, войдите снова")
        }
        if (res.code !in 200..299) throw IOException("HTTP ${res.code}")
        saveSession(res.json as? JSONObject ?: throw IOException("Пустой ответ сервера"))
        return accessToken ?: throw AuthException("Войдите в аккаунт")
    }

    // ---------- HTTP ----------

    private class Response(val code: Int, val json: Any?, val text: String)

    private suspend fun call(method: String, path: String, body: JSONObject?, auth: Boolean = true, prefer: String? = null): Response {
        if (!configured) throw AuthException("Сервер аккаунтов не подключён в этой сборке")
        var res = request(method, path, body, if (auth) validToken() else null, prefer)
        if (auth && res.code == 401) res = request(method, path, body, validToken(force = true), prefer)
        if (res.code !in 200..299) throw AuthException(errorMessage(res))
        return res
    }

    private suspend fun request(method: String, path: String, body: JSONObject?, token: String?, prefer: String?): Response =
        withContext(Dispatchers.IO) {
            val c = URL(URL_BASE + path).openConnection() as HttpURLConnection
            try {
                c.connectTimeout = 10_000
                c.readTimeout = 15_000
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
        val code = o?.optString("error_code")?.takeIf { it.isNotBlank() } ?: o?.optString("error").orEmpty()
        val msg = listOf("msg", "error_description", "message").firstNotNullOfOrNull { k -> o?.optString(k)?.takeIf { it.isNotBlank() } }.orEmpty()
        val lower = (code + " " + msg).lowercase()
        return when {
            "23505" in lower || "duplicate key" in lower || "database error saving new user" in lower -> "Этот никнейм уже занят"
            "pgrst202" in lower || "could not find the function" in lower -> "На сервере не выполнен SQL из README (функции никнейма)"
            "invalid_credentials" in lower || "invalid login credentials" in lower -> "Неверная почта или пароль"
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
