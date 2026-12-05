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
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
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
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.automirrored.filled.Login
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.PersonRemove
import androidx.compose.material.icons.filled.Sync
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.PhotoCamera
import androidx.compose.material.icons.filled.SwapHoriz
import androidx.compose.material.icons.filled.VideoLibrary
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
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.AsyncImage
import com.animedroch.app.data.Account
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Game
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus
import com.animedroch.app.data.Settings
import com.animedroch.app.data.WatchProgress
import kotlinx.coroutines.launch
import java.io.File

/** Профиль: баннер, аватар, никнейм, значок и статистика. Настройки — в «Меню» (кнопка по центру внизу). */
@Composable
fun ProfileScreen(
    settings: Settings,
    library: Library,
    progress: WatchProgress,
    onAccount: () -> Unit,
    onShop: () -> Unit,
    onAchievements: () -> Unit,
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

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(bottom = 110.dp)) {
        Box(Modifier.fillMaxWidth().height(220.dp)) {
            val banner = settings.bannerPath
            if (banner != null) {
                AsyncImage(File(banner), "Баннер", contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
            } else {
                Box(
                    Modifier.fillMaxSize().background(Brush.linearGradient(listOf(C.Accent.copy(alpha = 0.35f), C.SurfaceHigh, C.Surface))),
                    contentAlignment = Alignment.Center,
                ) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icons.Filled.Wallpaper, null, tint = C.TextDim, modifier = Modifier.size(28.dp))
                        Spacer(Modifier.height(6.dp))
                        Text("Здесь будет твой баннер", color = C.TextDim, fontSize = 13.sp)
                    }
                }
            }
            Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0f to Color(0x550E0E11), 0.4f to Color.Transparent, 1f to C.Bg)))
            Row(
                Modifier.align(Alignment.TopEnd).statusBarsPadding().padding(12.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                if (banner != null) {
                    IconCircleButton(Icons.Filled.Delete, "Убрать баннер", { settings.removeImage("banner") }, background = C.Scrim, size = 40.dp)
                }
                Row(
                    Modifier
                        .height(40.dp)
                        .clip(RoundedCornerShape(50))
                        .background(C.Scrim)
                        .clickable(onClick = pickBanner)
                        .padding(horizontal = 14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Wallpaper, null, tint = C.Text, modifier = Modifier.size(18.dp))
                    Spacer(Modifier.width(8.dp))
                    Text(if (banner == null) "Загрузить баннер" else "Сменить баннер", color = C.Text, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }

        Column(Modifier.fillMaxWidth().offset(y = (-56).dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Box {
                UserAvatar(settings.avatarPath, 112.dp, Modifier.clickable(onClick = pickAvatar))
                Box(
                    Modifier
                        .align(Alignment.BottomEnd)
                        .size(34.dp)
                        .clip(CircleShape)
                        .background(C.Accent)
                        .border(3.dp, C.Bg, CircleShape)
                        .clickable(onClick = pickAvatar),
                    contentAlignment = Alignment.Center,
                ) { Icon(Icons.Filled.PhotoCamera, "Сменить аватар", tint = Color.White, modifier = Modifier.size(16.dp)) }
            }
            Spacer(Modifier.height(12.dp))
            Game.prefix(Game.activePrefix)?.let { p ->
                PrefixChip(p, Modifier.clickable(onClick = onShop), fontSize = 13.sp)
                Spacer(Modifier.height(6.dp))
            }
            Text(settings.nickname, color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
            if (Account.user != null && Account.badge != null) {
                Spacer(Modifier.height(6.dp))
                AccountBadge(Account.badge)
                Spacer(Modifier.height(4.dp))
            }
            if (settings.bio.isNotBlank()) {
                Text(settings.bio, color = C.TextDim, fontSize = 14.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(horizontal = 32.dp))
            }
            Spacer(Modifier.height(14.dp))
            SecondaryButton("Редактировать профиль", Icons.Filled.Edit, onClick = { editing = true })
        }

        Column(Modifier.offset(y = (-36).dp).padding(horizontal = 16.dp)) {
            LevelCard(onShop = onShop, onAchievements = onAchievements)
            Spacer(Modifier.height(12.dp))
            ProfileStats(library, progress)
            if (Account.user == null) {
                Spacer(Modifier.height(12.dp))
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).clickable(onClick = onAccount).padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    MenuIcon(Icons.AutoMirrored.Filled.Login)
                    Spacer(Modifier.width(14.dp))
                    Column(Modifier.weight(1f)) {
                        Text("Войти или создать аккаунт", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                        Text("Списки и прогресс сохранятся и перенесутся на другие телефоны", color = C.TextMuted, fontSize = 12.sp)
                    }
                    Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
                }
            }
            Spacer(Modifier.height(24.dp))
            Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { AppLogo(emblem = 32.dp, textSize = 17.sp) }
        }
    }

    if (editing) {
        // С аккаунтом никнейм меняется отдельно (он уникален и проверяется на сервере).
        val withAccount = Account.loggedIn
        EditProfileDialog(settings.nickname, settings.bio, nameEditable = !withAccount, onDismiss = { editing = false }) { n, b ->
            settings.updateProfile(if (withAccount) settings.nickname else n, b)
            editing = false
        }
    }
}

@Composable
internal fun MenuGroup(title: String, content: @Composable () -> Unit) {
    Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
        Text(title, color = C.TextMuted, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(start = 6.dp, bottom = 8.dp))
        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface)) { content() }
    }
}

