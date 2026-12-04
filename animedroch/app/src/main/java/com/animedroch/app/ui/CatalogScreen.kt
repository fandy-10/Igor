package com.animedroch.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Library

enum class CatalogSort(val title: String) { Score("По оценке"), Year("Сначала новые"), Name("По алфавиту") }

@Composable
fun CatalogScreen(
    section: String?,
    genre: String?,
    sort: CatalogSort,
    library: Library,
    onSection: (String?) -> Unit,
    onGenre: (String?) -> Unit,
    onSort: (CatalogSort) -> Unit,
    onOpen: (Anime) -> Unit,
) {
    val list = Catalog.all
        .filter { section == null || section in it.sections }
        .filter { genre == null || genre in it.genres }
        .let { l ->
            when (sort) {
                CatalogSort.Score -> l.sortedByDescending { it.score ?: 0.0 }
                CatalogSort.Year -> l.sortedByDescending { it.year ?: 0 }
                CatalogSort.Name -> l.sortedBy { it.title }
            }
        }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Column(Modifier.statusBarsPadding().padding(start = 20.dp, end = 20.dp, top = 14.dp)) {
                GradientText("Каталог", size = 32.sp, brush = tabAccent(com.animedroch.app.data.AppTab.Catalog).horizontal)
                Text(
                    "${Catalog.all.size} тайтлов с описаниями · серии появятся позже",
                    color = C.TextDim,
                    fontSize = 13.sp,
                )
            }
        }
        item {
            LazyRow(
                contentPadding = PaddingValues(horizontal = 18.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                item { ColorChip("🌈 Все", Accent(C.Pink, C.Cyan), section == null) { onSection(null) } }
                items(Catalog.sections) { s ->
                    ColorChip("${s.emoji} ${s.title}", sectionAccent(s.key), section == s.key) {
                        onSection(if (section == s.key) null else s.key)
                    }
                }
            }
        }
        item {
            LazyRow(
                contentPadding = PaddingValues(horizontal = 18.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                items(Catalog.genres) { g ->
                    ColorChip("${Catalog.genreEmoji[g] ?: "✨"} $g", accentFor(g), genre == g) {
                        onGenre(if (genre == g) null else g)
                    }
                }
            }
        }
        item {
            LazyRow(
                contentPadding = PaddingValues(horizontal = 18.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                items(CatalogSort.entries) { s ->
                    ColorChip(s.title, Accent(C.TextDim, C.Purple), sort == s) { onSort(s) }
                }
            }
        }
        if (list.isEmpty()) {
            item {
                Column(Modifier.fillMaxWidth().padding(top = 50.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text("🤔", fontSize = 44.sp)
                    Spacer(Modifier.height(8.dp))
                    Text("Ничего не нашлось", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    Text("Попробуй убрать фильтры", color = C.TextDim, fontSize = 13.sp)
                }
            }
        } else {
            items(list, key = { it.id }) { a ->
                val e = library.entry(a.id)
                WideAnimeCard(
                    a,
                    onClick = { onOpen(a) },
                    modifier = Modifier.padding(horizontal = 16.dp),
                    status = e?.status,
                    favorite = e?.favorite ?: false,
                )
            }
        }
    }
}
