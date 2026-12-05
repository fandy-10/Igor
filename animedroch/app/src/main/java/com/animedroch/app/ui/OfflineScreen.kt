package com.animedroch.app.ui

import android.app.Activity
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.WifiOff
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.NetworkMonitor

/**
 * Экран «Нет подключения к интернету». Перекрывает всё приложение, пока нет сети;
 * исчезает сам, как только интернет появляется.
 */
@Composable
fun OfflineScreen() {
    val context = LocalContext.current
    // «Назад» сворачивает приложение, а не листает экраны под заглушкой.
    BackHandler { (context as? Activity)?.moveTaskToBack(true) }
    Box(
        Modifier
            .fillMaxSize()
            .background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
        contentAlignment = Alignment.Center,
    ) {
        Column(Modifier.padding(horizontal = 32.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Box(Modifier.size(88.dp).clip(CircleShape).background(C.Surface), contentAlignment = Alignment.Center) {
                Icon(Icons.Filled.WifiOff, null, tint = C.Accent, modifier = Modifier.size(42.dp))
            }
            Spacer(Modifier.height(20.dp))
            Text("Нет подключения к интернету", color = C.Text, fontSize = 21.sp, fontWeight = FontWeight.ExtraBold, textAlign = TextAlign.Center)
            Spacer(Modifier.height(8.dp))
            Text(
                "Animedroch работает только онлайн. Включите Wi-Fi или мобильный интернет — приложение продолжит работу автоматически.",
                color = C.TextDim, fontSize = 14.sp, textAlign = TextAlign.Center,
            )
            Spacer(Modifier.height(22.dp))
            PrimaryButton("Повторить", Icons.Filled.Refresh, onClick = { NetworkMonitor.recheck() })
        }
    }
}
