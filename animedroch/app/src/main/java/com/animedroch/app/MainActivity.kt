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
import com.animedroch.app.data.Kodik
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.Game
import com.animedroch.app.data.Library
import com.animedroch.app.data.NetworkMonitor
import com.animedroch.app.data.Notifications
import com.animedroch.app.data.Presence
import com.animedroch.app.data.PipController
import com.animedroch.app.data.PlayerSettings
import com.animedroch.app.data.PosterResolver
import com.animedroch.app.data.ProfileMedia
import com.animedroch.app.data.SearchHistory
import com.animedroch.app.data.Settings
import com.animedroch.app.data.StreamQuality
import com.animedroch.app.data.Perks
import com.animedroch.app.data.Updates
import com.animedroch.app.data.DeepLinks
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
        val app = AppGraph.get(applicationContext)
        if (app.fresh) {
            // Подтягиваем свежий список официальных серий из репозитория (без обновления APK).
            // Серии AniLibria загружаются на странице тайтла (см. AniLibria.load).
            app.scope.launch { runCatching { Episodes.refresh() } }
            clearAnime365Session()
            app.scope.launch { runCatching { Updates.check() } }
        }
        handleAuthIntent(intent)
        setContent {
            AnimedrochTheme {
                AnimedrochApp(app.library, app.settings, app.progress)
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
        // animedroch://u/123 — профиль по публичному ID.
        if (uri.scheme == "animedroch" && uri.host == "u") {
            uri.lastPathSegment?.trimStart('#')?.toLongOrNull()?.let { DeepLinks.profileId = it }
            i.data = null
            return
        }
        if (uri.scheme != "animedroch" || uri.host != "auth") return
        i.data = null
        val previous = Account.user?.id
        lifecycleScope.launch {
            if (Account.handleOAuthRedirect(uri)) CloudSync.afterLogin(previous)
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

    override fun onStart() {
        super.onStart()
        // «В сети»: пока приложение на экране, раз в минуту отмечаемся на сервере и обновляем заявки.
        Presence.foreground()
    }

    override fun onStop() {
        super.onStop()
        // Приложение уходит в фон — отправляем несохранённые изменения в аккаунт.
        CloudSync.flush()
        if (!isChangingConfigurations && !PipController.inPip) Presence.background()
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

/**
 * Данные приложения создаются один раз на процесс: при повторном открытии окна (после «Назад»
 * или поворота) ничего не загружается заново и не мигает.
 */
class AppGraph private constructor(context: android.content.Context) {
    val scope = kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.SupervisorJob() + kotlinx.coroutines.Dispatchers.Main)
    val library: Library
    val settings: Settings
    val progress: WatchProgress

    /** true — только что создан (первый запуск процесса). */
    var fresh = true
        private set

    init {
        Catalog.load(context)
        PosterResolver.init(context)
        library = Library(context)
        settings = Settings(context)
        Episodes.load(context)
        StreamQuality.init(context)
        PlayerSettings.init(context)
        AniLibria.init(context)
        Animevost.init(context)
        Kodik.init(context)
        progress = WatchProgress(context)
        NetworkMonitor.init(context)
        Account.init(context)
        SearchHistory.init(context)
        Notifications.init(context)
        Perks.init(context)
        Updates.init(context)
        Game.init(context, library)
        ProfileMedia.attach(settings)
        CloudSync.attach(library, progress, settings)
        // Подтягиваем списки, прогресс, уровни и друзей из аккаунта (если вход выполнен).
        CloudSync.syncNow()
    }

    companion object {
        private var instance: AppGraph? = null

        fun get(context: android.content.Context): AppGraph {
            instance?.let {
                it.fresh = false
                return it
            }
            return AppGraph(context.applicationContext).also { instance = it }
        }
    }
}
