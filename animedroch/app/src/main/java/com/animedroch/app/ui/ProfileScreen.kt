package com.animedroch.app.ui

import android.widget.Toast
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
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
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.filled.Login
import androidx.compose.material.icons.automirrored.filled.Message
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.Group
import androidx.compose.material.icons.filled.LocalFireDepartment
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.Wallpaper
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.layout
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.AsyncImage
import com.animedroch.app.data.Account
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.FavItem
import com.animedroch.app.data.Game
import com.animedroch.app.data.Library
import com.animedroch.app.data.Notifications
import com.animedroch.app.data.PublicProfile
import com.animedroch.app.data.PublicStats
import com.animedroch.app.data.Settings
import com.animedroch.app.data.ShopItem
import com.animedroch.app.data.Social
import com.animedroch.app.data.Perks
import com.animedroch.app.data.WatchProgress
import com.animedroch.app.data.WatchingNow
import dev.chrisbanes.haze.HazeState
import dev.chrisbanes.haze.HazeTint
import dev.chrisbanes.haze.haze
import dev.chrisbanes.haze.hazeChild
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Что показывает профиль — свой или чужой. */
data class ProfileModel(
    val nickname: String,
    val username: String?,
    val publicId: Long?,
    val avatarUrl: String?,
    val bannerUrl: String?,
    val bio: String?,
    val level: Int,
    val percent: Int?,
    val title: ShopItem?,
    val frame: ShopItem?,
    val badge: String?,
    val online: Boolean,
    val lastSeen: Long?,
    val watching: WatchingNow?,
    val joined: Long?,
    val stats: PublicStats?,
    val premium: Boolean = false,
)

private fun ownModel(settings: Settings, library: Library): ProfileModel {
    val user = Account.user
    return ProfileModel(
        nickname = user?.nickname ?: settings.nickname,
        username = user?.username,
        publicId = Account.publicId,
        avatarUrl = settings.avatarUrl,
        bannerUrl = settings.bannerUrl,
        bio = settings.bio.takeIf { it.isNotBlank() },
        level = Game.level,
        percent = levelPercent(),
        title = Game.title(),
        frame = Game.frame(),
        badge = Account.badge,
        online = true,
        lastSeen = null,
        watching = null,
        joined = Social.me?.joined,
        stats = PublicStats.local(library),
        premium = Perks.premium,
    )
}

private fun PublicProfile.toModel(): ProfileModel = ProfileModel(
    nickname = displayName,
    username = username,
    publicId = publicId,
    avatarUrl = avatarUrl,
    bannerUrl = bannerUrl,
    bio = bio,
    level = level,
    percent = null,
    title = Game.title(title),
    frame = Game.frame(frame),
    badge = badge,
    online = online,
    lastSeen = lastSeen,
    watching = watching.takeIf { online },
    joined = joined,
    stats = stats,
    premium = premium,
)

/** Свой профиль глазами других (кнопка «Так тебя видят другие»). */
fun ownPublicProfile(settings: Settings, library: Library): PublicProfile = PublicProfile(
    userId = Account.user?.id.orEmpty(),
    publicId = Account.publicId,
    username = Account.user?.username,
    nickname = Account.user?.nickname ?: settings.nickname,
    avatarUrl = settings.avatarUrl,
    bannerUrl = settings.bannerUrl,
    bio = settings.bio.takeIf { it.isNotBlank() },
    level = Game.level,
    title = Game.activeTitle,
    frame = Game.activeFrame,
    badge = Account.badge,
    online = true,
    stats = PublicStats.local(library),
    joined = Social.me?.joined,
    premium = Perks.premium,
)

