@file:OptIn(ExperimentalFoundationApi::class)

package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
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
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CollectionsBookmark
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material.icons.filled.KeyboardArrowUp
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.VideoLibrary
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.animedroch.app.R
import com.animedroch.app.data.Anime
import com.animedroch.app.data.AppTab
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Library
import com.animedroch.app.data.Settings
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

fun AppTab.icon(): ImageVector = when (this) {
    AppTab.Home -> Icons.Filled.Home
    AppTab.Catalog -> Icons.Filled.VideoLibrary
    AppTab.Search -> Icons.Filled.Search
    AppTab.Lists -> Icons.Filled.CollectionsBookmark
    AppTab.Profile -> Icons.Filled.Person
}

@Composable
fun AnimedrochApp(library: Library, settings: Settings) {
    var showSplash by rememberSaveable { mutableStateOf(true) }
    Box(Modifier.fillMaxSize().background(C.Bg)) {
        AuroraBackground()
        MainContent(library, settings)
        AnimatedVisibility(visible = showSplash, enter = fadeIn(), exit = fadeOut(tween(450))) {
            Splash(onDone = { showSplash = false })
        }
    }
}

@Composable
private fun MainContent(library: Library, settings: Settings) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val online = remember { OnlineState(scope) }
    val search = remember { SearchState(scope) }
    val homeList = rememberLazyListState()
    var tab by rememberSaveable { mutableStateOf(AppTab.Home) }
    val stack = remember { mutableStateListOf<Anime>() }
    var sheetFor by remember { mutableStateOf<Anime?>(null) }
    var editTabs by remember { mutableStateOf(false) }

    var catalogSection by rememberSaveable { mutableStateOf<String?>(null) }
    var catalogGenre by rememberSaveable { mutableStateOf<String?>(null) }
    var catalogSort by rememberSaveable { mutableStateOf(CatalogSort.Score) }
    var listFilter by rememberSaveable { mutableStateOf("all") }

    val homeTab = settings.tabOrder.firstOrNull() ?: AppTab.Home
    BackHandler(enabled = stack.isNotEmpty() || tab != homeTab) {
        if (stack.isNotEmpty()) stack.removeAt(stack.lastIndex) else tab = homeTab
    }

    val open: (Anime) -> Unit = { stack.add(Catalog.localize(it)) }
    val addToList: (Anime) -> Unit = { sheetFor = Catalog.localize(it) }
    val openStatus: (String) -> Unit = { listFilter = it; tab = AppTab.Lists }

    Box(Modifier.fillMaxSize()) {
        AnimatedContent(
            targetState = tab,
            transitionSpec = { fadeIn(tween(220)) togetherWith fadeOut(tween(160)) },
            label = "tabs",
        ) { current ->
            when (current) {
                AppTab.Home -> HomeScreen(
                    online = online,
                    library = library,
                    nickname = settings.nickname,
                    listState = homeList,
                    onOpen = open,
                    onAddToList = addToList,
                    onGenre = { g -> catalogGenre = g; catalogSection = null; tab = AppTab.Catalog },
                    onSection = { s -> catalogSection = s; catalogGenre = null; tab = AppTab.Catalog },
                    onStatus = openStatus,
                    onSearch = { tab = AppTab.Search },
                    onNotifications = {
                        Toast.makeText(context, "Новых уведомлений нет 💤", Toast.LENGTH_SHORT).show()
                    },
                )
                AppTab.Catalog -> CatalogScreen(
                    section = catalogSection,
                    genre = catalogGenre,
                    sort = catalogSort,
                    library = library,
                    onSection = { catalogSection = it },
                    onGenre = { catalogGenre = it },
                    onSort = { catalogSort = it },
                    onOpen = open,
                )
                AppTab.Search -> SearchScreen(search, library, onOpen = open)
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
                    onStatus = openStatus,
                    onEditTabs = { editTabs = true },
                )
            }
        }

        BottomBar(
            tabs = settings.tabOrder,
            current = tab,
            onSelect = { tab = it },
            onLongPress = { editTabs = true },
            modifier = Modifier.align(Alignment.BottomCenter),
        )

        AnimatedContent(
            targetState = stack.lastOrNull(),
            transitionSpec = {
                (slideInHorizontally(tween(300)) { it / 3 } + fadeIn(tween(300))) togetherWith
                    (slideOutHorizontally(tween(250)) { it / 4 } + fadeOut(tween(200)))
            },
            label = "details",
        ) { anime ->
            if (anime != null) {
                DetailsScreen(
                    initial = anime,
                    library = library,
                    onOpen = open,
                    onAddToList = addToList,
                    onBack = { if (stack.isNotEmpty()) stack.removeAt(stack.lastIndex) },
                )
            } else {
                Box(Modifier)
            }
        }
    }

    sheetFor?.let { a -> StatusSheet(a, library, onDismiss = { sheetFor = null }) }

    if (editTabs) {
        TabOrderDialog(settings, onDismiss = { editTabs = false })
    }
}

