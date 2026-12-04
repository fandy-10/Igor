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
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.JikanApi
import com.animedroch.app.data.Library
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class SearchState(private val scope: CoroutineScope) {
    var query by mutableStateOf("")
    var genre by mutableStateOf<String?>(null)
    var online by mutableStateOf<List<Anime>>(emptyList())
    var onlineLoading by mutableStateOf(false)
    var onlineFailed by mutableStateOf(false)
    private var job: Job? = null

    fun onQueryChange(value: String) {
        query = value
        if (value.isNotBlank()) genre = null
        searchOnline(debounce = 700)
    }

    fun pickGenre(g: String?) {
        genre = g
        query = ""
        online = emptyList()
        job?.cancel()
    }

    fun searchOnline(debounce: Long = 0) {
        job?.cancel()
        val q = query
        if (q.isBlank()) {
            online = emptyList()
            onlineLoading = false
            return
        }
        job = scope.launch {
            if (debounce > 0) delay(debounce)
            onlineLoading = true
            onlineFailed = false
            try {
                val localIds = Catalog.search(q).map { it.id }.toSet()
                online = JikanApi.search(q).filter { it.id !in localIds }
            } catch (e: kotlinx.coroutines.CancellationException) {
                throw e
            } catch (e: Exception) {
                onlineFailed = true
            } finally {
                onlineLoading = false
            }
        }
    }
}

private val popularQueries = listOf("Наруто", "Ван-Пис", "Фрирен", "Атака титанов", "Магическая битва", "Тетрадь смерти", "Евангелион", "Миядзаки")

@Composable
fun SearchScreen(state: SearchState, library: Library, onOpen: (Anime) -> Unit) {
    val focus = LocalFocusManager.current
    val local = when {
        state.query.isNotBlank() -> Catalog.search(state.query)
        state.genre != null -> Catalog.byGenre(state.genre!!)
        else -> emptyList()
    }
    val idle = state.query.isBlank() && state.genre == null

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Column(Modifier.statusBarsPadding().padding(start = 18.dp, end = 18.dp, top = 14.dp)) {
                GradientText("Поиск", size = 32.sp, brush = Accent(C.Cyan, C.Green).horizontal)
                Spacer(Modifier.height(12.dp))
                Row(
                    Modifier
                        .fillMaxWidth()
                        .height(56.dp)
                        .clip(RoundedCornerShape(20.dp))
                        .background(C.Surface)
                        .border(2.dp, Accent(C.Cyan, C.Pink).brush, RoundedCornerShape(20.dp))
                        .padding(horizontal = 16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Search, null, tint = C.Cyan, modifier = Modifier.size(23.dp))
                    Spacer(Modifier.width(10.dp))
                    Box(Modifier.weight(1f)) {
                        if (state.query.isEmpty()) {
                            Text("Название по-русски или по-английски…", color = C.TextMuted, fontSize = 15.sp)
                        }
                        BasicTextField(
                            value = state.query,
                            onValueChange = state::onQueryChange,
                            singleLine = true,
                            textStyle = TextStyle(color = C.Text, fontSize = 16.sp),
                            cursorBrush = SolidColor(C.Pink),
                            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                            keyboardActions = KeyboardActions(onSearch = {
                                focus.clearFocus()
                                state.searchOnline()
                            }),
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                    if (state.query.isNotEmpty() || state.genre != null) {
                        Icon(
                            Icons.Filled.Close,
                            "Очистить",
                            tint = C.TextDim,
                            modifier = Modifier
                                .size(24.dp)
                                .clip(RoundedCornerShape(50))
                                .clickable { state.pickGenre(null) },
                        )
                    }
                }
            }
        }

        if (idle) {
            item {
                Column {
                    SectionHeader("Часто ищут", "🔥", Accent(C.Orange, C.Pink))
                    Spacer(Modifier.height(10.dp))
                    LazyRow(
                        contentPadding = PaddingValues(horizontal = 18.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        items(popularQueries) { q -> ColorChip(q, accentFor(q), false) { state.onQueryChange(q) } }
                    }
                    Spacer(Modifier.height(18.dp))
                    SectionHeader("Жанры", "🎨", Accent(C.Green, C.Cyan))
                }
            }
            items(Catalog.genres.chunked(2)) { row ->
                Row(Modifier.padding(horizontal = 18.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    row.forEach { g -> GenreTile(g, Modifier.weight(1f)) { state.pickGenre(g) } }
                    if (row.size == 1) Spacer(Modifier.weight(1f))
                }
            }
        } else {
            item {
                val label = if (state.genre != null) "${Catalog.genreEmoji[state.genre!!] ?: ""} ${state.genre}" else "В приложении"
                SectionHeader(label, "📚", Accent(C.Pink, C.Purple), action = "${local.size}")
            }
            if (local.isEmpty()) {
                item {
                    Text(
                        "Во встроенном каталоге не нашлось — смотри онлайн-результаты ниже",
                        color = C.TextDim,
                        fontSize = 13.sp,
                        modifier = Modifier.padding(horizontal = 20.dp),
                    )
                }
            }
            items(local, key = { "l${it.id}" }) { a ->
                val e = library.entry(a.id)
                WideAnimeCard(a, onClick = { onOpen(a) }, modifier = Modifier.padding(horizontal = 16.dp), status = e?.status, favorite = e?.favorite ?: false)
            }
            if (state.query.isNotBlank()) {
                item {
                    Column {
                        Spacer(Modifier.height(8.dp))
                        SectionHeader("В базе MyAnimeList", "🌐", Accent(C.Cyan, C.Blue))
                    }
                }
                when {
                    state.onlineLoading -> item {
                        Row(Modifier.padding(horizontal = 18.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            repeat(3) { ShimmerBox(Modifier.weight(1f).aspectRatio(0.7f)) }
                        }
                    }
                    state.onlineFailed -> item {
                        Text("Онлайн-поиск недоступен. Проверь интернет.", color = C.TextDim, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 20.dp))
                    }
                    state.online.isEmpty() -> item {
                        Text("Онлайн ничего не нашлось", color = C.TextDim, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 20.dp))
                    }
                    else -> items(state.online.chunked(3)) { row ->
                        Row(Modifier.padding(horizontal = 18.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            row.forEach { a ->
                                PosterCard(a, onClick = { onOpen(a) }, width = null, modifier = Modifier.weight(1f), accent = Accent(C.Cyan, C.Blue))
                            }
                            repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun GenreTile(genre: String, modifier: Modifier, onClick: () -> Unit) {
    val a = accentFor(genre)
    Box(
        modifier
            .height(78.dp)
            .clip(RoundedCornerShape(20.dp))
            .background(a.brush)
            .clickable(onClick = onClick)
            .padding(14.dp),
    ) {
        Text(genre, color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Black, modifier = Modifier.align(Alignment.TopStart))
        Text(Catalog.genreEmoji[genre] ?: "✨", fontSize = 28.sp, modifier = Modifier.align(Alignment.BottomEnd))
        Text(
            "${Catalog.byGenre(genre).size} тайтлов",
            color = Color.White.copy(alpha = 0.85f),
            fontSize = 11.sp,
            fontWeight = FontWeight.Bold,
            modifier = Modifier.align(Alignment.BottomStart),
        )
    }
}
