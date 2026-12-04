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
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items as rowItems
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.VideoLibrary
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus

/** filter: "all", "fav" или имя ListStatus. */
@Composable
fun ListsScreen(
    library: Library,
    filter: String,
    onFilter: (String) -> Unit,
    onOpen: (Anime) -> Unit,
    onExplore: () -> Unit,
) {
    val status = ListStatus.entries.firstOrNull { it.name == filter }
    val entries = when (filter) {
        "fav" -> library.favorites()
        "all" -> library.list(null)
        else -> library.list(status)
    }
    val accent = when {
        status != null -> statusAccent(status)
        filter == "fav" -> FavoriteAccent
        else -> Accent(C.Orange, C.Yellow)
    }

    LazyVerticalGrid(
        columns = GridCells.Fixed(3),
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 120.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item(span = { GridItemSpan(maxLineSpan) }) {
            Column(Modifier.statusBarsPadding().padding(top = 14.dp, start = 4.dp)) {
                GradientText("Мои списки", size = 32.sp, brush = Accent(C.Orange, C.Pink).horizontal)
                Text("Отмечай, что смотришь, что в планах и что уже позади", color = C.TextDim, fontSize = 13.sp)
            }
        }
        item(span = { GridItemSpan(maxLineSpan) }) {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                item {
                    FilterTile("📚", "Все", library.list(null).size, Accent(C.Orange, C.Yellow), filter == "all") { onFilter("all") }
                }
                rowItems(ListStatus.entries) { s ->
                    FilterTile(s.emoji, s.title, library.count(s), statusAccent(s), filter == s.name) { onFilter(s.name) }
                }
                item {
                    FilterTile("❤️", "Любимое", library.favoriteCount(), FavoriteAccent, filter == "fav") { onFilter("fav") }
                }
            }
        }
        if (entries.isEmpty()) {
            item(span = { GridItemSpan(maxLineSpan) }) {
                Column(
                    Modifier
                        .fillMaxWidth()
                        .padding(top = 20.dp)
                        .clip(RoundedCornerShape(26.dp))
                        .background(accent.soft)
                        .border(1.dp, accent.brush, RoundedCornerShape(26.dp))
                        .padding(28.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text(
                        when (filter) { "fav" -> "💝"; "all" -> "📭"; else -> status?.emoji ?: "📭" },
                        fontSize = 52.sp,
                    )
                    Spacer(Modifier.height(12.dp))
                    Text("Здесь пока пусто", color = C.Text, fontSize = 20.sp, fontWeight = FontWeight.Black)
                    Spacer(Modifier.height(6.dp))
                    Text(
                        "Открой любое аниме и нажми «Добавить в список»",
                        color = C.TextDim,
                        fontSize = 14.sp,
                        textAlign = TextAlign.Center,
                    )
                    Spacer(Modifier.height(18.dp))
                    GradientButton("Открыть каталог", Icons.Filled.VideoLibrary, onExplore, brush = accent.horizontal)
                }
            }
        } else {
            items(entries, key = { it.anime.id }) { e ->
                PosterCard(
                    e.anime,
                    onClick = { onOpen(e.anime) },
                    width = null,
                    accent = e.status?.let { statusAccent(it) } ?: FavoriteAccent,
                    status = e.status,
                    favorite = e.favorite,
                )
            }
        }
    }
}

@Composable
private fun FilterTile(emoji: String, title: String, count: Int, accent: Accent, selected: Boolean, onClick: () -> Unit) {
    Column(
        Modifier
            .width(104.dp)
            .clip(RoundedCornerShape(20.dp))
            .background(if (selected) accent.brush else accent.soft)
            .border(if (selected) 2.dp else 1.dp, if (selected) Brush.linearGradient(listOf(Color.White, Color.White)) else accent.brush, RoundedCornerShape(20.dp))
            .clickable(onClick = onClick)
            .padding(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(emoji, fontSize = 18.sp)
            Spacer(Modifier.weight(1f))
            Text(count.toString(), color = if (selected) Color.White else accent.a, fontSize = 20.sp, fontWeight = FontWeight.Black)
        }
        Spacer(Modifier.height(8.dp))
        Text(title, color = if (selected) Color.White else C.Text, fontSize = 12.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
    }
}

/** Нижняя шторка «Добавить в список». */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun StatusSheet(anime: Anime, library: Library, onDismiss: () -> Unit) {
    val state = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val entry = library.entry(anime.id)
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = state,
        containerColor = C.Surface,
        dragHandle = {
            Box(
                Modifier
                    .padding(top = 10.dp, bottom = 6.dp)
                    .size(width = 44.dp, height = 5.dp)
                    .clip(RoundedCornerShape(50))
                    .background(BrandBrush),
            )
        },
    ) {
        Column(Modifier.padding(horizontal = 20.dp).padding(bottom = 28.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Poster(anime.imageUrl, anime.title, Modifier.size(width = 54.dp, height = 76.dp), corner = 12.dp)
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text("Добавить в список", color = C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    Text(anime.title, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.Black, maxLines = 2, overflow = TextOverflow.Ellipsis)
                }
            }
            Spacer(Modifier.height(16.dp))
            ListStatus.entries.forEach { s ->
                val selected = entry?.status == s
                val a = statusAccent(s)
                Row(
                    Modifier
                        .padding(vertical = 4.dp)
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(18.dp))
                        .background(if (selected) a.horizontal else a.soft)
                        .clickable {
                            library.setStatus(anime, if (selected) null else s)
                            onDismiss()
                        }
                        .padding(horizontal = 16.dp, vertical = 13.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(s.emoji, fontSize = 20.sp)
                    Spacer(Modifier.width(12.dp))
                    Text(s.title, color = if (selected) Color.White else C.Text, fontSize = 16.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f))
                    if (selected) Icon(Icons.Filled.Check, null, tint = Color.White)
                }
            }
            Spacer(Modifier.height(6.dp))
            val fav = entry?.favorite == true
            Row(
                Modifier
                    .padding(vertical = 4.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(18.dp))
                    .background(if (fav) FavoriteAccent.horizontal else FavoriteAccent.soft)
                    .clickable { library.toggleFavorite(anime) }
                    .padding(horizontal = 16.dp, vertical = 13.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(if (fav) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder, null, tint = if (fav) Color.White else C.Pink)
                Spacer(Modifier.width(12.dp))
                Text(if (fav) "В любимом" else "Добавить в любимое", color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.ExtraBold)
            }
            if (entry?.status != null) {
                Spacer(Modifier.height(6.dp))
                Row(
                    Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(18.dp))
                        .clickable {
                            library.setStatus(anime, null)
                            onDismiss()
                        }
                        .padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Delete, null, tint = C.TextMuted)
                    Spacer(Modifier.width(12.dp))
                    Text("Убрать из списков", color = C.TextMuted, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
    }
}
