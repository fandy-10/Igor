package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Block
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.PhotoLibrary
import androidx.compose.material.icons.filled.Storefront
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Account
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Game
import com.animedroch.app.data.ItemKind
import com.animedroch.app.data.ProfileMedia
import com.animedroch.app.data.Settings
import kotlinx.coroutines.launch

/** Редактирование всего профиля: аватарка, баннер (фото / GIF / видео), рамка, титул, ник, статус. */
@Composable
fun EditProfileScreen(settings: Settings, onClose: () -> Unit, onShop: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    BackHandler { onClose() }

    fun upload(uri: android.net.Uri?, kind: String) {
        if (uri == null) return
        scope.launch {
            runCatching { ProfileMedia.upload(context, uri, kind) }
                .onSuccess { Toast.makeText(context, if (kind == "avatar") "Аватарка обновлена" else "Баннер обновлён", Toast.LENGTH_SHORT).show() }
                .onFailure { Toast.makeText(context, it.message ?: "Не удалось загрузить файл", Toast.LENGTH_LONG).show() }
        }
    }

    fun remove(kind: String) {
        scope.launch {
            runCatching { ProfileMedia.remove(kind) }
                .onFailure { Toast.makeText(context, it.message ?: "Не удалось убрать", Toast.LENGTH_LONG).show() }
        }
    }

    val avatarPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { upload(it, "avatar") }
    val bannerPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { upload(it, "banner") }
    val media = PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo)

    var nick by remember { mutableStateOf(Account.user?.nickname ?: settings.nickname) }
    var bio by remember { mutableStateOf(settings.bio) }
    var busy by remember { mutableStateOf(false) }
    var nickError by remember { mutableStateOf<String?>(null) }
    val colors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = C.Accent,
        unfocusedBorderColor = C.Stroke,
        focusedLabelColor = C.Accent,
        unfocusedLabelColor = C.TextMuted,
        cursorColor = C.Accent,
        focusedTextColor = C.Text,
        unfocusedTextColor = C.Text,
    )

    OverlayPage("Редактировать профиль", "Изменения сохраняются в аккаунте", onClose) {
        // Предпросмотр.
        item {
            Box(Modifier.padding(horizontal = 16.dp).fillMaxWidth().height(190.dp).clip(RoundedCornerShape(20.dp))) {
                ProfileMediaView(settings.bannerUrl, Modifier.fillMaxSize()) {
                    Box(Modifier.fillMaxSize().background(Brush.linearGradient(listOf(C.Accent.copy(alpha = 0.45f), C.SurfaceHigh, Color(0xFF1B1530)))))
                }
                Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0f to Color.Transparent, 1f to Color(0xAA0E0E11))))
                Row(Modifier.align(Alignment.BottomStart).padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    UserAvatar(settings.avatarUrl, 76.dp)
                    Spacer(Modifier.width(10.dp))
                    Column {
                        Game.title()?.let { TitleChip(it, fontSize = 11.sp) }
                        Text(Account.user?.nickname ?: settings.nickname, color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
                    }
                }
                ProfileMedia.uploading?.let { kind ->
                    Row(
                        Modifier.align(Alignment.TopEnd).padding(10.dp).clip(RoundedCornerShape(50)).background(C.Scrim).padding(horizontal = 12.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        CircularProgressIndicator(color = C.Accent, strokeWidth = 2.dp, modifier = Modifier.size(14.dp))
                        Spacer(Modifier.width(8.dp))
                        Text(if (kind == "avatar") "Загружаем аватарку…" else "Загружаем баннер…", color = C.Text, fontSize = 12.sp)
                    }
                }
            }
        }

        item {
            EditSection("Аватарка", "Фото, GIF или видео до 50 МБ")
            Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                SecondaryButton("Загрузить", Icons.Filled.PhotoLibrary, onClick = { avatarPicker.launch(media) }, modifier = Modifier.weight(1f))
                if (settings.avatarUrl != null) SecondaryButton("Убрать", Icons.Filled.Delete, onClick = { remove("avatar") }, modifier = Modifier.weight(1f))
            }
            val presets = Game.ownedOf(ItemKind.Avatar)
            Spacer(Modifier.height(10.dp))
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                presets.forEach { p ->
                    val selected = settings.avatarUrl == "preset:${p.id}"
                    Box(
                        Modifier.size(58.dp).clip(CircleShape)
                            .border(2.dp, if (selected) C.Accent else Color.Transparent, CircleShape)
                            .clickable {
                                scope.launch {
                                    runCatching { ProfileMedia.setPreset(p.id) }
                                        .onFailure { Toast.makeText(context, it.message ?: "Не удалось поставить", Toast.LENGTH_LONG).show() }
                                }
                            },
                    ) { PresetAvatar(p, Modifier.fillMaxSize().padding(3.dp).clip(CircleShape)) }
                }
                ShopTile("Ещё аватарки", onShop)
            }
        }

        item {
            EditSection("Баннер", "Фото, GIF или видео до 50 МБ")
            Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                SecondaryButton("Загрузить", Icons.Filled.PhotoLibrary, onClick = { bannerPicker.launch(media) }, modifier = Modifier.weight(1f))
                if (settings.bannerUrl != null) SecondaryButton("Убрать", Icons.Filled.Delete, onClick = { remove("banner") }, modifier = Modifier.weight(1f))
            }
        }

        item {
            EditSection("Рамка аватарки", null)
            Row(
                Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(
                    Modifier.size(58.dp).clip(CircleShape).background(C.Surface)
                        .border(2.dp, if (Game.activeFrame == null) C.Accent else C.Stroke, CircleShape)
                        .clickable { Game.equipFrame(null) },
                    contentAlignment = Alignment.Center,
                ) { Icon(Icons.Filled.Block, "Без рамки", tint = C.TextMuted) }
                Game.ownedOf(ItemKind.Frame).forEach { f ->
                    Box(Modifier.clickable { Game.equipFrame(f.id) }, contentAlignment = Alignment.Center) {
                        UserAvatar(settings.avatarUrl, 58.dp, frame = f, playVideo = false)
                        if (Game.activeFrame == f.id) {
                            Icon(Icons.Filled.CheckCircle, null, tint = C.Accent, modifier = Modifier.size(18.dp).align(Alignment.BottomEnd).background(C.Bg, CircleShape))
                        }
                    }
                }
                ShopTile("Ещё рамки", onShop)
            }
        }

        item {
            EditSection("Титул", "Появляется над ником — его видят друзья")
            Column(Modifier.padding(horizontal = 16.dp)) {
                val titles = Game.ownedOf(ItemKind.Title)
                titles.chunked(2).forEach { row ->
                    Row(Modifier.padding(vertical = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        row.forEach { t ->
                            val selected = Game.activeTitle == t.id
                            Box(
                                Modifier.weight(1f).clip(RoundedCornerShape(14.dp)).background(if (selected) C.SurfaceHigh else C.Surface)
                                    .border(1.dp, if (selected) C.Accent else Color.Transparent, RoundedCornerShape(14.dp))
                                    .clickable { Game.equipTitle(if (selected) null else t.id) }.padding(10.dp),
                                contentAlignment = Alignment.Center,
                            ) { TitleChip(t, fontSize = 12.sp) }
                        }
                        if (row.size == 1) Spacer(Modifier.weight(1f))
                    }
                }
                Text(
                    "Новые титулы — в лавке и за достижения", color = C.Accent, fontSize = 13.sp, fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.padding(top = 6.dp).clip(RoundedCornerShape(8.dp)).clickable(onClick = onShop).padding(4.dp),
                )
            }
        }

        item {
            val left = Account.nicknameCooldownLeft()
            EditSection("Ник", if (left > 0) Account.cooldownText() else "Любой текст, можно менять раз в 7 дней")
            Column(Modifier.padding(horizontal = 16.dp)) {
                OutlinedTextField(
                    nick, { nick = it.take(Account.NICK_MAX); nickError = null },
                    label = { Text("Ник") }, singleLine = true, colors = colors, enabled = left == 0L,
                    isError = nickError != null,
                    modifier = Modifier.fillMaxWidth(),
                )
                nickError?.let { Text(it, color = Color(0xFFF87171), fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp)) }
                Spacer(Modifier.height(8.dp))
                if (left == 0L && nick.trim() != (Account.user?.nickname ?: "")) {
                    PrimaryButton(if (busy) "Сохраняем…" else "Сохранить ник", null, onClick = {
                        if (busy) return@PrimaryButton
                        nickError = Account.nicknameProblem(nick)
                        if (nickError != null) return@PrimaryButton
                        busy = true
                        scope.launch {
                            runCatching { CloudSync.changeNickname(nick) }
                                .onSuccess { Toast.makeText(context, "Ник изменён", Toast.LENGTH_SHORT).show() }
                                .onFailure { nickError = it.message ?: "Не удалось сменить ник" }
                            busy = false
                        }
                    }, modifier = Modifier.fillMaxWidth())
                }
            }
        }

        item {
            EditSection("Статус", null)
            Column(Modifier.padding(horizontal = 16.dp).imePadding()) {
                OutlinedTextField(bio, { bio = it.take(80) }, label = { Text("О себе") }, colors = colors, modifier = Modifier.fillMaxWidth())
                if (bio.trim() != settings.bio) {
                    Spacer(Modifier.height(8.dp))
                    PrimaryButton("Сохранить статус", null, onClick = {
                        settings.updateProfile(settings.nickname, bio)
                        Toast.makeText(context, "Статус сохранён", Toast.LENGTH_SHORT).show()
                    }, modifier = Modifier.fillMaxWidth())
                }
            }
        }

        item {
            EditSection("Аккаунт", null)
            Column(Modifier.padding(horizontal = 16.dp).fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(14.dp)) {
                Text("Юзернейм: @${Account.user?.username ?: "—"}", color = C.Text, fontSize = 14.sp)
                Text("Юзернейм не меняется, по нему можно входить вместо почты", color = C.TextMuted, fontSize = 12.sp)
                Account.publicId?.let {
                    Spacer(Modifier.height(6.dp))
                    Text("ID для друзей: $it", color = C.Text, fontSize = 14.sp)
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun EditSection(title: String, hint: String?) {
    Column(Modifier.padding(start = 22.dp, end = 22.dp, top = 18.dp, bottom = 8.dp)) {
        Text(title, color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.Bold)
        if (hint != null) Text(hint, color = C.TextMuted, fontSize = 12.sp)
    }
}

@Composable
private fun ShopTile(text: String, onClick: () -> Unit) {
    Column(
        Modifier.width(72.dp).clip(RoundedCornerShape(14.dp)).clickable(onClick = onClick).padding(4.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(Modifier.size(50.dp).clip(CircleShape).background(C.Surface), contentAlignment = Alignment.Center) {
            Icon(Icons.Filled.Storefront, null, tint = CoinGold)
        }
        Text(text, color = C.TextMuted, fontSize = 10.sp, maxLines = 1, modifier = Modifier.offset(y = 2.dp))
    }
}
