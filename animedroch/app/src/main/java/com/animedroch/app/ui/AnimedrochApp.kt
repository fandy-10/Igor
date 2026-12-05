@file:OptIn(ExperimentalFoundationApi::class)

package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedContentTransitionScope
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Apps
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateListOf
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
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.animedroch.app.data.Account
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.Anime
import com.animedroch.app.data.AppTab
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Library
import com.animedroch.app.data.NetworkMonitor
import com.animedroch.app.data.Settings
import com.animedroch.app.data.WatchProgress
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@Composable
fun AnimedrochApp(library: Library, settings: Settings, progress: WatchProgress) {
    // Заставка — только при холодном запуске, а не при каждом возврате в приложение.
    var showSplash by remember { mutableStateOf(!splashShown) }
    val online = NetworkMonitor.online
    // Без интернета приложение не загружается: экраны создаются только после первого подключения.
    var started by rememberSaveable { mutableStateOf(online) }
    LaunchedEffect(online) { if (online) started = true }
    Box(Modifier.fillMaxSize().background(C.Bg)) {
        if (started) MainContent(library, settings, progress)
        AnimatedVisibility(visible = !online, enter = fadeIn(), exit = fadeOut(tween(250))) {
            OfflineScreen()
        }
        AnimatedVisibility(visible = showSplash, enter = fadeIn(), exit = fadeOut(tween(400))) {
            Splash(onDone = {
                splashShown = true
                showSplash = false
            })
        }
    }
}

