@file:OptIn(ExperimentalFoundationApi::class)

package com.animedroch.app.ui

import androidx.compose.animation.animateContentSize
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
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Genres
import com.animedroch.app.data.JikanApi
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.absoluteValue

class HomeState(private val scope: CoroutineScope) {
    var airing by mutableStateOf<List<Anime>>(emptyList())
    var season by mutableStateOf<List<Anime>>(emptyList())
    var top by mutableStateOf<List<Anime>>(emptyList())
    var popular by mutableStateOf<List<Anime>>(emptyList())
    var upcoming by mutableStateOf<List<Anime>>(emptyList())
    var loading by mutableStateOf(false)
    var error by mutableStateOf<String?>(null)

    fun load() {
        if (loading) return
        loading = true
        error = null
        scope.launch {
            try {
                if (airing.isEmpty()) airing = JikanApi.topAiring()
                if (season.isEmpty()) season = JikanApi.seasonNow()
                if (top.isEmpty()) top = JikanApi.topAllTime()
                if (popular.isEmpty()) popular = JikanApi.popular()
                if (upcoming.isEmpty()) upcoming = JikanApi.upcoming()
            } catch (e: Exception) {
                error = "Проверьте интернет и попробуйте снова"
            } finally {
                loading = false
            }
        }
    }
}

@Composable
fun HomeScreen(
    state: HomeState,
    listState: LazyListState,
    onOpen: (Anime) -> Unit,
    onGenre: (Int) -> Unit,
    onNotifications: () -> Unit,
) {
    LaunchedEffect(Unit) { if (state.airing.isEmpty() && state.error == null) state.load() }

    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 110.dp),
    ) {
        item { HomeTopBar(onNotifications) }
        item {
            Column(Modifier.padding(start = 20.dp, end = 20.dp, top = 6.dp, bottom = 20.dp)) {
                Text("Привет, отаку! ✨", color = C.TextDim, fontSize = 14.sp)
                Text("Что смотрим сегодня?", color = C.Text, fontSize = 26.sp, fontWeight = FontWeight.ExtraBold)
            }
        }

        item {
            if (state.airing.isNotEmpty()) HeroPager(state.airing, onOpen)
            else if (state.error == null) ShimmerBox(Modifier.padding(horizontal = 28.dp).fillMaxWidth().height(420.dp), 28.dp)
        }

        if (state.error != null && state.airing.isEmpty()) {
            item { ErrorBox(state.error!!, onRetry = { state.load() }) }
        }

        item {
            LazyRow(
                modifier = Modifier.padding(top = 22.dp),
                contentPadding = PaddingValues(horizontal = 20.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                items(Genres) { g -> GenreChip(g.name, false) { onGenre(g.id) } }
            }
        }

        item { PosterRow("Онгоинги сезона", "🔥", state.season, onOpen) }
        item { TopRow(state.top, onOpen) }
        item { PosterRow("Популярное", "💜", state.popular, onOpen) }
        item { UpcomingRow(state.upcoming, onOpen) }

        if (state.error != null && state.airing.isNotEmpty()) {
            item { ErrorBox(state.error!!, onRetry = { state.load() }) }
        }
    }
}

@Composable
private fun HomeTopBar(onNotifications: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .statusBarsPadding()
            .padding(start = 20.dp, end = 14.dp, top = 10.dp, bottom = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        LogoAvatar(42.dp)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            GradientText("ANIMEDROCH", size = 22.sp, letterSpacing = 2.sp)
            Text("アニメドロチ", color = C.Cyan, fontSize = 11.sp, letterSpacing = 3.sp)
        }
        Box(
            Modifier
                .size(44.dp)
                .clip(CircleShape)
                .background(C.Surface)
                .border(1.dp, C.Stroke, CircleShape)
                .clickable(onClick = onNotifications),
            contentAlignment = Alignment.Center,
        ) {
            Icon(Icons.Filled.Notifications, "Уведомления", tint = C.Text, modifier = Modifier.size(22.dp))
            Box(
                Modifier
                    .align(Alignment.TopEnd)
                    .offset(x = (-11).dp, y = 11.dp)
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(C.Pink),
            )
        }
    }
}

