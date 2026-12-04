package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.PhotoCamera
import androidx.compose.material.icons.filled.SwapHoriz
import androidx.compose.material.icons.filled.Wallpaper
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.AsyncImage
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus
import com.animedroch.app.data.Settings
import kotlinx.coroutines.launch
import java.io.File

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ProfileScreen(
    settings: Settings,
    library: Library,
    onStatus: (String) -> Unit,
    onEditTabs: () -> Unit,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var editing by remember { mutableStateOf(false) }

    val bannerPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) scope.launch {
            if (!settings.saveImage(uri, "banner")) Toast.makeText(context, "Не удалось загрузить картинку", Toast.LENGTH_SHORT).show()
        }
    }
    val avatarPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) scope.launch {
            if (!settings.saveImage(uri, "avatar")) Toast.makeText(context, "Не удалось загрузить картинку", Toast.LENGTH_SHORT).show()
        }
    }
    val pickBanner = { bannerPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }
    val pickAvatar = { avatarPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }

    val completed = library.count(ListStatus.COMPLETED)
    val totalInLists = ListStatus.entries.sumOf { library.count(it) }
    val level = 1 + completed / 2 + totalInLists / 5
    val rank = when {
        completed >= 30 -> "ЛЕГЕНДА АНИМЕ"
        completed >= 15 -> "САМУРАЙ"
        completed >= 5 -> "ОТАКУ"
        else -> "НОВИЧОК"
    }

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(bottom = 120.dp),
    ) {
        // ---- Баннер ----
        Box(Modifier.fillMaxWidth().height(250.dp)) {
            val banner = settings.bannerPath
            if (banner != null) {
                AsyncImage(
                    model = File(banner),
                    contentDescription = "Баннер",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize(),
                )
            } else {
                DefaultBanner()
            }
            Box(
                Modifier
                    .fillMaxSize()
                    .background(Brush.verticalGradient(0f to Color(0x660E0820), 0.35f to Color.Transparent, 1f to C.Bg)),
            )
            Row(
                Modifier
                    .align(Alignment.TopEnd)
                    .statusBarsPadding()
                    .padding(12.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                if (banner != null) {
                    PillButton(Icons.Filled.Delete, "Убрать", Accent(C.Red, C.Pink)) { settings.removeImage("banner") }
                }
                PillButton(Icons.Filled.Wallpaper, if (banner == null) "Загрузить баннер" else "Сменить баннер", Accent(C.Purple, C.Cyan), pickBanner)
            }
        }

        // ---- Аватар и имя ----
        Column(
            Modifier
                .fillMaxWidth()
                .offset(y = (-64).dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box {
                UserAvatar(settings.avatarPath, 124.dp, ring = 4.dp, modifier = Modifier.clickable(onClick = pickAvatar))
                Box(
                    Modifier
                        .align(Alignment.BottomEnd)
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(Accent(C.Pink, C.Orange).brush)
                        .border(3.dp, C.Bg, CircleShape)
                        .clickable(onClick = pickAvatar),
                    contentAlignment = Alignment.Center,
                ) { Icon(Icons.Filled.PhotoCamera, "Сменить аватар", tint = Color.White, modifier = Modifier.size(18.dp)) }
            }
            Spacer(Modifier.height(10.dp))
            Row(
                Modifier.clip(RoundedCornerShape(12.dp)).clickable { editing = true }.padding(horizontal = 8.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(settings.nickname, color = C.Text, fontSize = 26.sp, fontWeight = FontWeight.Black)
                Spacer(Modifier.width(6.dp))
                Icon(Icons.Filled.Edit, "Изменить", tint = C.Pink, modifier = Modifier.size(18.dp))
            }
            if (settings.bio.isNotBlank()) {
                Text(settings.bio, color = C.TextDim, fontSize = 14.sp, modifier = Modifier.padding(horizontal = 32.dp))
            }
            Spacer(Modifier.height(10.dp))
            Text(
                "LV. $level  •  $rank",
                color = Color.White,
                fontSize = 11.sp,
                fontWeight = FontWeight.Black,
                letterSpacing = 1.sp,
                modifier = Modifier
                    .clip(RoundedCornerShape(50))
                    .background(RainbowBrush)
                    .padding(horizontal = 16.dp, vertical = 6.dp),
            )
        }

        Column(Modifier.offset(y = (-48).dp)) {
            // ---- Статистика ----
            Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatTile(Modifier.weight(1f), "👀", library.count(ListStatus.WATCHING), "Смотрю", statusAccent(ListStatus.WATCHING)) { onStatus(ListStatus.WATCHING.name) }
                StatTile(Modifier.weight(1f), "📌", library.count(ListStatus.PLANNED), "В планах", statusAccent(ListStatus.PLANNED)) { onStatus(ListStatus.PLANNED.name) }
            }
            Spacer(Modifier.height(10.dp))
            Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatTile(Modifier.weight(1f), "✅", completed, "Просмотрено", statusAccent(ListStatus.COMPLETED)) { onStatus(ListStatus.COMPLETED.name) }
                StatTile(Modifier.weight(1f), "❤️", library.favoriteCount(), "Любимое", FavoriteAccent) { onStatus("fav") }
            }

            // ---- Распределение по спискам ----
            if (totalInLists > 0) {
                Spacer(Modifier.height(22.dp))
                SectionHeader("Мои списки", "📊", Accent(C.Orange, C.Yellow), action = "Открыть →", onAction = { onStatus("all") })
                Spacer(Modifier.height(12.dp))
                Column(
                    Modifier
                        .padding(horizontal = 16.dp)
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(20.dp))
                        .background(C.Surface)
                        .border(1.dp, C.Stroke, RoundedCornerShape(20.dp))
                        .padding(16.dp),
                ) {
                    Row(Modifier.fillMaxWidth().height(14.dp).clip(RoundedCornerShape(50))) {
                        ListStatus.entries.forEach { s ->
                            val c = library.count(s)
                            if (c > 0) Box(Modifier.weight(c.toFloat()).fillMaxHeight().background(statusAccent(s).horizontal))
                        }
                    }
                    Spacer(Modifier.height(12.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        ListStatus.entries.forEach { s ->
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Box(Modifier.size(10.dp).clip(CircleShape).background(statusAccent(s).brush))
                                Spacer(Modifier.width(5.dp))
                                Text("${s.title} ${library.count(s)}", color = C.TextDim, fontSize = 12.sp)
                            }
                        }
                    }
                }
            }

            // ---- Любимые жанры ----
            val topGenres = library.entries.values
                .flatMap { e -> (Catalog.get(e.anime.id) ?: e.anime).genres }
                .groupingBy { it }.eachCount().entries.sortedByDescending { it.value }.take(6)
            if (topGenres.isNotEmpty()) {
                Spacer(Modifier.height(22.dp))
                SectionHeader("Любимые жанры", "🎨", Accent(C.Green, C.Cyan))
                Spacer(Modifier.height(12.dp))
                FlowRow(
                    Modifier.padding(horizontal = 18.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    topGenres.forEach { (g, n) -> ColorChip("${Catalog.genreEmoji[g] ?: "✨"} $g · $n", accentFor(g), true) {} }
                }
            }

            // ---- Настройки ----
            Spacer(Modifier.height(14.dp))
            Group("Оформление") {
                MenuRow(Icons.Filled.SwapHoriz, Accent(C.Orange, C.Yellow), "Порядок кнопок меню", "Изменить", onEditTabs)
                Divider()
                MenuRow(Icons.Filled.Wallpaper, Accent(C.Purple, C.Cyan), "Баннер профиля", if (settings.bannerPath == null) "Загрузить" else "Сменить", pickBanner)
                Divider()
                MenuRow(Icons.Filled.PhotoCamera, Accent(C.Pink, C.Orange), "Аватар", if (settings.avatarPath == null) "Загрузить" else "Сменить", pickAvatar)
                if (settings.avatarPath != null) {
                    Divider()
                    MenuRow(Icons.Filled.Delete, Accent(C.Red, C.Pink), "Вернуть стандартный аватар", null) { settings.removeImage("avatar") }
                }
                Divider()
                MenuRow(Icons.Filled.Edit, Accent(C.Green, C.Cyan), "Имя и статус", null) { editing = true }
            }
            Group("Уведомления") {
                ToggleRow(Icons.Filled.Notifications, Accent(C.Cyan, C.Blue), "О новых сериях", settings.notifications) { settings.updateNotifications(it) }
            }
            Group("О приложении") {
                MenuRow(Icons.Filled.Info, Accent(C.Magenta, C.Blue), "Версия", "2.0", onClick = {})
                Divider()
                MenuRow(Icons.Filled.Info, Accent(C.Yellow, C.Orange), "В каталоге", "${Catalog.all.size} тайтлов", onClick = {})
            }

            Spacer(Modifier.height(26.dp))
            Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
                AppLogo(emblem = 34.dp, textSize = 18.sp)
            }
        }
    }

    if (editing) {
        EditProfileDialog(settings.nickname, settings.bio, onDismiss = { editing = false }) { n, b ->
            settings.updateProfile(n, b)
            editing = false
        }
    }
}

