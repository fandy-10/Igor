package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONObject

/**
 * Привилегии с сервера (функции my_perks / claim_tg_reward из SQL 5.5):
 * номер регистрации (первые 100 — титул «Олд», первые 1000 — «Дедушка»), премиум и награда за Telegram-канал.
 */
object Perks {
    const val TG_URL = "https://t.me/animedrochk"
    const val TG_PREMIUM_DAYS = 10

    private var prefs: SharedPreferences? = null

    /** Каким по счёту зарегистрировался (0 — неизвестно). */
    var rank by mutableStateOf(0)
        private set
    var premiumUntil by mutableStateOf(0L)
        private set
    var tgClaimed by mutableStateOf(false)
        private set

    /** На сервере нет функций 5.5. */
    var unsupported by mutableStateOf(false)
        private set

    val premium: Boolean get() = premiumUntil > System.currentTimeMillis()

    /** Сколько дней премиума осталось (вверх). */
    val premiumDaysLeft: Int
        get() = if (!premium) 0 else (((premiumUntil - System.currentTimeMillis()) + 86_399_999L) / 86_400_000L).toInt()

    fun init(context: Context) {
        val p = context.getSharedPreferences("perks", Context.MODE_PRIVATE)
        prefs = p
        rank = p.getInt("rank", 0)
        premiumUntil = p.getLong("premium", 0L)
        tgClaimed = p.getBoolean("tg", false)
    }

    fun reset() {
        rank = 0
        premiumUntil = 0L
        tgClaimed = false
        unsupported = false
        prefs?.edit()?.clear()?.apply()
    }

    suspend fun refresh() {
        if (!Account.loggedIn) return
        try {
            apply(Account.rest("POST", "/rest/v1/rpc/my_perks", JSONObject()) as? JSONObject)
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            if (e.message?.contains("SQL") == true) unsupported = true
        }
    }

    /** Забрать награду за канал: титул «Ящик пандоры» и 10 дней премиума (один раз на аккаунт). */
    suspend fun claimTelegram(): String {
        if (!Account.loggedIn) return "Войди в аккаунт"
        return try {
            val wasClaimed = tgClaimed
            apply(Account.rest("POST", "/rest/v1/rpc/claim_tg_reward", JSONObject()) as? JSONObject)
            if (wasClaimed) "Награда уже получена" else "Титул «Ящик пандоры» и $TG_PREMIUM_DAYS дней премиума получены!"
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            e.message ?: "Не удалось получить награду"
        }
    }

    private fun apply(o: JSONObject?) {
        if (o == null) return
        unsupported = false
        rank = o.optInt("rank")
        premiumUntil = o.optString("premium_until").takeIf { it.isNotBlank() && it != "null" }?.let { CloudSync.parseIso(it) } ?: 0L
        tgClaimed = o.optBoolean("tg_claimed")
        prefs?.edit()?.putInt("rank", rank)?.putLong("premium", premiumUntil)?.putBoolean("tg", tgClaimed)?.apply()
        if (rank in 1..100) Game.grantSpecial("old")
        if (rank in 1..1000) Game.grantSpecial("grandpa")
        if (tgClaimed) Game.grantSpecial("tg")
        // Особые именные титулы, которые сервер выдаёт конкретным аккаунтам (my_perks.specials).
        o.optJSONArray("specials")?.let { arr -> for (i in 0 until arr.length()) arr.optString(i).takeIf { it.isNotBlank() }?.let { Game.grantSpecial(it) } }
    }
}
