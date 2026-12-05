package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** Настройки плеера Animedroch (Меню → Плеер). */
object PlayerSettings {
    val SPEEDS = listOf(0.5f, 0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f)
    val SEEK_STEPS = listOf(5, 10, 15, 30)

    private var prefs: SharedPreferences? = null

    /** Автоматически включать следующую серию. */
    var autoNext by mutableStateOf(true)
        private set

    /** Автоматически пропускать опенинг (если у серии есть разметка опенинга). */
    var autoSkipOpening by mutableStateOf(false)
        private set

    /** Автоматически пропускать эндинг (сразу следующая серия или конец эндинга). */
    var autoSkipEnding by mutableStateOf(false)
        private set

    /** Шаг перемотки двойным тапом, секунд. */
    var seekStep by mutableStateOf(10)
        private set

    /** Запоминать скорость воспроизведения между сериями. */
    var rememberSpeed by mutableStateOf(true)
        private set

    var speed by mutableStateOf(1f)
        private set

    /** «Картинка в картинке», когда сворачиваешь приложение во время просмотра. */
    var autoPip by mutableStateOf(true)
        private set

    /** Масштаб: 0 — вписать, 1 — заполнить (обрезать края), 2 — растянуть. */
    var resizeMode by mutableStateOf(0)
        private set

    fun init(context: Context) {
        val p = context.getSharedPreferences("player", Context.MODE_PRIVATE)
        prefs = p
        autoNext = p.getBoolean("auto_next", true)
        autoSkipOpening = p.getBoolean("auto_skip_op", false)
        autoSkipEnding = p.getBoolean("auto_skip_ed", false)
        seekStep = p.getInt("seek_step", 10)
        rememberSpeed = p.getBoolean("remember_speed", true)
        speed = if (rememberSpeed) p.getFloat("speed", 1f) else 1f
        autoPip = p.getBoolean("auto_pip", true)
        resizeMode = p.getInt("resize", 0)
    }

    fun updateAutoNext(v: Boolean) { autoNext = v; prefs?.edit()?.putBoolean("auto_next", v)?.apply() }
    fun updateAutoSkipOpening(v: Boolean) { autoSkipOpening = v; prefs?.edit()?.putBoolean("auto_skip_op", v)?.apply() }
    fun updateAutoSkipEnding(v: Boolean) { autoSkipEnding = v; prefs?.edit()?.putBoolean("auto_skip_ed", v)?.apply() }
    fun updateSeekStep(v: Int) { seekStep = v; prefs?.edit()?.putInt("seek_step", v)?.apply() }
    fun updateAutoPip(v: Boolean) { autoPip = v; prefs?.edit()?.putBoolean("auto_pip", v)?.apply() }
    fun updateResizeMode(v: Int) { resizeMode = v; prefs?.edit()?.putInt("resize", v)?.apply() }

    fun updateRememberSpeed(v: Boolean) {
        rememberSpeed = v
        prefs?.edit()?.putBoolean("remember_speed", v)?.apply()
        if (!v) updateSpeed(1f)
    }

    fun updateSpeed(v: Float) {
        speed = v
        prefs?.edit()?.putFloat("speed", if (rememberSpeed) v else 1f)?.apply()
    }
}

/** Состояние «картинки в картинке» (меняется в MainActivity). */
object PipController {
    /** Окно сейчас в режиме «картинка в картинке». */
    var inPip by mutableStateOf(false)

    /** Видео играет — при сворачивании приложения можно перейти в PiP. */
    var videoPlaying = false

    /** Вход в PiP (задаёт открытый плеер). */
    var enter: (() -> Unit)? = null
}

/** Таймер сна: пауза через N минут или в конце текущей серии. Живёт, пока открыто приложение. */
object SleepTimer {
    var endAt by mutableStateOf<Long?>(null)
        private set
    var endOfEpisode by mutableStateOf(false)
        private set

    val active: Boolean get() = endAt != null || endOfEpisode

    fun setMinutes(minutes: Int) {
        endAt = System.currentTimeMillis() + minutes * 60_000L
        endOfEpisode = false
    }

    fun setEndOfEpisode() {
        endAt = null
        endOfEpisode = true
    }

    fun clear() {
        endAt = null
        endOfEpisode = false
    }
}

/** Сколько времени смотрим в текущем заходе в плеер (таймер в верхней панели). */
object WatchSession {
    var ms by mutableLongStateOf(0L)
        private set

    fun reset() { ms = 0L }

    fun add(delta: Long) { ms += delta }
}
