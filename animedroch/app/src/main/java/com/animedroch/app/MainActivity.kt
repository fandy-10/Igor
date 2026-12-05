package com.animedroch.app

import android.content.Intent
import android.content.res.Configuration
import android.graphics.Color
import android.os.Bundle
import android.webkit.CookieManager
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.lifecycleScope
import com.animedroch.app.data.Account
import com.animedroch.app.data.AniLibria
import com.animedroch.app.data.Animevost
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.Game
import com.animedroch.app.data.Library
import com.animedroch.app.data.NetworkMonitor
import com.animedroch.app.data.PipController
import com.animedroch.app.data.PlayerSettings
import com.animedroch.app.data.PosterResolver
import com.animedroch.app.data.Settings
import com.animedroch.app.data.StreamQuality
import com.animedroch.app.data.WatchProgress
import com.animedroch.app.ui.AnimedrochApp
import com.animedroch.app.ui.AnimedrochTheme
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
        )
        super.onCreate(savedInstanceState)
        Catalog.load(applicationContext)
        PosterResolver.init(applicationContext)
        val library = Library(applicationContext)
        val settings = Settings(applicationContext)
        Episodes.load(applicationContext)
        StreamQuality.init(applicationContext)
        PlayerSettings.init(applicationContext)
        AniLibria.init(applicationContext)
        Animevost.init(applicationContext)
        val progress = WatchProgress(applicationContext)
        NetworkMonitor.init(applicationContext)
        Account.init(applicationContext)
        Game.init(applicationContext, library, progress)
        CloudSync.attach(library, progress, settings)
        Game.onLibraryChanged()
        // Подтягиваем списки и прогресс из аккаунта (если вход выполнен).
        CloudSync.syncNow()
        // Подтягиваем свежий список официальных серий из репозитория (без обновления APK).
        // Серии AniLibria загружаются на странице тайтла (см. AniLibria.load).
        lifecycleScope.launch { runCatching { Episodes.refresh() } }
        clearAnime365Session()
        handleAuthIntent(intent)
        setContent {
            AnimedrochTheme {
                AnimedrochApp(library, settings, progress)
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleAuthIntent(intent)
    }

    /** Возврат из браузера после входа через Google: animedroch://auth?code=… */
    private fun handleAuthIntent(intent: Intent?) {
        val i = intent ?: return
        val uri = i.data ?: return
        if (uri.scheme != "animedroch" || uri.host != "auth") return
        i.data = null
        lifecycleScope.launch {
            if (Account.handleOAuthRedirect(uri)) CloudSync.syncNow()
        }
    }

    /** Свернули приложение во время просмотра — «картинка в картинке». */
    override fun onUserLeaveHint() {
        super.onUserLeaveHint()
        if (PlayerSettings.autoPip && PipController.videoPlaying) PipController.enter?.invoke()
    }

    override fun onPictureInPictureModeChanged(isInPictureInPictureMode: Boolean, newConfig: Configuration) {
        super.onPictureInPictureModeChanged(isInPictureInPictureMode, newConfig)
        PipController.inPip = isInPictureInPictureMode
    }

    override fun onStop() {
        super.onStop()
        // Приложение уходит в фон — отправляем несохранённые изменения в аккаунт.
        CloudSync.flush()
    }

    /** Версия 4.5 сохраняла cookie входа в Anime365; источник убран — удаляем сессию с телефона. */
    private fun clearAnime365Session() {
        runCatching {
            val cm = CookieManager.getInstance()
            val site = "https://smotret-anime.com"
            cm.getCookie(site)?.split(';')?.map { it.substringBefore('=').trim() }?.filter { it.isNotEmpty() }?.forEach { name ->
                cm.setCookie(site, "$name=; Max-Age=0; Path=/")
            }
            cm.flush()
        }
    }
}