@Composable
private fun HeroPager(list: List<Anime>, onOpen: (Anime) -> Unit) {
    val pager = rememberPagerState { list.size }
    LaunchedEffect(pager, list.size) {
        while (true) {
            delay(5000)
            if (!pager.isScrollInProgress && list.isNotEmpty()) {
                pager.animateScrollToPage((pager.currentPage + 1) % list.size)
            }
        }
    }
    Column {
        HorizontalPager(
            state = pager,
            contentPadding = PaddingValues(horizontal = 28.dp),
            pageSpacing = 14.dp,
        ) { page ->
            val anime = list[page]
            val offset = ((pager.currentPage - page) + pager.currentPageOffsetFraction).absoluteValue
            val scale = 1f - 0.08f * offset.coerceIn(0f, 1f)
            Box(
                Modifier
                    .graphicsLayer { scaleX = scale; scaleY = scale }
                    .fillMaxWidth()
                    .height(420.dp)
                    .clip(RoundedCornerShape(28.dp))
                    .border(1.5.dp, BrandBrush, RoundedCornerShape(28.dp))
                    .clickable { onOpen(anime) },
            ) {
                Poster(anime.imageUrl, Modifier.fillMaxSize(), corner = 28.dp)
                Box(
                    Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                0f to Color.Transparent,
                                0.45f to Color(0x330B0812),
                                1f to Color(0xF20B0812),
                            ),
                        ),
                )
                Row(Modifier.padding(16.dp)) {
                    Text(
                        "#${page + 1} В ЭФИРЕ",
                        color = Color.White,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = 1.sp,
                        modifier = Modifier
                            .clip(RoundedCornerShape(8.dp))
                            .background(PinkPurpleBrush)
                            .padding(horizontal = 10.dp, vertical = 5.dp),
                    )
                    Spacer(Modifier.width(8.dp))
                    ScoreBadge(anime.score, Modifier.padding(top = 1.dp))
                }
                Column(
                    Modifier
                        .align(Alignment.BottomStart)
                        .padding(18.dp),
                ) {
                    Text(
                        anime.title,
                        color = Color.White,
                        fontSize = 24.sp,
                        fontWeight = FontWeight.ExtraBold,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                        lineHeight = 28.sp,
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        (listOf(anime.subtitle()) + anime.genres.take(2)).filter { it.isNotBlank() }.joinToString(" • "),
                        color = C.TextDim,
                        fontSize = 13.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Spacer(Modifier.height(14.dp))
                    GradientButton("Смотреть", Icons.Filled.PlayArrow, onClick = { onOpen(anime) })
                }
            }
        }
        Spacer(Modifier.height(14.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
            repeat(list.size) { i ->
                val selected = i == pager.currentPage
                Box(
                    Modifier
                        .padding(horizontal = 3.dp)
                        .animateContentSize()
                        .height(6.dp)
                        .width(if (selected) 22.dp else 6.dp)
                        .clip(CircleShape)
                        .background(if (selected) PinkPurpleBrush else Brush.linearGradient(listOf(C.Stroke, C.Stroke))),
                )
            }
        }
    }
}

@Composable
private fun PosterRow(title: String, emoji: String, list: List<Anime>, onOpen: (Anime) -> Unit) {
    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader(title, emoji)
        Spacer(Modifier.height(14.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 20.dp),
            horizontalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            if (list.isEmpty()) {
                items(5) { ShimmerBox(Modifier.width(130.dp).aspectRatio(0.7f)) }
            } else {
                items(list, key = { it.id }) { PosterCard(it, 130.dp, onClick = { onOpen(it) }) }
            }
        }
    }
}

@Composable
private fun TopRow(list: List<Anime>, onOpen: (Anime) -> Unit) {
    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader("Топ всех времён", "🏆")
        Spacer(Modifier.height(14.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 20.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            if (list.isEmpty()) {
                items(4) { ShimmerBox(Modifier.width(180.dp).height(190.dp)) }
            } else {
                itemsIndexed(list.take(10), key = { _, a -> a.id }) { i, anime ->
                    Box(
                        Modifier
                            .width(186.dp)
                            .height(196.dp)
                            .clip(RoundedCornerShape(16.dp))
                            .clickable { onOpen(anime) },
                    ) {
                        Text(
                            "${i + 1}",
                            modifier = Modifier.align(Alignment.BottomStart).offset(x = (-4).dp, y = 22.dp),
                            style = TextStyle(
                                brush = Brush.verticalGradient(listOf(C.Pink, C.Purple, Color(0x008B5CF6))),
                                fontSize = 120.sp,
                                fontWeight = FontWeight.Black,
                                fontStyle = FontStyle.Italic,
                            ),
                        )
                        Box(
                            Modifier
                                .align(Alignment.TopEnd)
                                .width(132.dp)
                                .height(188.dp),
                        ) {
                            Poster(anime.imageUrl, Modifier.fillMaxSize())
                            ScoreBadge(anime.score, Modifier.align(Alignment.TopStart).padding(7.dp))
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun UpcomingRow(list: List<Anime>, onOpen: (Anime) -> Unit) {
    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader("Скоро выйдет", "⏳")
        Spacer(Modifier.height(14.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 20.dp),
            horizontalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            if (list.isEmpty()) {
                items(3) { ShimmerBox(Modifier.width(290.dp).height(130.dp)) }
            } else {
                items(list, key = { it.id }) { anime ->
                    Row(
                        Modifier
                            .width(300.dp)
                            .height(134.dp)
                            .clip(RoundedCornerShape(20.dp))
                            .background(C.Surface)
                            .border(1.dp, C.Stroke, RoundedCornerShape(20.dp))
                            .clickable { onOpen(anime) }
                            .padding(10.dp),
                    ) {
                        Poster(anime.imageUrl, Modifier.width(80.dp).fillMaxHeight(), corner = 14.dp)
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f).padding(vertical = 4.dp)) {
                            Text(
                                "СКОРО",
                                color = C.Cyan,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Black,
                                letterSpacing = 2.sp,
                            )
                            Spacer(Modifier.height(4.dp))
                            Text(
                                anime.title,
                                color = C.Text,
                                fontSize = 15.sp,
                                fontWeight = FontWeight.Bold,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis,
                                lineHeight = 19.sp,
                            )
                            Spacer(Modifier.weight(1f))
                            Text(
                                anime.genres.take(2).joinToString(" • ").ifBlank { anime.type ?: "" },
                                color = C.TextMuted,
                                fontSize = 12.sp,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                        }
                    }
                }
            }
        }
    }
}
