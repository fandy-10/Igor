package com.animedroch.app.ui

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.content.pm.ActivityInfo
import android.graphics.Color as AndroidColor
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebView
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.OpenInNew
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Fullscreen
import androidx.compose.material.icons.filled.FullscreenExit
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.SkipPrevious
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material.icons.filled.WarningAmber
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.ui.PlayerView
import com.animedroch.app.data.Game
import com.animedroch.app.data.PipController
import com.animedroch.app.data.Presence
import com.animedroch.app.data.WatchSession
import com.animedroch.app.data.StreamQuality
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Episode
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus
import com.animedroch.app.data.WatchProgress
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONObject

/** Что открыть в плеере: серию тайтла или трейлер (trailerId). */
data class PlayRequest(val anime: Anime, val episode: Episode?, val trailerId: String? = null)

internal fun Context.findActivity(): Activity? {
    var c: Context? = this
    while (c is ContextWrapper) {
        if (c is Activity) return c
        c = c.baseContext
    }
    return null
}

@Composable
fun PlayerScreen(
    request: PlayRequest,
    library: Library,
    progress: WatchProgress,
    onClose: () -> Unit,
) {
    val context = LocalContext.current
    val activity = remember { context.findActivity() }
    val anime = request.anime
    val source = Episodes.get(anime.id)
    val episodes = source?.episodes ?: emptyList()
    // current — серия, которая сейчас играет; loaded — с какой серии загружен плеер
    // (плейлист YouTube сам переходит к следующему видео, перезагружать WebView не нужно).
    var current by remember { mutableStateOf(request.episode) }
    var loaded by remember { mutableStateOf(request.episode) }
    var fullscreen by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<Int?>(null) }
    var quality by remember { mutableStateOf(StreamQuality.preferred) }

    // Полноэкранный режим: поворачиваем в альбомную ориентацию и прячем системные панели.
    DisposableEffect(fullscreen) {
        if (activity != null) {
            val window = activity.window
            val controller = WindowCompat.getInsetsController(window, window.decorView)
            if (fullscreen) {
                activity.requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                controller.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
                controller.hide(WindowInsetsCompat.Type.systemBars())
            } else {
                activity.requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
                controller.show(WindowInsetsCompat.Type.systemBars())
            }
        }
        onDispose {}
    }
    DisposableEffect(Unit) {
        onDispose {
            activity?.requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
            activity?.window?.let { WindowCompat.getInsetsController(it, it.decorView).show(WindowInsetsCompat.Type.systemBars()) }
        }
    }
    BackHandler { if (fullscreen) fullscreen = false else onClose() }
    LaunchedEffect(Unit) { WatchSession.reset() }
    // «Смотрит сейчас» в профиле — видно друзьям, пока открыт плеер.
    LaunchedEffect(current?.number) { if (request.trailerId == null) Presence.setWatching(anime, current?.number) }
    DisposableEffect(Unit) { onDispose { Presence.clearWatching() } }

    val ep = current
    val trailer = request.trailerId

    // Восстановление после ошибки загрузки: свежие ссылки озвучки, потом другое качество.
    val scope = rememberCoroutineScope()
    var recoveries by remember { mutableIntStateOf(0) }
    val triedQualities = remember { mutableSetOf<Int>() }

    fun select(e: Episode) {
        if (e.number != current?.number || e.streams.keys != loaded?.streams?.keys) {
            recoveries = 0
            triedQualities.clear()
        }
        current = e
        loaded = e
        error = null
    }

    fun recover(code: Int) {
        val e = loaded
        if (e == null || e.streams.isEmpty() || recoveries >= 3) {
            error = code
            return
        }
        recoveries++
        scope.launch {
            Episodes.refreshDubs(anime)
            val fresh = Episodes.get(anime.id)?.episodes?.firstOrNull { it.number == e.number }
            if (fresh != null && fresh.streams != e.streams) {
                current = fresh
                loaded = fresh
                error = null
                return@launch
            }
            val now = StreamQuality.effective(e.streams, quality)
            now?.let { triedQualities += it }
            val other = StreamQuality.ALL.firstOrNull { it in e.streams && it !in triedQualities }
            if (other != null) quality = other else error = code
        }
    }
    // Ссылки из кэша могли устареть — обновляем озвучки при открытии плеера.
    LaunchedEffect(Unit) { if (request.trailerId == null) Episodes.refreshDubs(anime) }

    fun onProgress(pos: Int, dur: Int, playlistIndex: Int) {
        var e = current ?: return
        if (e.playlistId != null && playlistIndex >= 0 && playlistIndex != e.playlistIndex) {
            // Плейлист сам перешёл к следующему видео — переключаем номер серии.
            episodes.firstOrNull { it.playlistIndex == playlistIndex }?.let { e = it; current = it }
        }
        progress.update(anime.id, e.number, pos, dur)
        if (pos > 3) {
            val st = library.entry(anime.id)?.status
            if (st == null || st == ListStatus.PLANNED) library.setStatus(anime, ListStatus.WATCHING)
        }
    }

    fun next() {
        val e = current ?: return
        episodes.firstOrNull { it.number > e.number }?.let(::select)
    }

    fun prev() {
        val e = current ?: return
        episodes.lastOrNull { it.number < e.number }?.let(::select)
    }

    val pip = PipController.inPip
    val videoOnly = fullscreen || pip
    Column(Modifier.fillMaxSize().background(if (videoOnly) Color.Black else C.Bg)) {
        Box(
            Modifier
                .then(if (videoOnly) Modifier.fillMaxSize() else Modifier.statusBarsPadding().fillMaxWidth().aspectRatio(16f / 9f))
                .background(Color.Black),
        ) {
            val le = loaded
            val playUrl = le?.streams?.takeIf { it.isNotEmpty() }?.let { StreamQuality.pick(it, quality) } ?: le?.url
            val videoKey = trailer ?: "${le?.number}:${le?.youtubeId}:${le?.playlistId}:$playUrl:${le?.iframeUrl}"
            key(videoKey) {
                val startSec = remember { le?.let { e -> progress.get(anime.id, e.number)?.takeIf { !it.watched }?.positionSec } ?: 0 }
                val progressCb: (Int, Int, Int) -> Unit = { p, d, i -> onProgress(p, d, i) }
                when {
                    trailer != null -> YouTubeWebPlayer(trailer, null, 0, 0, { _, _, _ -> }, { error = it }, {})
                    playUrl != null -> AnimedrochVideoPlayer(
                        url = playUrl,
                        startSec = startSec,
                        title = anime.title,
                        subtitle = le?.let { e -> if (anime.type == "Movie") "Фильм" else "Серия ${e.number}" + (e.title?.let { " · $it" } ?: "") } ?: "",
                        openingSec = le?.openingSec,
                        endingSec = le?.endingSec,
                        fullscreen = fullscreen,
                        qualities = StreamQuality.ALL.filter { le?.streams?.containsKey(it) == true },
                        quality = le?.streams?.let { StreamQuality.effective(it, quality) },
                        hasPrev = le != null && episodes.any { it.number < le.number },
                        hasNext = le != null && episodes.any { it.number > le.number },
                        episodeNumbers = episodes.map { it.number },
                        currentEpisode = le?.number,
                        onEpisode = { n -> episodes.firstOrNull { it.number == n }?.let(::select) },
                        onQuality = { q ->
                            quality = q
                            StreamQuality.preferred = q
                        },
                        voices = Episodes.all(anime.id).map { it.source },
                        voice = source?.source,
                        onVoice = { name ->
                            Episodes.select(anime.id, name)
                            Episodes.get(anime.id)?.let { src ->
                                val n = current?.number ?: 1
                                (src.episodes.firstOrNull { it.number == n } ?: src.episodes.minByOrNull { kotlin.math.abs(it.number - n) })?.let(::select)
                            }
                        },
                        onWatchTime = { sec -> Game.addWatchTime(sec) },
                        onFinished = { real, dur -> le?.let { e -> Game.onEpisodeFinished("${anime.id}:${e.number}", real, dur) } },
                        onPrev = { prev() },
                        onNext = { next() },
                        onProgress = { p, d -> onProgress(p, d, -1) },
                        onError = { recover(it) },
                        onFullscreen = { fullscreen = it },
                        onBack = { if (fullscreen) fullscreen = false else onClose() },
                    )
                    // Kodik: ссылка ведёт на веб-плеер (iframe) — открываем во WebView.
                    le?.iframeUrl != null -> KodikWebPlayer(
                        url = le.iframeUrl.orEmpty(),
                        startSec = startSec,
                        onProgress = { p, d -> onProgress(p, d, -1) },
                        onEnded = { next() },
                        onFullscreen = { fullscreen = it },
                    )
                    le != null -> YouTubeWebPlayer(le.youtubeId, le.playlistId, le.playlistIndex, startSec, progressCb, { error = it }) {
                        if (le.playlistId == null) next()
                    }
                }
            }
            if (fullscreen && playUrl == null) {
                IconCircleButton(Icons.Filled.FullscreenExit, "Свернуть", { fullscreen = false }, Modifier.align(Alignment.TopEnd).padding(12.dp), background = C.Scrim)
            }
        }

        if (!videoOnly) {
            Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(16.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text(anime.title, color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold, maxLines = 2)
                        Text(
                            when {
                                trailer != null -> "Трейлер"
                                ep != null -> if (anime.type == "Movie") "Фильм" else "Серия ${ep.number}" + (ep.title?.let { " · $it" } ?: "")
                                else -> ""
                            },
                            color = C.TextDim,
                            fontSize = 13.sp,
                        )
                    }
                }
                if (source != null && trailer == null) {
                    Spacer(Modifier.height(10.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(if (source.official) Icons.Filled.Verified else Icons.Filled.Mic, null, tint = C.TextMuted, modifier = Modifier.size(15.dp))
                        Spacer(Modifier.width(6.dp))
                        Text(sourceLabel(source), color = C.TextMuted, fontSize = 12.sp)
                    }
                }

                error?.let { code ->
                    Spacer(Modifier.height(12.dp))
                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface).padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Icon(Icons.Filled.WarningAmber, null, tint = C.Gold, modifier = Modifier.size(22.dp))
                        Spacer(Modifier.width(12.dp))
                        Text(errorText(code), color = C.TextDim, fontSize = 13.sp, modifier = Modifier.weight(1f))
                    }
                }

                Spacer(Modifier.height(14.dp))
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).padding(6.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    val hasMany = trailer == null && episodes.size > 1
                    if (hasMany) IconCircleButton(Icons.Filled.SkipPrevious, "Предыдущая", { prev() }, size = 44.dp, background = C.SurfaceHigh)
                    Row(
                        Modifier.weight(1f).height(44.dp).clip(RoundedCornerShape(14.dp))
                            .background(Brush.horizontalGradient(listOf(C.Accent, Color(0xFFB45CF0))))
                            .clickable { fullscreen = true },
                        horizontalArrangement = Arrangement.Center,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Icon(Icons.Filled.Fullscreen, null, tint = Color.White, modifier = Modifier.size(20.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("Во весь экран", color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                    }
                    if (hasMany) IconCircleButton(Icons.Filled.SkipNext, "Следующая", { next() }, size = 44.dp, background = C.SurfaceHigh)
                }
                val qualities = StreamQuality.ALL.filter { ep?.streams?.containsKey(it) == true }
                val dubs = Episodes.all(anime.id)
                if (trailer == null && (dubs.size > 1 || qualities.size > 1)) {
                    Spacer(Modifier.height(10.dp))
                    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).padding(horizontal = 12.dp, vertical = 10.dp)) {
                        DubSwitcher(anime.id) { src ->
                            // Та же серия в другой озвучке, иначе ближайшая по номеру.
                            val n = current?.number ?: 1
                            (src.episodes.firstOrNull { it.number == n } ?: src.episodes.minByOrNull { kotlin.math.abs(it.number - n) })?.let(::select)
                        }
                        if (qualities.size > 1) {
                            if (dubs.size > 1) Spacer(Modifier.height(8.dp))
                            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Качество", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(end = 4.dp))
                                val active = ep?.streams?.let { StreamQuality.effective(it, quality) }
                                qualities.forEach { q ->
                                    SelectChip("${q}p", selected = q == active) {
                                        quality = q
                                        StreamQuality.preferred = q
                                    }
                                }
                            }
                        }
                    }
                }

                if (trailer == null && episodes.size > 1) {
                    Spacer(Modifier.height(18.dp))
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text("Серии", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                        Spacer(Modifier.width(8.dp))
                        Text("${episodes.size}", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(bottom = 2.dp))
                    }
                    Spacer(Modifier.height(10.dp))
                    EpisodeGrid(episodes, ep?.number, { n -> progress.get(anime.id, n) }) { select(it) }
                }
                Spacer(Modifier.navigationBarsPadding())
            }
        }
    }
}

