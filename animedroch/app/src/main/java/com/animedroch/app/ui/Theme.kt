package com.animedroch.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color

object C {
    val Bg = Color(0xFF0B0812)
    val Surface = Color(0xFF161022)
    val SurfaceHigh = Color(0xFF221836)
    val Stroke = Color(0xFF34284D)
    val Pink = Color(0xFFFF2E9A)
    val Magenta = Color(0xFFD63CFF)
    val Purple = Color(0xFF8B5CF6)
    val Cyan = Color(0xFF3FE0FF)
    val Gold = Color(0xFFFFC94D)
    val Text = Color(0xFFF6EEFF)
    val TextDim = Color(0xFFA99BC4)
    val TextMuted = Color(0xFF6E6288)
}

/** Градиент рамки логотипа: розовый → фиолетовый → голубой. */
val BrandBrush = Brush.linearGradient(listOf(C.Pink, C.Magenta, C.Purple, C.Cyan))
val PinkPurpleBrush = Brush.horizontalGradient(listOf(C.Pink, C.Purple))

@Composable
fun AnimedrochTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = C.Pink,
            secondary = C.Purple,
            tertiary = C.Cyan,
            background = C.Bg,
            surface = C.Surface,
            surfaceVariant = C.SurfaceHigh,
            onPrimary = Color.White,
            onBackground = C.Text,
            onSurface = C.Text,
            onSurfaceVariant = C.TextDim,
            outline = C.Stroke,
        ),
        content = content,
    )
}
