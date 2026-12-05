package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.PersonAdd
import androidx.compose.material.icons.filled.PersonRemove
import androidx.compose.material.icons.filled.Schedule
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Account
import com.animedroch.app.data.FriendStatus
import com.animedroch.app.data.Game
import com.animedroch.app.data.PublicProfile
import com.animedroch.app.data.Social
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Друзья: поиск по нику, @юзернейму или ID, заявки, список друзей. */
@Composable
fun FriendsScreen(onClose: () -> Unit) {
    val scope = rememberCoroutineScope()
    val focus = LocalFocusManager.current
    var query by rememberSaveable { mutableStateOf("") }
    var results by remember { mutableStateOf<List<PublicProfile>>(emptyList()) }
    var searching by remember { mutableStateOf(false) }
    var searchError by remember { mutableStateOf<String?>(null) }
    var tab by rememberSaveable { mutableStateOf(0) }
    var opened by remember { mutableStateOf<PublicProfile?>(null) }

    BackHandler { if (opened != null) opened = null else onClose() }
    LaunchedEffect(Unit) { Social.refreshFriends() }
    LaunchedEffect(query) {
        val q = query.trim()
        if (q.length < 2) {
            results = emptyList()
            searchError = null
            return@LaunchedEffect
        }
        delay(450)
        searching = true
        try {
            results = Social.search(q)
            searchError = null
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            searchError = e.message ?: "Поиск недоступен"
        } finally {
            searching = false
        }
    }

    var refreshing by remember { mutableStateOf(false) }
    Box(Modifier.fillMaxSize()) {
        RefreshBox(
            refreshing = refreshing,
            onRefresh = {
                refreshing = true
                scope.launch {
                    runCatching { Social.refreshFriends() }
                    refreshing = false
                }
            },
            modifier = Modifier.fillMaxSize(),
        ) {
        OverlayPage("Друзья", "Найди по нику, @юзернейму или ID · потяни вниз, чтобы обновить", onClose, header = {
            Column(Modifier.padding(horizontal = 16.dp, vertical = 6.dp)) {
                Row(
                    Modifier.fillMaxWidth().height(50.dp).clip(RoundedCornerShape(14.dp)).background(C.Surface)
                        .border(1.dp, C.Stroke, RoundedCornerShape(14.dp)).padding(horizontal = 14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Search, null, tint = C.TextMuted, modifier = Modifier.size(22.dp))
                    Spacer(Modifier.width(10.dp))
                    Box(Modifier.weight(1f)) {
                        if (query.isEmpty()) Text("Ник, @юзернейм или ID", color = C.TextMuted, fontSize = 15.sp)
                        BasicTextField(
                            value = query,
                            onValueChange = { query = it.take(40) },
                            singleLine = true,
                            textStyle = TextStyle(color = C.Text, fontSize = 16.sp),
                            cursorBrush = SolidColor(C.Accent),
                            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                            keyboardActions = KeyboardActions(onSearch = { focus.clearFocus() }),
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                    if (searching) CircularProgressIndicator(color = C.Accent, strokeWidth = 2.dp, modifier = Modifier.size(18.dp))
                    else if (query.isNotEmpty()) IconCircleButton(Icons.Filled.Close, "Очистить", { query = "" }, background = C.SurfaceHigh, size = 30.dp, tint = C.TextDim)
                }
                Account.publicId?.let {
                    Text("Твой ID: $it · юзернейм @${Account.user?.username ?: "—"}", color = C.TextMuted, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp, start = 4.dp))
                }
                if (query.isBlank()) {
                    Spacer(Modifier.height(10.dp))
                    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface).padding(4.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        listOf("Друзья ${Social.accepted.size}", "Заявки ${Social.incoming.size + Social.outgoing.size}").forEachIndexed { i, label ->
                            Box(
                                Modifier.weight(1f).height(38.dp).clip(RoundedCornerShape(11.dp)).background(if (tab == i) C.Accent else Color.Transparent).clickable { tab = i },
                                contentAlignment = Alignment.Center,
                            ) { Text(label, color = if (tab == i) Color.White else C.TextDim, fontSize = 14.sp, fontWeight = FontWeight.SemiBold) }
                        }
                    }
                }
                (searchError ?: Social.error)?.let { Text(it, color = Color(0xFFF87171), fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp)) }
            }
        }) {
            val list = when {
                query.isNotBlank() -> results.map { r -> r.copy(status = Social.statusOf(r.userId)) }
                tab == 0 -> Social.accepted
                else -> Social.incoming + Social.outgoing
            }
            if (list.isEmpty()) {
                item {
                    Text(
                        when {
                            query.isNotBlank() && query.trim().length < 2 -> "Введи хотя бы 2 символа"
                            query.isNotBlank() && !searching -> "Никого не нашли"
                            query.isNotBlank() -> ""
                            tab == 0 -> "Пока нет друзей. Найди их по нику, @юзернейму или ID"
                            else -> "Заявок нет"
                        },
                        color = C.TextMuted, fontSize = 14.sp, textAlign = TextAlign.Center,
                        modifier = Modifier.fillMaxWidth().padding(24.dp),
                    )
                }
            }
            items(list, key = { it.userId }) { p -> ProfileRow(p, onOpen = { opened = p }) }
        }
        }

        opened?.let { p ->
            val fresh = p.copy(status = Social.statusOf(p.userId))
            UserProfileScreen(fresh, onClose = { opened = null })
        }
    }
}