/** Вкладка «Профиль». Без аккаунта — только приглашение войти. */
@Composable
fun ProfileScreen(
    settings: Settings,
    library: Library,
    progress: WatchProgress,
    onAccount: () -> Unit,
    onShop: () -> Unit,
    onAchievements: () -> Unit,
    onLevels: () -> Unit,
    onEdit: () -> Unit,
    onFriends: () -> Unit,
    onNotifications: () -> Unit,
    onPreview: () -> Unit,
    onOpenAnime: (Anime) -> Unit,
    onContinue: (Anime, Int) -> Unit,
) {
    if (Account.user == null) {
        LoggedOutProfile(onAccount)
        return
    }
    val scope = rememberCoroutineScope()
    var refreshing by remember { mutableStateOf(false) }
    val model = ownModel(settings, library)
    ProfileView(
        model = model,
        refreshing = refreshing,
        onRefresh = {
            refreshing = true
            scope.launch {
                runCatching { CloudSync.refresh() }
                runCatching { Social.refreshFriends() }
                refreshing = false
            }
        },
        onBack = null,
        onLevel = onLevels,
        onFavorite = { f -> (Catalog.get(f.id) ?: library.entry(f.id)?.anime)?.let(onOpenAnime) },
        onChangeBanner = onEdit,
        onEditAvatar = onEdit,
        actions = {
            NotificationBell(onNotifications)
            Spacer(Modifier.width(8.dp))
            IconCircleButton(Icons.Filled.Group, "Друзья", onFriends, background = C.Scrim, size = 40.dp)
        },
    ) {
        val context = LocalContext.current
        ContinueCard(library, progress, onContinue)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            QuickAction(Icons.Filled.Group, "Друзья", "${Social.accepted.size}", Modifier.weight(1f), tint = Color(0xFF38BDF8), badge = Social.incoming.size, onClick = onFriends)
            QuickAction(Icons.Filled.EmojiEvents, "Награды", "${Game.unlockedCount}/${Game.ACHIEVEMENTS.size}", Modifier.weight(1f), tint = Color(0xFFF2C14E), onClick = onAchievements)
            QuickAction(Icons.Filled.ShoppingBag, "Лавка", formatCoins(Game.coins), Modifier.weight(1f), tint = Color(0xFFA78BFA), onClick = onShop)
            QuickAction(Icons.Filled.Share, "Профиль", "поделиться", Modifier.weight(1f), tint = Color(0xFF34D399)) {
                Account.publicId?.let { shareProfile(context, it, model.username) }
                    ?: Toast.makeText(context, "ID появится после синхронизации", Toast.LENGTH_SHORT).show()
            }
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            SmallPill(Icons.Filled.Visibility, "Как видят другие", Modifier.weight(1f), onPreview)
            SmallPill(Icons.Filled.Edit, "Редактировать", Modifier.weight(1f), onEdit)
        }
    }
}

/** Чужой профиль (или свой в режиме «как видят другие»). */
@Composable
fun UserProfileScreen(p: PublicProfile, onClose: () -> Unit, preview: Boolean = false, onMessage: ((PublicProfile) -> Unit)? = null) {
    val scope = rememberCoroutineScope()
    var profile by remember(p.userId) { mutableStateOf(p) }
    var refreshing by remember { mutableStateOf(false) }
    Box(
        Modifier.fillMaxSize().background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
    ) {
        ProfileView(
            model = profile.toModel(),
            refreshing = refreshing,
            onRefresh = {
                if (preview) return@ProfileView
                refreshing = true
                scope.launch {
                    runCatching { Social.profile(profile.userId) }.getOrNull()?.let { profile = it.copy(status = Social.statusOf(it.userId)) }
                    refreshing = false
                }
            },
            onBack = onClose,
            onLevel = null,
            onFavorite = null,
            onChangeBanner = null,
            onEditAvatar = null,
        ) {
            if (preview) {
                Text(
                    "Так твой профиль видят другие пользователи",
                    color = C.TextMuted, fontSize = 13.sp, textAlign = TextAlign.Center, modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp),
                )
            } else {
                val context = LocalContext.current
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.weight(1f)) { FriendAction(profile.copy(status = Social.statusOf(profile.userId)), compact = false) }
                    if (onMessage != null && profile.userId != Account.user?.id) {
                        Spacer(Modifier.width(8.dp))
                        IconCircleButton(Icons.AutoMirrored.Filled.Message, "Написать", { onMessage(profile) }, size = 44.dp)
                    }
                    profile.publicId?.let { id ->
                        Spacer(Modifier.width(8.dp))
                        IconCircleButton(Icons.Filled.Share, "Поделиться", { shareProfile(context, id, profile.username) }, size = 44.dp)
                    }
                }
            }
        }
    }
}

