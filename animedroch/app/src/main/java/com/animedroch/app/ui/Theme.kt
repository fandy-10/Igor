package com.animedroch.app.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import com.animedroch.app.data.AppTab
import com.animedroch.app.data.ListStatus
import kotlin.math.absoluteValue

object C {
    val Bg = Color(0xFF0E0820)
    val Surface = Color(0xFF1A1033)
    val SurfaceHigh = Color(0xFF261845)
    val Stroke = Color(0xFF3B2A63)
    val Pink = Color(0xFFFF2E9A)
    val Magenta = Color(0xFFD63CFF)
    val Purple = Color(0xFF8B5CF6)
    val Blue = Color(0xFF4D7CFF)
    val Cyan = Color(0xFF3FE0FF)
    val Green = Color(0xFF3DFFA8)
    val Yellow = Color(0xFFFFD23F)
    val Orange = Color(0xFFFF8A3D)
    val Red = Color(0xFFFF4D6D)
    val Gold = Color(0xFFFFC94D)
    val Text = Color(0xFFFBF5FF)
    val TextDim = Color(0xFFB9A9D9)
    val TextMuted = Color(0xFF7C6C9E)
}

/** Пара цветов для акцентного градиента. */
data class Accent(val a: Color, val b: Color) {
    val brush: Brush get() = Brush.linearGradient(listOf(a, b))
    val horizontal: Brush get() = Brush.horizontalGradient(listOf(a, b))
    val soft: Brush get() = Brush.linearGradient(listOf(a.copy(alpha = 0.22f), b.copy(alpha = 0.12f)))
}

val Accents = listOf(
    Accent(C.Pink, C.Orange),
    Accent(C.Purple, C.Cyan),
    Accent(C.Green, C.Cyan),
    Accent(C.Orange, C.Yellow),
    Accent(C.Magenta, C.Blue),
    Accent(C.Red, C.Pink),
    Accent(C.Blue, C.Green),
    Accent(C.Yellow, C.Pink),
    Accent(C.Cyan, C.Magenta),
)

fun accentFor(key: String): Accent = Accents[key.hashCode().absoluteValue % Accents.size]

fun sectionAccent(key: String): Accent = when (key) {
    "classics" -> Accent(C.Gold, C.Orange)
    "shonen" -> Accent(C.Red, C.Orange)
    "fantasy" -> Accent(C.Purple, C.Cyan)
    "romance" -> Accent(C.Pink, C.Magenta)
    "dark" -> Accent(C.Magenta, C.Blue)
    "comedy" -> Accent(C.Yellow, C.Green)
    "sport" -> Accent(C.Cyan, C.Green)
    "movies" -> Accent(C.Blue, C.Pink)
    else -> accentFor(key)
}

fun statusAccent(s: ListStatus): Accent = when (s) {
    ListStatus.WATCHING -> Accent(C.Cyan, C.Blue)
    ListStatus.PLANNED -> Accent(C.Purple, C.Magenta)
    ListStatus.COMPLETED -> Accent(C.Green, C.Cyan)
    ListStatus.ON_HOLD -> Accent(C.Orange, C.Yellow)
    ListStatus.DROPPED -> Accent(C.Red, C.Pink)
}

val FavoriteAccent = Accent(C.Pink, C.Red)

fun tabAccent(t: AppTab): Accent = when (t) {
    AppTab.Home -> Accent(C.Pink, C.Orange)
    AppTab.Catalog -> Accent(C.Purple, C.Cyan)
    AppTab.Search -> Accent(C.Cyan, C.Green)
    AppTab.Lists -> Accent(C.Orange, C.Yellow)
    AppTab.Profile -> Accent(C.Magenta, C.Blue)
}

/** Фирменный градиент: розовый → фиолетовый → голубой. */
val BrandBrush = Brush.linearGradient(listOf(C.Pink, C.Magenta, C.Purple, C.Cyan))
val RainbowBrush = Brush.linearGradient(listOf(C.Pink, C.Orange, C.Yellow, C.Green, C.Cyan, C.Purple))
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
            surfaceContainerLow = C.Surface,
            surfaceContainer = C.Surface,
            surfaceContainerHigh = C.SurfaceHigh,
            onPrimary = Color.White,
            onBackground = C.Text,
            onSurface = C.Text,
            onSurfaceVariant = C.TextDim,
            outline = C.Stroke,
        ),
        content = content,
    )
}
