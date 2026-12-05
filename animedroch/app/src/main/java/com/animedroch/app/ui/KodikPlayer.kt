package com.animedroch.app.ui

import android.annotation.SuppressLint
import android.graphics.Color as AndroidColor
import android.os.Handler
import android.os.Looper
import android.view.View
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.viewinterop.AndroidView

/** События веб-плеера Kodik (postMessage) -> Kotlin. */
private class KodikBridge(
    val onProgress: (Int, Int) -> Unit,
    val onEnded: () -> Unit,
) {
    private val main = Handler(Looper.getMainLooper())

    @JavascriptInterface
    fun progress(pos: Double, dur: Double) {
        main.post { onProgress(pos.toInt(), dur.toInt()) }
    }

    @JavascriptInterface
    fun ended() {
        main.post { onEnded() }
    }
}

/**
 * Плеер Kodik слушает и шлёт события через postMessage. Страница плеера открыта напрямую,
 * поэтому window.parent === window и события приходят в этот же window.
 */
private fun bridgeJs(startSec: Int) = """
    (function(){
      if (window.__animedroch) return; window.__animedroch = true;
      var start = $startSec, seeked = false, dur = 0, last = 0;
      window.addEventListener('message', function(e){
        var d = e.data;
        if (typeof d === 'string') { try { d = JSON.parse(d); } catch (x) { return; } }
        if (!d || !d.key) return;
        if (d.key === 'kodik_player_duration_update') { dur = +d.value || 0; }
        else if (d.key === 'kodik_player_time_update') {
          var t = +d.value || 0;
          if (!seeked) {
            seeked = true;
            if (start > 5) window.postMessage({key: 'kodik_player_api', value: {method: 'seek', seconds: start}}, '*');
          }
          if (Math.abs(t - last) >= 3) { last = t; AnimedrochKodik.progress(t, dur); }
        }
        else if (d.key === 'kodik_player_video_ended') { AnimedrochKodik.ended(); }
      });
    })();
""".trimIndent()

/**
 * Веб-плеер Kodik во WebView: JavaScript, DOM Storage и полноэкранное видео
 * (кнопка «во весь экран» внутри плеера -> onShowCustomView).
 */
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun KodikWebPlayer(
    url: String,
    startSec: Int,
    onProgress: (Int, Int) -> Unit,
    onEnded: () -> Unit,
    onFullscreen: (Boolean) -> Unit,
) {
    val context = LocalContext.current
    val activity = remember { context.findActivity() }
    val progressCb by rememberUpdatedState(onProgress)
    val endedCb by rememberUpdatedState(onEnded)
    val fullscreenCb by rememberUpdatedState(onFullscreen)

    var customView by remember { mutableStateOf<View?>(null) }
    var customCallback by remember { mutableStateOf<WebChromeClient.CustomViewCallback?>(null) }
    val decor = remember { activity?.window?.decorView as? ViewGroup }

    fun hideCustomView() {
        customView?.let { decor?.removeView(it) }
        customView = null
        customCallback = null
        fullscreenCb(false)
    }

    BackHandler(enabled = customView != null) {
        customCallback?.onCustomViewHidden()
        hideCustomView()
    }
    DisposableEffect(Unit) {
        onDispose {
            customView?.let { decor?.removeView(it) }
            customCallback?.onCustomViewHidden()
        }
    }

    AndroidView(
        modifier = Modifier.fillMaxSize(),
        factory = { ctx ->
            WebView(ctx).apply {
                setBackgroundColor(AndroidColor.BLACK)
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                settings.mediaPlaybackRequiresUserGesture = false
                settings.loadWithOverviewMode = true
                settings.useWideViewPort = true
                settings.setSupportMultipleWindows(false)
                settings.javaScriptCanOpenWindowsAutomatically = false
                CookieManager.getInstance().setAcceptCookie(true)
                CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)

                webViewClient = object : WebViewClient() {
                    // Внутри плеера остаёмся во WebView; intent://, market:// и т. п. не открываем.
                    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                        val scheme = request.url.scheme
                        return scheme != "http" && scheme != "https"
                    }

                    override fun onPageFinished(view: WebView, url: String?) {
                        view.evaluateJavascript(bridgeJs(startSec), null)
                    }
                }
                webChromeClient = object : WebChromeClient() {
                    override fun onShowCustomView(view: View, callback: CustomViewCallback) {
                        if (customView != null || decor == null) {
                            callback.onCustomViewHidden()
                            return
                        }
                        view.setBackgroundColor(AndroidColor.BLACK)
                        decor.addView(view, FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
                        customView = view
                        customCallback = callback
                        fullscreenCb(true)
                    }

                    override fun onHideCustomView() {
                        hideCustomView()
                    }
                }
                addJavascriptInterface(
                    KodikBridge({ p, d -> progressCb(p, d) }, { endedCb() }),
                    "AnimedrochKodik",
                )
                loadUrl(url)
            }
        },
        onRelease = {
            it.stopLoading()
            it.destroy()
        },
    )
}
