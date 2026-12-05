package com.animedroch.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.TrendingUp
import androidx.compose.material.icons.filled.CardGiftcard
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.NotificationsNone
import androidx.compose.material.icons.filled.People
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.AppNotice
import com.animedroch.app.data.Account
import com.animedroch.app.data.Game
import com.animedroch.app.data.Notifications
import com.animedroch.app.data.PublicProfile
import com.animedroch.app.data.Social
import kotlinx.coroutines.launch

/** Уведомления: заявки в друзья (принять / отклонить), принятые заявки, уровни, достижения, награды. */
@Composable
fun NotificationsScreen(onClose: () -> Unit, onMessage: (PublicProfile) -> Unit = {}) {
    val scope = rememberCoroutineScope()
    val context = androidx.compose.ui.platform.LocalContext.current
    var opened by remember { mutableStateOf<PublicProfile?>(null) }
    var refreshing by remember { mutableStateOf(false) }
    // Что было новым на момент открытия — подсвечиваем, а счётчик сразу обнуляем.
    val since = remember { Notifications.lastOpened }
    DisposableEffect(Unit) {
        Notifications.markRead()
        onDispose { Notifications.markRead() }
    }
    BackHandler { if (opened != null) opened = null else onClose() }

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
            val list = Notifications.all
            OverlayPage(
                "Уведомления", "Потяни вниз, чтобы обновить", onClose,
                trailing = {
                    if (list.any { it.profile == null }) {
                        Text(
                            "Очистить", color = C.TextDim, fontSize = 13.sp,
                            modifier = Modifier.clip(RoundedCornerShape(50)).background(C.Surface).clickable { Notifications.clearHistory() }
                                .padding(horizontal = 12.dp, vertical = 7.dp),
                        )
                    }
                },
            ) {
                if (!Account.loggedIn) {
                    item { Empty("Войди в аккаунт, чтобы получать заявки в друзья и награды") }
                } else if (list.isEmpty()) {
                    item { Empty("Пока ничего нет. Здесь появятся заявки в друзья, новые уровни и достижения") }
                } else {
                    val sections = listOf(
                        Section("Друзья", Icons.Filled.People, Color(0xFF38BDF8), list.filter { it.kind == AppNotice.Kind.FriendRequest || it.kind == AppNotice.Kind.FriendAccepted }),
                        Section("Уровни и достижения", Icons.AutoMirrored.Filled.TrendingUp, C.Accent, list.filter { it.kind == AppNotice.Kind.Level || it.kind == AppNotice.Kind.Achievement }),
                        Section("Награды и покупки", Icons.Filled.CardGiftcard, CoinGold, list.filter { it.kind == AppNotice.Kind.Reward || it.kind == AppNotice.Kind.Item }),
                        Section("Приложение", Icons.Filled.SystemUpdate, Color(0xFF38BDF8), list.filter { it.kind == AppNotice.Kind.Update }),
                    )
                    sections.forEach { s ->
                        if (s.rows.isNotEmpty()) {
                            item(key = "h_${s.title}") { SectionHeader(s.title, s.icon, s.tint, s.rows.size) }
                            items(s.rows, key = { it.id }) { n ->
                                NoticeRow(n, fresh = n.time > since || (n.kind == AppNotice.Kind.FriendRequest && n.time == 0L)) {
                                    if (n.kind == AppNotice.Kind.Update) openTelegram(context) else n.profile?.let { opened = it }
                                }
                            }
                        }
                    }
                }
            }
        }
        opened?.let { p ->
            UserProfileScreen(p.copy(status = Social.statusOf(p.userId)), onClose = { opened = null }, onMessage = { opened = null; onMessage(it) })
        }
    }
}

private data class Section(val title: String, val icon: ImageVector, val tint: Color, val rows: List<AppNotice>)

@Composable
private fun SectionHeader(title: String, icon: ImageVector, tint: Color, count: Int) {
    Row(
        Modifier.fillMaxWidth().padding(start = 18.dp, end = 18.dp, top = 18.dp, bottom = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(26.dp).clip(RoundedCornerShape(9.dp)).background(tint.copy(alpha = 0.16f)), contentAlignment = Alignment.Center) {
            Icon(icon, null, tint = tint, modifier = Modifier.size(16.dp))
        }
        Spacer(Modifier.width(9.dp))
        Text(title, color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.width(8.dp))
        Text(
            "$count", color = C.TextDim, fontSize = 11.sp, fontWeight = FontWeight.Bold,
            modifier = Modifier.clip(RoundedCornerShape(50)).background(C.Surface).padding(horizontal = 7.dp, vertical = 1.dp),
        )
    }
}

@Composable
private fun Empty(text: String) {
    Column(Modifier.fillMaxWidth().padding(32.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(Icons.Filled.NotificationsNone, null, tint = C.TextMuted, modifier = Modifier.size(48.dp))
        Spacer(Modifier.height(10.dp))
        Text(text, color = C.TextMuted, fontSize = 14.sp, textAlign = TextAlign.Center)
    }
}

@Composable
private fun NoticeRow(n: AppNotice, fresh: Boolean, onClick: () -> Unit) {
    Row(
        Modifier
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(if (fresh) C.SurfaceHigh else C.Surface)
            .then(if (fresh) Modifier.border(1.dp, C.Accent.copy(alpha = 0.45f), RoundedCornerShape(16.dp)) else Modifier)
            .clickable(enabled = n.profile != null || n.kind == AppNotice.Kind.Update, onClick = onClick)
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        val p = n.profile
        when {
            p != null -> UserAvatar(p.avatarUrl, 48.dp, frame = Game.frame(p.frame), playVideo = false)
            n.coins > 0 -> RaccoonCoin(46.dp, amount = n.coins, plus = true)
            else -> {
                val (icon, tint) = when (n.kind) {
                    AppNotice.Kind.Level -> Icons.AutoMirrored.Filled.TrendingUp to C.Accent
                    AppNotice.Kind.Achievement -> Icons.Filled.EmojiEvents to CoinGold
                    AppNotice.Kind.Item -> Icons.Filled.ShoppingBag to C.Accent
                    AppNotice.Kind.Update -> Icons.Filled.SystemUpdate to Color(0xFF38BDF8)
                    else -> Icons.Filled.CardGiftcard to CoinGold
                }
                Box(Modifier.size(46.dp).clip(CircleShape).background(tint.copy(alpha = 0.16f)), contentAlignment = Alignment.Center) {
                    Icon(icon, null, tint = tint, modifier = Modifier.size(24.dp))
                }
            }
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(n.title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(n.text, color = C.TextDim, fontSize = 13.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
            val ago = agoText(n.time)
            if (ago.isNotEmpty()) Text(ago, color = C.TextMuted, fontSize = 11.sp)
        }
        if (p != null && n.kind == AppNotice.Kind.FriendRequest) {
            Spacer(Modifier.width(8.dp))
            FriendAction(p.copy(status = Social.statusOf(p.userId)), compact = true)
        } else if (fresh) {
            Box(Modifier.size(8.dp).clip(CircleShape).background(C.Accent))
        }
    }
}

/** Открыть Telegram-канал Animedroch. */
fun openTelegram(context: android.content.Context) {
    runCatching {
        context.startActivity(
            android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(com.animedroch.app.data.Perks.TG_URL))
                .addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK),
        )
    }
}
