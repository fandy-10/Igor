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
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Share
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.JikanApi
import com.animedroch.app.data.Library

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun DetailsScreen(
    initial: Anime,
    library: Library,
    onOpen: (Anime) -> Unit,
    onAddToList: (Anime) -> Unit,
    onBack: () -> Unit,
) {
    val context = LocalContext.current
    var anime by remember(initial.id) { mutableStateOf(initial) }
    var expanded by remember { mutableStateOf(false) }
    val entry = library.entry(anime.id)
    val accent = anime.sections.firstOrNull()?.let { sectionAccent(it) } ?: accentFor(anime.title)
    val similar = remember(anime.id) { if (anime.local) Catalog.similar(anime) else emptyList() }

    LaunchedEffect(initial.id) {
        runCatching { JikanApi.details(initial.id) }.onSuccess { remote ->
            anime = if (initial.local) Catalog.merge(initial, remote) else remote
        }
    }

    fun open(url: String?) {
        if (url == null) {
            Toast.makeText(context, "Трейлер пока недоступен", Toast.LENGTH_SHORT).show()
            return
        }
        runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
    }

    Box(Modifier.fillMaxSize().background(C.Bg)) {
        AuroraBackground()
        Column(
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState()),
        ) {
            Box(Modifier.fillMaxWidth().height(500.dp)) {
                Poster(anime.imageUrl, anime.title, Modifier.fillMaxSize(), corner = 0.dp)
                Box(
                    Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                0f to Color(0x990E0820),
                                0.22f to Color.Transparent,
                                0.62f to Color(0x550E0820),
                                1f to C.Bg,
                            ),
                        ),
                )
                Column(Modifier.align(Alignment.BottomStart).padding(horizontal = 20.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        anime.sections.take(2).forEach { key ->
                            Catalog.section(key)?.let { s -> Tag("${s.emoji} ${s.title}", sectionAccent(key).horizontal) }
                        }
                        anime.status?.let { Tag(statusRu(it), Brush.horizontalGradient(listOf(C.SurfaceHigh, C.Stroke))) }
                    }
                    Spacer(Modifier.height(10.dp))
                    Text(anime.title, color = Color.White, fontSize = 30.sp, fontWeight = FontWeight.Black, lineHeight = 34.sp)
                    anime.altTitle?.let {
                        Spacer(Modifier.height(4.dp))
                        Text(it, color = accent.a, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }

            Column(Modifier.padding(horizontal = 18.dp)) {
                Spacer(Modifier.height(16.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Stat(Modifier.weight(1f), "⭐", formatScore(anime.score), "Оценка", Accent(C.Gold, C.Orange))
                    Stat(Modifier.weight(1f), "🎞️", anime.episodes?.toString() ?: "?", "Серий", Accent(C.Cyan, C.Blue))
                    Stat(Modifier.weight(1f), "📅", anime.year?.toString() ?: "—", "Год", Accent(C.Green, C.Cyan))
                    Stat(Modifier.weight(1f), "📺", typeRu(anime.type) ?: "—", "Формат", Accent(C.Pink, C.Magenta))
                }

                Spacer(Modifier.height(16.dp))
                val st = entry?.status
                GradientButton(
                    if (st != null) "${st.emoji}  ${st.title}" else "Добавить в список",
                    if (st != null) null else Icons.Filled.Add,
                    onClick = { onAddToList(anime) },
                    modifier = Modifier.fillMaxWidth(),
                    brush = st?.let { statusAccent(it).horizontal } ?: Brush.horizontalGradient(listOf(C.Pink, C.Magenta, C.Purple)),
                )
                Spacer(Modifier.height(10.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlineButton(
                        "Трейлер",
                        Icons.Filled.PlayArrow,
                        onClick = { open(anime.trailerUrl ?: anime.url) },
                        modifier = Modifier.weight(1f),
                        tint = C.Cyan,
                        borderBrush = Accent(C.Cyan, C.Blue).brush,
                    )
                    val fav = entry?.favorite == true
                    OutlineButton(
                        if (fav) "Любимое" else "В любимое",
                        if (fav) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                        onClick = { library.toggleFavorite(anime) },
                        modifier = Modifier.weight(1f),
                        tint = C.Pink,
                        borderBrush = FavoriteAccent.brush,
                    )
                }

                if (anime.genres.isNotEmpty()) {
                    Spacer(Modifier.height(20.dp))
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        anime.genres.forEach { g ->
                            val a = accentFor(g)
                            Text(
                                "${Catalog.genreEmoji[g] ?: "✨"} $g",
                                color = Color.White,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold,
                                modifier = Modifier
                                    .clip(RoundedCornerShape(50))
                                    .background(a.horizontal)
                                    .padding(horizontal = 12.dp, vertical = 6.dp),
                            )
                        }
                    }
                }

                Spacer(Modifier.height(24.dp))
                SectionTitle("Описание", accent)
                Spacer(Modifier.height(10.dp))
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
                        if (expanded) "Свернуть ▲" else "Читать полностью ▼",
                        color = accent.a,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier
                            .padding(top = 6.dp)
                            .clickable { expanded = !expanded },
                    )
                }

                Spacer(Modifier.height(24.dp))
                SectionTitle("Серии", Accent(C.Cyan, C.Blue))
                Spacer(Modifier.height(10.dp))
                EpisodesPlaceholder(anime)

                Spacer(Modifier.height(24.dp))
                SectionTitle("Информация", Accent(C.Green, C.Cyan))
                Spacer(Modifier.height(10.dp))
                Column(
                    Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(20.dp))
                        .background(C.Surface)
                        .border(1.dp, Accent(C.Green, C.Cyan).brush, RoundedCornerShape(20.dp))
                        .padding(horizontal = 16.dp, vertical = 6.dp),
                ) {
                    InfoRow("Формат", typeRu(anime.type))
                    InfoRow("Статус", anime.status?.let(::statusRu))
                    InfoRow("Студия", anime.studios.joinToString(", ").ifBlank { null })
                    InfoRow("Длительность", anime.duration?.replace("min per ep", "мин/эп")?.replace(" min", " мин")?.replace(" hr", " ч"))
                    InfoRow("Возраст", anime.rating?.substringBefore(" - "))
                    InfoRow("Зрителей на MAL", anime.members?.let { formatMembers(it) }, last = true)
                }
            }

            if (similar.isNotEmpty()) {
                Spacer(Modifier.height(26.dp))
                SectionHeader("Похожее", "✨", Accent(C.Magenta, C.Pink))
                Spacer(Modifier.height(12.dp))
                LazyRow(
                    contentPadding = PaddingValues(horizontal = 18.dp),
                    horizontalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    items(similar, key = { it.id }) { a -> PosterCard(a, onClick = { onOpen(a) }, width = 120.dp) }
                }
            }
            Spacer(Modifier.height(40.dp))
            Spacer(Modifier.navigationBarsPadding())
        }

        Row(
            Modifier
                .fillMaxWidth()
                .statusBarsPadding()
                .padding(horizontal = 16.dp, vertical = 8.dp),
        ) {
            RoundIcon(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClick = onBack)
            Spacer(Modifier.weight(1f))
            RoundIcon(Icons.Filled.Share, "Поделиться", onClick = {
                val text = "Смотри «${anime.title}» в Animedroch! ${anime.url ?: ""}".trim()
                val intent = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
                runCatching { context.startActivity(Intent.createChooser(intent, "Поделиться")) }
            })
            Spacer(Modifier.width(10.dp))
            val fav = entry?.favorite == true
            RoundIcon(
                if (fav) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                "Любимое",
                tint = if (fav) C.Pink else Color.White,
                onClick = { library.toggleFavorite(anime) },
            )
        }
    }
}

