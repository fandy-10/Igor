package com.animedroch.app.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Sort
import androidx.compose.material.icons.filled.SearchOff
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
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
        contentPadding = PaddingValues(bottom = 110.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        item {
            Row(
                Modifier.fillMaxWidth().statusBarsPadding().padding(start = 20.dp, end = 16.dp, top = 14.dp, bottom = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                ScreenTitle("Каталог", "${list.size} из ${Catalog.all.size} тайтлов", Modifier.weight(1f))
                SecondaryButton(
                    sort.title,
                    Icons.AutoMirrored.Filled.Sort,
                    onClick = { onSort(CatalogSort.entries[(sort.ordinal + 1) % CatalogSort.entries.size]) },
                )
            }
        }
        item {
            LazyRow(contentPadding = PaddingValues(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { Chip("Все разделы", section == null, { onSection(null) }) }
                items(Catalog.sections) { s ->
                    Chip(s.title, section == s.key, { onSection(if (section == s.key) null else s.key) })
                }
            }
        }
        item {
            LazyRow(contentPadding = PaddingValues(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { Chip("Все жанры", genre == null, { onGenre(null) }) }
                items(Catalog.genres) { g -> Chip(g, genre == g, { onGenre(if (genre == g) null else g) }) }
            }
        }
        if (list.isEmpty()) {
            item { EmptyState(Icons.Filled.SearchOff, "Ничего не нашлось", "Попробуй убрать фильтры") }
        } else {
            items(list, key = { it.id }) { a ->
                val e = library.entry(a.id)
                WideAnimeCard(a, onClick = { onOpen(a) }, modifier = Modifier.padding(horizontal = 16.dp), status = e?.status, favorite = e?.favorite ?: false)
            }
        }
    }
}
