package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.ChatBubbleOutline
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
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
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Account
import com.animedroch.app.data.Dm
import com.animedroch.app.data.DmThread
import com.animedroch.app.data.Game
import com.animedroch.app.data.PublicProfile
import com.animedroch.app.data.Social
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Личные сообщения: список диалогов и открытая переписка. */
@Composable
fun MessagesScreen(initialPeer: PublicProfile?, onClose: () -> Unit, onOpenProfile: (PublicProfile) -> Unit, onLogin: () -> Unit) {
    var openPeer by remember { mutableStateOf(initialPeer) }
    var picking by remember { mutableStateOf(false) }
    BackHandler { if (openPeer != null) { openPeer = null; Dm.close() } else onClose() }

    LaunchedEffect(initialPeer) { if (initialPeer != null) openPeer = initialPeer }
    LaunchedEffect(Account.loggedIn) {
        if (Account.loggedIn) Dm.loadThreads()
    }

    if (openPeer == null) {
        Box(Modifier.fillMaxSize().background(C.Bg)) {
            Column(Modifier.fillMaxSize()) {
                Row(
                    Modifier.fillMaxWidth().background(C.Surface).statusBarsPadding().padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose, background = C.SurfaceHigh)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text("Личные сообщения", color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                        Text(Dm.error ?: "Переписка один на один", color = if (Dm.error != null) C.Gold else C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    if (Account.loggedIn) IconCircleButton(Icons.Filled.Edit, "Новое сообщение", { picking = true }, background = C.SurfaceHigh, size = 40.dp)
                }
                Box(Modifier.weight(1f).fillMaxWidth()) {
                    when {
                        !Account.loggedIn -> DmEmpty("Личные сообщения доступны с аккаунтом", "Войти", onLogin)
                        Dm.loading && Dm.threads.isEmpty() -> CircularProgressIndicator(color = C.Accent, modifier = Modifier.align(Alignment.Center).size(34.dp))
                        Dm.threads.isEmpty() -> DmEmpty("Пока нет переписок. Начни первую — напиши другу.", "Написать", { picking = true })
                        else -> LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(vertical = 8.dp)) {
                            items(Dm.threads, key = { it.peer.userId }) { t ->
                                ThreadRow(t) { openPeer = t.peer }
                            }
                        }
                    }
                }
            }
        }
    } else {
        DmConversation(openPeer!!, onBack = { openPeer = null; Dm.close() }, onOpenProfile = onOpenProfile)
    }

    if (picking) {
        FriendPickerSheet(onDismiss = { picking = false }) { p ->
            picking = false
            openPeer = p
        }
    }
}