@Composable
private fun EpisodesPlaceholder(anime: Anime) {
    val total = anime.episodes
    Column(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(22.dp))
            .background(Accent(C.Cyan, C.Blue).soft)
            .border(1.dp, Accent(C.Cyan, C.Blue).brush, RoundedCornerShape(22.dp))
            .padding(16.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("🎬", fontSize = 26.sp)
            Spacer(Modifier.width(12.dp))
            Column {
                Text("Серии скоро появятся", color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.ExtraBold)
                Text(
                    if (total != null && total > 1) "Готовим плеер для всех $total серий" else "Готовим плеер для просмотра",
                    color = C.TextDim,
                    fontSize = 12.sp,
                )
            }
        }
        Spacer(Modifier.height(12.dp))
        val count = (total ?: 3).coerceIn(1, 3)
        repeat(count) { i ->
            Row(
                Modifier
                    .padding(vertical = 4.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(C.Surface.copy(alpha = 0.7f))
                    .padding(horizontal = 14.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Box(
                    Modifier
                        .size(30.dp)
                        .clip(CircleShape)
                        .background(Accents[i % Accents.size].brush),
                    contentAlignment = Alignment.Center,
                ) { Text("${i + 1}", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Black) }
                Spacer(Modifier.width(12.dp))
                Text(
                    if (anime.type == "Movie") "Фильм" else "Серия ${i + 1}",
                    color = C.TextDim,
                    fontSize = 14.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                )
                Icon(Icons.Filled.Lock, null, tint = C.TextMuted, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(6.dp))
                Text("скоро", color = C.TextMuted, fontSize = 12.sp)
            }
        }
    }
}

@Composable
private fun Tag(text: String, brush: Brush) {
    Text(
        text.uppercase(),
        color = Color.White,
        fontSize = 10.sp,
        fontWeight = FontWeight.Black,
        letterSpacing = 0.5.sp,
        maxLines = 1,
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(brush)
            .padding(horizontal = 9.dp, vertical = 5.dp),
    )
}

@Composable
private fun Stat(modifier: Modifier, emoji: String, value: String, label: String, accent: Accent) {
    Column(
        modifier
            .clip(RoundedCornerShape(18.dp))
            .background(accent.soft)
            .border(1.dp, accent.brush, RoundedCornerShape(18.dp))
            .padding(vertical = 10.dp, horizontal = 4.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(emoji, fontSize = 16.sp)
        Spacer(Modifier.height(2.dp))
        Text(value, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Black, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(label, color = accent.a, fontSize = 10.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun SectionTitle(text: String, accent: Accent) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier
                .size(width = 5.dp, height = 20.dp)
                .clip(RoundedCornerShape(3.dp))
                .background(Brush.verticalGradient(listOf(accent.a, accent.b))),
        )
        Spacer(Modifier.width(10.dp))
        Text(text, color = C.Text, fontSize = 19.sp, fontWeight = FontWeight.ExtraBold)
    }
}

@Composable
private fun InfoRow(label: String, value: String?, last: Boolean = false) {
    Row(Modifier.fillMaxWidth().padding(vertical = 11.dp)) {
        Text(label, color = C.TextMuted, fontSize = 14.sp, modifier = Modifier.width(130.dp))
        Text(value ?: "—", color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
    }
    if (!last) Box(Modifier.fillMaxWidth().height(1.dp).background(C.Stroke))
}

@Composable
private fun RoundIcon(icon: androidx.compose.ui.graphics.vector.ImageVector, desc: String, tint: Color = Color.White, onClick: () -> Unit) {
    Box(
        Modifier
            .size(44.dp)
            .clip(CircleShape)
            .background(Color(0x990E0820))
            .border(1.dp, BrandBrush, CircleShape)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, desc, tint = tint, modifier = Modifier.size(22.dp))
    }
}

fun statusRu(status: String): String = when (status) {
    "Currently Airing" -> "Выходит"
    "Finished Airing" -> "Завершено"
    "Not yet aired" -> "Анонс"
    else -> status
}
