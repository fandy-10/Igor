package com.animedroch.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.itemsIndexed
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.CloudOff
import androidx.compose.material.icons.filled.SearchOff
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.CatalogGenres
import com.animedroch.app.data.CatalogOrder
import com.animedroch.app.data.Library
import com.animedroch.app.data.OnlineCatalog
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch

/**
 * Лента онлайн-каталога (Shikimori, запасной — Jikan): сортировка, жанр и бесконечная подгрузка страниц.
 * Живёт в MainContent, поэтому при переключении вкладок ничего не грузится заново.
 */
class CatalogFeed(private val scope: CoroutineScope) {
    var order by mutableStateOf(CatalogOrder.Popular)
        private set
    var genre by mutableStateOf<Int?>(null)
        private set
    val items = mutableStateListOf<Anime>()
    var loading by mutableStateOf(false)
        private set
    var failed by mutableStateOf(false)
        private set
    var ended by mutableStateOf(false)
        private set
    private var page = 0
    private var job: Job? = null
    private val seen = HashSet<Int>()

    fun set(order: CatalogOrder = this.order, genre: Int? = this.genre) {
        if (order == this.order && genre == this.genre && (items.isNotEmpty() || loading)) return
        this.order = order
        this.genre = genre
        reset()
        more()
    }

    /** Жанр с главной приходит названием — ищем его ID. */
    fun setGenreName(name: String?) {
        val id = name?.let { n -> CatalogGenres.all.firstOrNull { it.second.equals(n, ignoreCase = true) }?.first }
        set(genre = id)
    }

    fun reload() {
        reset()
        more()
    }

    private fun reset() {
        job?.cancel()
        items.clear()
        seen.clear()
        page = 0
        ended = false
        failed = false
        loading = false
    }

    fun more() {
        if (loading || ended) return
        loading = true
        failed = false
        val o = order
        val g = genre
        job = scope.launch {
            try {
                val next = Catalog.localize(OnlineCatalog.page(page + 1, o, g))
                if (o != order || g != genre) return@launch
                page++
                val fresh = next.filter { seen.add(it.id) }
                items.addAll(fresh)
                if (next.isEmpty() || page >= 60) ended = true
            } catch (e: kotlinx.coroutines.CancellationException) {
                throw e
            } catch (_: Exception) {
                failed = true
            } finally {
                if (o == order && g == genre) loading = false
            }
        }
    }
}

@Composable
fun CatalogScreen(
    feed: CatalogFeed,
    search: SearchState,
    section: String?,
    library: Library,
    onSection: (String?) -> Unit,
    onOpen: (Anime) -> Unit,
) {
    LaunchedEffect(Unit) { if (feed.items.isEmpty()) feed.more() }
    val query = search.query.trim()

    if (query.isNotEmpty() || section != null) {
        // Поиск и подборки редакции — списком.
        val base = if (query.isNotEmpty()) Catalog.search(query) else Catalog.all
        val list = base.filter { section == null || section in it.sections }
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(bottom = 110.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item { CatalogHeader(feed, search, section, onSection, sticky = false) }
            if (list.isEmpty() && query.isNotEmpty()) {
                item { EmptyState(Icons.Filled.SearchOff, "В подборках нет", "Смотри результаты Shikimori ниже") }
            }
            items(list, key = { it.id }) { a ->
                val e = library.entry(a.id)
                WideAnimeCard(a, onClick = { onOpen(a) }, modifier = Modifier.padding(horizontal = 16.dp), status = e?.status, favorite = e?.favorite ?: false)
            }
            if (query.isNotEmpty()) onlineResults(search, onOpen)
        }
        return
    }

    val grid = rememberLazyGridState()
    val nearEnd by remember {
        derivedStateOf {
            val last = grid.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: 0
            last >= grid.layoutInfo.totalItemsCount - 9
        }
    }
    LaunchedEffect(nearEnd, feed.items.size) { if (nearEnd && feed.items.isNotEmpty()) feed.more() }

    LazyVerticalGrid(
        columns = GridCells.Adaptive(108.dp),
        state = grid,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 14.dp, end = 14.dp, bottom = 110.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item(span = { GridItemSpan(maxLineSpan) }) { CatalogHeader(feed, search, null, onSection, sticky = true) }
        itemsIndexed(feed.items, key = { _, a -> a.id }) { _, a ->
            val e = library.entry(a.id)
            PosterCard(a, onClick = { onOpen(a) }, width = null, status = e?.status, favorite = e?.favorite ?: false)
        }
        item(span = { GridItemSpan(maxLineSpan) }) {
            Box(Modifier.fillMaxWidth().padding(vertical = 18.dp), contentAlignment = Alignment.Center) {
                when {
                    feed.loading -> CircularProgressIndicator(color = C.Accent, strokeWidth = 2.5.dp, modifier = Modifier.size(28.dp))
                    feed.failed -> EmptyState(
                        Icons.Filled.CloudOff, "Каталог не загрузился", "Проверь интернет и попробуй ещё раз",
                        action = { SecondaryButton("Повторить", null, onClick = { feed.more() }) },
                    )
                    feed.ended && feed.items.isEmpty() -> EmptyState(Icons.Filled.SearchOff, "Ничего не нашлось", "Попробуй другой жанр")
                    feed.ended -> Text("Это всё", color = C.TextMuted, fontSize = 12.sp)
                }
            }
        }
    }
}

