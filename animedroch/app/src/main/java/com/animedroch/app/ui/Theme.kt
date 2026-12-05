package com.animedroch.app.ui

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Cancel
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.CollectionsBookmark
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.PauseCircle
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Schedule
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.VideoLibrary
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import com.animedroch.app.data.AppTab
import com.animedroch.app.data.ListStatus

/** Сдержанная палитра: нейтральный тёмный фон и один акцент — розовый из иконки. */
object C {
    val Bg = Color(0xFF0E0E11)
    val Surface = Color(0xFF17171B)
    val SurfaceHigh = Color(0xFF202026)
    val Stroke = Color(0xFF2A2A31)
    val Accent = Color(0xFFF2638F)
    val AccentSoft = Color(0x24F2638F)
    val Text = Color(0xFFF3F3F6)
    val TextDim = Color(0xFFA3A3AD)
    val TextMuted = Color(0xFF6C6C76)
    val Gold = Color(0xFFF2C14E)
    val Scrim = Color(0xCC0E0E11)
}

fun statusColor(s: ListStatus): Color = when (s) {
    ListStatus.WATCHING -> Color(0xFF60A5FA)
    ListStatus.PLANNED -> Color(0xFFA78BFA)
    ListStatus.COMPLETED -> Color(0xFF4ADE80)
    ListStatus.ON_HOLD -> Color(0xFFFBBF24)
    ListStatus.DROPPED -> Color(0xFFF87171)
}

fun statusIcon(s: ListStatus): ImageVector = when (s) {
    ListStatus.WATCHING -> Icons.Filled.Visibility
    ListStatus.PLANNED -> Icons.Filled.Schedule
    ListStatus.COMPLETED -> Icons.Filled.CheckCircle
    ListStatus.ON_HOLD -> Icons.Filled.PauseCircle
    ListStatus.DROPPED -> Icons.Filled.Cancel
}

fun AppTab.icon(): ImageVector = when (this) {
    AppTab.Home -> Icons.Filled.Home
    AppTab.Catalog -> Icons.Filled.VideoLibrary
    AppTab.Search -> Icons.Filled.Search
    AppTab.Lists -> Icons.Filled.CollectionsBookmark
    AppTab.Profile -> Icons.Filled.Person
}

@Composable
fun AnimedrochTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = C.Accent,
            secondary = C.Accent,
            tertiary = C.Accent,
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