@Composable
private fun ProfileRow(p: PublicProfile, onOpen: () -> Unit) {
    Row(
        Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface)
            .clickable(onClick = onOpen).padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        UserAvatar(p.avatarUrl, 52.dp, frame = Game.frame(p.frame), playVideo = false)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Game.title(p.title)?.let { TitleChip(it, fontSize = 10.sp) }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(p.displayName, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f, fill = false))
                Spacer(Modifier.width(6.dp))
                LevelBadge(p.level)
            }
            Text(listOfNotNull(p.username?.let { "@$it" }, p.publicId?.let { "ID $it" }).joinToString(" · "), color = C.TextMuted, fontSize = 12.sp, maxLines = 1)
            if (p.status == FriendStatus.Friend) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(7.dp).clip(androidx.compose.foundation.shape.CircleShape).background(if (p.online) Color(0xFF22C55E) else C.TextMuted))
                    Spacer(Modifier.width(5.dp))
                    Text(
                        when {
                            p.online && p.watching != null -> "Смотрит: ${p.watching.title}"
                            p.online -> "В сети"
                            else -> lastSeenText(p.lastSeen)
                        },
                        color = if (p.online) Color(0xFF4ADE80) else C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    )
                }
            }
        }
        FriendAction(p, compact = true)
    }
}

/** Кнопка «в друзья» по статусу: добавить / заявка отправлена / принять / удалить. */
@Composable
internal fun FriendAction(p: PublicProfile, compact: Boolean) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var busy by remember(p.userId, p.status) { mutableStateOf(false) }
    fun act(block: suspend () -> Unit) {
        if (busy) return
        busy = true
        scope.launch {
            runCatching { block() }.onFailure { Toast.makeText(context, it.message ?: "Не получилось", Toast.LENGTH_LONG).show() }
            busy = false
        }
    }
    if (busy) {
        CircularProgressIndicator(color = C.Accent, strokeWidth = 2.dp, modifier = Modifier.size(22.dp))
        return
    }
    when (p.status) {
        null -> ActionPill("Добавить", Icons.Filled.PersonAdd, C.Accent, compact) { act { Social.add(p) } }
        FriendStatus.Outgoing -> ActionPill("Заявка отправлена", Icons.Filled.Schedule, C.SurfaceHigh, compact) { act { Social.remove(p) } }
        FriendStatus.Incoming -> Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            ActionPill("Принять", Icons.Filled.Check, C.Accent, compact) { act { Social.accept(p) } }
            ActionPill("Отклонить", Icons.Filled.Close, C.SurfaceHigh, true) { act { Social.remove(p) } }
        }
        FriendStatus.Friend -> ActionPill("Удалить из друзей", Icons.Filled.PersonRemove, C.SurfaceHigh, compact) { act { Social.remove(p) } }
    }
}

@Composable
private fun ActionPill(text: String, icon: androidx.compose.ui.graphics.vector.ImageVector, color: Color, compact: Boolean, onClick: () -> Unit) {
    if (compact) {
        IconCircleButton(icon, text, onClick, background = color, tint = if (color == C.Accent) Color.White else C.TextDim, size = 38.dp)
    } else {
        PrimaryButton(text, icon, onClick = onClick, color = color, contentColor = if (color == C.Accent) Color.White else C.Text, modifier = Modifier.fillMaxWidth())
    }
}