@Composable
private fun MainContent(library: Library, settings: Settings, progress: WatchProgress) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val online = remember { OnlineState(scope) }
    val search = remember { SearchState(scope, "main") }
    val homeList = rememberLazyListState()
    var tab by rememberSaveable { mutableStateOf(AppTab.Home) }
    val stack = remember { mutableStateListOf<Anime>() }
    var sheetFor by remember { mutableStateOf<Anime?>(null) }
    var editTabs by remember { mutableStateOf(false) }
    var playing by remember { mutableStateOf<PlayRequest?>(null) }
    var accountOpen by rememberSaveable { mutableStateOf(false) }
    var menuOpen by rememberSaveable { mutableStateOf(false) }
    var searchOpen by rememberSaveable { mutableStateOf(false) }
    var shopOpen by rememberSaveable { mutableStateOf(false) }
    var achievementsOpen by rememberSaveable { mutableStateOf(false) }
    val catalogSearch = remember { SearchState(scope, "catalog") }
    var levelsOpen by rememberSaveable { mutableStateOf(false) }
    var editOpen by rememberSaveable { mutableStateOf(false) }
    var friendsOpen by rememberSaveable { mutableStateOf(false) }
    var notificationsOpen by rememberSaveable { mutableStateOf(false) }
    var previewOpen by rememberSaveable { mutableStateOf(false) }
    var chatOpen by rememberSaveable { mutableStateOf(false) }
    var tgOpen by rememberSaveable { mutableStateOf(false) }
    var messagesOpen by rememberSaveable { mutableStateOf(false) }
    var dmPeer by remember { mutableStateOf<com.animedroch.app.data.PublicProfile?>(null) }
    var linkedProfile by remember { mutableStateOf<com.animedroch.app.data.PublicProfile?>(null) }
    var loginPrompt by remember { mutableStateOf(false) }
    val activity = remember { context.findActivity() }

    var catalogSection by rememberSaveable { mutableStateOf<String?>(null) }
    val catalogFeed = remember { CatalogFeed(scope) }
    var listFilter by rememberSaveable { mutableStateOf("all") }

    val homeTab = settings.tabOrder.firstOrNull() ?: AppTab.Home
    BackHandler {
        when {
            stack.isNotEmpty() -> stack.removeAt(stack.lastIndex)
            searchOpen -> { searchOpen = false }
            menuOpen -> { menuOpen = false }
            tab != homeTab -> { tab = homeTab }
            // На главном экране «Назад» сворачивает приложение, а не закрывает: при возврате
            // ничего не загружается заново.
            else -> { activity?.moveTaskToBack(true) }
        }
    }

    // Смотреть аниме можно только с аккаунтом (трейлеры — без него).
    val play: (PlayRequest) -> Unit = { r ->
        if (Account.loggedIn || r.trailerId != null) {
            playing = r
        } else {
            loginPrompt = true
        }
    }

    val open: (Anime) -> Unit = { stack.add(Catalog.localize(it)) }
    val addToList: (Anime) -> Unit = { sheetFor = Catalog.localize(it) }
    val openDm: (com.animedroch.app.data.PublicProfile) -> Unit = { p ->
        notificationsOpen = false
        chatOpen = false
        linkedProfile = null
        dmPeer = p
        messagesOpen = true
    }

    Box(Modifier.fillMaxSize()) {
        // Переход между разделами: скольжение в сторону движения по вкладкам + лёгкий зум.
        fun tabRank(t: AppTab?): Int = if (t == null) settings.tabOrder.size else settings.tabOrder.indexOf(t).let { if (it < 0) 0 else it }
        AnimatedContent(
            targetState = if (menuOpen) null else tab,
            transitionSpec = {
                val forward = tabRank(targetState) >= tabRank(initialState)
                val dir = if (forward) 1 else -1
                (slideInHorizontally(tween(320, easing = FastOutSlowInEasing)) { (it * 0.12f * dir).toInt() } +
                    fadeIn(tween(240)) + scaleIn(tween(320, easing = FastOutSlowInEasing), initialScale = 0.97f)) togetherWith
                    (fadeOut(tween(160)) + scaleOut(tween(220), targetScale = 0.98f))
            },
            label = "tabs",
        ) { current ->
            when (current) {
                null -> MenuScreen(
                    settings = settings,
                    onAccount = { accountOpen = true },
                    onEditTabs = { editTabs = true },
                    onShop = { shopOpen = true },
                    onAchievements = { achievementsOpen = true },
                    onLevels = { levelsOpen = true },
                    onFriends = { friendsOpen = true },
                    onEditProfile = { editOpen = true },
                    onNotifications = { notificationsOpen = true },
                    onChat = { chatOpen = true },
                    onTelegram = { tgOpen = true },
                    onMessages = { messagesOpen = true },
                )
                AppTab.Home -> HomeScreen(
                    online = online,
                    library = library,
                    nickname = settings.nickname,
                    listState = homeList,
                    onOpen = open,
                    onAddToList = addToList,
                    onGenre = { g -> catalogFeed.setGenreName(g); catalogSection = null; tab = AppTab.Catalog },
                    onSection = { s -> catalogSection = s; tab = AppTab.Catalog },
                    onSearch = { searchOpen = true },
                    onNotifications = { notificationsOpen = true },
                    onChat = { chatOpen = true },
                    progress = progress,
                    onPlay = { a, e -> play(PlayRequest(a, e)) },
                )
                AppTab.Catalog -> CatalogScreen(
                    feed = catalogFeed,
                    search = catalogSearch,
                    section = catalogSection,
                    library = library,
                    onSection = { catalogSection = it },
                    onOpen = open,
                )
                AppTab.Lists -> ListsScreen(
                    library = library,
                    filter = listFilter,
                    onFilter = { listFilter = it },
                    onOpen = open,
                    onExplore = { tab = AppTab.Catalog },
                )
                AppTab.Profile -> ProfileScreen(
                    settings = settings,
                    library = library,
                    progress = progress,
                    onAccount = { accountOpen = true },
                    onShop = { shopOpen = true },
                    onAchievements = { achievementsOpen = true },
                    onLevels = { levelsOpen = true },
                    onEdit = { editOpen = true },
                    onFriends = { friendsOpen = true },
                    onNotifications = { notificationsOpen = true },
                    onPreview = { previewOpen = true },
                    onOpenAnime = open,
                    onContinue = { a, n ->
                        val e = Episodes.get(a.id)?.episodes?.firstOrNull { it.number == n }
                        if (e != null) play(PlayRequest(a, e)) else open(a)
                    },
                )
            }
        }

        BottomBar(
            tabs = settings.tabOrder,
            current = if (menuOpen) null else tab,
            onSelect = {
                menuOpen = false
                tab = it
            },
            onLongPress = { editTabs = true },
            menuSelected = menuOpen,
            onMenu = { menuOpen = !menuOpen },
            modifier = Modifier.align(Alignment.BottomCenter),
        )

        AnimatedVisibility(visible = searchOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            Box(Modifier.fillMaxSize().background(C.Bg)) {
                SearchScreen(search, library, onOpen = open, onBack = { searchOpen = false })
            }
        }

        AnimatedContent(
            targetState = stack.lastOrNull(),
            transitionSpec = {
                (slideInHorizontally(tween(280)) { it / 3 } + fadeIn(tween(280))) togetherWith
                    (slideOutHorizontally(tween(220)) { it / 4 } + fadeOut(tween(180)))
            },
            label = "details",
        ) { anime ->
            if (anime != null) {
                DetailsScreen(
                    initial = anime,
                    library = library,
                    progress = progress,
                    onOpen = open,
                    onAddToList = addToList,
                    onPlay = { play(it) },
                    onBack = { if (stack.isNotEmpty()) stack.removeAt(stack.lastIndex) },
                )
            } else {
                Box(Modifier)
            }
        }

        playing?.let { req ->
            key(req) { PlayerScreen(req, library, progress, onClose = { playing = null }) }
        }

        AnimatedVisibility(visible = accountOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            AccountScreen(onClose = { accountOpen = false })
        }
        AnimatedVisibility(visible = achievementsOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            AchievementsScreen(onClose = { achievementsOpen = false })
        }
        AnimatedVisibility(visible = levelsOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            LevelsScreen(onClose = { levelsOpen = false }, onShop = { shopOpen = true })
        }
        AnimatedVisibility(visible = editOpen && Account.loggedIn, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            EditProfileScreen(settings, onClose = { editOpen = false }, onShop = { shopOpen = true })
        }
        AnimatedVisibility(visible = friendsOpen && Account.loggedIn, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            FriendsScreen(onClose = { friendsOpen = false })
        }
        AnimatedVisibility(visible = previewOpen && Account.loggedIn, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            BackHandler { previewOpen = false }
            UserProfileScreen(ownPublicProfile(settings, library), onClose = { previewOpen = false }, preview = true)
        }
        AnimatedVisibility(visible = notificationsOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            NotificationsScreen(onClose = { notificationsOpen = false }, onMessage = openDm)
        }
        AnimatedVisibility(visible = shopOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            ShopScreen(onClose = { shopOpen = false })
        }
        AnimatedVisibility(visible = chatOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            ChatScreen(onClose = { chatOpen = false }, onLogin = { accountOpen = true }, onMessage = openDm)
        }
        AnimatedVisibility(visible = messagesOpen, enter = fadeIn(tween(200)), exit = fadeOut(tween(200))) {
            MessagesScreen(
                initialPeer = dmPeer,
                onClose = { messagesOpen = false; dmPeer = null },
                onOpenProfile = { linkedProfile = it },
                onLogin = { accountOpen = true },
            )
        }
        // Профиль по ссылке animedroch://u/ID (открывается и без входа).
        linkedProfile?.let { p ->
            BackHandler { linkedProfile = null }
            UserProfileScreen(p.copy(status = com.animedroch.app.data.Social.statusOf(p.userId)), onClose = { linkedProfile = null }, onMessage = openDm)
        }
        // Уровень, достижение, награда — всплывающее уведомление сверху.
        GameToastHost(Modifier.align(Alignment.TopCenter))
    }

    // Вход через Google или старый аккаунт без юзернейма — сначала выбираем уникальный юзернейм.
    if (Account.loggedIn && CloudSync.needsUsername) UsernameDialog(onDismiss = {})

    if (loginPrompt) {
        androidx.compose.material3.AlertDialog(
            onDismissRequest = { loginPrompt = false },
            containerColor = C.Surface,
            title = { Text("Нужен аккаунт", color = C.Text, fontWeight = FontWeight.Bold) },
            text = { Text("Смотреть аниме можно после входа в аккаунт Animedroch — так сохранятся прогресс, уровни, монетки и достижения.", color = C.TextDim) },
            confirmButton = {
                androidx.compose.material3.TextButton(onClick = {
                    loginPrompt = false
                    accountOpen = true
                }) { Text("Войти", color = C.Accent, fontWeight = FontWeight.Bold) }
            },
            dismissButton = { androidx.compose.material3.TextButton(onClick = { loginPrompt = false }) { Text("Не сейчас", color = C.TextDim) } },
        )
    }

    sheetFor?.let { a -> StatusSheet(a, library, onDismiss = { sheetFor = null }) }
    if (tgOpen) TelegramRewardDialog(onDismiss = { tgOpen = false }, onLogin = { accountOpen = true })
    com.animedroch.app.data.Updates.available?.let { UpdateDialog(it) }
    val linkId = com.animedroch.app.data.DeepLinks.profileId
    LaunchedEffect(linkId) {
        val id = linkId ?: return@LaunchedEffect
        com.animedroch.app.data.DeepLinks.profileId = null
        val p = runCatching { com.animedroch.app.data.Social.profileByPublicId(id) }.getOrNull()
        if (p != null) linkedProfile = p else android.widget.Toast.makeText(context, "Профиль #$id не найден", android.widget.Toast.LENGTH_SHORT).show()
    }
    if (editTabs) TabOrderDialog(settings, onDismiss = { editTabs = false })
}

