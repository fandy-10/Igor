package com.animedroch.app

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Library
import com.animedroch.app.data.PosterResolver
import com.animedroch.app.data.Settings
import com.animedroch.app.ui.AnimedrochApp
import com.animedroch.app.ui.AnimedrochTheme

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
        setContent {
            AnimedrochTheme {
                AnimedrochApp(library, settings)
            }
        }
    }
}