/** Баннер по умолчанию: яркие цветные полосы и круги. */
@Composable
private fun DefaultBanner() {
    Box(
        Modifier
            .fillMaxSize()
            .background(Brush.linearGradient(listOf(C.Pink, C.Magenta, C.Purple, C.Blue, C.Cyan))),
    ) {
        Box(Modifier.offset(x = (-40).dp, y = 40.dp).size(180.dp).clip(CircleShape).background(C.Orange.copy(alpha = 0.45f)))
        Box(Modifier.align(Alignment.TopEnd).offset(x = 50.dp, y = (-30).dp).size(200.dp).clip(CircleShape).background(C.Yellow.copy(alpha = 0.35f)))
        Box(Modifier.align(Alignment.BottomCenter).offset(y = 60.dp).size(160.dp).clip(CircleShape).background(C.Green.copy(alpha = 0.30f)))
        Text(
            "Нажми «Загрузить баннер», чтобы поставить свою картинку",
            color = Color.White.copy(alpha = 0.85f),
            fontSize = 12.sp,
            fontWeight = FontWeight.Bold,
            modifier = Modifier.align(Alignment.Center).padding(horizontal = 40.dp).offset(y = (-6).dp),
        )
    }
}

@Composable
private fun PillButton(icon: ImageVector, text: String, accent: Accent, onClick: () -> Unit) {
    Row(
        Modifier
            .clip(RoundedCornerShape(50))
            .background(accent.horizontal)
            .border(1.dp, Color(0x55FFFFFF), RoundedCornerShape(50))
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icon, null, tint = Color.White, modifier = Modifier.size(16.dp))
        Spacer(Modifier.width(6.dp))
        Text(text, color = Color.White, fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
    }
}