/** Колокольчик с числом непрочитанных. */
@Composable
fun NotificationBell(onClick: () -> Unit, background: Color = C.Scrim) {
    Box {
        IconCircleButton(Icons.Filled.Notifications, "Уведомления", onClick, background = background, size = 40.dp)
        val n = Notifications.unread
        if (n > 0) {
            Text(
                if (n > 9) "9+" else "$n", color = Color.White, fontSize = 10.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.align(Alignment.TopEnd).clip(CircleShape).background(C.Accent).padding(horizontal = 5.dp, vertical = 1.dp),
            )
        }
    }
}

// ---------- Общая разметка профиля ----------

private val BANNER = 150.dp

/** Поднять элемент на [by] вверх, не оставляя пустого места под ним. */
private fun Modifier.pullUp(by: Dp): Modifier = layout { measurable, constraints ->
    val p = measurable.measure(constraints)
    val shift = by.roundToPx()
    layout(p.width, (p.height - shift).coerceAtLeast(0)) { p.place(0, -shift) }
}

/** Поделиться профилем: ссылка animedroch://u/ID и ID для поиска. */
internal fun shareProfile(context: android.content.Context, id: Long, username: String?) {
    val text = "Профиль ${username?.let { "@$it " } ?: ""}в Animedroch — ID $id\nanimedroch://u/$id\nПриложение: ${Perks.TG_URL}"
    runCatching {
        context.startActivity(
            android.content.Intent.createChooser(
                android.content.Intent(android.content.Intent.ACTION_SEND).setType("text/plain").putExtra(android.content.Intent.EXTRA_TEXT, text),
                "Поделиться профилем",
            ),
        )
    }
}

@Composable
private fun ProfileView(
    model: ProfileModel,
    refreshing: Boolean,
    onRefresh: () -> Unit,
    onBack: (() -> Unit)?,
    onLevel: (() -> Unit)?,
    onFavorite: ((FavItem) -> Unit)?,
    onChangeBanner: (() -> Unit)?,
    onEditAvatar: (() -> Unit)?,
    actions: @Composable RowScope.() -> Unit = {},
    extra: @Composable ColumnScope.() -> Unit = {},
) {
    val scroll = rememberScrollState()
    val hazeState = remember { HazeState() }
    Box(Modifier.fillMaxSize().background(C.Bg)) {
        RefreshBox(refreshing, onRefresh, Modifier.fillMaxSize()) {
            Column(Modifier.fillMaxSize().haze(hazeState).verticalScroll(scroll)) {
                // ----- Фон -----
                Box(Modifier.fillMaxWidth().height(BANNER)) {
                    ProfileMediaView(model.bannerUrl, Modifier.fillMaxSize().graphicsLayer { translationY = scroll.value * 0.35f }) {
                        Box(Modifier.fillMaxSize().background(Brush.linearGradient(listOf(Color(0xFF1B1530), C.Accent.copy(alpha = 0.35f), Color(0xFF0F2A3A)))))
                    }
                    Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0f to Color(0x550E0E11), 0.5f to Color.Transparent, 1f to C.Bg)))
                    if (onChangeBanner != null) {
                        Box(
                            Modifier.align(Alignment.BottomEnd).padding(end = 14.dp, bottom = 10.dp).size(32.dp).clip(CircleShape)
                                .background(C.Scrim).clickable(onClick = onChangeBanner),
                            contentAlignment = Alignment.Center,
                        ) { Icon(Icons.Filled.Wallpaper, "Сменить фон", tint = C.Text, modifier = Modifier.size(16.dp)) }
                    }
                }

                Column(Modifier.padding(horizontal = 16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    // ----- Аватар по центру -----
                    Box(Modifier.pullUp(44.dp)) {
                        UserAvatar(model.avatarUrl, 104.dp, frame = model.frame)
                        if (onEditAvatar != null) {
                            Box(
                                Modifier.align(Alignment.BottomEnd).size(32.dp).clip(CircleShape).background(C.Bg).padding(3.dp)
                                    .clip(CircleShape).background(C.Accent).clickable(onClick = onEditAvatar),
                                contentAlignment = Alignment.Center,
                            ) { Icon(Icons.Filled.Edit, "Изменить", tint = Color.White, modifier = Modifier.size(15.dp)) }
                        }
                        if (model.online) {
                            Box(
                                Modifier.align(Alignment.TopEnd).padding(top = 8.dp, end = 8.dp).size(18.dp).clip(CircleShape).background(C.Bg)
                                    .padding(3.dp).clip(CircleShape).background(Color(0xFF22C55E)),
                            )
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            model.nickname, color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1,
                            overflow = TextOverflow.Ellipsis, textAlign = TextAlign.Center, modifier = Modifier.weight(1f, fill = false),
                        )
                        if (model.premium) {
                            Spacer(Modifier.width(6.dp))
                            Icon(Icons.Filled.Bolt, "Премиум", tint = Color(0xFF9FB4FF), modifier = Modifier.size(20.dp))
                        }
                    }
                    Spacer(Modifier.height(4.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        model.username?.let {
                            Text("@$it", color = C.TextMuted, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f, fill = false))
                            Spacer(Modifier.width(8.dp))
                        }
                        LevelBadge(model.level, percent = model.percent, onClick = onLevel)
                    }
                    Spacer(Modifier.height(6.dp))
                    StatusLine(model)
                    val streak = model.stats?.streak ?: 0
                    if (model.title != null || streak > 0 || model.badge != null || model.premium) {
                        Spacer(Modifier.height(8.dp))
                        Row(
                            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            model.title?.let { TitleChip(it, fontSize = 12.sp) }
                            if (model.premium) PremiumBadge()
                            if (streak > 0) StreakChip(streak)
                            if (model.badge != null) AccountBadge(model.badge, fontSize = 12.sp)
                        }
                    }
                    model.bio?.let {
                        Spacer(Modifier.height(8.dp))
                        Text(it, color = C.TextDim, fontSize = 14.sp, lineHeight = 19.sp, maxLines = 4, overflow = TextOverflow.Ellipsis, textAlign = TextAlign.Center)
                    }
                    model.watching?.let { w ->
                        Spacer(Modifier.height(10.dp))
                        WatchingCard(w)
                    }
                    Spacer(Modifier.height(12.dp))
                    model.stats?.let { StatsStrip(it) }
                    Spacer(Modifier.height(10.dp))
                    extra()
                    model.stats?.let { st ->
                        Spacer(Modifier.height(16.dp))
                        ListsBlock(st)
                        Spacer(Modifier.height(16.dp))
                        FavoritesBlock(st.favorites, onFavorite)
                    }
                    model.publicId?.let { id -> IdLine(id, model.username) }
                    Spacer(Modifier.height(120.dp))
                }
            }
        }
        ProfileTopBar(model.nickname, hazeState, { scroll.value }, onBack, actions)
    }
}

