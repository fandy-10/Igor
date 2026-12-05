package com.animedroch.app.ui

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
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Forum
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Notifications
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.WifiOff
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CloudSync
import com.animedroch.app.data.Episode
import com.animedroch.app.data.WatchProgress
import com.animedroch.app.data.AniLibria
import com.animedroch.app.data.OnlineCatalog
import com.animedroch.app.data.Library
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Онлайн-подборки с Shikimori, запасной вариант — Jikan (дополнение к встроенному каталогу). */
class OnlineState(private val scope: CoroutineScope) {
    var airing by mutableStateOf<List<Anime>>(emptyList())
    var upcoming by mutableStateOf<List<Anime>>(emptyList())
    /** Новое в озвучке AniLibria — тайтлы, которые можно сразу смотреть. */
    var dubbed by mutableStateOf<List<Anime>>(emptyList())
    var top by mutableStateOf<List<Anime>>(emptyList())
    var popular by mutableStateOf<List<Anime>>(emptyList())
    var loading by mutableStateOf(false)
    var failed by mutableStateOf(false)

    fun load() {
        if (loading) return
        loading = true
        failed = false
        scope.launch {
            // Подборки грузятся независимо: сбой одной не скрывает остальные.
            if (dubbed.isEmpty()) runCatching { dubbed = Catalog.localize(AniLibria.latest()) }
            try {
                if (airing.isEmpty()) airing = Catalog.localize(OnlineCatalog.seasonNow())
            } catch (e: Exception) {
                failed = true
            }
            if (upcoming.isEmpty()) runCatching { upcoming = Catalog.localize(OnlineCatalog.upcoming()) }
            if (top.isEmpty()) runCatching { top = Catalog.localize(OnlineCatalog.topAllTime()) }
            if (popular.isEmpty()) runCatching { popular = Catalog.localize(OnlineCatalog.popular()) }
            loading = false
        }
    }

