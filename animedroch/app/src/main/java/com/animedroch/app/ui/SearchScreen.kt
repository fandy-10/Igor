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
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.History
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
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.SearchHistory
import com.animedroch.app.data.SmartSearch
import com.animedroch.app.data.Library
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Состояние поиска. [key] — под каким именем сохранять введённый текст между запусками. */
class SearchState(private val scope: CoroutineScope, private val key: String) {
    var query by mutableStateOf(SearchHistory.savedQuery(key))
    var genre by mutableStateOf<String?>(null)
    var online by mutableStateOf<List<Anime>>(emptyList())
    var onlineLoading by mutableStateOf(false)
    var onlineFailed by mutableStateOf(false)
    private var job: Job? = null

    init {
        if (query.isNotBlank()) searchOnline()
    }

    fun onQueryChange(value: String) {
        query = value
        SearchHistory.saveQuery(key, value)
        if (value.isNotBlank()) genre = null
        searchOnline(debounce = 700)
    }

    /** Запомнить запрос в «Недавних» (поиск с клавиатуры или открытие результата). */
    fun commit() {
        SearchHistory.add(query)
    }

    fun pickGenre(g: String?) {
        genre = g
        query = ""
        SearchHistory.saveQuery(key, "")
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
                online = SmartSearch.online(q).filter { it.id !in localIds }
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

private val popularQueries = listOf("Наруто", "Ван-Пис", "Фрирен", "Атака титанов", "Магическая битва", "Тетрадь смерти", "Евангелион")

@Composable
fun SearchScreen(state: SearchState, library: Library, onOpen: (Anime) -> Unit, onBack: (() -> Unit)? = null) {
    val openResult: (Anime) -> Unit = { a ->
        state.commit()
        onOpen(a)
    }
    val local = when {
        state.query.isNotBlank() -> Catalog.search(state.query)
        state.genre != null -> Catalog.byGenre(state.genre!!)
        else -> emptyList()
    }
    val idle = state.query.isBlank() && state.genre == null

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(bottom = 110.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        item {
            Column(Modifier.statusBarsPadding().padding(start = 20.dp, end = 20.dp, top = 14.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    if (onBack != null) {
                        IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onBack)
                        Spacer(Modifier.width(12.dp))
                    }
                    ScreenTitle("Поиск")
                }
                Spacer(Modifier.height(12.dp))
                SearchField(state)
            }
        }

        if (idle) {
            if (SearchHistory.recent.isNotEmpty()) {
                item {
                    Column {
                        Spacer(Modifier.height(6.dp))
                        SectionHeader("Недавние", action = "Очистить", onAction = { SearchHistory.clear() })
                        Spacer(Modifier.height(4.dp))
                    }
                }
                items(SearchHistory.recent.toList(), key = { "r$it" }) { q ->
                    Row(
                        Modifier.padding(horizontal = 16.dp).fillMaxWidth().clip(RoundedCornerShape(12.dp))
                            .clickable { state.onQueryChange(q); state.commit() }.padding(horizontal = 8.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Icon(Icons.Filled.History, null, tint = C.TextMuted, modifier = Modifier.size(20.dp))
                        Spacer(Modifier.width(12.dp))
                        Text(q, color = C.Text, fontSize = 15.sp, maxLines = 1, modifier = Modifier.weight(1f))
                        IconCircleButton(Icons.Filled.Close, "Убрать", { SearchHistory.remove(q) }, background = C.Bg, size = 30.dp, tint = C.TextMuted)
                    }
                }
            }
            item {
                Column {
                    Spacer(Modifier.height(6.dp))
                    SectionHeader("Часто ищут")
                    Spacer(Modifier.height(10.dp))
                    LazyRow(contentPadding = PaddingValues(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(popularQueries) { q -> Chip(q, false, { state.onQueryChange(q) }, icon = Icons.Filled.Search) }
                    }
                    Spacer(Modifier.height(18.dp))
                    SectionHeader("Жанры")
                }
            }
            items(Catalog.genres) { g -> GenreRow(g) { state.pickGenre(g) } }
        } else {
            item {
                SectionHeader(state.genre ?: "Найдено", action = "${local.size}")
            }
            if (local.isEmpty()) {
                item {
                    Text("В подборке приложения нет — смотри результаты ниже", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 20.dp))
                }
            }
            items(local, key = { "l${it.id}" }) { a ->
                val e = library.entry(a.id)
                WideAnimeCard(a, onClick = { openResult(a) }, modifier = Modifier.padding(horizontal = 16.dp), status = e?.status, favorite = e?.favorite ?: false)
            }
            if (state.query.isNotBlank()) onlineResults(state, openResult)
        }
    }
}

/** Поле поиска (Поиск и Каталог). */
@Composable
fun SearchField(state: SearchState, placeholder: String = "Название по-русски или по-английски") {
    val focus = LocalFocusManager.current
    Row(
        Modifier
            .fillMaxWidth()
            .height(52.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(C.Surface)
            .border(1.dp, C.Stroke, RoundedCornerShape(14.dp))
            .padding(horizontal = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Search, null, tint = C.TextMuted, modifier = Modifier.size(22.dp))
        Spacer(Modifier.width(10.dp))
        Box(Modifier.weight(1f)) {
            if (state.query.isEmpty()) Text(placeholder, color = C.TextMuted, fontSize = 15.sp, maxLines = 1)
            BasicTextField(
                value = state.query,
                onValueChange = state::onQueryChange,
                singleLine = true,
                textStyle = TextStyle(color = C.Text, fontSize = 16.sp),
                cursorBrush = SolidColor(C.Accent),
                keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                keyboardActions = KeyboardActions(onSearch = { focus.clearFocus(); state.commit(); state.searchOnline() }),
                modifier = Modifier.fillMaxWidth(),
            )
        }
        if (state.query.isNotEmpty() || state.genre != null) {
            IconCircleButton(Icons.Filled.Close, "Очистить", { state.pickGenre(null) }, background = C.SurfaceHigh, size = 30.dp, tint = C.TextDim)
        }
    }
}

/** Результаты онлайн-поиска Shikimori (сеткой по 3). */
fun androidx.compose.foundation.lazy.LazyListScope.onlineResults(state: SearchState, onOpen: (Anime) -> Unit) {
                item { Spacer(Modifier.height(10.dp)) }
                when {
                    state.onlineLoading -> item {
                        Row(Modifier.padding(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            repeat(3) { ShimmerBox(Modifier.weight(1f).aspectRatio(0.7f)) }
                        }
                    }
                    state.onlineFailed -> item {
                        Text("Онлайн-поиск недоступен. Проверь интернет.", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 20.dp))
                    }
                    state.online.isEmpty() -> item {
                        Text("Онлайн ничего не нашлось", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 20.dp))
                    }
                    else -> items(state.online.chunked(3)) { row ->
                        Row(Modifier.padding(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                            row.forEach { a -> PosterCard(a, onClick = { onOpen(a) }, width = null, modifier = Modifier.weight(1f)) }
                            repeat(3 - row.size) { Spacer(Modifier.weight(1f)) }
                        }
                    }
                }
}

@Composable
private fun GenreRow(genre: String, onClick: () -> Unit) {
    Row(
        Modifier
            .padding(horizontal = 16.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(C.Surface)
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(genre, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
        Text("${Catalog.byGenre(genre).size}", color = C.TextMuted, fontSize = 13.sp)
        Spacer(Modifier.width(6.dp))
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
    }
}
