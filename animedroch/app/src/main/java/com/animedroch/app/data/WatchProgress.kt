package com.animedroch.app.data

import android.content.Context
import androidx.compose.runtime.mutableStateMapOf
import org.json.JSONArray
import org.json.JSONObject

data class EpisodeProgress(
    val animeId: Int,
    val episode: Int,
    val positionSec: Int,
    val durationSec: Int,
    val updatedAt: Long,
) {
    val fraction: Float get() = if (durationSec > 0) (positionSec.toFloat() / durationSec).coerceIn(0f, 1f) else 0f
    val watched: Boolean get() = durationSec > 0 && positionSec >= durationSec * 0.9f
}

/** Где остановился пользователь в каждой серии. Хранится в SharedPreferences. */
class WatchProgress(context: Context) {
    private val prefs = context.getSharedPreferences("progress", Context.MODE_PRIVATE)
    val items = mutableStateMapOf<String, EpisodeProgress>()

    /** Вызывается после каждого изменения (синхронизация с аккаунтом). */
    var onChange: (() -> Unit)? = null

    /** Для уровней: (секунд просмотра с прошлой отметки, серия только что досмотрена). */
    var onWatch: ((Int, Boolean) -> Unit)? = null

    init {
        prefs.getString("items", null)?.let { raw ->
            runCatching {
                val arr = JSONArray(raw)
                for (i in 0 until arr.length()) {
                    val o = arr.getJSONObject(i)
                    val p = EpisodeProgress(o.getInt("a"), o.getInt("e"), o.getInt("p"), o.getInt("d"), o.getLong("t"))
                    items[key(p.animeId, p.episode)] = p
                }
            }
        }
    }

    private fun key(animeId: Int, ep: Int) = "$animeId:$ep"

    fun get(animeId: Int, ep: Int): EpisodeProgress? = items[key(animeId, ep)]

    fun update(animeId: Int, ep: Int, positionSec: Int, durationSec: Int) {
        if (durationSec <= 0 && positionSec <= 0) return
        val old = items[key(animeId, ep)]
        // Если серия уже досмотрена, не сбрасываем отметку при повторном открытии с начала.
        val pos = if (old != null && old.watched && positionSec < 5) old.positionSec else positionSec
        val updated = EpisodeProgress(animeId, ep, pos, maxOf(durationSec, old?.durationSec ?: 0), System.currentTimeMillis())
        items[key(animeId, ep)] = updated
        save()
        onChange?.invoke()
        // Опыт только за реальный просмотр: прирост позиции за одну отметку (раз в ~3 с), без перемотки.
        val delta = if (old != null) (positionSec - old.positionSec).takeIf { it in 1..20 } ?: 0 else 0
        val completed = old?.watched != true && updated.watched
        if (delta > 0 || completed) onWatch?.invoke(delta, completed)
    }

    /** Последняя открытая серия тайтла. */
    fun last(animeId: Int): EpisodeProgress? = items.values.filter { it.animeId == animeId }.maxByOrNull { it.updatedAt }

    /** «Продолжить просмотр»: по одной записи на тайтл, самые свежие сверху. */
    fun continueWatching(): List<EpisodeProgress> =
        items.values.groupBy { it.animeId }.mapNotNull { (_, list) -> list.maxByOrNull { it.updatedAt } }
            .sortedByDescending { it.updatedAt }

    private fun save() {
        prefs.edit().putString("items", exportJson().toString()).apply()
    }

    // ---------- Синхронизация ----------

    fun exportJson(): JSONArray {
        val arr = JSONArray()
        items.values.forEach {
            arr.put(JSONObject().put("a", it.animeId).put("e", it.episode).put("p", it.positionSec).put("d", it.durationSec).put("t", it.updatedAt))
        }
        return arr
    }

    /** Слияние с данными сервера: по каждой серии побеждает более свежая запись. */
    fun mergeJson(arr: JSONArray?) {
        if (arr == null) return
        for (i in 0 until arr.length()) {
            val o = arr.optJSONObject(i) ?: continue
            val p = runCatching { EpisodeProgress(o.getInt("a"), o.getInt("e"), o.getInt("p"), o.getInt("d"), o.getLong("t")) }.getOrNull() ?: continue
            val local = items[key(p.animeId, p.episode)]
            if (local == null || p.updatedAt > local.updatedAt) items[key(p.animeId, p.episode)] = p
        }
        save()
    }
}
