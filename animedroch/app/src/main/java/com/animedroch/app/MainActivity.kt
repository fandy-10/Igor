package com.animedroch.app

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.animedroch.app.data.Favorites
import com.animedroch.app.ui.AnimedrochApp
import com.animedroch.app.ui.AnimedrochTheme

class MainActivity : ComponentActivity() {
    private lateinit var favorites: Favorites

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
        )
        super.onCreate(savedInstanceState)
        favorites = Favorites(applicationContext)
        setContent {
            AnimedrochTheme {
                AnimedrochApp(favorites)
            }
        }
    }
}
