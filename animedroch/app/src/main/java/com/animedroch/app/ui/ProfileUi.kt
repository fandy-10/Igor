package com.animedroch.app.ui

import android.content.Context
import android.graphics.Matrix
import android.os.Build
import android.view.TextureView
import androidx.activity.ComponentActivity
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.material3.pulltorefresh.PullToRefreshDefaults
import androidx.compose.material3.pulltorefresh.rememberPullToRefreshState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.media3.common.MediaItem
import androidx.media3.common.Player
import androidx.media3.common.VideoSize
import androidx.media3.common.util.UnstableApi
import androidx.media3.exoplayer.ExoPlayer
import coil.ImageLoader
import coil.compose.AsyncImage
import coil.decode.GifDecoder
import coil.decode.ImageDecoderDecoder
import coil.decode.VideoFrameDecoder
import com.animedroch.app.R
import com.animedroch.app.data.Game
import com.animedroch.app.data.ProfileMedia
import com.animedroch.app.data.ShopItem

/** Загрузчик картинок с поддержкой GIF и кадров из видео (для аватарок и баннеров). */
object MediaLoader {
    @Volatile
    private var loader: ImageLoader? = null

    fun get(context: Context): ImageLoader = loader ?: synchronized(this) {
        loader ?: ImageLoader.Builder(context.applicationContext)
            .components {
                if (Build.VERSION.SDK_INT >= 28) add(ImageDecoderDecoder.Factory()) else add(GifDecoder.Factory())
                add(VideoFrameDecoder.Factory())
            }
            .crossfade(true)
            .build()
            .also { loader = it }
    }
}

/**
 * Аватарка или баннер: картинка / GIF, видео (играет без звука по кругу; в списках — первый кадр),
 * готовая аватарка из лавки. [fallback] — что показать, если ничего не задано.
 */
@Composable
fun ProfileMediaView(
    url: String?,
    modifier: Modifier = Modifier,
    playVideo: Boolean = true,
    fallback: @Composable () -> Unit = {},
) {
    val context = LocalContext.current
    Box(modifier) {
        val preset = Game.item(ProfileMedia.presetId(url))
        when {
            url == null -> fallback()
            preset != null -> PresetAvatar(preset, Modifier.fillMaxSize())
            ProfileMedia.isPreset(url) -> fallback()
            ProfileMedia.isVideo(url) && playVideo -> LoopingVideo(url, Modifier.fillMaxSize())
            else -> AsyncImage(
                model = url,
                contentDescription = null,
                imageLoader = MediaLoader.get(context),
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
            )
        }
    }
}

/** Аватарка в рамке. frame — рамка из лавки (null — обычная тонкая обводка). */
@Composable
fun UserAvatar(url: String?, size: Dp, modifier: Modifier = Modifier, frame: ShopItem? = Game.frame(), playVideo: Boolean = true) {
    Box(modifier.size(size), contentAlignment = Alignment.Center) {
        ProfileMediaView(
            url,
            Modifier.padding(size * if (frame != null) 0.085f else 0.05f).fillMaxSize().clip(CircleShape).background(C.SurfaceHigh),
            playVideo = playVideo,
        ) {
            Image(painterResource(R.drawable.ic_launcher_face), "Аватар", contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
        }
        FrameRing(frame, size)
    }
}

/** Видео без звука по кругу, заполняет область (обрезка по центру). Пауза, когда приложение в фоне. */
@androidx.annotation.OptIn(UnstableApi::class)
@Composable
fun LoopingVideo(url: String, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val player = remember(url) {
        ExoPlayer.Builder(context).build().apply {
            volume = 0f
            repeatMode = Player.REPEAT_MODE_ONE
            setMediaItem(MediaItem.fromUri(url))
            prepare()
            playWhenReady = true
        }
    }
    DisposableEffect(player) {
        val lifecycle = (context.findActivity() as? ComponentActivity)?.lifecycle
        val observer = LifecycleEventObserver { _, e ->
            when (e) {
                Lifecycle.Event.ON_STOP -> player.pause()
                Lifecycle.Event.ON_START -> player.play()
                else -> Unit
            }
        }
        lifecycle?.addObserver(observer)
        onDispose {
            lifecycle?.removeObserver(observer)
            player.release()
        }
    }
    AndroidView(
        modifier = modifier,
        factory = { ctx ->
            TextureView(ctx).also { tv ->
                fun crop() {
                    val vs = player.videoSize
                    val w = tv.width.toFloat()
                    val h = tv.height.toFloat()
                    if (vs.width <= 0 || vs.height <= 0 || w <= 0f || h <= 0f) return
                    val vw = vs.width * vs.pixelWidthHeightRatio
                    val vh = vs.height.toFloat()
                    val scale = maxOf(w / vw, h / vh)
                    val m = Matrix()
                    m.setScale(vw * scale / w, vh * scale / h, w / 2f, h / 2f)
                    tv.setTransform(m)
                }
                player.setVideoTextureView(tv)
                player.addListener(object : Player.Listener {
                    override fun onVideoSizeChanged(videoSize: VideoSize) = crop()
                })
                tv.addOnLayoutChangeListener { _, _, _, _, _, _, _, _, _ -> crop() }
            }
        },
    )
}

/** Потянуть вниз — обновить (профиль, друзья, уведомления, главная). */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun RefreshBox(refreshing: Boolean, onRefresh: () -> Unit, modifier: Modifier = Modifier, content: @Composable BoxScope.() -> Unit) {
    val state = rememberPullToRefreshState()
    PullToRefreshBox(
        isRefreshing = refreshing,
        onRefresh = onRefresh,
        modifier = modifier,
        state = state,
        indicator = {
            PullToRefreshDefaults.Indicator(
                state = state,
                isRefreshing = refreshing,
                modifier = Modifier.align(Alignment.TopCenter).statusBarsPadding(),
                containerColor = C.SurfaceHigh,
                color = C.Accent,
            )
        },
        content = content,
    )
}