@Composable
private fun BottomBar(
    tabs: List<AppTab>,
    current: AppTab?,
    onSelect: (AppTab) -> Unit,
    onLongPress: () -> Unit,
    menuSelected: Boolean,
    onMenu: () -> Unit,
    modifier: Modifier = Modifier,
    preview: Boolean = false,
) {
    // Кнопка «Меню» строго по центру: слева первые две вкладки, справа остальные.
    val left = tabs.take(2)
    val right = tabs.drop(2)
    Column(modifier.fillMaxWidth().background(if (preview) C.SurfaceHigh else C.Surface)) {
        if (!preview) Box(Modifier.fillMaxWidth().height(1.dp).background(C.Stroke))
        Row(
            Modifier
                .fillMaxWidth()
                .then(if (preview) Modifier else Modifier.navigationBarsPadding())
                .height(64.dp)
                .padding(horizontal = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Row(Modifier.weight(1f)) {
                left.forEach { t -> TabItem(t, t == current, onSelect, onLongPress, Modifier.weight(1f)) }
            }
            MenuButton(menuSelected, onMenu, Modifier.padding(horizontal = 6.dp))
            Row(Modifier.weight(1f)) {
                right.forEach { t -> TabItem(t, t == current, onSelect, onLongPress, Modifier.weight(1f)) }
            }
        }
    }
}

@Composable
private fun TabItem(t: AppTab, selected: Boolean, onSelect: (AppTab) -> Unit, onLongPress: () -> Unit, modifier: Modifier) {
    Column(
        modifier
            .combinedClickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onLongClick = onLongPress,
                onClick = { onSelect(t) },
            )
            .padding(vertical = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(
            Modifier
                .size(width = 48.dp, height = 28.dp)
                .clip(RoundedCornerShape(50))
                .background(if (selected) C.AccentSoft else Color.Transparent),
            contentAlignment = Alignment.Center,
        ) {
            Icon(t.icon(), t.title, tint = if (selected) C.Accent else C.TextMuted, modifier = Modifier.size(22.dp))
        }
        Spacer(Modifier.height(3.dp))
        Text(
            t.title,
            color = if (selected) C.Text else C.TextMuted,
            fontSize = 11.sp,
            fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal,
            maxLines = 1,
        )
    }
}

/** Круглая кнопка «Меню» по центру нижней панели. */
@Composable
private fun MenuButton(selected: Boolean, onClick: () -> Unit, modifier: Modifier = Modifier) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Box(
            Modifier
                .size(46.dp)
                .clip(CircleShape)
                .background(if (selected) Brush.linearGradient(listOf(C.Accent, Color(0xFFB0457A))) else Brush.linearGradient(listOf(C.Accent.copy(alpha = 0.85f), C.Accent.copy(alpha = 0.6f))))
                .clickable(onClick = onClick),
            contentAlignment = Alignment.Center,
        ) {
            Icon(if (selected) Icons.Filled.Close else Icons.Filled.Apps, "Меню", tint = Color.White, modifier = Modifier.size(24.dp))
        }
        Spacer(Modifier.height(2.dp))
        Text("Меню", color = if (selected) C.Text else C.TextMuted, fontSize = 10.sp, fontWeight = FontWeight.SemiBold)
    }
}

