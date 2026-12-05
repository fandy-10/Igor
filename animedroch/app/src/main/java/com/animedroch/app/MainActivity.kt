package com.animedroch.app

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.lifecycle.lifecycleScope
import com.animedroch.app.data.AniLibria
import com.animedroch.app.data.Anime365
import com.animedroch.app.data.Animevost
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.Library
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
        AniLibria.init(applicationContext)
        Animevost.init(applicationContext)
        val progress = WatchProgress(applicationContext)
        // Подтягиваем свежий список официальных серий из репозитория (без обновления APK).
        // Серии AniLibria загружаются на странице тайтла (см. AniLibria.load).
        lifecycleScope.launch { runCatching { Episodes.refresh() } }
        // Проверяем сохранённую сессию Anime365 (cookie после входа в Профиле).
        lifecycleScope.launch { runCatching { Anime365.refreshAccount() } }
        setContent {
            AnimedrochTheme {
                AnimedrochApp(library, settings, progress)
            }
        }
    }
}
