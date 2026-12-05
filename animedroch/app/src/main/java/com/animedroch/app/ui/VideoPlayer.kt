package com.animedroch.app.ui

import android.app.PictureInPictureParams
import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioManager
import android.os.Build
import android.provider.Settings
import android.util.Rational
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material.icons.filled.Bedtime
import androidx.compose.material.icons.filled.BrightnessMedium
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.FastForward
import androidx.compose.material.icons.filled.FastRewind
import androidx.compose.material.icons.filled.Forward10
import androidx.compose.material.icons.filled.Fullscreen
import androidx.compose.material.icons.filled.FullscreenExit
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.LockOpen
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PictureInPictureAlt
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Replay
import androidx.compose.material.icons.filled.Replay10
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.SkipPrevious
import androidx.compose.material.icons.filled.Speed
import androidx.compose.material.icons.filled.Timer
import androidx.compose.material.icons.automirrored.filled.VolumeUp
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.media3.common.AudioAttributes
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.datasource.DefaultDataSource
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.exoplayer.upstream.DefaultLoadErrorHandlingPolicy
import androidx.media3.ui.AspectRatioFrameLayout
import androidx.media3.ui.PlayerView
import com.animedroch.app.data.Game
import com.animedroch.app.data.NetworkMonitor
import com.animedroch.app.data.PipController
import com.animedroch.app.data.PlayerSettings
import com.animedroch.app.data.SleepTimer
import com.animedroch.app.data.WatchSession
import kotlinx.coroutines.delay
import kotlin.math.abs
import kotlin.math.roundToInt

/** Подсказка поверх видео: перемотка, яркость, громкость, скорость. side: -1 слева, 0 по центру, 1 справа. */
private data class Feedback(
    val icon: ImageVector,
    val text: String,
    val level: Float? = null,
    val side: Int = 0,
    val transient: Boolean = true,
    val id: Long = System.nanoTime(),
)

private val RESIZE_LABELS = listOf("Вписать", "Заполнить", "Растянуть")

/**
 * Плеер Animedroch (Media3 ExoPlayer + свои элементы управления на Compose).
 *
 * Жесты: тап — показать / скрыть панель; двойной тап слева / справа — перемотка (шаг в настройках),
 * по центру — пауза; удержание — скорость 2×; свайп по горизонтали — перемотка, по вертикали слева —
 * яркость, справа — громкость. Есть блокировка экрана, скорость, качество, масштаб, таймер сна,
 * пропуск опенинга, следующая серия с обратным отсчётом и «картинка в картинке».
 */
