package com.animedroch.app.ui

import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CalendarToday
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.Movie
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Tv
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
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch
import com.animedroch.app.data.AniLibria
import com.animedroch.app.data.Anime365
import com.animedroch.app.data.Animevost
import com.animedroch.app.data.YummyAnime
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.WatchProgress
import com.animedroch.app.data.youtubeIdFrom
import com.animedroch.app.data.OnlineCatalog
import com.animedroch.app.data.Library

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun DetailsScreen(
    initial: Anime,
    library: Library,
    progress: WatchProgress,
    onOpen: (Anime) -> Unit,
    onAddToList: (Anime) -> Unit,
    onPlay: (PlayRequest) -> Unit,
    onBack: () -> Unit,
) {
    val context = LocalContext.current
    var anime by remember(initial.id) { mutableStateOf(initial) }
    var expanded by remember { mutableStateOf(false) }
    val entry = library.entry(anime.id)
    val similar = remember(anime.id) { if (anime.local) Catalog.similar(anime) else emptyList() }

    LaunchedEffect(initial.id) {
        runCatching { OnlineCatalog.details(initial.id) }.onSuccess { remote ->
            anime = if (initial.local) Catalog.merge(initial, remote) else remote
        }
    }
    // Озвучки AniLibria и AnimeVost ищутся параллельно; официальный источник остаётся в приоритете.
    LaunchedEffect(initial.id) {
        launch { AniLibria.load(initial) }
        launch { Animevost.load(initial) }
        launch { YummyAnime.load(initial) }
    }
    // Студии Anime365 — только после входа в аккаунт (Профиль → Озвучки).
    LaunchedEffect(initial.id, Anime365.account.loggedIn) { Anime365.load(initial) }

    fun trailer() {
        val id = youtubeIdFrom(anime.trailerUrl)
        when {
            id != null -> onPlay(PlayRequest(anime, null, trailerId = id))
            anime.trailerUrl != null -> runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(anime.trailerUrl))) }
            else -> Toast.makeText(context, "Трейлер пока недоступен", Toast.LENGTH_SHORT).show()
        }
    }
    val hasEpisodes = Episodes.get(anime.id)?.episodes?.isNotEmpty() == true

    Box(Modifier.fillMaxSize().background(C.Bg)) {
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
            Box(Modifier.fillMaxWidth().height(480.dp)) {
                AnimePoster(anime, Modifier.fillMaxSize(), corner = 0.dp)
                Box(
                    Modifier
                        .fillMaxSize()
                        .background(Brush.verticalGradient(0f to Color(0x880E0E11), 0.22f to Color.Transparent, 0.6f to Color(0x440E0E11), 1f to C.Bg)),
                )
                Column(Modifier.align(Alignment.BottomStart).padding(horizontal = 20.dp)) {
                    val tags = anime.sections.take(2).mapNotNull { Catalog.section(it)?.title } + listOfNotNull(anime.status?.let(::statusRu))
                    if (tags.isNotEmpty()) {
                        Text(tags.joinToString("  ·  "), color = C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                        Spacer(Modifier.height(6.dp))
                    }
                    Text(anime.title, color = Color.White, fontSize = 28.sp, fontWeight = FontWeight.ExtraBold, lineHeight = 32.sp)
                    anime.altTitle?.let {
                        Spacer(Modifier.height(4.dp))
                        Text(it, color = C.TextMuted, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }

            Column(Modifier.padding(horizontal = 20.dp)) {
                Spacer(Modifier.height(16.dp))
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(vertical = 12.dp),
                ) {
                    Stat(Modifier.weight(1f), Icons.Filled.Star, C.Gold, formatScore(anime.score), "Оценка")
                    Stat(Modifier.weight(1f), Icons.Filled.Movie, C.TextDim, anime.episodes?.toString() ?: "?", "Серий")
                    Stat(Modifier.weight(1f), Icons.Filled.CalendarToday, C.TextDim, anime.year?.toString() ?: "—", "Год")
                    Stat(Modifier.weight(1f), Icons.Filled.Tv, C.TextDim, typeRu(anime.type) ?: "—", "Формат")
                }

                Spacer(Modifier.height(16.dp))
                val st = entry?.status
                if (hasEpisodes) {
                    PrimaryButton(
                        watchLabel(anime, progress),
                        Icons.Filled.PlayArrow,
                        onClick = { onPlay(PlayRequest(anime, resumeEpisode(anime.id, progress))) },
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Spacer(Modifier.height(10.dp))
                    if (st == null) {
                        SecondaryButton("Добавить в список", Icons.Filled.Add, onClick = { onAddToList(anime) }, modifier = Modifier.fillMaxWidth())
                    } else {
                        SecondaryButton(st.title, statusIcon(st), onClick = { onAddToList(anime) }, modifier = Modifier.fillMaxWidth(), iconTint = statusColor(st))
                    }
                } else if (st == null) {
                    PrimaryButton("Добавить в список", Icons.Filled.Add, onClick = { onAddToList(anime) }, modifier = Modifier.fillMaxWidth())
                } else {
                    SecondaryButton(st.title, statusIcon(st), onClick = { onAddToList(anime) }, modifier = Modifier.fillMaxWidth(), iconTint = statusColor(st))
                }
                Spacer(Modifier.height(10.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    SecondaryButton("Трейлер", Icons.Filled.Movie, onClick = { trailer() }, modifier = Modifier.weight(1f))
                    val fav = entry?.favorite == true
                    SecondaryButton(
                        if (fav) "В любимом" else "В любимое",
                        if (fav) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                        onClick = { library.toggleFavorite(anime) },
                        modifier = Modifier.weight(1f),
                        iconTint = C.Accent,
                    )
                }

                if (anime.genres.isNotEmpty()) {
                    Spacer(Modifier.height(20.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        anime.genres.forEach { g ->
                            Text(
                                g,
                                color = C.TextDim,
                                fontSize = 12.sp,
                                modifier = Modifier
                                    .clip(RoundedCornerShape(50))
                                    .border(1.dp, C.Stroke, RoundedCornerShape(50))
                                    .padding(horizontal = 12.dp, vertical = 6.dp),
                            )
                        }
                    }
                }

                Spacer(Modifier.height(24.dp))
                Title("Описание")
                Spacer(Modifier.height(8.dp))
                val synopsis = anime.synopsis
                if (synopsis.isNullOrBlank()) {
                    ShimmerBox(Modifier.fillMaxWidth().height(90.dp), 12.dp)
                } else {
                    Text(
                        synopsis,
                        color = C.TextDim,
                        fontSize = 15.sp,
                        lineHeight = 22.sp,
                        maxLines = if (expanded) Int.MAX_VALUE else 6,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.animateContentSize(),
                    )
                    Text(
                        if (expanded) "Свернуть" else "Читать полностью",
                        color = C.Accent,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.padding(top = 6.dp).clickable { expanded = !expanded },
                    )
                }

                Spacer(Modifier.height(24.dp))
                Title("Серии")
                Spacer(Modifier.height(8.dp))
                EpisodesBlock(anime, progress) { e -> onPlay(PlayRequest(anime, e)) }

                Spacer(Modifier.height(24.dp))
                Title("Информация")
                Spacer(Modifier.height(8.dp))
                Column(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(horizontal = 16.dp, vertical = 4.dp),
                ) {
                    InfoRow("Формат", typeRu(anime.type))
                    InfoRow("Статус", anime.status?.let(::statusRu))
                    InfoRow("Студия", anime.studios.joinToString(", ").ifBlank { null })
                    InfoRow("Длительность", anime.duration?.replace("min per ep", "мин/эп")?.replace(" min", " мин")?.replace(" hr", " ч"))
                    InfoRow("Возраст", anime.rating?.substringBefore(" - "))
                    InfoRow("В списках у зрителей", anime.members?.let { formatMembers(it) }, last = true)
                }
            }

            if (similar.isNotEmpty()) {
                Spacer(Modifier.height(26.dp))
                SectionHeader("Похожее")
                Spacer(Modifier.height(12.dp))
                LazyRow(contentPadding = PaddingValues(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    items(similar, key = { it.id }) { a -> PosterCard(a, onClick = { onOpen(a) }, width = 116.dp) }
                }
            }
            Spacer(Modifier.height(40.dp))
            Spacer(Modifier.navigationBarsPadding())
        }

        Row(Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 8.dp)) {
            IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onBack, background = C.Scrim)
            Spacer(Modifier.weight(1f))
            IconCircleButton(Icons.Filled.Share, "Поделиться", {
                val text = "Смотри «${anime.title}» в Animedroch! ${anime.url ?: ""}".trim()
                val intent = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
                runCatching { context.startActivity(Intent.createChooser(intent, "Поделиться")) }
            }, background = C.Scrim)
            Spacer(Modifier.width(10.dp))
            val fav = entry?.favorite == true
            IconCircleButton(
                if (fav) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                "Любимое",
                { library.toggleFavorite(anime) },
                tint = if (fav) C.Accent else C.Text,
                background = C.Scrim,
            )
        }
    }
}

@Composable
private fun Stat(modifier: Modifier, icon: ImageVector, tint: Color, value: String, label: String) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(icon, null, tint = tint, modifier = Modifier.size(18.dp))
        Spacer(Modifier.height(4.dp))
        Text(value, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(label, color = C.TextMuted, fontSize = 11.sp)
    }
}

@Composable
private fun Title(text: String) {
    Text(text, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.Bold)
}

@Composable
private fun InfoRow(label: String, value: String?, last: Boolean = false) {
    Row(Modifier.fillMaxWidth().padding(vertical = 11.dp)) {
        Text(label, color = C.TextMuted, fontSize = 14.sp, modifier = Modifier.width(150.dp))
        Text(value ?: "—", color = C.Text, fontSize = 14.sp, modifier = Modifier.weight(1f))
    }
    if (!last) Box(Modifier.fillMaxWidth().height(1.dp).background(C.Stroke))
}

fun statusRu(status: String): String = when (status) {
    "Currently Airing" -> "Выходит"
    "Finished Airing" -> "Завершено"
    "Not yet aired" -> "Анонс"
    else -> status
}
