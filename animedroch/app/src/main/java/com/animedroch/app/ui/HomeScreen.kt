package com.animedroch.app.ui

import androidx.compose.animation.animateContentSize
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
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.JikanApi
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.absoluteValue

/** Онлайн-подборки с MyAnimeList (дополнение к встроенному каталогу). */
class OnlineState(private val scope: CoroutineScope) {
    var airing by mutableStateOf<List<Anime>>(emptyList())
    var upcoming by mutableStateOf<List<Anime>>(emptyList())
    var loading by mutableStateOf(false)
    var failed by mutableStateOf(false)

    fun load() {
        if (loading) return
        loading = true
        failed = false
        scope.launch {
            try {
                if (airing.isEmpty()) airing = Catalog.localize(JikanApi.seasonNow())
                if (upcoming.isEmpty()) upcoming = Catalog.localize(JikanApi.upcoming())
            } catch (e: Exception) {
                failed = true
            } finally {
                loading = false
            }
        }
    }
}

@Composable
fun HomeScreen(
    online: OnlineState,
    library: Library,
    nickname: String,
    listState: LazyListState,
    onOpen: (Anime) -> Unit,
    onAddToList: (Anime) -> Unit,
    onGenre: (String) -> Unit,
    onSection: (String) -> Unit,
    onStatus: (String) -> Unit,
    onSearch: () -> Unit,
    onNotifications: () -> Unit,
) {
    LaunchedEffect(Unit) { if (online.airing.isEmpty() && !online.failed) online.load() }
    val picks = remember { Catalog.editorsPicks.mapNotNull { Catalog.get(it) } }

    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 120.dp),
    ) {
        item {
            Row(
                Modifier
                    .fillMaxWidth()
                    .statusBarsPadding()
                    .padding(start = 18.dp, end = 14.dp, top = 12.dp, bottom = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                AppLogo(Modifier.weight(1f))
                TopRoundButton(Icons.Filled.Search, "Поиск", Accent(C.Cyan, C.Green), onSearch)
                Spacer(Modifier.width(8.dp))
                TopRoundButton(Icons.Filled.Notifications, "Уведомления", Accent(C.Pink, C.Orange), onNotifications)
            }
        }

        item {
            Column(
                Modifier
                    .padding(horizontal = 18.dp, vertical = 8.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(24.dp))
                    .background(Brush.linearGradient(listOf(C.Pink.copy(alpha = 0.35f), C.Purple.copy(alpha = 0.30f), C.Cyan.copy(alpha = 0.25f))))
                    .border(1.dp, BrandBrush, RoundedCornerShape(24.dp))
                    .padding(18.dp),
            ) {
                Text("Привет, $nickname! 👋", color = C.Text, fontSize = 22.sp, fontWeight = FontWeight.Black)
                Spacer(Modifier.height(4.dp))
                Text(
                    "В каталоге ${Catalog.all.size} тайтлов. Выбирай, что посмотреть, и собирай свои списки.",
                    color = C.TextDim,
                    fontSize = 13.sp,
                    lineHeight = 18.sp,
                )
            }
        }

        item {
            Column {
                Spacer(Modifier.height(14.dp))
                SectionHeader("Выбор редакции", "🌟", Accent(C.Pink, C.Purple))
                Spacer(Modifier.height(12.dp))
                HeroPager(picks, onOpen, onAddToList)
            }
        }

        item {
            Column {
                Spacer(Modifier.height(24.dp))
                SectionHeader("Мои списки", "📚", Accent(C.Orange, C.Yellow), action = "Все →", onAction = { onStatus("all") })
                Spacer(Modifier.height(12.dp))
                LazyRow(
                    contentPadding = PaddingValues(horizontal = 18.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    items(ListStatus.entries) { s ->
                        StatusTile(s.emoji, s.title, library.count(s), statusAccent(s)) { onStatus(s.name) }
                    }
                    item { StatusTile("❤️", "Любимое", library.favoriteCount(), FavoriteAccent) { onStatus("fav") } }
                }
            }
        }

        item {
            Column {
                Spacer(Modifier.height(24.dp))
                SectionHeader("Жанры", "🎨", Accent(C.Green, C.Cyan))
                Spacer(Modifier.height(12.dp))
                LazyRow(
                    contentPadding = PaddingValues(horizontal = 18.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(Catalog.genres) { g ->
                        ColorChip("${Catalog.genreEmoji[g] ?: "✨"} $g", accentFor(g), selected = true) { onGenre(g) }
                    }
                }
            }
        }

        Catalog.sections.forEach { section ->
            item(key = "sec_${section.key}") {
                val accent = sectionAccent(section.key)
                PosterRow(
                    title = section.title,
                    emoji = section.emoji,
                    accent = accent,
                    list = Catalog.inSection(section.key),
                    library = library,
                    onOpen = onOpen,
                    onAll = { onSection(section.key) },
                )
            }
        }

        item {
            Column {
                Spacer(Modifier.height(30.dp))
                SectionHeader("Онлайн: сезон сейчас", "📡", Accent(C.Cyan, C.Blue))
                Spacer(Modifier.height(12.dp))
                when {
                    online.failed && online.airing.isEmpty() -> OnlineNote { online.load() }
                    else -> LazyRow(
                        contentPadding = PaddingValues(horizontal = 18.dp),
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) {
                        if (online.airing.isEmpty()) {
                            items(5) { ShimmerBox(Modifier.width(132.dp).aspectRatio(0.7f)) }
                        } else {
                            items(online.airing, key = { it.id }) { a ->
                                PosterCard(a, onClick = { onOpen(a) }, accent = Accent(C.Cyan, C.Blue))
                            }
                        }
                    }
                }
            }
        }

        if (online.upcoming.isNotEmpty()) {
            item {
                Column {
                    Spacer(Modifier.height(28.dp))
                    SectionHeader("Скоро выйдет", "⏳", Accent(C.Yellow, C.Orange))
                    Spacer(Modifier.height(12.dp))
                    LazyRow(
                        contentPadding = PaddingValues(horizontal = 18.dp),
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) {
                        items(online.upcoming, key = { it.id }) { a -> UpcomingCard(a) { onOpen(a) } }
                    }
                }
            }
        }
    }
}

@Composable
fun TopRoundButton(icon: ImageVector, desc: String, accent: Accent, onClick: () -> Unit) {
    Box(
        Modifier
            .size(44.dp)
            .clip(CircleShape)
            .background(accent.brush)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, desc, tint = Color.White, modifier = Modifier.size(22.dp))
    }
}

@Composable
private fun StatusTile(emoji: String, title: String, count: Int, accent: Accent, onClick: () -> Unit) {
    Column(
        Modifier
            .width(112.dp)
            .clip(RoundedCornerShape(20.dp))
            .background(accent.brush)
            .clickable(onClick = onClick)
            .padding(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(emoji, fontSize = 20.sp)
            Spacer(Modifier.weight(1f))
            Text(count.toString(), color = Color.White, fontSize = 22.sp, fontWeight = FontWeight.Black)
        }
        Spacer(Modifier.height(10.dp))
        Text(title, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
    }
}

@Composable
private fun HeroPager(list: List<Anime>, onOpen: (Anime) -> Unit, onAddToList: (Anime) -> Unit) {
    if (list.isEmpty()) return
    val pager = rememberPagerState { list.size }
    LaunchedEffect(pager, list.size) {
        while (true) {
            delay(5500)
            if (!pager.isScrollInProgress) pager.animateScrollToPage((pager.currentPage + 1) % list.size)
        }
    }
    Column {
        HorizontalPager(
            state = pager,
            contentPadding = PaddingValues(horizontal = 26.dp),
            pageSpacing = 14.dp,
        ) { page ->
            val anime = list[page]
            val accent = Accents[page % Accents.size]
            val offset = ((pager.currentPage - page) + pager.currentPageOffsetFraction).absoluteValue
            val scale = 1f - 0.08f * offset.coerceIn(0f, 1f)
            Box(
                Modifier
                    .graphicsLayer { scaleX = scale; scaleY = scale }
                    .fillMaxWidth()
                    .height(440.dp)
                    .clip(RoundedCornerShape(30.dp))
                    .background(accent.brush)
                    .padding(3.dp)
                    .clip(RoundedCornerShape(27.dp))
                    .clickable { onOpen(anime) },
            ) {
                Poster(anime.imageUrl, anime.title, Modifier.fillMaxSize(), corner = 27.dp)
                Box(
                    Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                0f to Color.Transparent,
                                0.40f to Color(0x220E0820),
                                1f to Color(0xF50E0820),
                            ),
                        ),
                )
                Row(Modifier.padding(14.dp)) {
                    Text(
                        "★ ВЫБОР РЕДАКЦИИ",
                        color = Color.White,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.Black,
                        letterSpacing = 1.sp,
                        modifier = Modifier
                            .clip(RoundedCornerShape(8.dp))
                            .background(accent.horizontal)
                            .padding(horizontal = 10.dp, vertical = 5.dp),
                    )
                    Spacer(Modifier.width(8.dp))
                    ScoreBadge(anime.score, Modifier.padding(top = 1.dp))
                }
                Column(Modifier.align(Alignment.BottomStart).padding(18.dp)) {
                    Text(
                        anime.title,
                        color = Color.White,
                        fontSize = 25.sp,
                        fontWeight = FontWeight.Black,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                        lineHeight = 29.sp,
                    )
                    Spacer(Modifier.height(6.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                        anime.genres.take(3).forEach { MiniGenre(it) }
                    }
                    Spacer(Modifier.height(8.dp))
                    Text(
                        anime.synopsis ?: "",
                        color = C.TextDim,
                        fontSize = 13.sp,
                        lineHeight = 17.sp,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Spacer(Modifier.height(14.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        GradientButton("Подробнее", Icons.Filled.Info, onClick = { onOpen(anime) }, brush = accent.horizontal, modifier = Modifier.weight(1f))
                        Spacer(Modifier.width(10.dp))
                        Box(
                            Modifier
                                .size(50.dp)
                                .clip(RoundedCornerShape(16.dp))
                                .background(Color(0x33FFFFFF))
                                .border(1.dp, Color(0x55FFFFFF), RoundedCornerShape(16.dp))
                                .clickable { onAddToList(anime) },
                            contentAlignment = Alignment.Center,
                        ) { Icon(Icons.Filled.Add, "В список", tint = Color.White) }
                    }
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
                        .width(if (selected) 24.dp else 6.dp)
                        .clip(CircleShape)
                        .background(if (selected) Accents[i % Accents.size].horizontal else Brush.linearGradient(listOf(C.Stroke, C.Stroke))),
                )
            }
        }
    }
}

@Composable
private fun PosterRow(
    title: String,
    emoji: String,
    accent: Accent,
    list: List<Anime>,
    library: Library,
    onOpen: (Anime) -> Unit,
    onAll: () -> Unit,
) {
    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader(title, emoji, accent, action = "Все →", onAction = onAll)
        Spacer(Modifier.height(12.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            itemsIndexed(list, key = { _, a -> a.id }) { i, a ->
                val e = library.entry(a.id)
                if (i == 0 && title.isNotEmpty()) {
                    RankedCard(a, accent) { onOpen(a) }
                } else {
                    PosterCard(a, onClick = { onOpen(a) }, accent = accent, status = e?.status, favorite = e?.favorite ?: false)
                }
            }
        }
    }
}

/** Первая карточка раздела — крупнее, с цифрой «1». */
@Composable
private fun RankedCard(anime: Anime, accent: Accent, onClick: () -> Unit) {
    Box(
        Modifier
            .width(196.dp)
            .height(196.dp)
            .clip(RoundedCornerShape(18.dp))
            .clickable(onClick = onClick),
    ) {
        Text(
            "1",
            modifier = Modifier.align(Alignment.BottomStart).offset(x = 2.dp, y = 26.dp),
            style = TextStyle(
                brush = Brush.verticalGradient(listOf(accent.a, accent.b, Color.Transparent)),
                fontSize = 130.sp,
                fontWeight = FontWeight.Black,
                fontStyle = FontStyle.Italic,
            ),
        )
        Box(
            Modifier
                .align(Alignment.TopEnd)
                .width(136.dp)
                .fillMaxHeight()
                .clip(RoundedCornerShape(18.dp))
                .background(accent.brush)
                .padding(2.dp),
        ) {
            Poster(anime.imageUrl, anime.title, Modifier.fillMaxSize(), corner = 16.dp)
            ScoreBadge(anime.score, Modifier.align(Alignment.TopStart).padding(6.dp))
        }
    }
}

@Composable
private fun UpcomingCard(anime: Anime, onClick: () -> Unit) {
    Row(
        Modifier
            .width(300.dp)
            .height(134.dp)
            .clip(RoundedCornerShape(22.dp))
            .background(Brush.linearGradient(listOf(C.Yellow.copy(alpha = 0.2f), C.Orange.copy(alpha = 0.12f))))
            .border(1.dp, Brush.linearGradient(listOf(C.Yellow, C.Orange)), RoundedCornerShape(22.dp))
            .clickable(onClick = onClick)
            .padding(10.dp),
    ) {
        Poster(anime.imageUrl, anime.title, Modifier.width(82.dp).fillMaxHeight(), corner = 14.dp)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f).padding(vertical = 4.dp)) {
            Text("СКОРО", color = C.Yellow, fontSize = 10.sp, fontWeight = FontWeight.Black, letterSpacing = 2.sp)
            Spacer(Modifier.height(4.dp))
            Text(anime.title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 19.sp)
            Spacer(Modifier.weight(1f))
            Text(anime.genres.take(2).joinToString(" • ").ifBlank { typeRu(anime.type) ?: "" }, color = C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun OnlineNote(onRetry: () -> Unit) {
    Row(
        Modifier
            .padding(horizontal = 18.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(18.dp))
            .background(C.Surface)
            .border(1.dp, Brush.linearGradient(listOf(C.Cyan, C.Blue)), RoundedCornerShape(18.dp))
            .clickable(onClick = onRetry)
            .padding(16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text("📡", fontSize = 24.sp)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text("Онлайн-подборки недоступны", color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.Bold)
            Text("Каталог работает и без интернета. Нажми, чтобы повторить.", color = C.TextDim, fontSize = 12.sp)
        }
    }
}
