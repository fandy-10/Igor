package com.animedroch.app.ui

import androidx.compose.animation.animateContentSize
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.FavoriteBorder
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Star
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
import android.content.Intent
import android.net.Uri
import android.widget.Toast
import com.animedroch.app.data.Anime
import com.animedroch.app.data.JikanApi

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun DetailsScreen(
    initial: Anime,
    isFavorite: Boolean,
    onToggleFavorite: (Anime) -> Unit,
    onBack: () -> Unit,
) {
    val context = LocalContext.current
    var anime by remember(initial.id) { mutableStateOf(initial) }
    var expanded by remember { mutableStateOf(false) }

    LaunchedEffect(initial.id) {
        runCatching { JikanApi.details(initial.id) }.onSuccess { anime = it }
    }

    fun open(url: String?) {
        if (url == null) {
            Toast.makeText(context, "Ссылка недоступна", Toast.LENGTH_SHORT).show()
            return
        }
        runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
    }

    Box(Modifier.fillMaxSize().background(C.Bg)) {
        Column(
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState()),
        ) {
            // Шапка: постер во всю ширину с затемнением снизу
            Box(Modifier.fillMaxWidth().height(500.dp)) {
                Poster(anime.imageUrl, Modifier.fillMaxSize(), corner = 0.dp)
                Box(
                    Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                0f to Color(0x990B0812),
                                0.25f to Color.Transparent,
                                0.6f to Color(0x660B0812),
                                1f to C.Bg,
                            ),
                        ),
                )
                Column(
                    Modifier
                        .align(Alignment.BottomStart)
                        .padding(horizontal = 20.dp),
                ) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        anime.rank?.let { Tag("#$it в рейтинге", PinkPurpleBrush) }
                        anime.status?.let { Tag(statusRu(it), Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh))) }
                    }
                    Spacer(Modifier.height(10.dp))
                    Text(anime.title, color = Color.White, fontSize = 30.sp, fontWeight = FontWeight.Black, lineHeight = 34.sp)
                    anime.titleJapanese?.let {
                        Spacer(Modifier.height(4.dp))
                        Text(it, color = C.Cyan, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                }
            }

            Column(Modifier.padding(horizontal = 20.dp)) {
                Spacer(Modifier.height(18.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Stat(Modifier.weight(1f), formatScore(anime.score), "Оценка", Icons.Filled.Star, C.Gold)
                    Stat(Modifier.weight(1f), anime.episodes?.toString() ?: "?", "Серий")
                    Stat(Modifier.weight(1f), anime.year?.toString() ?: "—", "Год")
                    Stat(Modifier.weight(1f), formatMembers(anime.members), "Зрителей")
                }

                Spacer(Modifier.height(18.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    GradientButton(
                        "Трейлер",
                        Icons.Filled.PlayArrow,
                        onClick = { open(anime.trailerUrl ?: anime.url) },
                        modifier = Modifier.weight(1f),
                    )
                    OutlineButton(
                        if (isFavorite) "В избранном" else "В избранное",
                        if (isFavorite) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                        onClick = { onToggleFavorite(anime) },
                        modifier = Modifier.weight(1f),
                        tint = C.Pink,
                    )
                }

                if (anime.genres.isNotEmpty()) {
                    Spacer(Modifier.height(22.dp))
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        anime.genres.forEach { g ->
                            Text(
                                g,
                                color = C.TextDim,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Medium,
                                modifier = Modifier
                                    .clip(RoundedCornerShape(50))
                                    .border(1.dp, C.Stroke, RoundedCornerShape(50))
                                    .padding(horizontal = 12.dp, vertical = 6.dp),
                            )
                        }
                    }
                }

                Spacer(Modifier.height(26.dp))
                SectionTitle("Сюжет")
                Spacer(Modifier.height(10.dp))
                val synopsis = anime.synopsis
                if (synopsis == null) {
                    ShimmerBox(Modifier.fillMaxWidth().height(90.dp), 12.dp)
                } else {
                    Text(
                        synopsis,
                        color = C.TextDim,
                        fontSize = 14.sp,
                        lineHeight = 21.sp,
                        maxLines = if (expanded) Int.MAX_VALUE else 5,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.animateContentSize(),
                    )
                    Text(
                        if (expanded) "Свернуть" else "Читать полностью",
                        color = C.Pink,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold,
                        modifier = Modifier
                            .padding(top = 6.dp)
                            .clickable { expanded = !expanded },
                    )
                }

                Spacer(Modifier.height(26.dp))
                SectionTitle("Информация")
                Spacer(Modifier.height(10.dp))
                Column(
                    Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(20.dp))
                        .background(C.Surface)
                        .border(1.dp, C.Stroke, RoundedCornerShape(20.dp))
                        .padding(horizontal = 16.dp, vertical = 6.dp),
                ) {
                    InfoRow("Формат", anime.type)
                    InfoRow("Статус", anime.status?.let(::statusRu))
                    InfoRow("Студия", anime.studios.joinToString(", ").ifBlank { null })
                    InfoRow("Длительность", anime.duration?.replace("min per ep", "мин/эп")?.replace(" min", " мин")?.replace(" hr", " ч"))
                    InfoRow("Возраст", anime.rating?.substringBefore(" - "), last = true)
                }
                Spacer(Modifier.height(40.dp))
                Spacer(Modifier.navigationBarsPadding())
            }
        }

        // Плавающие кнопки поверх шапки
        Row(
            Modifier
                .fillMaxWidth()
                .statusBarsPadding()
                .padding(horizontal = 16.dp, vertical = 8.dp),
        ) {
            RoundIcon(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClick = onBack)
            Spacer(Modifier.weight(1f))
            RoundIcon(Icons.Filled.Share, "Поделиться") {
                val text = "Смотри «${anime.title}» в Animedroch! ${anime.url ?: ""}".trim()
                val intent = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
                runCatching { context.startActivity(Intent.createChooser(intent, "Поделиться")) }
            }
            Spacer(Modifier.width(10.dp))
            RoundIcon(
                if (isFavorite) Icons.Filled.Favorite else Icons.Filled.FavoriteBorder,
                "Избранное",
                tint = if (isFavorite) C.Pink else Color.White,
            ) { onToggleFavorite(anime) }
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
        letterSpacing = 1.sp,
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(brush)
            .padding(horizontal = 10.dp, vertical = 5.dp),
    )
}