@Composable
private fun StatTile(modifier: Modifier, emoji: String, value: Int, label: String, accent: Accent, onClick: () -> Unit) {
    Row(
        modifier
            .clip(RoundedCornerShape(22.dp))
            .background(accent.brush)
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(emoji, fontSize = 24.sp)
        Spacer(Modifier.width(10.dp))
        Column {
            Text(value.toString(), color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Black)
            Text(label, color = Color.White.copy(alpha = 0.9f), fontSize = 12.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun Group(title: String, content: @Composable () -> Unit) {
    Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
        Text(
            title.uppercase(),
            style = androidx.compose.ui.text.TextStyle(brush = RainbowBrush, fontSize = 12.sp, fontWeight = FontWeight.Black, letterSpacing = 1.5.sp),
            modifier = Modifier.padding(start = 6.dp, bottom = 8.dp),
        )
        Column(
            Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(22.dp))
                .background(C.Surface)
                .border(1.dp, C.Stroke, RoundedCornerShape(22.dp)),
        ) { content() }
    }
}

@Composable
private fun Divider() {
    Box(Modifier.padding(start = 64.dp).fillMaxWidth().height(1.dp).background(C.Stroke))
}

@Composable
private fun IconBubble(icon: ImageVector, accent: Accent) {
    Box(
        Modifier
            .size(36.dp)
            .clip(RoundedCornerShape(12.dp))
            .background(accent.brush),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, null, tint = Color.White, modifier = Modifier.size(19.dp))
    }
}

@Composable
private fun MenuRow(icon: ImageVector, accent: Accent, title: String, value: String?, onClick: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconBubble(icon, accent)
        Spacer(Modifier.width(14.dp))
        Text(title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
        if (value != null) Text(value, color = accent.a, fontSize = 13.sp, fontWeight = FontWeight.Bold)
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
    }
}

@Composable
private fun ToggleRow(icon: ImageVector, accent: Accent, title: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 14.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconBubble(icon, accent)
        Spacer(Modifier.width(14.dp))
        Text(title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
        Switch(
            checked = checked,
            onCheckedChange = onChange,
            colors = SwitchDefaults.colors(
                checkedThumbColor = Color.White,
                checkedTrackColor = accent.a,
                uncheckedThumbColor = C.TextDim,
                uncheckedTrackColor = C.SurfaceHigh,
                uncheckedBorderColor = C.Stroke,
            ),
        )
    }
}

@Composable
private fun EditProfileDialog(name: String, bio: String, onDismiss: () -> Unit, onSave: (String, String) -> Unit) {
    var n by remember { mutableStateOf(name) }
    var b by remember { mutableStateOf(bio) }
    val colors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = C.Pink,
        unfocusedBorderColor = C.Stroke,
        focusedLabelColor = C.Pink,
        cursorColor = C.Pink,
        focusedTextColor = C.Text,
        unfocusedTextColor = C.Text,
    )
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = C.Surface,
        title = { GradientText("Профиль", size = 22.sp) },
        text = {
            Column {
                OutlinedTextField(n, { n = it.take(30) }, label = { Text("Имя") }, singleLine = true, colors = colors)
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(b, { b = it.take(80) }, label = { Text("Статус") }, colors = colors)
            }
        },
        confirmButton = { TextButton(onClick = { onSave(n, b) }) { Text("Сохранить", color = C.Pink, fontWeight = FontWeight.Bold) } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Отмена", color = C.TextDim) } },
    )
}