@Composable
private fun CatalogHeader(feed: CatalogFeed, search: SearchState, section: String?, onSection: (String?) -> Unit, sticky: Boolean) {
    Column(Modifier.fillMaxWidth()) {
        ScreenTitle(
            "Каталог",
            if (sticky) "Тысячи тайтлов с Shikimori" else "Подборки и поиск",
            Modifier.statusBarsPadding().padding(start = if (sticky) 6.dp else 20.dp, top = 14.dp, bottom = 10.dp),
        )
        Box(Modifier.padding(horizontal = if (sticky) 0.dp else 16.dp)) { SearchField(search, "Поиск по всем аниме") }
        Spacer(Modifier.height(12.dp))
        if (section != null) {
            val title = Catalog.section(section)?.title ?: section
            Row(
                Modifier.padding(horizontal = 16.dp).clip(RoundedCornerShape(50)).background(C.Accent.copy(alpha = 0.16f))
                    .clickable { onSection(null) }.padding(horizontal = 14.dp, vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text("Подборка: $title", color = C.Accent, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.width(6.dp))
                Icon(Icons.Filled.Close, "Убрать", tint = C.Accent, modifier = Modifier.size(16.dp))
            }
            Spacer(Modifier.height(4.dp))
            return@Column
        }
        if (!sticky) return@Column
        // Сортировка — сегменты, жанры и подборки — чипы.
        Row(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface).padding(4.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            CatalogOrder.entries.forEach { o ->
                val on = o == feed.order
                Box(
                    Modifier.weight(1f).clip(RoundedCornerShape(10.dp))
                        .background(if (on) C.Accent else androidx.compose.ui.graphics.Color.Transparent)
                        .clickable { feed.set(order = o) }.padding(vertical = 8.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(o.title, color = if (on) androidx.compose.ui.graphics.Color.White else C.TextDim, fontSize = 11.5.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
                }
            }
        }
        Spacer(Modifier.height(10.dp))
        LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            item { Chip("Все жанры", feed.genre == null, { feed.set(genre = null) }) }
            items(CatalogGenres.all) { (id, name) -> Chip(name, feed.genre == id, { feed.set(genre = if (feed.genre == id) null else id) }) }
        }
        if (Catalog.sections.isNotEmpty()) {
            Spacer(Modifier.height(8.dp))
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(Catalog.sections) { s -> Chip("★ " + s.title, false, { onSection(s.key) }) }
            }
        }
        Spacer(Modifier.height(4.dp))
    }
}