/** Шапка: при прокрутке вниз появляется размытие (haze) и ник. */
@Composable
private fun ProfileTopBar(
    nickname: String,
    hazeState: HazeState,
    scrollValue: () -> Int,
    onBack: (() -> Unit)?,
    actions: @Composable RowScope.() -> Unit,
) {
    val density = LocalDensity.current
    val distance = with(density) { (BANNER - 90.dp).toPx() }
    val collapse by remember { derivedStateOf { (scrollValue() / distance).coerceIn(0f, 1f) } }
    Box(Modifier.fillMaxWidth()) {
        Box(
            Modifier.matchParentSize().hazeChild(hazeState) {
                alpha = collapse
                backgroundColor = C.Bg
                tints = listOf(HazeTint(C.Bg.copy(alpha = 0.55f)))
                blurRadius = 24.dp
            },
        )
        Box(Modifier.matchParentSize().graphicsLayer { alpha = collapse }.background(Brush.verticalGradient(listOf(Color(0x330E0E11), Color(0x110E0E11)))))
        Row(
            Modifier.fillMaxWidth().statusBarsPadding().height(58.dp).padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (onBack != null) {
                IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onBack, background = C.Scrim, size = 40.dp)
                Spacer(Modifier.width(12.dp))
            }
            Text(
                nickname, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f).graphicsLayer { alpha = collapse },
            )
            actions()
        }
    }
}