@Composable
internal fun MenuDivider() {
    Box(Modifier.padding(start = 62.dp).fillMaxWidth().height(1.dp).background(C.Stroke))
}

@Composable
internal fun MenuIcon(icon: ImageVector) {
    Box(Modifier.size(34.dp).clip(RoundedCornerShape(10.dp)).background(C.SurfaceHigh), contentAlignment = Alignment.Center) {
        Icon(icon, null, tint = C.TextDim, modifier = Modifier.size(19.dp))
    }
}

@Composable
internal fun MenuRow(icon: ImageVector, title: String, value: String?, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        MenuIcon(icon)
        Spacer(Modifier.width(14.dp))
        Text(title, color = C.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
        if (value != null) Text(value, color = C.TextMuted, fontSize = 13.sp)
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
    }
}

@Composable
private fun EditProfileDialog(name: String, bio: String, nameEditable: Boolean, onDismiss: () -> Unit, onSave: (String, String) -> Unit) {
    var n by remember { mutableStateOf(name) }
    var b by remember { mutableStateOf(bio) }
    val colors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = C.Accent,
        unfocusedBorderColor = C.Stroke,
        focusedLabelColor = C.Accent,
        cursorColor = C.Accent,
        focusedTextColor = C.Text,
        unfocusedTextColor = C.Text,
    )
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = C.Surface,
        title = { Text("Профиль", color = C.Text, fontWeight = FontWeight.Bold) },
        text = {
            Column {
                if (nameEditable) {
                    OutlinedTextField(n, { n = it.take(30) }, label = { Text("Имя") }, singleLine = true, colors = colors)
                    Spacer(Modifier.height(10.dp))
                } else {
                    Text("Никнейм меняется в разделе «Аккаунт»", color = C.TextMuted, fontSize = 12.sp)
                    Spacer(Modifier.height(10.dp))
                }
                OutlinedTextField(b, { b = it.take(80) }, label = { Text("Статус") }, colors = colors)
            }
        },
        confirmButton = { TextButton(onClick = { onSave(n, b) }) { Text("Сохранить", color = C.Accent, fontWeight = FontWeight.Bold) } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Отмена", color = C.TextDim) } },
    )
}

/** Статистика: списки, просмотренные серии и время просмотра. */
@Composable
private fun ProfileStats(library: Library, progress: WatchProgress) {
    val watchedEpisodes = progress.items.values.count { it.watched }
    val hours = progress.items.values.sumOf { it.positionSec.toLong() } / 3600.0
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(C.Surface).padding(vertical = 14.dp)) {
        Row(Modifier.fillMaxWidth()) {
            StatCell("${library.count(ListStatus.WATCHING)}", "Смотрю", Modifier.weight(1f))
            StatCell("${library.count(ListStatus.COMPLETED)}", "Просмотрено", Modifier.weight(1f))
            StatCell("${library.count(ListStatus.PLANNED)}", "В планах", Modifier.weight(1f))
            StatCell("${library.favoriteCount()}", "Любимое", Modifier.weight(1f))
        }
        Box(Modifier.padding(horizontal = 16.dp, vertical = 12.dp).fillMaxWidth().height(1.dp).background(C.Stroke))
        Row(Modifier.fillMaxWidth()) {
            StatCell("$watchedEpisodes", "серий досмотрено", Modifier.weight(1f))
            StatCell(if (hours < 10) "%.1f".format(hours) else "${hours.toInt()}", "часов за просмотром", Modifier.weight(1f))
        }
    }
}

@Composable
private fun StatCell(value: String, label: String, modifier: Modifier = Modifier) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, color = C.Text, fontSize = 20.sp, fontWeight = FontWeight.ExtraBold)
        Text(label, color = C.TextMuted, fontSize = 11.sp, textAlign = TextAlign.Center, maxLines = 1)
    }
}