private fun errorText(code: Int): String = when (code) {
    100 -> "Видео удалено или скрыто владельцем."
    101, 150, 152, 153 -> "Видео недоступно в твоём регионе или владелец запретил показ в приложениях. Попробуй другую озвучку."
    5 -> "Ошибка плеера. Попробуй ещё раз."
    -1 -> "Не удалось загрузить видео: обновили ссылки и перебрали качество. Попробуй другую озвучку или зайди позже."
    else -> "Не удалось воспроизвести видео (код $code)."
}

/** Серии плиткой: номер, полоска прогресса, галочка у просмотренных. */
@OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
private fun EpisodeGrid(
    episodes: List<Episode>,
    selected: Int?,
    progressOf: (Int) -> com.animedroch.app.data.EpisodeProgress?,
    onClick: (Episode) -> Unit,
) {
    androidx.compose.foundation.layout.FlowRow(
        Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        episodes.forEach { e ->
            val p = progressOf(e.number)
            val on = e.number == selected
            Box(
                Modifier.width(58.dp).height(46.dp).clip(RoundedCornerShape(12.dp))
                    .background(
                        when {
                            on -> Brush.linearGradient(listOf(C.Accent, Color(0xFFB45CF0)))
                            p?.watched == true -> Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh))
                            else -> Brush.linearGradient(listOf(C.Surface, C.Surface))
                        },
                    )
                    .clickable { onClick(e) },
                contentAlignment = Alignment.Center,
            ) {
                if (on) {
                    Icon(Icons.Filled.PlayArrow, "Серия ${e.number}", tint = Color.White, modifier = Modifier.size(20.dp))
                } else {
                    Text("${e.number}", color = if (p?.watched == true) C.TextMuted else C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                }
                if (p?.watched == true && !on) {
                    Icon(Icons.Filled.CheckCircle, null, tint = C.Accent, modifier = Modifier.align(Alignment.TopEnd).padding(3.dp).size(11.dp))
                }
                if (p != null && !p.watched && p.fraction > 0.01f) {
                    Box(Modifier.align(Alignment.BottomStart).fillMaxWidth().height(3.dp).background(Color(0x22FFFFFF))) {
                        Box(Modifier.fillMaxWidth(p.fraction).fillMaxHeight().background(if (on) Color.White else C.Accent))
                    }
                }
            }
        }
    }
}