@Composable
private fun StatusLine(model: ProfileModel) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        if (!model.online) {
            Box(Modifier.size(7.dp).clip(CircleShape).background(C.TextMuted))
            Spacer(Modifier.width(6.dp))
        }
        Text(
            if (model.online) "В сети" else lastSeenText(model.lastSeen),
            color = if (model.online) Color(0xFF4ADE80) else C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.SemiBold,
        )
        model.joined?.let {
            Text("  ·  с ${monthYear(it)}", color = C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun WatchingCard(w: WatchingNow) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp))
            .background(Brush.horizontalGradient(listOf(Color(0x3322C55E), C.Surface)))
            .border(1.dp, Color(0x4422C55E), RoundedCornerShape(14.dp)).padding(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Poster(w.image, w.title, Modifier.width(34.dp).height(48.dp), corner = 8.dp)
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text("СМОТРИТ СЕЙЧАС", color = Color(0xFF4ADE80), fontSize = 10.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
            Text(w.title, color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            w.episode?.let { Text("Серия $it", color = C.TextDim, fontSize = 12.sp) }
        }
        Icon(Icons.Filled.PlayArrow, null, tint = Color(0xFF4ADE80), modifier = Modifier.size(22.dp))
    }
}

@Composable
private fun StreakChip(days: Int) {
    Row(
        Modifier.clip(RoundedCornerShape(50)).background(C.Surface).border(1.dp, C.Stroke, RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.LocalFireDepartment, null, tint = Color(0xFFF97316), modifier = Modifier.size(15.dp))
        Spacer(Modifier.width(4.dp))
        Text("$days", color = C.Text, fontSize = 13.sp, fontWeight = FontWeight.Bold)
    }
}

/** Статистика одной строкой: часы, серии, досмотрено, награды. */
@Composable
private fun StatsStrip(st: PublicStats) {
    val hours = st.watchSeconds / 3600
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        StatCell(if (hours > 0) "$hours" else "${st.watchSeconds / 60}", if (hours > 0) hoursWord(hours) else "минут", Color(0xFF38BDF8), Modifier.weight(1f))
        StatCell("${st.episodes}", "серий", C.Accent, Modifier.weight(1f))
        StatCell("${st.completed}", "досмотрено", Color(0xFF8B5CF6), Modifier.weight(1f))
        StatCell("${st.achievements}", "наград", CoinGold, Modifier.weight(1f))
    }
}

@Composable
private fun StatCell(value: String, label: String, accent: Color, modifier: Modifier) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(value, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
        Box(Modifier.padding(vertical = 3.dp).width(16.dp).height(2.dp).clip(RoundedCornerShape(1.dp)).background(accent))
        Text(label, color = C.TextMuted, fontSize = 11.sp, maxLines = 1)
    }
}

private data class Slice(val label: String, val value: Int, val color: Color)

@Composable
private fun ListsBlock(st: PublicStats) {
    val slices = listOf(
        Slice("Смотрю", st.watching, Color(0xFF22C55E)),
        Slice("В планах", st.planned, Color(0xFF3B82F6)),
        Slice("Просмотрено", st.completed, Color(0xFF8B5CF6)),
        Slice("Отложено", st.onHold, Color(0xFFF2C14E)),
        Slice("Брошено", st.dropped, Color(0xFFEF4444)),
    )
    val total = st.listed
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Списки", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
            Text("$total тайтлов", color = C.TextMuted, fontSize = 12.sp)
        }
        Spacer(Modifier.height(8.dp))
        Row(Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)).background(C.SurfaceHigh)) {
            if (total > 0) slices.filter { it.value > 0 }.forEach { sl ->
                Box(Modifier.weight(sl.value.toFloat()).fillMaxHeight().background(sl.color))
            }
        }
        Spacer(Modifier.height(8.dp))
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            slices.forEach { sl ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(7.dp).clip(CircleShape).background(sl.color))
                    Spacer(Modifier.width(4.dp))
                    Text("${sl.label} ", color = C.TextMuted, fontSize = 11.sp)
                    Text("${sl.value}", color = C.Text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
    }
}