@Composable
private fun BottomBar(
    tabs: List<AppTab>,
    current: AppTab,
    onSelect: (AppTab) -> Unit,
    onLongPress: () -> Unit,
    modifier: Modifier = Modifier,
    preview: Boolean = false,
) {
    Box(
        modifier
            .fillMaxWidth()
            .then(
                if (preview) Modifier
                else Modifier
                    .background(Brush.verticalGradient(listOf(Color.Transparent, C.Bg.copy(alpha = 0.85f), C.Bg)))
                    .navigationBarsPadding()
                    .padding(start = 12.dp, end = 12.dp, top = 18.dp, bottom = 10.dp),
            ),
    ) {
        Row(
            Modifier
                .fillMaxWidth()
                .height(70.dp)
                .shadow(24.dp, RoundedCornerShape(28.dp), ambientColor = C.Pink, spotColor = C.Magenta)
                .clip(RoundedCornerShape(28.dp))
                .background(C.Surface)
                .border(1.5.dp, BrandBrush, RoundedCornerShape(28.dp))
                .padding(horizontal = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceAround,
        ) {
            tabs.forEach { t ->
                val selected = t == current
                val accent = tabAccent(t)
                val scale by animateFloatAsState(if (selected) 1f else 0.9f, label = "tabScale")
                Column(
                    Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(18.dp))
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
                            .scale(scale)
                            .size(width = 48.dp, height = 32.dp)
                            .clip(RoundedCornerShape(50))
                            .then(if (selected) Modifier.background(accent.brush) else Modifier),
                        contentAlignment = Alignment.Center,
                    ) {
                        Icon(t.icon(), t.title, tint = if (selected) Color.White else accent.a.copy(alpha = 0.75f), modifier = Modifier.size(22.dp))
                    }
                    Spacer(Modifier.height(3.dp))
                    Text(
                        t.title,
                        color = if (selected) C.Text else C.TextMuted,
                        fontSize = 10.sp,
                        fontWeight = if (selected) FontWeight.Black else FontWeight.Medium,
                        maxLines = 1,
                    )
                }
            }
        }
    }
}

/** Окно «Порядок кнопок»: стрелками двигаем вкладки, сверху — живой предпросмотр меню. */
@Composable
private fun TabOrderDialog(settings: Settings, onDismiss: () -> Unit) {
    Dialog(onDismissRequest = onDismiss) {
        Column(
            Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(28.dp))
                .background(C.Surface)
                .border(1.5.dp, BrandBrush, RoundedCornerShape(28.dp))
                .padding(18.dp),
        ) {
            GradientText("Порядок кнопок", size = 22.sp)
            Text("Двигай кнопки стрелками. Первая кнопка открывается кнопкой «Назад».", color = C.TextDim, fontSize = 12.sp)
            Spacer(Modifier.height(14.dp))
            BottomBar(settings.tabOrder, settings.tabOrder.firstOrNull() ?: AppTab.Home, {}, {}, preview = true)
            Spacer(Modifier.height(14.dp))
            settings.tabOrder.forEachIndexed { i, t ->
                val accent = tabAccent(t)
                Row(
                    Modifier
                        .padding(vertical = 4.dp)
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(16.dp))
                        .background(accent.soft)
                        .padding(horizontal = 10.dp, vertical = 6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text("${i + 1}", color = accent.a, fontSize = 15.sp, fontWeight = FontWeight.Black, modifier = Modifier.width(20.dp))
                    Box(
                        Modifier.size(34.dp).clip(RoundedCornerShape(11.dp)).background(accent.brush),
                        contentAlignment = Alignment.Center,
                    ) { Icon(t.icon(), null, tint = Color.White, modifier = Modifier.size(19.dp)) }
                    Spacer(Modifier.width(10.dp))
                    Text(t.title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    ArrowButton(Icons.Filled.KeyboardArrowUp, enabled = i > 0) { settings.move(t, -1) }
                    Spacer(Modifier.width(6.dp))
                    ArrowButton(Icons.Filled.KeyboardArrowDown, enabled = i < settings.tabOrder.lastIndex) { settings.move(t, 1) }
                }
            }
            Spacer(Modifier.height(14.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlineButton("Сбросить", null, onClick = { settings.resetOrder() }, modifier = Modifier.weight(1f))
                GradientButton("Готово", null, onClick = onDismiss, modifier = Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun ArrowButton(icon: ImageVector, enabled: Boolean, onClick: () -> Unit) {
    Box(
        Modifier
            .size(34.dp)
            .clip(CircleShape)
            .background(if (enabled) C.SurfaceHigh else Color.Transparent)
            .clickable(enabled = enabled, onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, null, tint = if (enabled) C.Text else C.Stroke)
    }
}

@Composable
private fun Splash(onDone: () -> Unit) {
    val scale = remember { Animatable(0.6f) }
    val alpha = remember { Animatable(0f) }
    LaunchedEffect(Unit) {
        launch { alpha.animateTo(1f, tween(500)) }
        scale.animateTo(1f, tween(900, easing = FastOutSlowInEasing))
        delay(700)
        onDone()
    }

    Box(
        Modifier
            .fillMaxSize()
            .background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
        contentAlignment = Alignment.Center,
    ) {
        AuroraBackground()
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            modifier = Modifier.graphicsLayer {
                scaleX = scale.value
                scaleY = scale.value
                this.alpha = alpha.value
            },
        ) {
            Box(
                Modifier
                    .size(220.dp)
                    .shadow(40.dp, RoundedCornerShape(48.dp), ambientColor = C.Pink, spotColor = C.Magenta)
                    .clip(RoundedCornerShape(48.dp))
                    .background(RainbowBrush)
                    .padding(4.dp),
            ) {
                Image(
                    painterResource(R.drawable.ic_launcher_face),
                    contentDescription = "Animedroch",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier
                        .fillMaxSize()
                        .clip(RoundedCornerShape(44.dp)),
                )
            }
            Spacer(Modifier.height(28.dp))
            AppLogo(emblem = 46.dp, textSize = 28.sp, tagline = false)
            Spacer(Modifier.height(8.dp))
            Text(
                "твой яркий аниме-портал",
                color = C.TextDim,
                fontSize = 14.sp,
                letterSpacing = 1.sp,
                textAlign = TextAlign.Center,
            )
        }
    }
}