@Composable
fun EpisodeRow(episode: Episode, p: com.animedroch.app.data.EpisodeProgress?, selected: Boolean, onClick: () -> Unit) {
    Column(
        Modifier
            .padding(vertical = 3.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(if (selected) C.SurfaceHigh else C.Surface)
            .clickable(onClick = onClick),
    ) {
        Row(Modifier.padding(horizontal = 12.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier.size(30.dp).clip(CircleShape).background(if (selected) C.Accent else C.Stroke),
                contentAlignment = Alignment.Center,
            ) {
                if (selected) Icon(Icons.Filled.PlayArrow, null, tint = Color.White, modifier = Modifier.size(18.dp))
                else Text("${episode.number}", color = C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.width(12.dp))
            Text(
                "Серия ${episode.number}" + (episode.title?.let { " · $it" } ?: ""),
                color = if (selected) C.Text else C.TextDim,
                fontSize = 14.sp,
                maxLines = 1,
                modifier = Modifier.weight(1f),
            )
            if (p?.watched == true) Icon(Icons.Filled.CheckCircle, "Просмотрено", tint = C.TextMuted, modifier = Modifier.size(18.dp))
        }
        if (p != null && !p.watched && p.fraction > 0.01f) {
            Box(Modifier.fillMaxWidth().height(2.dp).background(C.Stroke)) {
                Box(Modifier.fillMaxWidth(p.fraction).fillMaxHeight().background(C.Accent))
            }
        }
    }
}

// ---------- YouTube: официальный IFrame API во WebView ----------

private const val PLAYER_ORIGIN = "https://com.animedroch.app"

private class YouTubeBridge(
    val onProgress: (Int, Int, Int) -> Unit,
    val onError: (Int) -> Unit,
    val onEnded: () -> Unit,
) {
    private val main = Handler(Looper.getMainLooper())

    @JavascriptInterface
    fun progress(pos: Double, dur: Double, index: Int) {
        main.post { onProgress(pos.toInt(), dur.toInt(), index) }
    }

    @JavascriptInterface
    fun error(code: Int) {
        main.post { onError(code) }
    }

    @JavascriptInterface
    fun state(s: Int) {
        if (s == 0) main.post { onEnded() }
    }
}

@SuppressLint("SetJavaScriptEnabled")
@Composable
private fun YouTubeWebPlayer(
    videoId: String?,
    playlistId: String?,
    playlistIndex: Int,
    startSec: Int,
    onProgress: (Int, Int, Int) -> Unit,
    onError: (Int) -> Unit,
    onEnded: () -> Unit,
) {
    val progressCb by rememberUpdatedState(onProgress)
    val errorCb by rememberUpdatedState(onError)
    val endedCb by rememberUpdatedState(onEnded)

    val vars = JSONObject()
        .put("autoplay", 1).put("playsinline", 1).put("rel", 0).put("fs", 0)
        .put("modestbranding", 1).put("origin", PLAYER_ORIGIN).put("start", startSec)
    if (playlistId != null) vars.put("listType", "playlist").put("list", playlistId).put("index", playlistIndex)
    val config = JSONObject().put("width", "100%").put("height", "100%").put("playerVars", vars)
    if (videoId != null) config.put("videoId", videoId)

    val html = """
        <!DOCTYPE html><html><head>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>html,body{margin:0;padding:0;background:#000;height:100%;overflow:hidden}#p{position:absolute;inset:0;width:100%;height:100%}</style>
        </head><body><div id="p"></div>
        <script>
          var player;
          var cfg = $config;
          cfg.events = {
            onReady: function(e){ e.target.playVideo(); },
            onStateChange: function(e){ Android.state(e.data); },
            onError: function(e){ Android.error(e.data); }
          };
          function onYouTubeIframeAPIReady(){
            player = new YT.Player('p', cfg);
            setInterval(function(){
              try {
                if (player && player.getCurrentTime && player.getPlayerState() === 1) {
                  var idx = player.getPlaylistIndex ? player.getPlaylistIndex() : -1;
                  Android.progress(player.getCurrentTime() || 0, player.getDuration() || 0, idx == null ? -1 : idx);
                }
              } catch (err) {}
            }, 3000);
          }
        </script>
        <script src="https://www.youtube.com/iframe_api" onerror="Android.error(-1)"></script>
        </body></html>
    """.trimIndent()

    AndroidView(
        modifier = Modifier.fillMaxSize(),
        factory = { ctx ->
            WebView(ctx).apply {
                setBackgroundColor(AndroidColor.BLACK)
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                settings.mediaPlaybackRequiresUserGesture = false
                webChromeClient = WebChromeClient()
                addJavascriptInterface(
                    YouTubeBridge({ p, d, i -> progressCb(p, d, i) }, { errorCb(it) }, { endedCb() }),
                    "Android",
                )
                loadDataWithBaseURL(PLAYER_ORIGIN, html, "text/html", "utf-8", null)
            }
        },
        onRelease = { it.destroy() },
    )
}
