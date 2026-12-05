package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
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
import androidx.compose.material.icons.filled.Forum
import androidx.compose.material.icons.filled.WorkspacePremium
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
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
import com.animedroch.app.data.Chat
import com.animedroch.app.data.ChatMessage
import com.animedroch.app.data.Game
import com.animedroch.app.data.PublicProfile
import com.animedroch.app.data.Social
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Общий чат: сообщения обновляются раз в 4 секунды, своё сообщение (или любое — разработчику) удаляется долгим нажатием. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ChatScreen(onClose: () -> Unit, onLogin: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val list = rememberLazyListState()
    var text by remember { mutableStateOf("") }
    var opened by remember { mutableStateOf<PublicProfile?>(null) }
    var deleting by remember { mutableStateOf<ChatMessage?>(null) }
    val me = Account.user?.id
    val developer = Social.me?.badge == "developer"
    BackHandler { if (opened != null) opened = null else onClose() }

    LaunchedEffect(Account.loggedIn) {
        if (!Account.loggedIn) return@LaunchedEffect
        Chat.loadLatest()
        while (true) {
            delay(4000)
            Chat.poll()
        }
    }
    // Новое сообщение — прокручиваем вниз, если пользователь и так был внизу.
    val count = Chat.messages.size
    LaunchedEffect(count) {
        if (count == 0) return@LaunchedEffect
        val last = list.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: -1
        if (last < 0 || last >= list.layoutInfo.totalItemsCount - 4) list.animateScrollToItem(count)
    }
    // Долистали до верха — подгружаем более старые.
    LaunchedEffect(list.firstVisibleItemIndex == 0 && count > 0) {
        if (list.firstVisibleItemIndex == 0 && count > 0 && Chat.hasOlder) Chat.older()
    }

    Box(Modifier.fillMaxSize().background(C.Bg)) {
        Column(Modifier.fillMaxSize().imePadding()) {
            Row(
                Modifier.fillMaxWidth().background(C.Surface).statusBarsPadding().padding(horizontal = 12.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose, background = C.SurfaceHigh)
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("Общий чат", color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    Text(
                        Chat.error ?: "Будь вежлив · до ${Chat.MAX_LENGTH} символов",
                        color = if (Chat.error != null) C.Gold else C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    )
                }
                Icon(Icons.Filled.Forum, null, tint = C.Accent, modifier = Modifier.size(24.dp))
            }

            Box(Modifier.weight(1f).fillMaxWidth()) {
                when {
                    !Account.loggedIn -> ChatEmpty("Чат доступен с аккаунтом", "Войти", onLogin)
                    Chat.loading -> CircularProgressIndicator(color = C.Accent, modifier = Modifier.align(Alignment.Center).size(34.dp))
                    Chat.messages.isEmpty() -> ChatEmpty("Тут пока тихо. Напиши первым!", null) {}
                    else -> LazyColumn(
                        state = list,
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 12.dp),
                        verticalArrangement = Arrangement.spacedBy(2.dp),
                    ) {
                        items(Chat.messages, key = { it.id }) { m ->
                            val idx = Chat.messages.indexOf(m)
                            val prev = Chat.messages.getOrNull(idx - 1)
                            val grouped = prev != null && prev.userId == m.userId && m.time - prev.time < 5 * 60_000
                            val mine = m.userId == me
                            MessageBubble(
                                m, mine, grouped,
                                onAuthor = { opened = m.author },
                                onLong = { if (mine || developer) deleting = m },
                            )
                        }
                    }
                }
            }

            if (Account.loggedIn) {
                Row(
                    Modifier.fillMaxWidth().background(C.Surface).navigationBarsPadding().padding(horizontal = 12.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.Bottom,
                ) {
                    Box(
                        Modifier.weight(1f).heightIn(min = 44.dp).clip(RoundedCornerShape(22.dp)).background(C.SurfaceHigh)
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                    ) {
                        if (text.isEmpty()) Text("Сообщение…", color = C.TextMuted, fontSize = 15.sp)
                        BasicTextField(
                            value = text,
                            onValueChange = { if (it.length <= Chat.MAX_LENGTH) text = it },
                            textStyle = TextStyle(color = C.Text, fontSize = 15.sp),
                            cursorBrush = SolidColor(C.Accent),
                            maxLines = 5,
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                    Spacer(Modifier.width(8.dp))
                    val canSend = text.isNotBlank() && !Chat.sending
                    Box(
                        Modifier.size(44.dp).clip(CircleShape)
                            .background(if (canSend) Brush.linearGradient(listOf(C.Accent, Color(0xFFB45CF0))) else Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh)))
                            .clickable(enabled = canSend) {
                                val body = text
                                scope.launch {
                                    val err = Chat.send(body)
                                    if (err == null) text = "" else Toast.makeText(context, err, Toast.LENGTH_SHORT).show()
                                }
                            },
                        contentAlignment = Alignment.Center,
                    ) {
                        if (Chat.sending) CircularProgressIndicator(color = Color.White, strokeWidth = 2.dp, modifier = Modifier.size(18.dp))
                        else Icon(Icons.AutoMirrored.Filled.Send, "Отправить", tint = if (canSend) Color.White else C.TextMuted, modifier = Modifier.size(20.dp))
                    }
                }
            }
        }

        opened?.let { p ->
            UserProfileScreen(p.copy(status = Social.statusOf(p.userId)), onClose = { opened = null })
            LaunchedEffect(p.userId) {
                // В сообщении — только основное; подгружаем полный профиль.
                runCatching { Social.profile(p.userId) }.getOrNull()?.let { full -> if (opened?.userId == full.userId) opened = full }
            }
        }
    }

    deleting?.let { m ->
        AlertDialog(
            onDismissRequest = { deleting = null },
            title = { Text("Удалить сообщение?") },
            text = { Text(m.body, maxLines = 4, overflow = TextOverflow.Ellipsis) },
            confirmButton = {
                TextButton(onClick = {
                    deleting = null
                    scope.launch { Chat.delete(m)?.let { Toast.makeText(context, it, Toast.LENGTH_SHORT).show() } }
                }) { Text("Удалить", color = C.Accent) }
            },
            dismissButton = { TextButton(onClick = { deleting = null }) { Text("Отмена") } },
            containerColor = C.Surface,
        )
    }
}

