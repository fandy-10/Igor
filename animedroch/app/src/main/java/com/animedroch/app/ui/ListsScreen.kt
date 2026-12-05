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
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.items as rowItems
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.ArrowBackIosNew
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.CollectionsBookmark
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
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Library
import com.animedroch.app.data.ListStatus

/** Отдельный экран списков. filter: "all", "fav" или имя ListStatus. */
@Composable
fun ListsScreen(
    library: Library,
    filter: String,
    onFilter: (String) -> Unit,
    onOpen: (Anime) -> Unit,
    onExplore: () -> Unit,
) {
    val status = ListStatus.entries.firstOrNull { it.name == filter }
    val collectionsMode = filter == "col"
    var openCol by rememberSaveable { mutableStateOf<String?>(null) }
    var creating by remember { mutableStateOf(false) }
    var renaming by remember { mutableStateOf<String?>(null) }
    val entries = when (filter) {
        "fav" -> library.favorites()
        "all" -> library.list(null)
        "col" -> emptyList()
        else -> library.list(status)
    }
    val current = openCol?.let { id -> library.collection(id) }

    LazyVerticalGrid(
        columns = GridCells.Fixed(3),
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 110.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item(span = { GridItemSpan(maxLineSpan) }) {
            ScreenTitle("Списки", "Смотрю, в планах, просмотрено и свои подборки", Modifier.statusBarsPadding().padding(top = 14.dp, start = 4.dp))
        }
        item(span = { GridItemSpan(maxLineSpan) }) {
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                item { Chip("Все · ${library.list(null).size}", filter == "all", { onFilter("all") }, icon = Icons.Filled.Bookmark) }
                rowItems(ListStatus.entries) { s ->
                    Chip("${s.title} · ${library.count(s)}", filter == s.name, { onFilter(s.name) }, icon = statusIcon(s), iconTint = statusColor(s))
                }
                item { Chip("Любимое · ${library.favoriteCount()}", filter == "fav", { onFilter("fav") }, icon = Icons.Filled.Favorite, iconTint = C.Accent) }
                item { Chip("Подборки · ${library.collections.size}", collectionsMode, { onFilter("col"); openCol = null }, icon = Icons.Filled.CollectionsBookmark, iconTint = Color(0xFFA78BFA)) }
            }
        }

        if (collectionsMode && current != null) {
            // Просмотр одной подборки
            item(span = { GridItemSpan(maxLineSpan) }) {
                CollectionHeader(current.name, current.items.size, onBack = { openCol = null }, onRename = { renaming = current.id }, onDelete = { library.deleteCollection(current.id); openCol = null })
            }
            if (current.items.isEmpty()) {
                item(span = { GridItemSpan(maxLineSpan) }) {
                    EmptyState(Icons.Filled.CollectionsBookmark, "Подборка пуста", "Открой аниме, нажми «В подборку» и выбери эту подборку") { PrimaryButton("Открыть каталог", Icons.Filled.VideoLibrary, onExplore) }
                }
            } else {
                items(current.items, key = { it.id }) { a ->
                    PosterCard(a, onClick = { onOpen(a) }, width = null)
                }
            }
        } else if (collectionsMode) {
            // Список подборок
            item(span = { GridItemSpan(maxLineSpan) }) {
                CreateCollectionTile { creating = true }
            }
            if (library.collections.isEmpty()) {
                item(span = { GridItemSpan(maxLineSpan) }) {
                    EmptyState(Icons.Filled.CollectionsBookmark, "Подборок пока нет", "Собери свои тематические списки: «Любимые сёнены», «На вечер» и что угодно ещё")
                }
            } else {
                items(library.collections, span = { GridItemSpan(maxLineSpan) }, key = { it.id }) { c ->
                    CollectionRow(c, onOpen = { onFilter("col"); openCol = c.id })
                }
            }
        } else if (entries.isEmpty()) {
            item(span = { GridItemSpan(maxLineSpan) }) {
                EmptyState(
                    icon = when {
                        status != null -> statusIcon(status)
                        filter == "fav" -> Icons.Filled.FavoriteBorder
                        else -> Icons.Filled.Bookmark
                    },
                    title = "Здесь пока пусто",
                    text = "Открой любое аниме и нажми «Добавить в список»",
                ) { PrimaryButton("Открыть каталог", Icons.Filled.VideoLibrary, onExplore) }
            }
        } else {
            items(entries, key = { it.anime.id }) { e ->
                PosterCard(e.anime, onClick = { onOpen(e.anime) }, width = null, status = e.status, favorite = e.favorite)
            }
        }
    }

    if (creating) {
        CreateCollectionDialog(onDismiss = { creating = false }) { name -> library.createCollection(name); creating = false }
    }
    renaming?.let { id ->
        val c = library.collection(id)
        if (c == null) renaming = null
        else RenameCollectionDialog(c.name, onDismiss = { renaming = null }) { name -> library.renameCollection(id, name); renaming = null }
    }
}

