package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.filled.Login
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material.icons.filled.CardGiftcard
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Storefront
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.FastForward
import androidx.compose.material.icons.filled.HighQuality
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.PersonRemove
import androidx.compose.material.icons.filled.PhotoCamera
import androidx.compose.material.icons.filled.PictureInPictureAlt
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.Speed
import androidx.compose.material.icons.filled.SwapHoriz
import androidx.compose.material.icons.filled.Sync
import androidx.compose.material.icons.filled.TouchApp
import androidx.compose.material.icons.filled.VideoLibrary
import androidx.compose.material.icons.filled.Wallpaper
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Account
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Game
import com.animedroch.app.data.PlayerSettings
import com.animedroch.app.data.Settings
import com.animedroch.app.data.StreamQuality
import kotlinx.coroutines.launch

/** «Меню» (кнопка по центру нижней панели): аккаунт, плеер, оформление, уведомления, о приложении. */
@Composable
fun MenuScreen(
    settings: Settings,
    onAccount: () -> Unit,
    onEditTabs: () -> Unit,
    onShop: () -> Unit,
    onAchievements: () -> Unit,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var confirmLogout by remember { mutableStateOf(false) }
    var confirmDelete by remember { mutableStateOf(false) }
    var editNickname by remember { mutableStateOf(false) }
    var quality by remember { mutableIntStateOf(StreamQuality.preferred) }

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

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).statusBarsPadding().padding(bottom = 110.dp)) {
        ScreenTitle("Меню", "Настройки приложения и аккаунта", Modifier.padding(horizontal = 20.dp, vertical = 12.dp))

        // Карточка аккаунта.
        val user = Account.user
        Row(
            Modifier
                .padding(horizontal = 16.dp, vertical = 4.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(18.dp))
                .background(C.Surface)
                .then(if (user == null) Modifier.clickable(onClick = onAccount) else Modifier)
                .padding(14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            UserAvatar(settings.avatarPath, 52.dp)
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                if (user == null) {
                    Text("Войти или создать аккаунт", color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                    Text("Синхронизация списков и прогресса", color = C.TextMuted, fontSize = 12.sp)
                } else {
                    Game.prefix(Game.activePrefix)?.let { p ->
                        PrefixChip(p, fontSize = 11.sp)
                        Spacer(Modifier.height(4.dp))
                    }
                    Text(user.nickname ?: settings.nickname, color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    Text(user.email, color = C.TextMuted, fontSize = 12.sp, maxLines = 1)
                    if (Account.badge != null) {
                        Spacer(Modifier.height(6.dp))
                        AccountBadge(Account.badge, fontSize = 12.sp)
                    }
                }
            }
            if (user == null) Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
            else Column(horizontalAlignment = Alignment.End) {
                Text("${Game.level} ур.", color = C.Accent, fontSize = 14.sp, fontWeight = FontWeight.ExtraBold)
                TokenAmount(Game.tokens, fontSize = 13.sp)
            }
        }

        MenuGroup("Прогресс") {
            MenuRow(Icons.Filled.Star, "Уровень ${Game.level} · ${Game.rank()}", "${Game.levelXp}/${Game.xpToNext(Game.level)} XP", onAchievements)
            MenuDivider()
            MenuRow(Icons.Filled.Storefront, "Магазин префиксов", formatTokens(Game.tokens) + " ток.", onShop)
            MenuDivider()
            MenuRow(Icons.Filled.EmojiEvents, "Достижения", "${Game.achievements.size}/${Game.ACHIEVEMENTS.size}", onAchievements)
            if (Game.dailyAvailable) {
                MenuDivider()
                MenuRow(Icons.Filled.CardGiftcard, "Ежедневная награда", "+${Game.nextDailyReward()}") { Game.claimDaily() }
            }
        }

        if (user == null) {
            MenuGroup("Аккаунт") {
                MenuRow(Icons.AutoMirrored.Filled.Login, "Войти или создать аккаунт", null, onAccount)
            }
        } else {
            MenuGroup("Аккаунт") {
                MenuRow(Icons.Filled.Badge, "Никнейм", user.nickname ?: "Задать") { editNickname = true }
                MenuDivider()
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
                MenuDivider()
                MenuRow(Icons.AutoMirrored.Filled.Logout, "Выйти из аккаунта", null) { confirmLogout = true }
                MenuDivider()
                MenuRow(Icons.Filled.PersonRemove, "Удалить аккаунт", null) { confirmDelete = true }
            }
        }

        MenuGroup("Плеер") {
            ChoiceRow(Icons.Filled.HighQuality, "Качество по умолчанию") {
                StreamQuality.ALL.forEach { q ->
                    SelectChip("${q}p", selected = quality == q) {
                        quality = q
                        StreamQuality.preferred = q
                    }
                }
            }
            MenuDivider()
            ChoiceRow(Icons.Filled.TouchApp, "Перемотка двойным тапом") {
                PlayerSettings.SEEK_STEPS.forEach { s ->
                    SelectChip("$s с", selected = PlayerSettings.seekStep == s) { PlayerSettings.updateSeekStep(s) }
                }
            }
            MenuDivider()
            SettingSwitchRow("Следующая серия автоматически", PlayerSettings.autoNext, Icons.Filled.SkipNext) { PlayerSettings.updateAutoNext(it) }
            MenuDivider()
            SettingSwitchRow("Пропускать опенинг", PlayerSettings.autoSkipOpening, Icons.Filled.FastForward) { PlayerSettings.updateAutoSkipOpening(it) }
            MenuDivider()
            SettingSwitchRow("Пропускать эндинг", PlayerSettings.autoSkipEnding, Icons.Filled.SkipNext) { PlayerSettings.updateAutoSkipEnding(it) }
            MenuDivider()
            SettingSwitchRow("Запоминать скорость", PlayerSettings.rememberSpeed, Icons.Filled.Speed) { PlayerSettings.updateRememberSpeed(it) }
            MenuDivider()
            SettingSwitchRow("«Картинка в картинке» при сворачивании", PlayerSettings.autoPip, Icons.Filled.PictureInPictureAlt) { PlayerSettings.updateAutoPip(it) }
        }

        MenuGroup("Оформление") {
            MenuRow(Icons.Filled.SwapHoriz, "Порядок кнопок меню", null, onEditTabs)
            MenuDivider()
            MenuRow(Icons.Filled.Wallpaper, "Баннер профиля", if (settings.bannerPath == null) "Загрузить" else "Сменить") {
                bannerPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
            }
            if (settings.bannerPath != null) {
                MenuDivider()
                MenuRow(Icons.Filled.Delete, "Убрать баннер", null) { settings.removeImage("banner") }
            }
            MenuDivider()
            MenuRow(Icons.Filled.PhotoCamera, "Аватар", if (settings.avatarPath == null) "Загрузить" else "Сменить") {
                avatarPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
            }
            if (settings.avatarPath != null) {
                MenuDivider()
                MenuRow(Icons.Filled.Delete, "Вернуть стандартный аватар", null) { settings.removeImage("avatar") }
            }
        }

        MenuGroup("Уведомления") {
            SettingSwitchRow("О новых сериях", settings.notifications, Icons.Filled.Notifications) { settings.updateNotifications(it) }
        }

        MenuGroup("О приложении") {
            val version = remember {
                runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }.getOrNull() ?: "—"
            }
            MenuRow(Icons.Filled.Info, "Версия", version, onClick = {})
            MenuDivider()
            MenuRow(Icons.Filled.VideoLibrary, "В каталоге", "${Catalog.all.size} тайтлов", onClick = {})
        }
        Spacer(Modifier.height(24.dp))
        Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { AppLogo(emblem = 32.dp, textSize = 17.sp) }
    }

    if (editNickname) {
        NicknameDialog(initial = Account.user?.nickname ?: "", required = false, onDismiss = { editNickname = false })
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
}

/** Строка настройки с переключателем. */
@Composable
fun SettingSwitchRow(title: String, checked: Boolean, icon: ImageVector? = null, onChange: (Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable { onChange(!checked) }.padding(horizontal = if (icon != null) 14.dp else 0.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon != null) {
            MenuIcon(icon)
            Spacer(Modifier.width(14.dp))
        }
        Text(title, color = C.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
        Switch(
            checked = checked,
            onCheckedChange = onChange,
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

@Composable
private fun ChoiceRow(icon: ImageVector, title: String, chips: @Composable () -> Unit) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            MenuIcon(icon)
            Spacer(Modifier.width(14.dp))
            Text(title, color = C.Text, fontSize = 15.sp)
        }
        Spacer(Modifier.height(10.dp))
        Row(
            Modifier.padding(start = 48.dp).horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) { chips() }
    }
}