@Composable
private fun ThreadRow(t: DmThread, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        UserAvatar(t.peer.avatarUrl, 50.dp, frame = Game.frame(t.peer.frame), playVideo = false)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(t.peer.displayName, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(
                (if (t.lastMine) "Вы: " else "") + t.lastBody,
                color = if (t.unread > 0) C.Text else C.TextMuted, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
        }
        Spacer(Modifier.width(8.dp))
        Column(horizontalAlignment = Alignment.End) {
            Text(dmTime(t.lastTime), color = C.TextMuted, fontSize = 11.sp)
            if (t.unread > 0) {
                Spacer(Modifier.size(4.dp))
                Text(
                    if (t.unread > 9) "9+" else "${t.unread}", color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.Bold,
                    modifier = Modifier.clip(CircleShape).background(C.Accent).padding(horizontal = 6.dp, vertical = 1.dp),
                )
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun DmConversation(peer: PublicProfile, onBack: () -> Unit, onOpenProfile: (PublicProfile) -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val list = rememberLazyListState()
    var text by remember { mutableStateOf("") }
    val me = Account.user?.id

    LaunchedEffect(peer.userId) {
        Dm.open(peer)
        while (true) {
            delay(4000)
            Dm.pollConversation()
        }
    }
    val count = Dm.messages.size
    LaunchedEffect(count) {
        if (count > 0) list.animateScrollToItem(count)
    }

    Box(Modifier.fillMaxSize().background(C.Bg)) {
        Column(Modifier.fillMaxSize().imePadding()) {
            Row(
                Modifier.fillMaxWidth().background(C.Surface).statusBarsPadding().padding(horizontal = 12.dp, vertical = 10.dp)
                    .clickable { onOpenProfile(peer) },
                verticalAlignment = Alignment.CenterVertically,
            ) {
                IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onBack, background = C.SurfaceHigh)
                Spacer(Modifier.width(12.dp))
                UserAvatar(peer.avatarUrl, 40.dp, frame = Game.frame(peer.frame), playVideo = false)
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f)) {
                    Text(peer.displayName, color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    Text("Уровень ${peer.level}", color = C.TextMuted, fontSize = 12.sp)
                }
            }

            Box(Modifier.weight(1f).fillMaxWidth()) {
                when {
                    Dm.loading && Dm.messages.isEmpty() -> CircularProgressIndicator(color = C.Accent, modifier = Modifier.align(Alignment.Center).size(34.dp))
                    Dm.messages.isEmpty() -> DmEmpty("Напиши первое сообщение ${peer.displayName}", null) {}
                    else -> LazyColumn(
                        state = list,
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 12.dp),
                        verticalArrangement = Arrangement.spacedBy(3.dp),
                    ) {
                        items(Dm.messages, key = { it.id }) { m ->
                            val mine = m.mine || m.id < 0
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = if (mine) Arrangement.End else Arrangement.Start) {
                                val shape = if (mine) RoundedCornerShape(18.dp, 6.dp, 18.dp, 18.dp) else RoundedCornerShape(6.dp, 18.dp, 18.dp, 18.dp)
                                Column(
                                    Modifier.widthIn(max = 290.dp).clip(shape)
                                        .background(if (mine) Brush.linearGradient(listOf(C.Accent, Color(0xFF9B4DE0))) else Brush.linearGradient(listOf(C.Surface, C.Surface)))
                                        .padding(horizontal = 12.dp, vertical = 8.dp),
                                ) {
                                    Text(m.body, color = if (mine) Color.White else C.Text, fontSize = 15.sp, lineHeight = 20.sp)
                                    Text(dmTime(m.time), color = if (mine) Color.White.copy(alpha = 0.7f) else C.TextMuted, fontSize = 10.sp, modifier = Modifier.align(Alignment.End))
                                }
                            }
                        }
                    }
                }
            }

            Row(
                Modifier.fillMaxWidth().background(C.Surface).navigationBarsPadding().padding(horizontal = 12.dp, vertical = 8.dp),
                verticalAlignment = Alignment.Bottom,
            ) {
                Box(
                    Modifier.weight(1f).heightIn(min = 44.dp).clip(RoundedCornerShape(22.dp)).background(C.SurfaceHigh).padding(horizontal = 16.dp, vertical = 12.dp),
                ) {
                    if (text.isEmpty()) Text("Сообщение…", color = C.TextMuted, fontSize = 15.sp)
                    BasicTextField(
                        value = text,
                        onValueChange = { if (it.length <= Dm.MAX_LENGTH) text = it },
                        textStyle = TextStyle(color = C.Text, fontSize = 15.sp),
                        cursorBrush = SolidColor(C.Accent),
                        maxLines = 5,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
                Spacer(Modifier.width(8.dp))
                val canSend = text.isNotBlank() && !Dm.sending
                Box(
                    Modifier.size(44.dp).clip(CircleShape)
                        .background(if (canSend) Brush.linearGradient(listOf(C.Accent, Color(0xFFB45CF0))) else Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh)))
                        .clickable(enabled = canSend) {
                            val body = text
                            scope.launch {
                                val err = Dm.send(body)
                                if (err == null) text = "" else Toast.makeText(context, err, Toast.LENGTH_SHORT).show()
                            }
                        },
                    contentAlignment = Alignment.Center,
                ) {
                    if (Dm.sending) CircularProgressIndicator(color = Color.White, strokeWidth = 2.dp, modifier = Modifier.size(18.dp))
                    else Icon(Icons.AutoMirrored.Filled.Send, "Отправить", tint = if (canSend) Color.White else C.TextMuted, modifier = Modifier.size(20.dp))
                }
            }
        }
    }
}

/** Выбор друга для новой переписки. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun FriendPickerSheet(onDismiss: () -> Unit, onPick: (PublicProfile) -> Unit) {
    val state = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = state,
        containerColor = C.Surface,
        dragHandle = {
            Box(Modifier.padding(top = 10.dp, bottom = 6.dp).size(width = 40.dp, height = 4.dp).clip(RoundedCornerShape(50)).background(C.Stroke))
        },
    ) {
        Column(Modifier.padding(horizontal = 16.dp).padding(bottom = 28.dp)) {
            Text("Новое сообщение", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(start = 4.dp, bottom = 10.dp))
            if (Social.accepted.isEmpty()) {
                Text("Сначала добавь друзей — им можно писать в личные сообщения.", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 4.dp, vertical = 8.dp))
            } else {
                Social.accepted.forEach { f ->
                    Row(
                        Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).clickable { onPick(f) }.padding(horizontal = 8.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        UserAvatar(f.avatarUrl, 44.dp, frame = Game.frame(f.frame), playVideo = false)
                        Spacer(Modifier.width(12.dp))
                        Text(f.displayName, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }
        }
    }
}

@Composable
private fun DmEmpty(text: String, action: String?, onAction: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(32.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        Icon(Icons.Filled.ChatBubbleOutline, null, tint = C.TextMuted, modifier = Modifier.size(52.dp))
        Spacer(Modifier.size(10.dp))
        Text(text, color = C.TextDim, fontSize = 15.sp, textAlign = TextAlign.Center)
        if (action != null) {
            Spacer(Modifier.size(14.dp))
            PrimaryButton(action, null, onClick = onAction)
        }
    }
}

private fun dmTime(ms: Long): String {
    if (ms <= 0) return ""
    val now = System.currentTimeMillis()
    val pattern = if (now - ms < 20 * 3600_000L) "HH:mm" else "d MMM, HH:mm"
    return SimpleDateFormat(pattern, Locale("ru")).format(Date(ms))
}