@Composable
private fun Stat(modifier: Modifier, value: String, label: String, icon: ImageVector? = null, iconTint: Color = C.Text) {
    Column(
        modifier
            .clip(RoundedCornerShape(18.dp))
            .background(C.Surface)
            .border(1.dp, C.Stroke, RoundedCornerShape(18.dp))
            .padding(vertical = 12.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (icon != null) {
                Icon(icon, null, tint = iconTint, modifier = Modifier.size(16.dp))
                Spacer(Modifier.width(3.dp))
            }
            Text(value, color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1)
        }
        Spacer(Modifier.height(2.dp))
        Text(label, color = C.TextMuted, fontSize = 11.sp)
    }
}

@Composable
private fun SectionTitle(text: String) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Box(
            Modifier
                .size(width = 4.dp, height = 18.dp)
                .clip(RoundedCornerShape(2.dp))
                .background(Brush.verticalGradient(listOf(C.Pink, C.Purple))),
        )
        Spacer(Modifier.width(10.dp))
        Text(text, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
    }
}

@Composable
private fun InfoRow(label: String, value: String?, last: Boolean = false) {
    Row(Modifier.fillMaxWidth().padding(vertical = 11.dp)) {
        Text(label, color = C.TextMuted, fontSize = 14.sp, modifier = Modifier.width(120.dp))
        Text(value ?: "—", color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
    }
    if (!last) Box(Modifier.fillMaxWidth().height(1.dp).background(C.Stroke))
}

@Composable
private fun RoundIcon(icon: ImageVector, desc: String, tint: Color = Color.White, onClick: () -> Unit) {
    Box(
        Modifier
            .size(44.dp)
            .clip(CircleShape)
            .background(Color(0x990B0812))
            .border(1.dp, Color(0x33FFFFFF), CircleShape)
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
