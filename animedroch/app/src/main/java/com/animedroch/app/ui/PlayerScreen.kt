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
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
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
import com.animedroch.app.data.Anime365
import com.animedroch.app.data.StreamQuality
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Episode
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus
import com.animedroch.app.data.WatchProgress
import kotlinx.coroutines.delay
import org.json.JSONObject

/** Что открыть в плеере: серию тайтла или трейлер (trailerId). */
data class PlayRequest(val anime: Anime, val episode: Episode?, val trailerId: String? = null)

private fun Context.findActivity(): Activity? {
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
    onAnime365Login: () -> Unit = {},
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
    var streamError by remember { mutableStateOf<String?>(null) }
    // Выбранный встраиваемый плеер (YummyAnime): Kodik / Alloha / CVH.
    var embedPlayer by remember { mutableStateOf<String?>(null) }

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

    val ep = current
    val trailer = request.trailerId

    fun select(e: Episode) {
        current = e
        loaded = e
        error = null
    }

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

    fun openExternal() {
        val url = when {
            trailer != null -> "https://www.youtube.com/watch?v=$trailer"
            ep?.youtubeId != null -> "https://www.youtube.com/watch?v=${ep.youtubeId}"
            ep?.playlistId != null -> "https://www.youtube.com/playlist?list=${ep.playlistId}"
            ep?.streams?.isNotEmpty() == true -> StreamQuality.pick(ep.streams, quality)
            ep?.translationId != null -> Anime365.streams[ep.translationId]?.let { StreamQuality.pick(it, quality) }
            ep?.embeds?.isNotEmpty() == true -> embedPlayer?.let { ep.embeds[it] } ?: ep.embeds.values.first()
            ep?.url != null -> ep.url
            else -> null
        } ?: return
        runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
    }

    Column(Modifier.fillMaxSize().background(if (fullscreen) Color.Black else C.Bg)) {
        Box(
            Modifier
                .then(if (fullscreen) Modifier.fillMaxSize() else Modifier.statusBarsPadding().fillMaxWidth().aspectRatio(16f / 9f))
                .background(Color.Black),
        ) {
            val le = loaded
            // Anime365: поток запрашивается по ID перевода при запуске серии.
            val tid = le?.translationId
            LaunchedEffect(tid) {
                streamError = null
                if (tid != null && Anime365.streams[tid] == null) {
                    when (val r = Anime365.resolve(tid)) {
                        is Anime365.StreamResult.Ok -> Unit
                        Anime365.StreamResult.NeedLogin -> streamError = "login"
                        is Anime365.StreamResult.Failed -> streamError = r.message
                    }
                }
            }
            val leStreams = le?.streams?.takeIf { it.isNotEmpty() } ?: tid?.let { Anime365.streams[it] }
            val playUrl = leStreams?.let { StreamQuality.pick(it, quality) } ?: le?.url
            val embedUrl = le?.embeds?.takeIf { it.isNotEmpty() }?.let { e -> embedPlayer?.let { e[it] } ?: e.values.first() }
            val videoKey = trailer ?: "${le?.number}:${le?.youtubeId}:${le?.playlistId}:$playUrl:$embedUrl"
            key(videoKey) {
                val startSec = remember { le?.let { e -> progress.get(anime.id, e.number)?.takeIf { !it.watched }?.positionSec } ?: 0 }
                val progressCb: (Int, Int, Int) -> Unit = { p, d, i -> onProgress(p, d, i) }
                when {
                    trailer != null -> YouTubeWebPlayer(trailer, null, 0, 0, { _, _, _ -> }, { error = it }, {})
                    playUrl != null -> ExoVideoPlayer(playUrl, startSec, le?.openingSec, progressCb, { error = it }, { next() }) { fullscreen = it }
                    embedUrl != null -> {
                        // Встроенный плеер не сообщает позицию: отмечаем, что серию начали смотреть.
                        LaunchedEffect(Unit) { le?.let { progress.update(anime.id, it.number, 1, 0) } }
                        EmbedWebPlayer(embedUrl)
                    }
                    tid != null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text(
                            when (streamError) {
                                null -> "Загружаем видео Anime365…"
                                "login" -> "Войдите в Anime365, чтобы смотреть эту озвучку"
                                else -> streamError ?: ""
                            },
                            color = Color.White,
                            fontSize = 14.sp,
                            modifier = Modifier.padding(24.dp),
                        )
                    }
                    le != null -> YouTubeWebPlayer(le.youtubeId, le.playlistId, le.playlistIndex, startSec, progressCb, { error = it }) {
                        if (le.playlistId == null) next()
                    }
                }
            }
            if (fullscreen) {
                IconCircleButton(Icons.Filled.FullscreenExit, "Свернуть", { fullscreen = false }, Modifier.align(Alignment.TopEnd).padding(12.dp), background = C.Scrim)
            }
        }

        if (!fullscreen) {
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
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (trailer == null && episodes.size > 1) {
                        IconCircleButton(Icons.Filled.SkipPrevious, "Предыдущая", { prev() }, size = 48.dp)
                        IconCircleButton(Icons.Filled.SkipNext, "Следующая", { next() }, size = 48.dp)
                    }
                    SecondaryButton("Во весь экран", Icons.Filled.Fullscreen, onClick = { fullscreen = true }, modifier = Modifier.weight(1f))
                }
                if (trailer == null) {
                    DubSwitcher(anime.id, Modifier.padding(top = 12.dp)) { src ->
                        // Та же серия в другой озвучке, иначе первая доступная.
                        (src.episodes.firstOrNull { it.number == current?.number } ?: src.episodes.firstOrNull())?.let(::select)
                    }
                }
                val epStreams = ep?.streams?.takeIf { it.isNotEmpty() } ?: ep?.translationId?.let { Anime365.streams[it] }
                if (trailer == null && streamError == "login") {
                    Spacer(Modifier.height(12.dp))
                    SecondaryButton("Войти в Anime365", Icons.AutoMirrored.Filled.OpenInNew, onClick = onAnime365Login, modifier = Modifier.fillMaxWidth())
                }
                val players = ep?.embeds?.keys?.toList().orEmpty()
                if (trailer == null && players.size > 1) {
                    Spacer(Modifier.height(12.dp))
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("Плеер", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(end = 4.dp))
                        val activePlayer = embedPlayer?.takeIf { it in players } ?: players.first()
                        players.forEach { p -> SelectChip(p, selected = p == activePlayer) { embedPlayer = p } }
                    }
                }
                val qualities = StreamQuality.ALL.filter { epStreams?.containsKey(it) == true }
                if (trailer == null && qualities.size > 1) {
                    Spacer(Modifier.height(12.dp))
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("Качество", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(end = 4.dp))
                        val active = epStreams?.let { StreamQuality.effective(it, quality) }
                        qualities.forEach { q ->
                            SelectChip("${q}p", selected = q == active) {
                                quality = q
                                StreamQuality.preferred = q
                            }
                        }
                    }
                }
                Spacer(Modifier.height(8.dp))
                val external = if (trailer != null || ep?.youtubeId != null || ep?.playlistId != null) "Открыть в YouTube" else "Открыть во внешнем плеере"
                SecondaryButton(external, Icons.AutoMirrored.Filled.OpenInNew, onClick = { openExternal() }, modifier = Modifier.fillMaxWidth())

                if (trailer == null && episodes.size > 1) {
                    Spacer(Modifier.height(20.dp))
                    Text("Серии", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(8.dp))
                    episodes.forEach { e ->
                        EpisodeRow(e, progress.get(anime.id, e.number), selected = e.number == ep?.number) { select(e) }
                    }
                }
                Spacer(Modifier.navigationBarsPadding())
            }
        }
    }
}