@Composable
private fun ChatEmpty(text: String, action: String?, onAction: () -> Unit) {
    Column(Modifier.fillMaxSize().padding(32.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        Icon(Icons.Filled.Forum, null, tint = C.TextMuted, modifier = Modifier.size(52.dp))
        Spacer(Modifier.size(10.dp))
        Text(text, color = C.TextDim, fontSize = 15.sp, textAlign = TextAlign.Center)
        if (action != null) {
            Spacer(Modifier.size(14.dp))
            PrimaryButton(action, null, onClick = onAction)
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun MessageBubble(m: ChatMessage, mine: Boolean, grouped: Boolean, onAuthor: () -> Unit, onLong: () -> Unit) {
    val a = m.author
    Row(
        Modifier.fillMaxWidth().padding(top = if (grouped) 2.dp else 10.dp),
        horizontalArrangement = if (mine) Arrangement.End else Arrangement.Start,
        verticalAlignment = Alignment.Top,
    ) {
        if (!mine) {
            Box(Modifier.size(38.dp)) {
                if (!grouped) UserAvatar(a.avatarUrl, 38.dp, Modifier.clickable(onClick = onAuthor), frame = Game.frame(a.frame), playVideo = false)
            }
            Spacer(Modifier.width(8.dp))
        }
        Column(horizontalAlignment = if (mine) Alignment.End else Alignment.Start, modifier = Modifier.widthIn(max = 290.dp)) {
            if (!grouped && !mine) {
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(start = 4.dp, bottom = 3.dp).clickable(onClick = onAuthor)) {
                    Text(a.displayName, color = C.Text, fontSize = 13.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.widthIn(max = 140.dp))
                    if (a.premium) {
                        Spacer(Modifier.width(4.dp))
                        Icon(Icons.Filled.WorkspacePremium, "Премиум", tint = CoinGold, modifier = Modifier.size(14.dp))
                    }
                    Game.title(a.title)?.takeIf { it.id != "newbie" }?.let {
                        Spacer(Modifier.width(6.dp))
                        TitleChip(it, fontSize = 10.sp)
                    }
                    if (a.badge != null) {
                        Spacer(Modifier.width(6.dp))
                        AccountBadge(a.badge, fontSize = 10.sp)
                    }
                }
            }
            val shape = when {
                mine -> RoundedCornerShape(18.dp, if (grouped) 18.dp else 6.dp, 18.dp, 18.dp)
                else -> RoundedCornerShape(if (grouped) 18.dp else 6.dp, 18.dp, 18.dp, 18.dp)
            }
            Column(
                Modifier.clip(shape)
                    .background(if (mine) Brush.linearGradient(listOf(C.Accent, Color(0xFF9B4DE0))) else Brush.linearGradient(listOf(C.Surface, C.Surface)))
                    .then(if (!mine && a.premium) Modifier.border(1.dp, CoinGold.copy(alpha = 0.45f), shape) else Modifier)
                    .combinedClickable(onClick = {}, onLongClick = onLong)
                    .padding(horizontal = 12.dp, vertical = 8.dp),
            ) {
                Text(m.body, color = if (mine) Color.White else C.Text, fontSize = 15.sp, lineHeight = 20.sp)
                Text(
                    timeText(m.time), color = if (mine) Color.White.copy(alpha = 0.7f) else C.TextMuted, fontSize = 10.sp,
                    modifier = Modifier.align(Alignment.End),
                )
            }
        }
    }
}

private fun timeText(ms: Long): String {
    if (ms <= 0) return ""
    val now = System.currentTimeMillis()
    val pattern = if (now - ms < 20 * 3600_000L) "HH:mm" else "d MMM, HH:mm"
    return SimpleDateFormat(pattern, Locale("ru")).format(Date(ms))
}
