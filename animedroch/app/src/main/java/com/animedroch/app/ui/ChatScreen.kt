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
import androidx.compose.material.icons.automirrored.filled.Reply
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Forum
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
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
fun ChatScreen(onClose: () -> Unit, onLogin: () -> Unit, onMessage: (PublicProfile) -> Unit = {}) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val list = rememberLazyListState()
    var text by remember { mutableStateOf("") }
    var opened by remember { mutableStateOf<PublicProfile?>(null) }
    var deleting by remember { mutableStateOf<ChatMessage?>(null) }
    var actions by remember { mutableStateOf<ChatMessage?>(null) }
    var replyTo by remember { mutableStateOf<ChatMessage?>(null) }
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
                                onLong = { actions = m },
                                onReact = { emoji -> scope.launch { Chat.react(m, emoji) } },
                            )
                        }
                    }
                }
            }

            if (Account.loggedIn) {
              Column(Modifier.fillMaxWidth().background(C.Surface).navigationBarsPadding()) {
                replyTo?.let { r ->
                    Row(
                        Modifier.fillMaxWidth().padding(start = 12.dp, end = 12.dp, top = 8.dp)
                            .clip(RoundedCornerShape(12.dp)).background(C.SurfaceHigh).padding(horizontal = 10.dp, vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Box(Modifier.width(3.dp).size(width = 3.dp, height = 32.dp).clip(RoundedCornerShape(50)).background(C.Accent))
                        Spacer(Modifier.width(10.dp))
                        Column(Modifier.weight(1f)) {
                            Text("Ответ ${r.author.displayName}", color = C.Accent, fontSize = 12.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(r.body, color = C.TextDim, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                        Box(Modifier.size(28.dp).clip(CircleShape).clickable { replyTo = null }, contentAlignment = Alignment.Center) {
                            Icon(Icons.Filled.Close, "Отменить", tint = C.TextMuted, modifier = Modifier.size(18.dp))
                        }
                    }
                }
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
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
                                val rid = replyTo?.id
                                scope.launch {
                                    val err = Chat.send(body, rid)
                                    if (err == null) { text = ""; replyTo = null } else Toast.makeText(context, err, Toast.LENGTH_SHORT).show()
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
        }

        opened?.let { p ->
            UserProfileScreen(p.copy(status = Social.statusOf(p.userId)), onClose = { opened = null }, onMessage = { opened = null; onMessage(it) })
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

    actions?.let { m ->
        MessageActionsSheet(
            m,
            canDelete = m.userId == me || developer,
            onReact = { emoji -> actions = null; scope.launch { Chat.react(m, emoji) } },
            onReply = { actions = null; replyTo = m },
            onDelete = { actions = null; deleting = m },
            onDismiss = { actions = null },
        )
    }
}

/** Меню действий над сообщением: реакции, ответить, удалить. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MessageActionsSheet(
    m: ChatMessage,
    canDelete: Boolean,
    onReact: (String) -> Unit,
    onReply: () -> Unit,
    onDelete: () -> Unit,
    onDismiss: () -> Unit,
) {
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
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.SurfaceHigh).padding(6.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Chat.EMOJIS.forEach { e ->
                    val mine = m.reactions.any { it.emoji == e && it.mine }
                    Box(
                        Modifier.size(44.dp).clip(CircleShape)
                            .then(if (mine) Modifier.background(C.Accent.copy(alpha = 0.28f)) else Modifier)
                            .clickable { onReact(e) },
                        contentAlignment = Alignment.Center,
                    ) { Text(e, fontSize = 22.sp) }
                }
            }
            Spacer(Modifier.size(10.dp))
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).clickable(onClick = onReply).padding(horizontal = 12.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(Icons.AutoMirrored.Filled.Reply, null, tint = C.Accent, modifier = Modifier.size(22.dp))
                Spacer(Modifier.width(14.dp))
                Text("Ответить", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
            }
            if (canDelete) {
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).clickable(onClick = onDelete).padding(horizontal = 12.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Delete, null, tint = Color(0xFFF87171), modifier = Modifier.size(22.dp))
                    Spacer(Modifier.width(14.dp))
                    Text("Удалить", color = Color(0xFFF87171), fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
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
private fun MessageBubble(m: ChatMessage, mine: Boolean, grouped: Boolean, onAuthor: () -> Unit, onLong: () -> Unit, onReact: (String) -> Unit) {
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
                        Icon(Icons.Filled.Bolt, "Премиум", tint = Color(0xFF9FB4FF), modifier = Modifier.size(14.dp))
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
                m.replyTo?.let { r ->
                    Row(
                        Modifier.padding(bottom = 6.dp).clip(RoundedCornerShape(8.dp))
                            .background(if (mine) Color.White.copy(alpha = 0.18f) else C.SurfaceHigh)
                            .padding(horizontal = 8.dp, vertical = 5.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Box(Modifier.size(width = 2.dp, height = 28.dp).clip(RoundedCornerShape(50)).background(if (mine) Color.White else C.Accent))
                        Spacer(Modifier.width(7.dp))
                        Column(Modifier.widthIn(max = 230.dp)) {
                            Text(r.authorName, color = if (mine) Color.White else C.Accent, fontSize = 11.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(r.body, color = if (mine) Color.White.copy(alpha = 0.85f) else C.TextDim, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
                Text(m.body, color = if (mine) Color.White else C.Text, fontSize = 15.sp, lineHeight = 20.sp)
                Text(
                    timeText(m.time), color = if (mine) Color.White.copy(alpha = 0.7f) else C.TextMuted, fontSize = 10.sp,
                    modifier = Modifier.align(Alignment.End),
                )
            }
            if (m.reactions.isNotEmpty()) {
                Spacer(Modifier.size(4.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    m.reactions.forEach { r ->
                        Row(
                            Modifier.clip(RoundedCornerShape(50))
                                .background(if (r.mine) C.Accent.copy(alpha = 0.28f) else C.SurfaceHigh)
                                .then(if (r.mine) Modifier.border(1.dp, C.Accent.copy(alpha = 0.6f), RoundedCornerShape(50)) else Modifier)
                                .clickable { onReact(r.emoji) }
                                .padding(horizontal = 7.dp, vertical = 3.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text(r.emoji, fontSize = 12.sp)
                            Spacer(Modifier.width(3.dp))
                            Text("${r.count}", color = if (r.mine) C.Text else C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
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