@Composable
private fun FavoritesBlock(list: List<FavItem>, onClick: ((FavItem) -> Unit)?) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("Любимое", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
        Text("${list.size}/${Library.MAX_FAVORITES}", color = C.TextMuted, fontSize = 12.sp)
    }
    Spacer(Modifier.height(8.dp))
    if (list.isEmpty()) {
        Text(
            "Пока пусто. Нажми ♥ на странице тайтла — в «Любимое» помещается 10 аниме.",
            color = C.TextMuted, fontSize = 12.sp,
            modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface).padding(12.dp),
        )
        return
    }
    LazyRow(contentPadding = PaddingValues(end = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        itemsIndexed(list, key = { _, f -> f.id }) { i, f ->
            Box(
                Modifier.width(96.dp).height(138.dp).clip(RoundedCornerShape(12.dp)).background(C.Surface)
                    .border(1.dp, if (i == 0) CoinGold.copy(alpha = 0.6f) else C.Stroke, RoundedCornerShape(12.dp))
                    .then(if (onClick != null) Modifier.clickable { onClick(f) } else Modifier),
            ) {
                AsyncImage(model = f.image, contentDescription = f.title, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0.5f to Color.Transparent, 1f to Color(0xE6000000))))
                Text(
                    "${i + 1}", color = if (i == 0) Color(0xFF3B2600) else Color.White, fontSize = 11.sp, fontWeight = FontWeight.Black,
                    modifier = Modifier.padding(6.dp).clip(CircleShape).background(if (i == 0) CoinGold else C.Scrim).padding(horizontal = 7.dp, vertical = 2.dp),
                )
                Column(Modifier.align(Alignment.BottomStart).padding(6.dp)) {
                    Text(f.title, color = Color.White, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 13.sp)
                    f.score?.let {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Filled.Star, null, tint = CoinGold, modifier = Modifier.size(11.dp))
                            Spacer(Modifier.width(2.dp))
                            Text(formatScore(it), color = CoinGold, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun IdLine(id: Long, username: String?) {
    val context = LocalContext.current
    Spacer(Modifier.height(12.dp))
    Text(
        "ID $id · нажми, чтобы скопировать",
        color = C.TextMuted, fontSize = 12.sp, textAlign = TextAlign.Center,
        modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).clickable {
            val clip = context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
            clip.setPrimaryClip(android.content.ClipData.newPlainText("Animedroch", id.toString()))
            Toast.makeText(context, "ID скопирован" + (username?.let { " (@$it)" } ?: ""), Toast.LENGTH_SHORT).show()
        }.padding(8.dp),
    )
}

@Composable
private fun ContinueCard(library: Library, progress: WatchProgress, onContinue: (Anime, Int) -> Unit) {
    val item = remember(progress.items.size, progress.items.values.maxOfOrNull { it.updatedAt }) {
        progress.continueWatching().firstNotNullOfOrNull { p ->
            val anime = Catalog.get(p.animeId) ?: library.entry(p.animeId)?.anime ?: return@firstNotNullOfOrNull null
            val eps = Episodes.get(anime.id)?.episodes
            val n = if (p.watched) eps?.firstOrNull { it.number > p.episode }?.number else p.episode
            if (n == null) null else Triple(anime, n, p.fraction.takeIf { !p.watched } ?: 0f)
        }
    } ?: return
    val (anime, n, fraction) = item
    Box(
        Modifier.padding(bottom = 8.dp).fillMaxWidth().height(62.dp).clip(RoundedCornerShape(14.dp))
            .background(Brush.horizontalGradient(listOf(Color(0xFF7C3AED), C.Accent)))
            .clickable { onContinue(anime, n) },
    ) {
        Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically) {
            AnimePoster(anime, Modifier.width(46.dp).fillMaxHeight(), corner = 0.dp)
            Column(Modifier.weight(1f).padding(horizontal = 12.dp)) {
                Text(anime.title, color = Color.White, fontSize = 14.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text("Продолжить · серия $n", color = Color(0xCCFFFFFF), fontSize = 12.sp)
            }
            Box(Modifier.padding(end = 12.dp).size(38.dp).clip(CircleShape).background(Color(0x33FFFFFF)), contentAlignment = Alignment.Center) {
                Icon(Icons.Filled.PlayArrow, "Смотреть", tint = Color.White, modifier = Modifier.size(22.dp))
            }
        }
        if (fraction > 0.01f) {
            Box(Modifier.align(Alignment.BottomStart).fillMaxWidth(fraction).height(3.dp).background(Color.White))
        }
    }
}

@Composable
private fun QuickAction(icon: ImageVector, title: String, value: String, modifier: Modifier, tint: Color = C.Accent, badge: Int = 0, onClick: () -> Unit) {
    Column(
        modifier.clip(RoundedCornerShape(16.dp))
            .background(Brush.verticalGradient(listOf(C.Surface, C.Surface)))
            .border(1.dp, C.Stroke, RoundedCornerShape(16.dp))
            .clickable(onClick = onClick).padding(vertical = 12.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(contentAlignment = Alignment.Center) {
            Box(
                Modifier.size(40.dp).clip(RoundedCornerShape(13.dp))
                    .background(Brush.linearGradient(listOf(tint.copy(alpha = 0.26f), tint.copy(alpha = 0.10f))))
                    .border(1.dp, tint.copy(alpha = 0.35f), RoundedCornerShape(13.dp)),
                contentAlignment = Alignment.Center,
            ) { Icon(icon, null, tint = tint, modifier = Modifier.size(21.dp)) }
            if (badge > 0) {
                Text(
                    if (badge > 9) "9+" else "$badge", color = Color.White, fontSize = 9.sp, fontWeight = FontWeight.Bold,
                    modifier = Modifier.align(Alignment.TopEnd).offset(x = 4.dp, y = (-4).dp).clip(CircleShape).background(C.Accent).padding(horizontal = 4.dp, vertical = 1.dp),
                )
            }
        }
        Spacer(Modifier.height(6.dp))
        Text(title, color = C.Text, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
        Text(value, color = C.TextMuted, fontSize = 10.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun SmallPill(icon: ImageVector, text: String, modifier: Modifier, onClick: () -> Unit) {
    Row(
        modifier.clip(RoundedCornerShape(12.dp)).border(1.dp, C.Stroke, RoundedCornerShape(12.dp)).clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 9.dp),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(icon, null, tint = C.TextDim, modifier = Modifier.size(16.dp))
        Spacer(Modifier.width(6.dp))
        Text(text, color = C.TextDim, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

// ---------- Тексты ----------

fun lastSeenText(ms: Long?): String {
    if (ms == null) return "Не в сети"
    val min = ((System.currentTimeMillis() - ms) / 60_000).coerceAtLeast(0)
    return when {
        min < 2 -> "Был(а) только что"
        min < 60 -> "Был(а) $min мин назад"
        min < 24 * 60 -> "Был(а) ${min / 60} ч назад"
        min < 7 * 24 * 60 -> "Был(а) ${min / 1440} дн. назад"
        else -> "Был(а) " + SimpleDateFormat("d MMMM", Locale("ru")).format(Date(ms))
    }
}

fun agoText(ms: Long): String {
    if (ms <= 0) return ""
    val min = ((System.currentTimeMillis() - ms) / 60_000).coerceAtLeast(0)
    return when {
        min < 1 -> "только что"
        min < 60 -> "$min мин назад"
        min < 24 * 60 -> "${min / 60} ч назад"
        min < 7 * 24 * 60 -> "${min / 1440} дн. назад"
        else -> SimpleDateFormat("d MMMM", Locale("ru")).format(Date(ms))
    }
}

private fun monthYear(ms: Long): String = SimpleDateFormat("LLLL yyyy", Locale("ru")).format(Date(ms))

private fun plural(n: Long, one: String, few: String, many: String): String {
    val m10 = n % 10
    val m100 = n % 100
    return when {
        m10 == 1L && m100 != 11L -> one
        m10 in 2L..4L && m100 !in 12L..14L -> few
        else -> many
    }
}

private fun hoursWord(n: Long) = plural(n, "час", "часа", "часов")

private fun daysWord(n: Long) = plural(n, "день", "дня", "дней")

/** Без аккаунта: только приглашение войти (статистики, уровней и аватарки нет). */
@Composable
private fun LoggedOutProfile(onAccount: () -> Unit) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).statusBarsPadding().padding(horizontal = 24.dp).padding(bottom = 110.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Spacer(Modifier.height(56.dp))
        RaccoonEmblem(110.dp)
        Spacer(Modifier.height(20.dp))
        Text("Профиль", color = C.Text, fontSize = 26.sp, fontWeight = FontWeight.ExtraBold)
        Spacer(Modifier.height(8.dp))
        Text(
            "Войди в аккаунт, чтобы смотреть аниме, ставить аватарку и баннер, получать уровни, монетки, титулы и достижения, добавлять друзей.",
            color = C.TextDim, fontSize = 14.sp, textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(22.dp))
        PrimaryButton("Войти или создать аккаунт", Icons.AutoMirrored.Filled.Login, onClick = onAccount, modifier = Modifier.fillMaxWidth())
        Spacer(Modifier.height(28.dp))
        AppLogo(emblem = 32.dp, textSize = 17.sp)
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
