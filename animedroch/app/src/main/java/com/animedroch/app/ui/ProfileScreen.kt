package com.animedroch.app.ui

import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Star
import androidx.compose.material3.Icon
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime

@Composable
fun ProfileScreen(favorites: List<Anime>, onFavorites: () -> Unit) {
    val context = LocalContext.current
    var notify by rememberSaveable { mutableStateOf(true) }
    var nsfwOff by rememberSaveable { mutableStateOf(true) }
    val avgScore = favorites.mapNotNull { it.score }.takeIf { it.isNotEmpty() }?.average()
    val episodes = favorites.sumOf { it.episodes ?: 0 }

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(bottom = 110.dp),
    ) {
        // Шапка с градиентом бренда
        Box(
            Modifier
                .fillMaxWidth()
                .background(
                    Brush.verticalGradient(
                        listOf(Color(0x66D63CFF), Color(0x228B5CF6), C.Bg),
                    ),
                )
                .statusBarsPadding()
                .padding(top = 28.dp, bottom = 10.dp),
            contentAlignment = Alignment.Center,
        ) {
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                LogoAvatar(118.dp, ring = 4.dp)
                Spacer(Modifier.height(14.dp))
                Text("Отаку-гость", color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                Text("@animedroch_fan", color = C.Cyan, fontSize = 14.sp)
                Spacer(Modifier.height(12.dp))
                Text(
                    "LV. ${1 + favorites.size / 3}  •  НОВИЧОК",
                    color = Color.White,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Black,
                    letterSpacing = 1.sp,
                    modifier = Modifier
                        .clip(RoundedCornerShape(50))
                        .background(PinkPurpleBrush)
                        .padding(horizontal = 14.dp, vertical = 6.dp),
                )
            }
        }

        Row(
            Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp, vertical = 14.dp),
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            StatCard(Modifier.weight(1f), favorites.size.toString(), "Избранное")
            StatCard(Modifier.weight(1f), episodes.toString(), "Серий")
            StatCard(Modifier.weight(1f), formatScore(avgScore), "Ср. оценка")
        }

        Group("Коллекция") {
            MenuRow(Icons.Filled.Favorite, C.Pink, "Моё избранное", "${favorites.size}", onClick = onFavorites)
            Divider()
            MenuRow(Icons.Filled.Star, C.Gold, "Оценить приложение", null) {
                Toast.makeText(context, "Спасибо! ♡", Toast.LENGTH_SHORT).show()
            }
        }

        Group("Настройки") {
            ToggleRow(Icons.Filled.Notifications, C.Cyan, "Уведомления о новых сериях", notify) { notify = it }
            Divider()
            ToggleRow(Icons.Filled.Settings, C.Purple, "Безопасный режим (18+ скрыто)", nsfwOff) {
                nsfwOff = it
                if (!it) Toast.makeText(context, "Каталог всегда показывает только SFW", Toast.LENGTH_SHORT).show()
            }
        }

        Group("О приложении") {
            MenuRow(Icons.Filled.Info, C.TextDim, "Версия", "1.0", onClick = {})
            Divider()
            MenuRow(Icons.Filled.Info, C.TextDim, "Данные", "Jikan / MyAnimeList", onClick = {})
        }

        Spacer(Modifier.height(24.dp))
        Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
            GradientText("ANIMEDROCH", size = 18.sp, letterSpacing = 3.sp)
            Text("アニメドロチ", color = C.TextMuted, fontSize = 11.sp, letterSpacing = 3.sp)
        }
    }
}

@Composable
private fun StatCard(modifier: Modifier, value: String, label: String) {
    Column(
        modifier
            .clip(RoundedCornerShape(20.dp))
            .background(C.Surface)
            .border(1.dp, C.Stroke, RoundedCornerShape(20.dp))
            .padding(vertical = 16.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        GradientText(value, size = 22.sp, brush = PinkPurpleBrush, letterSpacing = 0.sp)
        Spacer(Modifier.height(2.dp))
        Text(label, color = C.TextMuted, fontSize = 12.sp)
    }
}

@Composable
private fun Group(title: String, content: @Composable () -> Unit) {
    Column(Modifier.padding(horizontal = 20.dp, vertical = 8.dp)) {
        Text(
            title.uppercase(),
            color = C.TextMuted,
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            letterSpacing = 1.5.sp,
            modifier = Modifier.padding(start = 6.dp, bottom = 8.dp),
        )
        Column(
            Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(20.dp))
                .background(C.Surface)
                .border(1.dp, C.Stroke, RoundedCornerShape(20.dp)),
        ) { content() }
    }
}

@Composable
private fun Divider() {
    Box(Modifier.padding(start = 62.dp).fillMaxWidth().height(1.dp).background(C.Stroke))
}

@Composable
private fun IconBubble(icon: ImageVector, tint: Color) {
    Box(
        Modifier
            .size(34.dp)
            .clip(RoundedCornerShape(11.dp))
            .background(tint.copy(alpha = 0.15f)),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, null, tint = tint, modifier = Modifier.size(19.dp))
    }
}

@Composable
private fun MenuRow(icon: ImageVector, tint: Color, title: String, value: String?, onClick: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconBubble(icon, tint)
        Spacer(Modifier.width(14.dp))
        Text(title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
        if (value != null) Text(value, color = C.TextDim, fontSize = 14.sp)
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
    }
}

@Composable
private fun ToggleRow(icon: ImageVector, tint: Color, title: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 14.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconBubble(icon, tint)
        Spacer(Modifier.width(14.dp))
        Text(title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
        Switch(
            checked = checked,
            onCheckedChange = onChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color.White,
                checkedTrackColor = C.Pink,
                uncheckedThumbColor = C.TextDim,
                uncheckedTrackColor = C.SurfaceHigh,
                uncheckedBorderColor = C.Stroke,
            ),
        )
    }
}