/** Нижняя шторка «Добавить в список». */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun StatusSheet(anime: Anime, library: Library, onDismiss: () -> Unit) {
    val state = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val entry = library.entry(anime.id)
    var showCollections by androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf(false) }
    var creating by androidx.compose.runtime.remember { androidx.compose.runtime.mutableStateOf(false) }
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = state,
        containerColor = C.Surface,
        dragHandle = {
            Box(Modifier.padding(top = 10.dp, bottom = 6.dp).size(width = 40.dp, height = 4.dp).clip(RoundedCornerShape(50)).background(C.Stroke))
        },
    ) {
        Column(Modifier.padding(horizontal = 16.dp).padding(bottom = 28.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(horizontal = 4.dp)) {
                AnimePoster(anime, Modifier.size(width = 48.dp, height = 68.dp), corner = 10.dp)
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text(if (showCollections) "Добавить в подборку" else "Добавить в список", color = C.TextMuted, fontSize = 12.sp)
                    Text(anime.title, color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold, maxLines = 2, overflow = TextOverflow.Ellipsis)
                }
            }
            Spacer(Modifier.height(14.dp))
            if (showCollections) {
                SheetRow(Icons.Filled.ArrowBackIosNew, C.TextMuted, "Назад к спискам", false) { showCollections = false }
                SheetRow(Icons.Filled.Add, C.Accent, "Создать новую подборку", false) { creating = true }
                library.collections.forEach { c ->
                    val inside = c.items.any { it.id == anime.id }
                    SheetRow(if (inside) Icons.Filled.Check else Icons.Filled.CollectionsBookmark, if (inside) C.Accent else C.TextDim, "${c.name} · ${c.items.size}", inside) {
                        library.toggleInCollection(c.id, anime)
                    }
                }
                if (library.collections.isEmpty()) {
                    Text("Пока нет подборок. Создай первую — например «Любимые сёнены».", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp))
                }
            } else {
                ListStatus.entries.forEach { s ->
                    val selected = entry?.status == s
                    SheetRow(statusIcon(s), statusColor(s), s.title, selected) {
                        library.setStatus(anime, if (selected) null else s)
                        onDismiss()
                    }
                }
                val fav = entry?.favorite == true
                val context = androidx.compose.ui.platform.LocalContext.current
                SheetRow(
                    if (fav) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder, C.Accent,
                    if (fav) "В любимом" else "Добавить в любимое · ${library.favoriteCount()}/${Library.MAX_FAVORITES}", fav,
                ) {
                    toggleFavorite(context, library, anime)
                }
                SheetRow(Icons.Filled.CollectionsBookmark, Color(0xFFA78BFA), "В подборку" + if (library.collections.isNotEmpty()) " · ${library.collections.count { c -> c.items.any { it.id == anime.id } }}" else "", false) {
                    showCollections = true
                }
                if (entry?.status != null) {
                    SheetRow(Icons.Filled.Delete, C.TextMuted, "Убрать из списков", false) {
                        library.setStatus(anime, null)
                        onDismiss()
                    }
                }
            }
        }
    }
    if (creating) {
        CreateCollectionDialog(onDismiss = { creating = false }) { name ->
            val c = library.createCollection(name)
            library.toggleInCollection(c.id, anime)
            creating = false
        }
    }
}

@Composable
internal fun SheetRow(icon: ImageVector, tint: Color, title: String, selected: Boolean, onClick: () -> Unit) {
    Row(
        Modifier
            .padding(vertical = 2.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(if (selected) C.SurfaceHigh else Color.Transparent)
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 11.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(36.dp).clip(CircleShape).background(C.SurfaceHigh), contentAlignment = Alignment.Center) {
            Icon(icon, null, tint = tint, modifier = Modifier.size(20.dp))
        }
        Spacer(Modifier.width(12.dp))
        Text(title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
        if (selected) Icon(Icons.Filled.Check, null, tint = C.Accent)
    }
}

/** «Любимое» — до 10 тайтлов; при переполнении — подсказка. */
internal fun toggleFavorite(context: android.content.Context, library: Library, anime: com.animedroch.app.data.Anime) {
    if (!library.toggleFavorite(anime)) {
        android.widget.Toast.makeText(
            context, "В «Любимом» уже ${Library.MAX_FAVORITES} тайтлов — убери один, чтобы добавить новый", android.widget.Toast.LENGTH_LONG,
        ).show()
    }
}