private fun errorText(code: Int): String = when (code) {
    100 -> "Видео удалено или скрыто владельцем."
    101, 150, 152, 153 -> "Видео недоступно в твоём регионе или владелец запретил показ в приложениях. Попробуй «Открыть в YouTube»."
    5 -> "Ошибка плеера. Попробуй ещё раз или открой в YouTube."
    -1 -> "Не удалось загрузить видео. Проверь интернет или выбери другое качество."
    else -> "Не удалось воспроизвести видео (код $code)."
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

// ---------- Встраиваемые плееры источников (YummyAnime: Kodik / Alloha / CVH) ----------

@SuppressLint("SetJavaScriptEnabled")
@Composable
private fun EmbedWebPlayer(url: String) {
    val host = remember(url) { Uri.parse(url).host }
    AndroidView(
        modifier = Modifier.fillMaxSize(),
        factory = { ctx ->
            WebView(ctx).apply {
                setBackgroundColor(AndroidColor.BLACK)
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                settings.mediaPlaybackRequiresUserGesture = false
                settings.javaScriptCanOpenWindowsAutomatically = false
                settings.setSupportMultipleWindows(false)
                webChromeClient = WebChromeClient()
                webViewClient = object : android.webkit.WebViewClient() {
                    // Рекламные переходы на сторонние сайты не открываем: остаёмся на странице плеера.
                    override fun shouldOverrideUrlLoading(view: WebView, request: android.webkit.WebResourceRequest): Boolean =
                        request.isForMainFrame && request.url.host != host
                }
                loadUrl(url)
            }
        },
        onRelease = { it.destroy() },
    )
}

// ---------- Прямые ссылки (MP4/HLS): Media3 ExoPlayer ----------

@androidx.annotation.OptIn(UnstableApi::class)
@Composable
private fun ExoVideoPlayer(
    url: String,
    startSec: Int,
    openingSec: IntRange?,
    onProgress: (Int, Int, Int) -> Unit,
    onError: (Int) -> Unit,
    onEnded: () -> Unit,
    onFullscreen: (Boolean) -> Unit,
) {
    val context = LocalContext.current
    val progressCb by rememberUpdatedState(onProgress)
    val errorCb by rememberUpdatedState(onError)
    val endedCb by rememberUpdatedState(onEnded)
    val player = remember(url) {
        ExoPlayer.Builder(context).build().apply {
            val item = MediaItem.Builder().setUri(url)
            // Ссылки AniLibria — .m3u8 с параметрами в query: тип HLS задаём явно.
            if (url.substringBefore('?').endsWith(".m3u8", ignoreCase = true)) item.setMimeType(MimeTypes.APPLICATION_M3U8)
            setMediaItem(item.build())
            prepare()
            if (startSec > 0) seekTo(startSec * 1000L)
            playWhenReady = true
        }
    }
    DisposableEffect(player) {
        val listener = object : Player.Listener {
            override fun onPlayerError(error: PlaybackException) = errorCb(-1)
            override fun onPlaybackStateChanged(state: Int) {
                if (state == Player.STATE_ENDED) endedCb()
            }
        }
        player.addListener(listener)
        onDispose {
            player.removeListener(listener)
            player.release()
        }
    }
    LaunchedEffect(player) {
        while (true) {
            delay(3000)
            if (player.isPlaying) {
                val dur = player.duration.takeIf { it > 0 } ?: 0L
                progressCb((player.currentPosition / 1000).toInt(), (dur / 1000).toInt(), -1)
            }
        }
    }
    // Кнопка «Пропустить опенинг», пока позиция внутри диапазона опенинга.
    var inOpening by remember(player) { mutableStateOf(false) }
    if (openingSec != null) {
        LaunchedEffect(player, openingSec) {
            while (true) {
                inOpening = (player.currentPosition / 1000).toInt() in openingSec.first until openingSec.last
                delay(500)
            }
        }
    }
    Box(Modifier.fillMaxSize()) {
        AndroidView(
            modifier = Modifier.fillMaxSize(),
            factory = { ctx ->
                PlayerView(ctx).apply {
                    this.player = player
                    setFullscreenButtonClickListener { onFullscreen(it) }
                }
            },
        )
        if (inOpening && openingSec != null) {
            Text(
                "Пропустить опенинг",
                color = Color.White,
                fontSize = 13.sp,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier
                    .align(Alignment.BottomEnd)
                    .padding(end = 12.dp, bottom = 56.dp)
                    .clip(RoundedCornerShape(50))
                    .background(C.Scrim)
                    .clickable { player.seekTo(openingSec.last * 1000L) }
                    .padding(horizontal = 14.dp, vertical = 8.dp),
            )
        }
    }
}
