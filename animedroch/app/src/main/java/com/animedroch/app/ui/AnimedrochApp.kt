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
import androidx.compose.foundation.Image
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
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Search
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.R
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Favorites
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

enum class Tab(val title: String, val icon: ImageVector) {
    Home("Главная", Icons.Filled.Home),
    Search("Поиск", Icons.Filled.Search),
    Favorites("Избранное", Icons.Filled.Favorite),
    Profile("Профиль", Icons.Filled.Person),
}

@Composable
fun AnimedrochApp(favorites: Favorites) {
    var showSplash by rememberSaveable { mutableStateOf(true) }

    Box(Modifier.fillMaxSize().background(C.Bg)) {
        MainContent(favorites)
        AnimatedVisibility(visible = showSplash, enter = fadeIn(), exit = fadeOut(tween(450))) {
            Splash(onDone = { showSplash = false })
        }
    }
}

@Composable
private fun MainContent(favorites: Favorites) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val home = remember { HomeState(scope) }
    val search = remember { SearchState(scope) }
    val homeList = rememberLazyListState()
    var tab by rememberSaveable { mutableStateOf(Tab.Home) }
    val stack = remember { mutableStateListOf<Anime>() }

    BackHandler(enabled = stack.isNotEmpty() || tab != Tab.Home) {
        if (stack.isNotEmpty()) stack.removeAt(stack.lastIndex) else tab = Tab.Home
    }

    val open: (Anime) -> Unit = { stack.add(it) }

    Box(Modifier.fillMaxSize()) {
        AnimatedContent(
            targetState = tab,
            transitionSpec = { fadeIn(tween(220)) togetherWith fadeOut(tween(160)) },
            label = "tabs",
        ) { current ->
            when (current) {
                Tab.Home -> HomeScreen(
                    state = home,
                    listState = homeList,
                    onOpen = open,
                    onGenre = { id ->
                        search.query = ""
                        search.genre = null
                        search.selectGenre(id)
                        tab = Tab.Search
                    },
                    onNotifications = {
                        Toast.makeText(context, "Новых уведомлений нет", Toast.LENGTH_SHORT).show()
                    },
                )
                Tab.Search -> SearchScreen(search, onOpen = open)
                Tab.Favorites -> FavoritesScreen(
                    favorites.items,
                    onOpen = open,
                    onExplore = { tab = Tab.Search },
                )
                Tab.Profile -> ProfileScreen(favorites.items, onFavorites = { tab = Tab.Favorites })
            }
        }

        BottomBar(
            current = tab,
            favCount = favorites.items.size,
            onSelect = { tab = it },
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
                    isFavorite = favorites.items.any { it.id == anime.id },
                    onToggleFavorite = { favorites.toggle(it) },
                    onBack = { if (stack.isNotEmpty()) stack.removeAt(stack.lastIndex) },
                )
            } else {
                Box(Modifier)
            }
        }
    }
}

@Composable
private fun BottomBar(current: Tab, favCount: Int, onSelect: (Tab) -> Unit, modifier: Modifier = Modifier) {
    Box(
        modifier
            .fillMaxWidth()
            .background(Brush.verticalGradient(listOf(Color.Transparent, C.Bg.copy(alpha = 0.9f), C.Bg)))
            .navigationBarsPadding()
            .padding(start = 16.dp, end = 16.dp, top = 18.dp, bottom = 12.dp),
    ) {
        Row(
            Modifier
                .fillMaxWidth()
                .height(68.dp)
                .shadow(24.dp, RoundedCornerShape(26.dp), ambientColor = C.Pink, spotColor = C.Pink)
                .clip(RoundedCornerShape(26.dp))
                .background(C.Surface)
                .border(1.dp, C.Stroke, RoundedCornerShape(26.dp))
                .padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceAround,
        ) {
            Tab.entries.forEach { t ->
                val selected = t == current
                val scale by animateFloatAsState(if (selected) 1f else 0.92f, label = "tabScale")
                Column(
                    Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(18.dp))
                        .clickable(
                            interactionSource = remember { MutableInteractionSource() },
                            indication = null,
                        ) { onSelect(t) }
                        .padding(vertical = 6.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Box(
                        Modifier
                            .scale(scale)
                            .size(width = 52.dp, height = 32.dp)
                            .clip(RoundedCornerShape(50))
                            .then(if (selected) Modifier.background(PinkPurpleBrush) else Modifier),
                        contentAlignment = Alignment.Center,
                    ) {
                        Icon(t.icon, t.title, tint = if (selected) Color.White else C.TextMuted, modifier = Modifier.size(22.dp))
                        if (t == Tab.Favorites && favCount > 0 && !selected) {
                            Box(
                                Modifier
                                    .align(Alignment.TopEnd)
                                    .padding(top = 2.dp, end = 8.dp)
                                    .size(8.dp)
                                    .clip(RoundedCornerShape(50))
                                    .background(C.Pink),
                            )
                        }
                    }
                    Spacer(Modifier.height(3.dp))
                    Text(
                        t.title,
                        color = if (selected) C.Text else C.TextMuted,
                        fontSize = 11.sp,
                        fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium,
                    )
                }
            }
        }
    }
}

@Composable
private fun Splash(onDone: () -> Unit) {
    val scale = remember { Animatable(0.7f) }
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
            .background(Brush.radialGradient(listOf(Color(0xFF2A1046), C.Bg)))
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
            Box(
                Modifier
                    .size(236.dp)
                    .shadow(40.dp, RoundedCornerShape(40.dp), ambientColor = C.Pink, spotColor = C.Magenta)
                    .clip(RoundedCornerShape(40.dp))
                    .background(BrandBrush)
                    .padding(3.dp),
            ) {
                Image(
                    painterResource(R.drawable.logo_full),
                    contentDescription = "Animedroch",
                    modifier = Modifier
                        .fillMaxSize()
                        .clip(RoundedCornerShape(37.dp)),
                )
            }
            Spacer(Modifier.height(26.dp))
            GradientText("ANIMEDROCH", size = 32.sp, letterSpacing = 4.sp)
            Spacer(Modifier.height(4.dp))
            Text("твой аниме-портал", color = C.TextDim, fontSize = 14.sp, letterSpacing = 2.sp)
        }
    }
}
