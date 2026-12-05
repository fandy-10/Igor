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
import com.animedroch.app.data.Settings
import kotlinx.coroutines.launch
import java.io.File

/** Профиль: баннер, аватар, имя и настройки. Списки — на отдельном экране «Списки». */
@Composable
fun ProfileScreen(settings: Settings, onEditTabs: () -> Unit, onAccount: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var editing by remember { mutableStateOf(false) }
    var confirmLogout by remember { mutableStateOf(false) }
    var confirmDelete by remember { mutableStateOf(false) }
    var editNickname by remember { mutableStateOf(false) }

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
            Text(settings.nickname, color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
            if (settings.bio.isNotBlank()) {
                Text(settings.bio, color = C.TextDim, fontSize = 14.sp, textAlign = TextAlign.Center, modifier = Modifier.padding(horizontal = 32.dp))
            }
            Spacer(Modifier.height(14.dp))
            SecondaryButton("Редактировать профиль", Icons.Filled.Edit, onClick = { editing = true })
        }

        Column(Modifier.offset(y = (-36).dp)) {
            Group("Аккаунт") {
                val user = Account.user
                if (user == null) {
                    MenuRow(Icons.AutoMirrored.Filled.Login, "Войти или создать аккаунт", null, onAccount)
                    Text(
                        "Списки и прогресс просмотра будут сохраняться в аккаунте и переноситься на другие телефоны",
                        color = C.TextMuted, fontSize = 12.sp,
                        modifier = Modifier.padding(start = 62.dp, end = 14.dp, bottom = 12.dp),
                    )
                } else {
                    MenuRow(Icons.Filled.AccountCircle, user.email, null, onClick = {})
                    Divider()
                    MenuRow(Icons.Filled.Badge, "Никнейм", user.nickname ?: "Задать") { editNickname = true }
                    Divider()
                    val syncText = when {
                        CloudSync.syncing -> "Синхронизация…"
                        CloudSync.error != null -> "Ошибка"
                        CloudSync.lastSync != null -> "Готово, " + java.text.SimpleDateFormat("HH:mm", java.util.Locale.getDefault()).format(java.util.Date(CloudSync.lastSync!!))
                        else -> "Синхронизировать"
                    }
                    MenuRow(Icons.Filled.Sync, "Синхронизация", syncText) { CloudSync.syncNow() }
                    CloudSync.error?.let {
                        Text(it, color = Color(0xFFF87171), fontSize = 12.sp, modifier = Modifier.padding(start = 62.dp, end = 14.dp, bottom = 10.dp))
                    }
                    Divider()
                    MenuRow(Icons.AutoMirrored.Filled.Logout, "Выйти из аккаунта", null) { confirmLogout = true }
                    Divider()
                    MenuRow(Icons.Filled.PersonRemove, "Удалить аккаунт", null) { confirmDelete = true }
                }
            }
            Group("Оформление") {
                MenuRow(Icons.Filled.SwapHoriz, "Порядок кнопок меню", null, onEditTabs)
                Divider()
                MenuRow(Icons.Filled.Wallpaper, "Баннер профиля", if (settings.bannerPath == null) "Загрузить" else "Сменить", pickBanner)
                Divider()
                MenuRow(Icons.Filled.PhotoCamera, "Аватар", if (settings.avatarPath == null) "Загрузить" else "Сменить", pickAvatar)
                if (settings.avatarPath != null) {
                    Divider()
                    MenuRow(Icons.Filled.Delete, "Вернуть стандартный аватар", null) { settings.removeImage("avatar") }
                }
            }
            Group("Уведомления") {
                Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                    MenuIcon(Icons.Filled.Notifications)
                    Spacer(Modifier.width(14.dp))
                    Text("О новых сериях", color = C.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
                    Switch(
                        checked = settings.notifications,
                        onCheckedChange = { settings.updateNotifications(it) },
                        colors = SwitchDefaults.colors(
                            checkedThumbColor = Color.White,
                            checkedTrackColor = C.Accent,
                            uncheckedThumbColor = C.TextMuted,
                            uncheckedTrackColor = C.SurfaceHigh,
                            uncheckedBorderColor = C.Stroke,
                        ),
                    )
                }
            }
            Group("О приложении") {
                val version = remember {
                    runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }.getOrNull() ?: "—"
                }
                MenuRow(Icons.Filled.Info, "Версия", version, onClick = {})
                Divider()
                MenuRow(Icons.Filled.VideoLibrary, "В каталоге", "${Catalog.all.size} тайтлов", onClick = {})
            }
            Spacer(Modifier.height(24.dp))
            Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { AppLogo(emblem = 32.dp, textSize = 17.sp) }
        }
    }

    if (confirmLogout) {
        AlertDialog(
            onDismissRequest = { confirmLogout = false },
            containerColor = C.Surface,
            title = { Text("Выйти из аккаунта?", color = C.Text, fontWeight = FontWeight.Bold) },
            text = { Text("Списки и прогресс останутся на телефоне и в аккаунте.", color = C.TextDim) },
            confirmButton = {
                TextButton(onClick = {
                    confirmLogout = false
                    scope.launch {
                        CloudSync.reset()
                        Account.signOut()
                    }
                }) { Text("Выйти", color = C.Accent, fontWeight = FontWeight.Bold) }
            },
            dismissButton = { TextButton(onClick = { confirmLogout = false }) { Text("Отмена", color = C.TextDim) } },
        )
    }

    if (confirmDelete) {
        AlertDialog(
            onDismissRequest = { confirmDelete = false },
            containerColor = C.Surface,
            title = { Text("Удалить аккаунт?", color = C.Text, fontWeight = FontWeight.Bold) },
            text = { Text("Аккаунт и сохранённые в нём данные будут удалены с сервера навсегда. На телефоне списки останутся.", color = C.TextDim) },
            confirmButton = {
                TextButton(onClick = {
                    confirmDelete = false
                    scope.launch {
                        CloudSync.reset()
                        runCatching { Account.deleteAccount() }
                            .onSuccess { Toast.makeText(context, "Аккаунт удалён", Toast.LENGTH_SHORT).show() }
                            .onFailure { Toast.makeText(context, it.message ?: "Не удалось удалить аккаунт", Toast.LENGTH_LONG).show() }
                    }
                }) { Text("Удалить", color = Color(0xFFF87171), fontWeight = FontWeight.Bold) }
            },
            dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("Отмена", color = C.TextDim) } },
        )
    }

    if (editNickname) {
        NicknameDialog(initial = Account.user?.nickname ?: "", required = false, onDismiss = { editNickname = false })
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
private fun Group(title: String, content: @Composable () -> Unit) {
    Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
        Text(title, color = C.TextMuted, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(start = 6.dp, bottom = 8.dp))
        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface)) { content() }
    }
}

@Composable
private fun Divider() {
    Box(Modifier.padding(start = 62.dp).fillMaxWidth().height(1.dp).background(C.Stroke))
}

@Composable
private fun MenuIcon(icon: ImageVector) {
    Box(Modifier.size(34.dp).clip(RoundedCornerShape(10.dp)).background(C.SurfaceHigh), contentAlignment = Alignment.Center) {
        Icon(icon, null, tint = C.TextDim, modifier = Modifier.size(19.dp))
    }
}

@Composable
private fun MenuRow(icon: ImageVector, title: String, value: String?, onClick: () -> Unit) {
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