    /** Потянули вниз — загрузить подборки заново. */
    fun reload() {
        if (loading) return
        airing = emptyList()
        upcoming = emptyList()
        top = emptyList()
        popular = emptyList()
        dubbed = emptyList()
        load()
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
    onSearch: () -> Unit,
    onNotifications: () -> Unit,
    onChat: () -> Unit,
    progress: WatchProgress,
    onPlay: (Anime, Episode) -> Unit,
) {
    LaunchedEffect(Unit) { if (online.airing.isEmpty() && !online.failed) online.load() }
    val picks = remember { Catalog.editorsPicks.mapNotNull { Catalog.get(it) } }

    var pulled by remember { mutableStateOf(false) }
    LaunchedEffect(online.loading) { if (!online.loading) pulled = false }
    RefreshBox(
        refreshing = pulled && online.loading,
        onRefresh = {
            pulled = true
            online.reload()
            CloudSync.syncNow()
        },
        modifier = Modifier.fillMaxSize(),
    ) {
    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 110.dp),
    ) {
        item {
            Row(
                Modifier
                    .fillMaxWidth()
                    .statusBarsPadding()
                    .padding(start = 20.dp, end = 16.dp, top = 12.dp, bottom = 6.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                AppLogo(Modifier.weight(1f))
                IconCircleButton(Icons.Filled.Search, "Поиск", onSearch)
                Spacer(Modifier.width(8.dp))
                IconCircleButton(Icons.Filled.Forum, "Чат", onChat)
                Spacer(Modifier.width(8.dp))
                NotificationBell(onNotifications, background = C.Surface)
            }
        }
        item {
            Column(Modifier.padding(start = 20.dp, end = 20.dp, top = 14.dp, bottom = 16.dp)) {
                Text("Привет, $nickname", color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
                Text("Что посмотрим сегодня?", color = C.TextDim, fontSize = 14.sp)
            }
        }
        item { HeroPager(picks, library, onOpen, onAddToList) }
        item { ContinueWatchingRow(progress, onPlay) }
        if (online.dubbed.isNotEmpty()) {
            item(key = "dubbed") { OnlineRow("Новое в озвучке AniLibria", online.dubbed, library, onOpen) }
        }

        item {
            Column {
                Spacer(Modifier.height(26.dp))
                SectionHeader("Жанры")
                Spacer(Modifier.height(10.dp))
                LazyRow(
                    contentPadding = PaddingValues(horizontal = 20.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(Catalog.genres) { g -> Chip(g, false, { onGenre(g) }) }
                }
            }
        }

        Catalog.sections.forEach { section ->
            item(key = "sec_${section.key}") {
                PosterRow(section.title, Catalog.inSection(section.key), library, onOpen) { onSection(section.key) }
            }
        }

        item {
            Column {
                Spacer(Modifier.height(28.dp))
                SectionHeader("Сейчас выходит")
                Spacer(Modifier.height(12.dp))
                if (online.failed && online.airing.isEmpty()) {
                    OnlineNote { online.load() }
                } else {
                    LazyRow(
                        contentPadding = PaddingValues(horizontal = 20.dp),
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        if (online.airing.isEmpty()) {
                            items(5) { ShimmerBox(Modifier.width(128.dp).aspectRatio(0.7f)) }
                        } else {
                            items(online.airing, key = { it.id }) { a ->
                                val e = library.entry(a.id)
                                PosterCard(a, onClick = { onOpen(a) }, status = e?.status, favorite = e?.favorite ?: false)
                            }
                        }
                    }
                }
            }
        }

        if (online.top.isNotEmpty()) {
            item(key = "top") { OnlineRow("Топ за всё время", online.top, library, onOpen) }
        }
        if (online.popular.isNotEmpty()) {
            item(key = "popular") { OnlineRow("Популярное", online.popular, library, onOpen) }
        }

        if (online.upcoming.isNotEmpty()) {
            item {
                Column {
                    Spacer(Modifier.height(28.dp))
                    SectionHeader("Скоро выйдет")
                    Spacer(Modifier.height(12.dp))
                    LazyRow(
                        contentPadding = PaddingValues(horizontal = 20.dp),
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        items(online.upcoming, key = { it.id }) { a -> UpcomingCard(a) { onOpen(a) } }
                    }
                }
            }
        }
    }
    }
}

@Composable
private fun HeroPager(list: List<Anime>, library: Library, onOpen: (Anime) -> Unit, onAddToList: (Anime) -> Unit) {
    if (list.isEmpty()) return
    val pager = rememberPagerState { list.size }
    LaunchedEffect(pager, list.size) {
        while (true) {
            delay(6000)
            if (!pager.isScrollInProgress) pager.animateScrollToPage((pager.currentPage + 1) % list.size)
        }
    }
    Column {
        HorizontalPager(
            state = pager,
            contentPadding = PaddingValues(horizontal = 20.dp),
            pageSpacing = 12.dp,
        ) { page ->
            val anime = list[page]
            val inList = library.entry(anime.id)?.status != null
            Box(
                Modifier
                    .fillMaxWidth()
                    .height(420.dp)
                    .clip(RoundedCornerShape(22.dp))
                    .clickable { onOpen(anime) },
            ) {
                AnimePoster(anime, Modifier.fillMaxSize(), corner = 22.dp)
                Box(
                    Modifier
                        .fillMaxSize()
                        .background(Brush.verticalGradient(0f to Color.Transparent, 0.45f to Color(0x110E0E11), 1f to Color(0xF20E0E11))),
                )
                Text(
                    "Выбор редакции",
                    color = C.Text,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier
                        .padding(14.dp)
                        .clip(RoundedCornerShape(8.dp))
                        .background(C.Scrim)
                        .padding(horizontal = 10.dp, vertical = 5.dp),
                )
                Column(Modifier.align(Alignment.BottomStart).padding(18.dp)) {
                    Text(anime.title, color = Color.White, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 28.sp)
                    Spacer(Modifier.height(4.dp))
                    Text(
                        (listOfNotNull(anime.score?.let { "★ ${formatScore(it)}" }) + anime.subtitle() + anime.genres.take(2)).joinToString("  ·  "),
                        color = C.TextDim,
                        fontSize = 12.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Spacer(Modifier.height(8.dp))
                    Text(anime.synopsis ?: "", color = C.TextDim, fontSize = 13.sp, lineHeight = 17.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    Spacer(Modifier.height(14.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        PrimaryButton("Подробнее", null, onClick = { onOpen(anime) }, modifier = Modifier.weight(1f))
                        Spacer(Modifier.width(10.dp))
                        IconCircleButton(
                            if (inList) Icons.Filled.Check else Icons.Filled.Add,
                            "В список",
                            onClick = { onAddToList(anime) },
                            size = 48.dp,
                            background = Color(0x33FFFFFF),
                        )
                    }
                }
            }
        }
        Spacer(Modifier.height(12.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
            repeat(list.size) { i ->
                Box(
                    Modifier
                        .padding(horizontal = 3.dp)
                        .size(6.dp)
                        .clip(CircleShape)
                        .background(if (i == pager.currentPage) C.Accent else C.Stroke),
                )
            }
        }
    }
}

@Composable
private fun PosterRow(title: String, list: List<Anime>, library: Library, onOpen: (Anime) -> Unit, onAll: () -> Unit) {
    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader(title, action = "Все", onAction = onAll)
        Spacer(Modifier.height(12.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 20.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            items(list, key = { it.id }) { a ->
                val e = library.entry(a.id)
                PosterCard(a, onClick = { onOpen(a) }, status = e?.status, favorite = e?.favorite ?: false)
            }
        }
    }
}

/** Ряд онлайн-подборки без кнопки «Все». */
@Composable
private fun OnlineRow(title: String, list: List<Anime>, library: Library, onOpen: (Anime) -> Unit) {
    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader(title)
        Spacer(Modifier.height(12.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 20.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            items(list, key = { it.id }) { a ->
                val e = library.entry(a.id)
                PosterCard(a, onClick = { onOpen(a) }, status = e?.status, favorite = e?.favorite ?: false)
            }
        }
    }
}

@Composable
private fun UpcomingCard(anime: Anime, onClick: () -> Unit) {
    Row(
        Modifier
            .width(290.dp)
            .height(124.dp)
            .clip(RoundedCornerShape(18.dp))
            .background(C.Surface)
            .clickable(onClick = onClick)
            .padding(10.dp),
    ) {
        AnimePoster(anime, Modifier.width(74.dp).fillMaxHeight(), corner = 12.dp)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f).padding(vertical = 4.dp)) {
            Text("Анонс", color = C.Accent, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(2.dp))
            Text(anime.title, color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 18.sp)
            Spacer(Modifier.weight(1f))
            Text(anime.genres.take(2).joinToString(" · ").ifBlank { typeRu(anime.type) ?: "" }, color = C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
private fun OnlineNote(onRetry: () -> Unit) {
    Row(
        Modifier
            .padding(horizontal = 20.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(C.Surface)
            .border(1.dp, C.Stroke, RoundedCornerShape(16.dp))
            .padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.WifiOff, null, tint = C.TextDim, modifier = Modifier.size(22.dp))
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text("Онлайн-подборки недоступны", color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Text("Каталог работает и без интернета", color = C.TextMuted, fontSize = 12.sp)
        }
        IconCircleButton(Icons.Filled.Refresh, "Повторить", onRetry, background = C.SurfaceHigh, size = 38.dp)
    }
}