@androidx.annotation.OptIn(UnstableApi::class)
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AnimedrochVideoPlayer(
    url: String,
    startSec: Int,
    title: String,
    subtitle: String,
    openingSec: IntRange?,
    endingSec: IntRange?,
    fullscreen: Boolean,
    qualities: List<Int>,
    quality: Int?,
    hasPrev: Boolean,
    hasNext: Boolean,
    episodeNumbers: List<Int>,
    currentEpisode: Int?,
    onEpisode: (Int) -> Unit,
    onQuality: (Int) -> Unit,
    voices: List<String>,
    voice: String?,
    onVoice: (String) -> Unit,
    onWatchTime: (Int) -> Unit,
    onFinished: (Int, Int) -> Unit,
    onPrev: () -> Unit,
    onNext: () -> Unit,
    onProgress: (Int, Int) -> Unit,
    onError: (Int) -> Unit,
    onFullscreen: (Boolean) -> Unit,
    onBack: () -> Unit,
) {
    val context = LocalContext.current
    val activity = remember { context.findActivity() }
    val progressCb by rememberUpdatedState(onProgress)
    val errorCb by rememberUpdatedState(onError)
    val nextCb by rememberUpdatedState(onNext)
    val hasNextNow by rememberUpdatedState(hasNext)
    val watchCb by rememberUpdatedState(onWatchTime)
    val finishedCb by rememberUpdatedState(onFinished)
    // Реальное время просмотра этой серии (мс) и ещё не отправленный остаток для опыта.
    val watch = remember(url) { longArrayOf(0L, 0L) }
    var finishedReported by remember(url) { mutableStateOf(false) }
    // Ошибка загрузки: сначала тихо пробуем ещё раз, потом показываем экран с выбором.
    var retries by remember(url) { mutableIntStateOf(0) }
    var failed by remember(url) { mutableStateOf(false) }

    val player = remember(url) {
        // Свой HTTP-источник: User-Agent, редиректы http <-> https (видео AnimeVost отдаётся по http
        // и перенаправляется на зеркала), длинные таймауты и больше повторов при сбое сегмента.
        val http = DefaultHttpDataSource.Factory()
            .setUserAgent(com.animedroch.app.data.Http.USER_AGENT)
            .setAllowCrossProtocolRedirects(true)
            .setConnectTimeoutMs(20_000)
            .setReadTimeoutMs(30_000)
        val media = DefaultMediaSourceFactory(DefaultDataSource.Factory(context, http))
            .setLoadErrorHandlingPolicy(DefaultLoadErrorHandlingPolicy(6))
        ExoPlayer.Builder(context)
            .setMediaSourceFactory(media)
            .setAudioAttributes(AudioAttributes.DEFAULT, true)
            .setHandleAudioBecomingNoisy(true)
            .build().apply {
                val item = MediaItem.Builder().setUri(url)
                // Ссылки AniLibria — .m3u8 с параметрами в query: тип HLS задаём явно.
                if (url.substringBefore('?').endsWith(".m3u8", ignoreCase = true)) item.setMimeType(MimeTypes.APPLICATION_M3U8)
                setMediaItem(item.build())
                prepare()
                if (startSec > 0) seekTo(startSec * 1000L)
                setPlaybackSpeed(PlayerSettings.speed)
                playWhenReady = true
            }
    }

    var isPlaying by remember { mutableStateOf(false) }
    var buffering by remember { mutableStateOf(true) }
    var ended by remember { mutableStateOf(false) }
    var position by remember { mutableLongStateOf(startSec * 1000L) }
    var duration by remember { mutableLongStateOf(0L) }
    var buffered by remember { mutableLongStateOf(0L) }

    var controls by remember { mutableStateOf(true) }
    var interaction by remember { mutableIntStateOf(0) }
    var locked by remember { mutableStateOf(false) }
    var lockHint by remember { mutableStateOf(false) }
    var settingsOpen by remember { mutableStateOf(false) }
    var scrubbing by remember { mutableStateOf(false) }
    var showRemaining by remember { mutableStateOf(false) }
    var feedback by remember { mutableStateOf<Feedback?>(null) }
    var seekAcc by remember { mutableIntStateOf(0) }
    var seekSide by remember { mutableIntStateOf(0) }
    var boosting by remember { mutableStateOf(false) }
    var openingSkipped by remember(url) { mutableStateOf(false) }
    var endingSkipped by remember(url) { mutableStateOf(false) }
    var episodesOpen by remember { mutableStateOf(false) }
    var countdown by remember { mutableIntStateOf(-1) }
    var toast by remember { mutableStateOf<String?>(null) }
    var playerView by remember { mutableStateOf<PlayerView?>(null) }

    val audio = remember { context.getSystemService(Context.AUDIO_SERVICE) as AudioManager }
    val maxVolume = remember { audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1) }
    var brightness by remember {
        val window = activity?.window?.attributes?.screenBrightness ?: -1f
        mutableFloatStateOf(
            if (window >= 0f) window
            else runCatching { Settings.System.getInt(context.contentResolver, Settings.System.SCREEN_BRIGHTNESS) / 255f }.getOrDefault(0.5f),
        )
    }
    var brightnessChanged by remember { mutableStateOf(false) }

    fun poke() {
        controls = true
        interaction++
    }

    fun togglePlay() {
        if (ended) {
            player.seekTo(0)
            ended = false
            countdown = -1
        }
        if (player.isPlaying) player.pause() else player.play()
        poke()
    }

    fun seekBy(sec: Int) {
        val target = (player.currentPosition + sec * 1000L).coerceIn(0L, (player.duration.takeIf { it > 0 } ?: Long.MAX_VALUE))
        player.seekTo(target)
        position = target
    }

    fun setBrightness(level: Float) {
        val w = activity?.window ?: return
        brightness = level
        brightnessChanged = true
        w.attributes = w.attributes.apply { screenBrightness = level }
    }

    fun enterPip() {
        val a = activity ?: return
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        if (!a.packageManager.hasSystemFeature(PackageManager.FEATURE_PICTURE_IN_PICTURE)) return
        controls = false
        runCatching { a.enterPictureInPictureMode(PictureInPictureParams.Builder().setAspectRatio(Rational(16, 9)).build()) }
    }

    fun reportProgress() {
        val dur = player.duration.takeIf { it > 0 } ?: 0L
        progressCb((player.currentPosition / 1000).toInt(), (dur / 1000).toInt())
    }

    DisposableEffect(player) {
        val listener = object : Player.Listener {
            override fun onIsPlayingChanged(playing: Boolean) {
                isPlaying = playing
            }

            override fun onPlaybackStateChanged(state: Int) {
                buffering = state == Player.STATE_BUFFERING
                if (state == Player.STATE_ENDED) {
                    ended = true
                    controls = true
                    reportProgress()
                    if (SleepTimer.endOfEpisode) {
                        SleepTimer.clear()
                        toast = "Таймер сна: серия закончилась"
                    } else if (hasNextNow && PlayerSettings.autoNext) {
                        countdown = 5
                    }
                } else if (state == Player.STATE_READY) {
                    ended = false
                    failed = false
                }
            }

            override fun onPlayerError(error: PlaybackException) {
                if (retries < 2) {
                    // Сеть моргнула или CDN озвучки ответил не сразу — повторяем с той же позиции.
                    retries++
                    val pos = player.currentPosition
                    player.prepare()
                    if (pos > 0) player.seekTo(pos)
                    player.play()
                } else {
                    failed = true
                    controls = true
                    errorCb(-1)
                }
            }
        }
        player.addListener(listener)
        PipController.enter = { enterPip() }
        // Приложение ушло в фон (и это не «картинка в картинке») — ставим на паузу.
        val lifecycle = (activity as? ComponentActivity)?.lifecycle
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_STOP && !PipController.inPip) player.pause()
        }
        lifecycle?.addObserver(observer)
        onDispose {
            reportProgress()
            if (watch[1] >= 1000L) watchCb((watch[1] / 1000L).toInt())
            watch[1] = 0L
            lifecycle?.removeObserver(observer)
            if (PipController.enter != null) PipController.enter = null
            PipController.videoPlaying = false
            player.removeListener(listener)
            player.release()
        }
    }
    DisposableEffect(Unit) {
        onDispose {
            if (brightnessChanged) activity?.window?.let { w ->
                w.attributes = w.attributes.apply { screenBrightness = WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE }
            }
        }
    }

    // Позиция, буфер, длительность; прогресс сохраняем раз в 3 секунды; автопропуск опенинга; таймер сна.
    LaunchedEffect(player) {
        var ticks = 0
        var lastTick = android.os.SystemClock.elapsedRealtime()
        while (true) {
            // Опыт — только за реальное время воспроизведения (перемотка не считается).
            val nowTick = android.os.SystemClock.elapsedRealtime()
            val dt = (nowTick - lastTick).coerceIn(0L, 2_000L)
            lastTick = nowTick
            if (player.isPlaying && !scrubbing) {
                watch[0] += dt
                watch[1] += dt
                WatchSession.add(dt)
                if (watch[1] >= 10_000L) {
                    watchCb((watch[1] / 1000L).toInt())
                    watch[1] %= 1000L
                }
            }
            if (!scrubbing) position = player.currentPosition
            duration = player.duration.takeIf { it > 0 } ?: 0L
            // Серия засчитывается по таймеру: 15 минут реального просмотра (короткие — 90% длины).
            if (!finishedReported && duration > 0 && watch[0] / 1000L >= Game.episodeThreshold((duration / 1000L).toInt())) {
                finishedReported = true
                finishedCb((watch[0] / 1000L).toInt(), (duration / 1000L).toInt())
            }
            buffered = player.bufferedPosition
            val sec = (position / 1000).toInt()
            if (openingSec != null && PlayerSettings.autoSkipOpening && !openingSkipped &&
                sec >= openingSec.first && sec < openingSec.last - 1
            ) {
                openingSkipped = true
                player.seekTo(openingSec.last * 1000L)
                toast = "Опенинг пропущен"
            }
            if (endingSec != null && PlayerSettings.autoSkipEnding && !endingSkipped &&
                sec >= endingSec.first && sec < endingSec.last - 1 && !SleepTimer.endOfEpisode
            ) {
                endingSkipped = true
                if (hasNextNow) {
                    reportProgress()
                    toast = "Эндинг пропущен — следующая серия"
                    nextCb()
                } else {
                    player.seekTo(endingSec.last * 1000L)
                    toast = "Эндинг пропущен"
                }
            }
            SleepTimer.endAt?.let { end ->
                if (System.currentTimeMillis() >= end) {
                    SleepTimer.clear()
                    player.pause()
                    controls = true
                    toast = "Таймер сна: пауза"
                }
            }
            if (++ticks % 12 == 0 && player.isPlaying) reportProgress()
            delay(250)
        }
    }
    LaunchedEffect(isPlaying) {
        PipController.videoPlaying = isPlaying
        playerView?.keepScreenOn = isPlaying
    }
    // Пропал интернет — ставим на паузу (поверх плеера показывается экран «Нет подключения»).
    val online = NetworkMonitor.online
    LaunchedEffect(online) { if (!online) player.pause() }
    LaunchedEffect(PipController.inPip) { if (PipController.inPip) controls = false }
    // Панель прячется через 3,5 с, пока видео играет.
    LaunchedEffect(controls, isPlaying, interaction, settingsOpen, scrubbing, episodesOpen) {
        if (controls && isPlaying && !settingsOpen && !scrubbing && !episodesOpen) {
            delay(3500)
            controls = false
        }
    }
    LaunchedEffect(lockHint) {
        if (lockHint) {
            delay(2500)
            lockHint = false
        }
    }
    LaunchedEffect(feedback?.id) {
        val f = feedback ?: return@LaunchedEffect
        if (f.transient) {
            delay(700)
            if (feedback?.id == f.id) {
                feedback = null
                seekAcc = 0
            }
        }
    }
    LaunchedEffect(toast) {
        if (toast != null) {
            delay(2200)
            toast = null
        }
    }
    LaunchedEffect(countdown) {
        if (countdown > 0) {
            delay(1000)
            if (countdown > 0) countdown -= 1
        } else if (countdown == 0) {
            countdown = -1
            nextCb()
        }
    }
    LaunchedEffect(PlayerSettings.speed) { if (!boosting) player.setPlaybackSpeed(PlayerSettings.speed) }

    val inPip = PipController.inPip
    val posSec = (position / 1000).toInt()
    val inOpening = openingSec != null && posSec >= openingSec.first && posSec < openingSec.last
    val inEnding = endingSec != null && posSec >= endingSec.first && posSec < endingSec.last
    val nearEnd = duration > 0 && (
        (endingSec != null && posSec >= endingSec.first) || (endingSec == null && duration - position < 60_000)
        )

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        AndroidView(
            modifier = Modifier.fillMaxSize(),
            factory = { ctx ->
                PlayerView(ctx).apply {
                    useController = false
                    this.player = player
                    setShutterBackgroundColor(android.graphics.Color.BLACK)
                    playerView = this
                }
            },
            update = { view ->
                view.resizeMode = when (PlayerSettings.resizeMode) {
                    1 -> AspectRatioFrameLayout.RESIZE_MODE_ZOOM
                    2 -> AspectRatioFrameLayout.RESIZE_MODE_FILL
                    else -> AspectRatioFrameLayout.RESIZE_MODE_FIT
                }
            },
        )

        if (!inPip) {
        // ---------- Жесты ----------
        Box(
            Modifier
                .fillMaxSize()
                .pointerInput(locked) {
                    if (locked) return@pointerInput
                    var mode = 0 // 0 — не определён, 1 — перемотка, 2 — яркость, 3 — громкость
                    var acc = Offset.Zero
                    var startX = 0f
                    var startPos = 0L
                    var target = 0L
                    var startLevel = 0f
                    detectDragGestures(
                        onDragStart = { o ->
                            mode = 0
                            acc = Offset.Zero
                            startX = o.x
                        },
                        onDragEnd = {
                            if (mode == 1) {
                                player.seekTo(target)
                                position = target
                            }
                            if (mode != 0) feedback = null
                            mode = 0
                        },
                        onDragCancel = {
                            if (mode != 0) feedback = null
                            mode = 0
                        },
                    ) { change, d ->
                        acc += d
                        if (mode == 0) {
                            if (abs(acc.x) < 24f && abs(acc.y) < 24f) return@detectDragGestures
                            mode = when {
                                abs(acc.x) > abs(acc.y) -> 1
                                startX < size.width / 2f -> 2
                                else -> 3
                            }
                            startPos = player.currentPosition
                            startLevel = if (mode == 2) brightness else audio.getStreamVolume(AudioManager.STREAM_MUSIC) / maxVolume.toFloat()
                        }
                        change.consume()
                        when (mode) {
                            1 -> {
                                val dur = player.duration.takeIf { it > 0 } ?: return@detectDragGestures
                                val delta = (acc.x / size.width * 120_000f).toLong()
                                target = (startPos + delta).coerceIn(0L, dur)
                                val shown = (target - startPos) / 1000
                                feedback = Feedback(
                                    if (shown >= 0) Icons.Filled.FastForward else Icons.Filled.FastRewind,
                                    (if (shown >= 0) "+" else "−") + "${abs(shown)} с\n" + formatTime(target),
                                    transient = false,
                                )
                            }
                            2 -> {
                                val lvl = (startLevel - acc.y / (size.height * 0.8f)).coerceIn(0.01f, 1f)
                                setBrightness(lvl)
                                feedback = Feedback(Icons.Filled.BrightnessMedium, "${(lvl * 100).roundToInt()}%", lvl, transient = false)
                            }
                            3 -> {
                                val lvl = (startLevel - acc.y / (size.height * 0.8f)).coerceIn(0f, 1f)
                                audio.setStreamVolume(AudioManager.STREAM_MUSIC, (lvl * maxVolume).roundToInt(), 0)
                                feedback = Feedback(Icons.AutoMirrored.Filled.VolumeUp, "${(lvl * 100).roundToInt()}%", lvl, transient = false)
                            }
                        }
                    }
                }
                .pointerInput(locked) {
                    detectTapGestures(
                        onTap = {
                            if (locked) {
                                lockHint = !lockHint
                            } else if (controls) {
                                controls = false
                            } else {
                                poke()
                            }
                        },
                        onDoubleTap = { o ->
                            if (locked) return@detectTapGestures
                            val third = size.width / 3f
                            val dir = when {
                                o.x < third -> -1
                                o.x > third * 2 -> 1
                                else -> 0
                            }
                            if (dir == 0) {
                                togglePlay()
                            } else {
                                if (seekSide != dir) seekAcc = 0
                                seekSide = dir
                                seekAcc += PlayerSettings.seekStep
                                seekBy(dir * PlayerSettings.seekStep)
                                feedback = Feedback(
                                    if (dir < 0) Icons.Filled.FastRewind else Icons.Filled.FastForward,
                                    (if (dir < 0) "−" else "+") + "$seekAcc с",
                                    side = dir,
                                )
                            }
                        },
                        onLongPress = {
                            if (!locked && player.isPlaying) {
                                boosting = true
                                player.setPlaybackSpeed(2f)
                                feedback = Feedback(Icons.Filled.FastForward, "2× скорость", transient = false)
                            }
                        },
                        onPress = {
                            tryAwaitRelease()
                            if (boosting) {
                                boosting = false
                                player.setPlaybackSpeed(PlayerSettings.speed)
                                feedback = null
                            }
                        },
                    )
                },
        )

        // ---------- Панель управления ----------
        AnimatedVisibility(visible = controls && !locked, enter = fadeIn(), exit = fadeOut()) {
            Box(
                Modifier
                    .fillMaxSize()
                    .background(Brush.verticalGradient(0f to Color(0xB3000000), 0.3f to Color(0x33000000), 0.7f to Color(0x33000000), 1f to Color(0xCC000000))),
            ) {
                // Верх: назад, название, быстрые кнопки.
                Row(
                    Modifier.fillMaxWidth().align(Alignment.TopStart).padding(horizontal = 8.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    PlayerIcon(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onBack)
                    Column(Modifier.weight(1f).padding(horizontal = 6.dp)) {
                        if (fullscreen) {
                            Text(title, color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                        }
                        if (subtitle.isNotBlank()) {
                            Text(
                                subtitle, color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, maxLines = 1,
                                modifier = Modifier.padding(top = 2.dp).clip(RoundedCornerShape(50)).background(C.Accent.copy(alpha = 0.35f))
                                    .padding(horizontal = 8.dp, vertical = 2.dp),
                            )
                        }
                    }
                    WatchTimerPill { settingsOpen = true }
                    if (voices.size > 1) PlayerIcon(Icons.Filled.Mic, "Озвучка", { settingsOpen = true })
                    if (episodeNumbers.size > 1) PlayerIcon(Icons.AutoMirrored.Filled.List, "Серии", { episodesOpen = true })
                    SpeedPill(PlayerSettings.speed) {
                        val i = PlayerSettings.SPEEDS.indexOf(PlayerSettings.speed)
                        PlayerSettings.updateSpeed(PlayerSettings.SPEEDS[(i + 1).mod(PlayerSettings.SPEEDS.size)])
                        poke()
                    }
                    PlayerIcon(Icons.Filled.Lock, "Заблокировать экран", {
                        locked = true
                        lockHint = true
                        controls = false
                    })
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) PlayerIcon(Icons.Filled.PictureInPictureAlt, "Картинка в картинке", { enterPip() })
                    PlayerIcon(Icons.Filled.Settings, "Настройки плеера", { settingsOpen = true })
                }

                // Центр: предыдущая, −10, пауза, +10, следующая.
                Row(
                    Modifier.align(Alignment.Center),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(if (fullscreen) 28.dp else 14.dp),
                ) {
                    GlassIcon(Icons.Filled.SkipPrevious, "Предыдущая серия", { if (hasPrev) onPrev() }, enabled = hasPrev)
                    GlassIcon(Icons.Filled.Replay10, "Назад на ${PlayerSettings.seekStep} с", { seekBy(-PlayerSettings.seekStep); poke() })
                    val pulse = rememberInfiniteTransition(label = "pulse")
                    val halo by pulse.animateFloat(1f, if (isPlaying) 1f else 1.18f, infiniteRepeatable(tween(1100), RepeatMode.Reverse), label = "halo")
                    val big = if (fullscreen) 72.dp else 60.dp
                    Box(Modifier.size(big + 26.dp), contentAlignment = Alignment.Center) {
                        Box(Modifier.size(big * halo + 12.dp).clip(CircleShape).background(C.Accent.copy(alpha = 0.22f)))
                        Box(
                            Modifier.size(big).clip(CircleShape)
                                .background(Brush.linearGradient(listOf(C.Accent, Color(0xFFB45CF0))))
                                .clickable { togglePlay() },
                            contentAlignment = Alignment.Center,
                        ) {
                            when {
                                buffering && !ended -> CircularProgressIndicator(color = Color.White, strokeWidth = 3.dp, modifier = Modifier.size(30.dp))
                                ended -> Icon(Icons.Filled.Replay, "Сначала", tint = Color.White, modifier = Modifier.size(34.dp))
                                isPlaying -> Icon(Icons.Filled.Pause, "Пауза", tint = Color.White, modifier = Modifier.size(36.dp))
                                else -> Icon(Icons.Filled.PlayArrow, "Смотреть", tint = Color.White, modifier = Modifier.size(38.dp))
                            }
                        }
                    }
                    GlassIcon(Icons.Filled.Forward10, "Вперёд на ${PlayerSettings.seekStep} с", { seekBy(PlayerSettings.seekStep); poke() })
                    GlassIcon(Icons.Filled.SkipNext, "Следующая серия", { if (hasNext) onNext() }, enabled = hasNext)
                }

                // Низ: время, полоса перемотки, полный экран.
                Column(Modifier.fillMaxWidth().align(Alignment.BottomStart).padding(horizontal = 12.dp, vertical = if (fullscreen) 10.dp else 4.dp)) {
                    SeekBar(
                        position = position,
                        buffered = buffered,
                        duration = duration,
                        opening = openingSec,
                        ending = endingSec,
                        onScrub = { ms ->
                            scrubbing = true
                            position = ms
                            interaction++
                        },
                        onScrubEnd = { ms ->
                            player.seekTo(ms)
                            position = ms
                            scrubbing = false
                            ended = false
                            countdown = -1
                        },
                    )
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            formatTime(position) + " / " + if (showRemaining && duration > 0) "−" + formatTime(duration - position) else formatTime(duration),
                            color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.SemiBold,
                            modifier = Modifier.clip(RoundedCornerShape(50)).background(Color(0x33FFFFFF))
                                .clickable { showRemaining = !showRemaining; poke() }.padding(horizontal = 10.dp, vertical = 4.dp),
                        )
                        Spacer(Modifier.weight(1f))
                        Text(
                            RESIZE_LABELS[PlayerSettings.resizeMode.coerceIn(0, 2)],
                            color = Color(0xCCFFFFFF), fontSize = 12.sp,
                            modifier = Modifier.clip(RoundedCornerShape(6.dp)).clickable {
                                PlayerSettings.updateResizeMode((PlayerSettings.resizeMode + 1) % 3)
                                poke()
                            }.padding(horizontal = 8.dp, vertical = 4.dp),
                        )
                        PlayerIcon(
                            if (fullscreen) Icons.Filled.FullscreenExit else Icons.Filled.Fullscreen,
                            if (fullscreen) "Свернуть" else "Во весь экран",
                            { onFullscreen(!fullscreen) },
                        )
                    }
                }
            }
        }

        // Пропустить опенинг / следующая серия.
        val chipBottom = if (controls && !locked) (if (fullscreen) 92.dp else 70.dp) else 16.dp
        if (!locked && inOpening && !ended) {
            OverlayChip("Пропустить опенинг", Icons.Filled.FastForward, Modifier.align(Alignment.BottomEnd).padding(end = 12.dp, bottom = chipBottom)) {
                openingSec?.let { player.seekTo(it.last * 1000L) }
            }
        } else if (!locked && inEnding && !ended && countdown < 0) {
            OverlayChip(
                if (hasNext) "Пропустить эндинг · далее" else "Пропустить эндинг", Icons.Filled.SkipNext,
                Modifier.align(Alignment.BottomEnd).padding(end = 12.dp, bottom = chipBottom),
                accent = true,
            ) {
                endingSkipped = true
                if (hasNext) onNext() else endingSec?.let { player.seekTo(it.last * 1000L) }
            }
        } else if (!locked && hasNext && nearEnd && !ended && countdown < 0) {
            OverlayChip("Следующая серия", Icons.Filled.SkipNext, Modifier.align(Alignment.BottomEnd).padding(end = 12.dp, bottom = chipBottom)) { onNext() }
        }

        // Блокировка: только кнопка «разблокировать».
        if (locked) {
            AnimatedVisibility(lockHint, enter = fadeIn(), exit = fadeOut(), modifier = Modifier.align(Alignment.Center)) {
                Row(
                    Modifier.clip(RoundedCornerShape(50)).background(C.Scrim).clickable {
                        locked = false
                        lockHint = false
                        poke()
                    }.padding(horizontal = 18.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.LockOpen, null, tint = Color.White, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("Разблокировать", color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }

        // Подсветка стороны при двойном тапе.
        feedback?.takeIf { it.side != 0 }?.let { f ->
            Box(
                Modifier
                    .align(if (f.side < 0) Alignment.CenterStart else Alignment.CenterEnd)
                    .fillMaxHeight()
                    .fillMaxWidth(0.36f)
                    .clip(if (f.side < 0) RoundedCornerShape(topEndPercent = 50, bottomEndPercent = 50) else RoundedCornerShape(topStartPercent = 50, bottomStartPercent = 50))
                    .background(Color(0x22FFFFFF)),
            )
        }

        // Подсказка жеста.
        feedback?.let { f ->
            val align = when (f.side) {
                -1 -> Alignment.CenterStart
                1 -> Alignment.CenterEnd
                else -> Alignment.Center
            }
            Column(
                Modifier
                    .align(align)
                    .padding(horizontal = 36.dp)
                    .clip(RoundedCornerShape(16.dp))
                    .background(C.Scrim)
                    .padding(horizontal = 18.dp, vertical = 12.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Icon(f.icon, null, tint = Color.White, modifier = Modifier.size(28.dp))
                Spacer(Modifier.height(4.dp))
                Text(f.text, color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
                f.level?.let { lvl ->
                    Spacer(Modifier.height(8.dp))
                    Box(Modifier.width(96.dp).height(4.dp).clip(RoundedCornerShape(2.dp)).background(Color(0x55FFFFFF))) {
                        Box(Modifier.fillMaxHeight().fillMaxWidth(lvl).background(C.Accent))
                    }
                }
            }
        }

        // Тонкая полоска прогресса, пока панель скрыта.
        if (!controls && !locked && duration > 0 && !PipController.inPip) {
            Box(Modifier.align(Alignment.BottomStart).fillMaxWidth().height(2.dp).background(Color(0x33FFFFFF))) {
                Box(
                    Modifier.fillMaxHeight().fillMaxWidth((position.toFloat() / duration).coerceIn(0f, 1f))
                        .background(Brush.horizontalGradient(listOf(C.Accent, Color(0xFFB45CF0)))),
                )
            }
        }

        if (buffering && !controls && !ended && !failed) {
            CircularProgressIndicator(color = C.Accent, strokeWidth = 3.dp, modifier = Modifier.align(Alignment.Center).size(42.dp))
        }

        // Видео не загрузилось: повторить, другая озвучка или качество.
        if (failed) {
            Column(
                Modifier.align(Alignment.Center).padding(16.dp).clip(RoundedCornerShape(18.dp)).background(Color(0xE6101014))
                    .padding(horizontal = 18.dp, vertical = 14.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text("Не удалось загрузить видео", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                Text(
                    if (voices.size > 1) "Попробуй ещё раз или выбери другую озвучку" else "Проверь интернет и попробуй ещё раз",
                    color = Color(0xB3FFFFFF), fontSize = 12.sp, textAlign = TextAlign.Center,
                )
                Spacer(Modifier.height(10.dp))
                OverlayChip("Повторить", Icons.Filled.Refresh, accent = true) {
                    failed = false
                    retries = 0
                    val pos = position
                    player.prepare()
                    if (pos > 0) player.seekTo(pos)
                    player.play()
                }
                val others = voices.filter { it != voice }
                if (others.isNotEmpty()) {
                    Spacer(Modifier.height(8.dp))
                    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        others.forEach { v -> OverlayChip(v, Icons.Filled.Mic) { onVoice(v) } }
                    }
                }
                val otherQ = qualities.filter { it != quality }
                if (otherQ.isNotEmpty()) {
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        otherQ.forEach { q -> OverlayChip("${q}p", null) { onQuality(q) } }
                    }
                }
            }
        }

        // Автопереход к следующей серии.
        if (countdown > 0) {
            Column(
                Modifier.align(Alignment.Center).clip(RoundedCornerShape(18.dp)).background(C.Scrim).padding(horizontal = 22.dp, vertical = 16.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Text("Следующая серия через $countdown", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(12.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    OverlayChip("Отмена", null) { countdown = -1 }
                    OverlayChip("Смотреть", Icons.Filled.PlayArrow, accent = true) {
                        countdown = -1
                        onNext()
                    }
                }
            }
        }

        toast?.let {
            Text(
                it, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.SemiBold,
                modifier = Modifier.align(Alignment.TopCenter).padding(top = 56.dp).clip(RoundedCornerShape(50)).background(C.Scrim)
                    .padding(horizontal = 14.dp, vertical = 8.dp),
            )
        }
        }
    }

    if (episodesOpen) {
        ModalBottomSheet(
            onDismissRequest = { episodesOpen = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = C.Surface,
        ) {
            Column(Modifier.fillMaxWidth().padding(horizontal = 20.dp).padding(bottom = 24.dp).navigationBarsPadding()) {
                Text("Серии", color = C.Text, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(12.dp))
                episodeNumbers.chunked(6).forEach { row ->
                    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        row.forEach { n ->
                            val selected = n == currentEpisode
                            Box(
                                Modifier.weight(1f).height(44.dp).clip(RoundedCornerShape(12.dp))
                                    .background(if (selected) Brush.linearGradient(listOf(C.Accent, Color(0xFFB45CF0))) else Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh)))
                                    .clickable {
                                        episodesOpen = false
                                        if (!selected) {
                                            reportProgress()
                                            onEpisode(n)
                                        }
                                    },
                                contentAlignment = Alignment.Center,
                            ) {
                                Text("$n", color = if (selected) Color.White else C.TextDim, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                            }
                        }
                        repeat(6 - row.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
            }
        }
    }

    if (settingsOpen) {
        ModalBottomSheet(
            onDismissRequest = { settingsOpen = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = C.Surface,
        ) {
            PlayerSettingsSheet(
                voices = voices,
                voice = voice,
                onVoice = { v ->
                    reportProgress()
                    settingsOpen = false
                    onVoice(v)
                },
                qualities = qualities,
                quality = quality,
                onQuality = { q ->
                    reportProgress()
                    onQuality(q)
                },
            )
        }
    }
}

@Composable
private fun PlayerSettingsSheet(voices: List<String>, voice: String?, onVoice: (String) -> Unit, qualities: List<Int>, quality: Int?, onQuality: (Int) -> Unit) {
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 24.dp).navigationBarsPadding()) {
        Text("Настройки плеера", color = C.Text, fontSize = 19.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(16.dp))

        if (voices.size > 1) {
            SheetLabel(Icons.Filled.Mic, "Озвучка")
            ChipRow {
                voices.forEach { v -> SelectChip(v, selected = v == voice) { if (v != voice) onVoice(v) } }
            }
        }

        SheetLabel(Icons.Filled.Speed, "Скорость")
        ChipRow {
            PlayerSettings.SPEEDS.forEach { s ->
                SelectChip(formatSpeed(s), selected = s == PlayerSettings.speed) { PlayerSettings.updateSpeed(s) }
            }
        }
        if (qualities.size > 1) {
            SheetLabel(Icons.Filled.Settings, "Качество")
            ChipRow {
                qualities.forEach { q -> SelectChip("${q}p", selected = q == quality) { onQuality(q) } }
            }
        }
        SheetLabel(Icons.Filled.Fullscreen, "Масштаб видео")
        ChipRow {
            RESIZE_LABELS.forEachIndexed { i, label ->
                SelectChip(label, selected = PlayerSettings.resizeMode == i) { PlayerSettings.updateResizeMode(i) }
            }
        }
        SheetLabel(Icons.Filled.Timer, "Таймер сна" + sleepLeft())
        ChipRow {
            SelectChip("Выкл", selected = !SleepTimer.active) { SleepTimer.clear() }
            listOf(10, 15, 20, 30, 45, 60, 90).forEach { m -> SelectChip("$m мин", selected = false) { SleepTimer.setMinutes(m) } }
            SelectChip("Конец серии", selected = SleepTimer.endOfEpisode) { SleepTimer.setEndOfEpisode() }
        }
        Spacer(Modifier.height(10.dp))
        SettingSwitchRow("Следующая серия автоматически", PlayerSettings.autoNext) { PlayerSettings.updateAutoNext(it) }
        SettingSwitchRow("Пропускать опенинг", PlayerSettings.autoSkipOpening) { PlayerSettings.updateAutoSkipOpening(it) }
        SettingSwitchRow("Пропускать эндинг", PlayerSettings.autoSkipEnding) { PlayerSettings.updateAutoSkipEnding(it) }
    }
}

/** Таймер в верхней панели: сколько смотришь сейчас; при таймере сна — сколько осталось. */
@Composable
private fun WatchTimerPill(onClick: () -> Unit) {
    val end = SleepTimer.endAt
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(end) {
        while (end != null) {
            now = System.currentTimeMillis()
            delay(1000)
        }
    }
    val sleeping = SleepTimer.active
    val text = when {
        end != null -> formatTime((end - now).coerceAtLeast(0L))
        SleepTimer.endOfEpisode -> "до конца серии"
        else -> formatTime(WatchSession.ms)
    }
    Row(
        Modifier.padding(horizontal = 4.dp).clip(RoundedCornerShape(50))
            .background(if (sleeping) C.Accent.copy(alpha = 0.45f) else Color(0x33FFFFFF))
            .clickable(onClick = onClick).padding(horizontal = 9.dp, vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(if (sleeping) Icons.Filled.Bedtime else Icons.Filled.Timer, if (sleeping) "Таймер сна" else "Время просмотра", tint = Color.White, modifier = Modifier.size(14.dp))
        Spacer(Modifier.width(4.dp))
        Text(text, color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun sleepLeft(): String {
    val end = SleepTimer.endAt ?: return if (SleepTimer.endOfEpisode) " · в конце серии" else ""
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(end) {
        while (true) {
            now = System.currentTimeMillis()
            delay(1000)
        }
    }
    val left = ((end - now) / 60_000L).coerceAtLeast(0) + 1
    return " · осталось ~$left мин"
}

@Composable
private fun SheetLabel(icon: ImageVector, text: String) {
    Row(Modifier.padding(top = 12.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, tint = C.TextMuted, modifier = Modifier.size(16.dp))
        Spacer(Modifier.width(8.dp))
        Text(text, color = C.TextDim, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun ChipRow(content: @Composable () -> Unit) {
    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) { content() }
}

@Composable
private fun PlayerIcon(icon: ImageVector, desc: String, onClick: () -> Unit, size: androidx.compose.ui.unit.Dp = 40.dp, tint: Color = Color.White) {
    Box(Modifier.size(size).clip(CircleShape).clickable(onClick = onClick), contentAlignment = Alignment.Center) {
        Icon(icon, desc, tint = tint, modifier = Modifier.size(size * 0.58f))
    }
}

/** Кнопка в «стеклянном» круге (центр плеера). */
@Composable
private fun GlassIcon(icon: ImageVector, desc: String, onClick: () -> Unit, enabled: Boolean = true) {
    Box(
        Modifier
            .size(46.dp)
            .clip(CircleShape)
            .background(Color(0x40000000))
            .border(1.dp, Color(0x26FFFFFF), CircleShape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, desc, tint = if (enabled) Color.White else Color(0x55FFFFFF), modifier = Modifier.size(26.dp))
    }
}

@Composable
private fun SpeedPill(speed: Float, onClick: () -> Unit) {
    Text(
        formatSpeed(speed),
        color = if (speed != 1f) C.Accent else Color.White,
        fontSize = 13.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.padding(horizontal = 2.dp).clip(RoundedCornerShape(50)).background(Color(0x33FFFFFF)).clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 5.dp),
    )
}

@Composable
private fun OverlayChip(text: String, icon: ImageVector?, modifier: Modifier = Modifier, accent: Boolean = false, onClick: () -> Unit) {
    Row(
        modifier.clip(RoundedCornerShape(50)).background(if (accent) C.Accent else C.Scrim).clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 9.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = Color.White, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(text, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
    }
}

/** Полоса перемотки: просмотрено, загружено, отметка опенинга, превью времени при перетаскивании. */
@Composable
private fun SeekBar(
    position: Long,
    buffered: Long,
    duration: Long,
    opening: IntRange?,
    ending: IntRange?,
    onScrub: (Long) -> Unit,
    onScrubEnd: (Long) -> Unit,
) {
    var dragging by remember { mutableStateOf(false) }
    var dragMs by remember { mutableLongStateOf(0L) }
    val density = LocalDensity.current
    BoxWithConstraints(Modifier.fillMaxWidth().height(28.dp)) {
        val widthPx = constraints.maxWidth.toFloat().coerceAtLeast(1f)
        fun msAt(x: Float): Long = if (duration <= 0) 0L else ((x / widthPx).coerceIn(0f, 1f) * duration).toLong()
        val shown = if (dragging) dragMs else position
        Canvas(
            Modifier
                .fillMaxSize()
                .pointerInput(duration) {
                    detectTapGestures { o ->
                        if (duration > 0) onScrubEnd(msAt(o.x))
                    }
                }
                .pointerInput(duration) {
                    detectHorizontalDragGestures(
                        onDragStart = { o ->
                            if (duration > 0) {
                                dragging = true
                                dragMs = msAt(o.x)
                                onScrub(dragMs)
                            }
                        },
                        onDragEnd = {
                            if (dragging) onScrubEnd(dragMs)
                            dragging = false
                        },
                        onDragCancel = { dragging = false },
                    ) { change, _ ->
                        if (!dragging) return@detectHorizontalDragGestures
                        change.consume()
                        dragMs = msAt(change.position.x)
                        onScrub(dragMs)
                    }
                },
        ) {
            val h = if (dragging) 6.dp.toPx() else 4.dp.toPx()
            val y = size.height / 2f - h / 2f
            val r = CornerRadius(h / 2f)
            drawRoundRect(Color(0x40FFFFFF), Offset(0f, y), Size(size.width, h), r)
            if (duration > 0) {
                drawRoundRect(Color(0x66FFFFFF), Offset(0f, y), Size(size.width * (buffered.toFloat() / duration).coerceIn(0f, 1f), h), r)
                if (opening != null) {
                    val x1 = size.width * (opening.first * 1000f / duration).coerceIn(0f, 1f)
                    val x2 = size.width * (opening.last * 1000f / duration).coerceIn(0f, 1f)
                    drawRect(C.Gold.copy(alpha = 0.7f), Offset(x1, y), Size((x2 - x1).coerceAtLeast(2f), h))
                }
                if (ending != null) {
                    val x1 = size.width * (ending.first * 1000f / duration).coerceIn(0f, 1f)
                    val x2 = size.width * (ending.last * 1000f / duration).coerceIn(0f, 1f)
                    drawRect(Color(0xFFA78BFA).copy(alpha = 0.7f), Offset(x1, y), Size((x2 - x1).coerceAtLeast(2f), h))
                }
                val px = size.width * (shown.toFloat() / duration).coerceIn(0f, 1f)
                drawRoundRect(Brush.horizontalGradient(listOf(C.Accent, Color(0xFFB45CF0)), startX = 0f, endX = px.coerceAtLeast(1f)), Offset(0f, y), Size(px, h), r)
                drawCircle(C.Accent.copy(alpha = 0.3f), radius = if (dragging) 15.dp.toPx() else 10.dp.toPx(), center = Offset(px, size.height / 2f))
                drawCircle(C.Accent, radius = if (dragging) 9.dp.toPx() else 6.5.dp.toPx(), center = Offset(px, size.height / 2f))
                drawCircle(Color.White, radius = if (dragging) 3.5.dp.toPx() else 2.5.dp.toPx(), center = Offset(px, size.height / 2f))
            }
        }
        if (dragging && duration > 0) {
            val px = widthPx * (dragMs.toFloat() / duration).coerceIn(0f, 1f)
            val bubbleW = with(density) { 64.dp.toPx() }
            val x = (px - bubbleW / 2f).coerceIn(0f, (widthPx - bubbleW).coerceAtLeast(0f))
            Text(
                formatTime(dragMs),
                color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center,
                modifier = Modifier
                    .offset { IntOffset(x.roundToInt(), with(density) { (-30).dp.roundToPx() }) }
                    .widthIn(min = 64.dp)
                    .clip(RoundedCornerShape(8.dp))
                    .background(C.Accent)
                    .padding(horizontal = 8.dp, vertical = 3.dp),
            )
        }
    }
}

fun formatTime(ms: Long): String {
    val total = (ms / 1000).coerceAtLeast(0)
    val h = total / 3600
    val m = (total % 3600) / 60
    val s = total % 60
    return if (h > 0) "%d:%02d:%02d".format(h, m, s) else "%d:%02d".format(m, s)
}

private fun formatSpeed(s: Float): String =
    (if (s % 1f == 0f) s.toInt().toString() else s.toString().trimEnd('0').trimEnd('.')) + "×"
