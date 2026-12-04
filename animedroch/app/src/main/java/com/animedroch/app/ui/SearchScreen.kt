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
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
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
import androidx.compose.runtime.LaunchedEffect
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
import com.animedroch.app.data.Genres
import com.animedroch.app.data.JikanApi
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

class SearchState(private val scope: CoroutineScope) {
    var query by mutableStateOf("")
    var genre by mutableStateOf<Int?>(null)
    var results by mutableStateOf<List<Anime>>(emptyList())
    var loading by mutableStateOf(false)
    var error by mutableStateOf<String?>(null)
    private var job: Job? = null

    fun onQueryChange(value: String) {
        query = value
        search(debounce = 650)
    }

    fun selectGenre(id: Int?) {
        genre = if (genre == id) null else id
        search(debounce = 0)
    }

    fun search(debounce: Long = 0) {
        job?.cancel()
        job = scope.launch {
            if (debounce > 0) delay(debounce)
            loading = true
            error = null
            try {
                results = if (query.isBlank() && genre == null) JikanApi.popular()
                else JikanApi.search(query, genre)
            } catch (e: kotlinx.coroutines.CancellationException) {
                throw e
            } catch (e: Exception) {
                error = "Проверьте интернет и попробуйте снова"
            } finally {
                loading = false
            }
        }
    }
}

@Composable
fun SearchScreen(state: SearchState, onOpen: (Anime) -> Unit) {
    val focus = LocalFocusManager.current
    LaunchedEffect(Unit) { if (state.results.isEmpty() && !state.loading) state.search() }

    LazyVerticalGrid(
        columns = GridCells.Fixed(3),
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, bottom = 110.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
    ) {
        item(span = { GridItemSpan(maxLineSpan) }) {
            Column(Modifier.statusBarsPadding().padding(top = 14.dp)) {
                Text("Поиск", color = C.Text, fontSize = 30.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.padding(horizontal = 4.dp))
                Spacer(Modifier.height(14.dp))
                Row(
                    Modifier
                        .fillMaxWidth()
                        .height(54.dp)
                        .clip(RoundedCornerShape(18.dp))
                        .background(C.Surface)
                        .border(1.5.dp, if (state.query.isNotEmpty()) BrandBrush else SolidColor(C.Stroke), RoundedCornerShape(18.dp))
                        .padding(horizontal = 16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Search, null, tint = C.Pink, modifier = Modifier.size(22.dp))
                    Spacer(Modifier.width(10.dp))
                    Box(Modifier.weight(1f)) {
                        if (state.query.isEmpty()) {
                            Text("Название аниме…", color = C.TextMuted, fontSize = 16.sp)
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
                                state.search()
                            }),
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                    if (state.query.isNotEmpty()) {
                        Icon(
                            Icons.Filled.Close,
                            "Очистить",
                            tint = C.TextDim,
                            modifier = Modifier
                                .size(22.dp)
                                .clip(RoundedCornerShape(50))
                                .clickable { state.onQueryChange("") },
                        )
                    }
                }
                Spacer(Modifier.height(14.dp))
            }
        }
        item(span = { GridItemSpan(maxLineSpan) }) {
            LazyRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                contentPadding = PaddingValues(horizontal = 4.dp),
            ) {
                items(Genres) { g -> GenreChip(g.name, state.genre == g.id) { state.selectGenre(g.id) } }
            }
        }
        item(span = { GridItemSpan(maxLineSpan) }) {
            val label = when {
                state.query.isNotBlank() -> "Результаты"
                state.genre != null -> Genres.firstOrNull { it.id == state.genre }?.name ?: "Жанр"
                else -> "Популярное сейчас"
            }
            Text(
                label,
                color = C.TextDim,
                fontSize = 13.sp,
                fontWeight = FontWeight.SemiBold,
                letterSpacing = 1.sp,
                modifier = Modifier.padding(start = 4.dp, top = 4.dp),
            )
        }

        when {
            state.loading -> items(9) { ShimmerBox(Modifier.fillMaxWidth().aspectRatio(0.62f)) }
            state.error != null -> item(span = { GridItemSpan(maxLineSpan) }) {
                ErrorBox(state.error!!, onRetry = { state.search() })
            }
            state.results.isEmpty() -> item(span = { GridItemSpan(maxLineSpan) }) {
                Column(Modifier.fillMaxWidth().padding(top = 60.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text("(・_・;)", color = C.Purple, fontSize = 34.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(10.dp))
                    Text("Ничего не нашлось", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    Text("Попробуйте другое название", color = C.TextDim, fontSize = 13.sp)
                }
            }
            else -> items(state.results, key = { it.id }) { anime ->
                PosterCard(anime, 200.dp, onClick = { onOpen(anime) }, modifier = Modifier.fillMaxWidth())
            }
        }
    }
}