/** Окно «Порядок кнопок»: стрелками переставляем вкладки, сверху — предпросмотр меню. */
@Composable
private fun TabOrderDialog(settings: Settings, onDismiss: () -> Unit) {
    Dialog(onDismissRequest = onDismiss) {
        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp)).background(C.Surface).padding(18.dp)) {
            Text("Порядок кнопок", color = C.Text, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            Text("Первая кнопка открывается при нажатии «Назад»", color = C.TextMuted, fontSize = 12.sp)
            Spacer(Modifier.height(14.dp))
            Box(Modifier.clip(RoundedCornerShape(14.dp))) {
                BottomBar(settings.tabOrder, settings.tabOrder.firstOrNull() ?: AppTab.Home, {}, {}, menuSelected = false, onMenu = {}, preview = true)
            }
            Spacer(Modifier.height(12.dp))
            settings.tabOrder.forEachIndexed { i, t ->
                Row(
                    Modifier.padding(vertical = 3.dp).fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(C.SurfaceHigh).padding(horizontal = 12.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(t.icon(), null, tint = C.TextDim, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(12.dp))
                    Text(t.title, color = C.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
                    IconCircleButton(Icons.Filled.KeyboardArrowUp, "Выше", { if (i > 0) settings.move(t, -1) },
                        tint = if (i > 0) C.Text else C.Stroke, background = C.Surface, size = 34.dp)
                    Spacer(Modifier.width(6.dp))
                    val last = i == settings.tabOrder.lastIndex
                    IconCircleButton(Icons.Filled.KeyboardArrowDown, "Ниже", { if (!last) settings.move(t, 1) },
                        tint = if (!last) C.Text else C.Stroke, background = C.Surface, size = 34.dp)
                }
            }
            Spacer(Modifier.height(14.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                SecondaryButton("Сбросить", null, onClick = { settings.resetOrder() }, modifier = Modifier.weight(1f))
                PrimaryButton("Готово", null, onClick = onDismiss, modifier = Modifier.weight(1f))
            }
        }
    }
}

/** Заставка показана в этом запуске процесса. */
private var splashShown = false

private val splashSteps = listOf("Загружаем каталог…", "Подключаем аккаунт…", "Готовим плеер…", "Почти готово…")

@Composable
private fun Splash(onDone: () -> Unit) {
    val scale = remember { Animatable(0.85f) }
    val alpha = remember { Animatable(0f) }
    val loading = remember { Animatable(0f) }
    LaunchedEffect(Unit) {
        launch { alpha.animateTo(1f, tween(450)) }
        launch { scale.animateTo(1f, tween(800, easing = FastOutSlowInEasing)) }
        // Симуляция загрузки: полоса внизу экрана с этапами.
        loading.animateTo(0.42f, tween(520, easing = FastOutSlowInEasing))
        loading.animateTo(0.71f, tween(420))
        loading.animateTo(0.93f, tween(380))
        loading.animateTo(1f, tween(220))
        delay(160)
        onDone()
    }
    Box(
        Modifier
            .fillMaxSize()
            .background(Brush.verticalGradient(listOf(Color(0xFF1A1020), C.Bg, C.Bg)))
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
        contentAlignment = Alignment.Center,
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            modifier = Modifier.graphicsLayer {
                scaleX = scale.value
                scaleY = scale.value
                this.alpha = alpha.value
            },
        ) {
            RaccoonEmblem(150.dp)
            Spacer(Modifier.height(22.dp))
            Row {
                Text("Anime", color = C.Text, fontSize = 30.sp, fontWeight = FontWeight.ExtraBold)
                Text("droch", color = C.Accent, fontSize = 30.sp, fontWeight = FontWeight.ExtraBold)
            }
            Spacer(Modifier.height(4.dp))
            Text("Смотри · прокачивайся · собирай титулы", color = C.TextDim, fontSize = 14.sp)
        }
        Column(
            Modifier.align(Alignment.BottomCenter).fillMaxWidth().navigationBarsPadding().padding(horizontal = 40.dp, vertical = 28.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            val p = loading.value
            val step = splashSteps[(p * splashSteps.size).toInt().coerceIn(0, splashSteps.lastIndex)]
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(step, color = C.TextMuted, fontSize = 12.sp, modifier = Modifier.weight(1f))
                Text("${(p * 100).toInt()}%", color = C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.height(8.dp))
            Box(Modifier.fillMaxWidth().height(6.dp).clip(RoundedCornerShape(3.dp)).background(C.Surface)) {
                Box(
                    Modifier.fillMaxHeight().fillMaxWidth(p).clip(RoundedCornerShape(3.dp))
                        .background(Brush.horizontalGradient(listOf(C.Accent, Color(0xFFA78BFA)))),
                )
            }
        }
    }
}
