package com.animedroch.app.ui

import android.annotation.SuppressLint
import android.graphics.Bitmap
import android.webkit.CookieManager
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.animedroch.app.data.Anime365
import kotlinx.coroutines.launch

/**
 * Вход в Anime365 на странице сайта. Логин и пароль вводятся только на smotret-anime.com;
 * приложение получает лишь cookie сессии (CookieManager) и проверяет вход через /api/me.
 */
@SuppressLint("SetJavaScriptEnabled")
@Composable
fun Anime365LoginScreen(onDone: () -> Unit) {
    val scope = rememberCoroutineScope()
    val done by rememberUpdatedState(onDone)
    var status by remember { mutableStateOf("Войдите в свой аккаунт Anime365") }

    fun check() {
        scope.launch {
            CookieManager.getInstance().flush()
            Anime365.refreshAccount()
            if (Anime365.account.loggedIn) done()
        }
    }

    /** Закрыть экран: сначала обновляем статус аккаунта, затем выходим. */
    fun close() {
        scope.launch {
            CookieManager.getInstance().flush()
            Anime365.refreshAccount()
            done()
        }
    }

    BackHandler { close() }

    Column(Modifier.fillMaxSize().background(C.Bg)) {
        Row(
            Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", { close() })
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text("Anime365", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                Text(status, color = C.TextMuted, fontSize = 12.sp, maxLines = 1)
            }
        }
        Box(Modifier.fillMaxSize()) {
            AndroidView(
                modifier = Modifier.fillMaxSize(),
                factory = { ctx ->
                    CookieManager.getInstance().setAcceptCookie(true)
                    WebView(ctx).apply {
                        settings.javaScriptEnabled = true
                        settings.domStorageEnabled = true
                        CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)
                        webViewClient = object : WebViewClient() {
                            override fun onPageStarted(view: WebView, url: String, favicon: Bitmap?) {
                                status = "Загрузка…"
                            }

                            override fun onPageFinished(view: WebView, url: String) {
                                status = "Войдите в свой аккаунт Anime365"
                                // После входа сайт уводит со страницы логина — проверяем сессию.
                                if (!url.contains("/users/login")) check()
                            }
                        }
                        loadUrl(Anime365.LOGIN_URL)
                    }
                },
                onRelease = { it.destroy() },
            )
        }
    }
}
