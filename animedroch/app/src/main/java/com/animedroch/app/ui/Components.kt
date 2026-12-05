package com.animedroch.app.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Favorite
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.WifiOff
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.AsyncImage
import coil.request.ImageRequest
import com.animedroch.app.R
import com.animedroch.app.data.Anime
import com.animedroch.app.data.ListStatus
import com.animedroch.app.data.PosterResolver
import com.animedroch.app.data.Http
import java.util.Locale

// ---------- Логотип ----------

/** Иконка приложения (енот в очках) в скруглённом квадрате. */
@Composable
fun RaccoonEmblem(size: Dp, modifier: Modifier = Modifier) {
    Box(
        modifier
            .size(size)
            .clip(RoundedCornerShape(size * 0.28f))
            .background(C.Accent),
        contentAlignment = Alignment.Center,
    ) {
        // Видимая часть адаптивной иконки — 72 из 108 единиц, поэтому увеличиваем в 1.5 раза.
        Image(
            painterResource(R.drawable.ic_launcher_foreground),
            contentDescription = "Animedroch",
            modifier = Modifier.requiredSize(size * 1.5f),
        )
    }
}

@Composable
fun AppLogo(modifier: Modifier = Modifier, emblem: Dp = 38.dp, textSize: TextUnit = 21.sp) {
    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        RaccoonEmblem(emblem)
        Spacer(Modifier.width(10.dp))
        Text("Anime", color = C.Text, fontSize = textSize, fontWeight = FontWeight.ExtraBold)
        Text("droch", color = C.Accent, fontSize = textSize, fontWeight = FontWeight.ExtraBold)
    }
}

// ---------- Постеры ----------

@Composable
fun Poster(url: String?, title: String, modifier: Modifier = Modifier, corner: Dp = 14.dp, onError: ((String) -> Unit)? = null) {
    val context = LocalContext.current
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(corner))
            .background(Brush.linearGradient(listOf(C.SurfaceHigh, C.Surface))),
        contentAlignment = Alignment.Center,
    ) {
        Text(title.take(1).uppercase(), color = C.TextMuted, fontSize = 36.sp, fontWeight = FontWeight.Bold)
        if (url != null) {
            AsyncImage(
                model = remember(url) {
                    ImageRequest.Builder(context).data(url).crossfade(true)
                        .apply { if (url.startsWith("http")) addHeader("User-Agent", Http.USER_AGENT) }
                        .build()
                },
                contentDescription = title,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
                onError = { onError?.invoke(url) },
            )
        }
    }
}

/**
 * Постер тайтла. Нет ссылки или картинка не загрузилась — подбирает обложку из других источников
 * (MyAnimeList, GraphQL Shikimori), поэтому вместо буквы-заглушки почти всегда будет картинка.
 */
@Composable
fun AnimePoster(anime: Anime, modifier: Modifier = Modifier, corner: Dp = 14.dp) {
    var url by remember(anime.id, anime.imageUrl) {
        mutableStateOf(anime.imageUrl?.takeUnless { PosterResolver.isBroken(it) } ?: PosterResolver.cached(anime.id))
    }
    var attempt by remember(anime.id, anime.imageUrl) { mutableIntStateOf(if (url == null) 1 else 0) }
    if (attempt in 1..2) {
        LaunchedEffect(anime.id, attempt) {
            val found = PosterResolver.resolve(anime.id)
            if (found != null && found != url) url = found else attempt = 3
        }
    }
    Poster(url, anime.title, modifier, corner, onError = { failed ->
        PosterResolver.markBroken(anime.id, failed)
        if (attempt < 2) attempt++ else attempt = 3
    })
}

fun formatScore(score: Double?): String =
    if (score == null) "—" else String.format(Locale.US, "%.1f", score)

fun formatMembers(n: Int?): String = when {
    n == null -> "—"
    n >= 1_000_000 -> String.format(Locale.US, "%.1fM", n / 1_000_000.0)
    n >= 1_000 -> "${n / 1000}K"
    else -> n.toString()
}

fun typeRu(type: String?): String? = when (type) {
    "TV" -> "Сериал"
    "Movie" -> "Фильм"
    "Special" -> "Спешл"
    else -> type
}

fun Anime.subtitle(): String = listOfNotNull(
    typeRu(type),
    year?.toString(),
    episodes?.takeIf { type != "Movie" }?.let { "$it эп." },
).joinToString(" · ")

@Composable
fun ScoreBadge(score: Double?, modifier: Modifier = Modifier) {
    if (score == null) return
    Row(
        modifier = modifier
            .clip(RoundedCornerShape(8.dp))
            .background(C.Scrim)
            .padding(horizontal = 6.dp, vertical = 3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Star, null, tint = C.Gold, modifier = Modifier.size(12.dp))
        Spacer(Modifier.width(3.dp))
        Text(formatScore(score), color = C.Text, fontSize = 11.sp, fontWeight = FontWeight.Bold)
    }
}

/** Маленькие значки статуса списка и «любимого» на постере. */
@Composable
fun StatusBadge(status: ListStatus?, favorite: Boolean, modifier: Modifier = Modifier) {
    if (status == null && !favorite) return
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        if (status != null) BadgeIcon(statusIcon(status), statusColor(status))
        if (favorite) BadgeIcon(Icons.Filled.Favorite, C.Accent)
    }
}

@Composable
private fun BadgeIcon(icon: ImageVector, tint: Color) {
    Box(
        Modifier.size(22.dp).clip(CircleShape).background(C.Scrim),
        contentAlignment = Alignment.Center,
    ) { Icon(icon, null, tint = tint, modifier = Modifier.size(14.dp)) }
}

@Composable
fun PosterCard(
    anime: Anime,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    width: Dp? = 128.dp,
    status: ListStatus? = null,
    favorite: Boolean = false,
) {
    Column(
        modifier = modifier
            .then(if (width != null) Modifier.width(width) else Modifier.fillMaxWidth())
            .clip(RoundedCornerShape(14.dp))
            .clickable(onClick = onClick),
    ) {
        Box(Modifier.fillMaxWidth().aspectRatio(0.7f)) {
            AnimePoster(anime, Modifier.fillMaxSize())
            ScoreBadge(anime.score, Modifier.align(Alignment.TopStart).padding(6.dp))
            StatusBadge(status, favorite, Modifier.align(Alignment.BottomEnd).padding(6.dp))
        }
        Spacer(Modifier.height(8.dp))
        Text(anime.title, color = C.Text, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 16.sp)
        Spacer(Modifier.height(2.dp))
        Text(anime.subtitle(), color = C.TextMuted, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Широкая карточка: постер, название, жанры и описание. */
@Composable
fun WideAnimeCard(
    anime: Anime,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    status: ListStatus? = null,
    favorite: Boolean = false,
) {
    Row(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(18.dp))
            .background(C.Surface)
            .clickable(onClick = onClick)
            .padding(10.dp),
    ) {
        Box(Modifier.width(96.dp).aspectRatio(0.7f)) {
            AnimePoster(anime, Modifier.fillMaxSize(), corner = 12.dp)
            ScoreBadge(anime.score, Modifier.align(Alignment.TopStart).padding(5.dp))
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Row(verticalAlignment = Alignment.Top) {
                Text(anime.title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 19.sp, modifier = Modifier.weight(1f))
                StatusBadge(status, favorite, Modifier.padding(start = 6.dp))
            }
            Spacer(Modifier.height(3.dp))
            Text(anime.subtitle(), color = C.TextDim, fontSize = 12.sp, maxLines = 1)
            if (anime.genres.isNotEmpty()) {
                Text(anime.genres.take(3).joinToString(" · "), color = C.TextMuted, fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.height(6.dp))
            Text(anime.synopsis ?: "", color = C.TextDim, fontSize = 12.sp, lineHeight = 16.sp, maxLines = 3, overflow = TextOverflow.Ellipsis)
        }
    }
}

@Composable
fun SectionHeader(title: String, modifier: Modifier = Modifier, action: String? = null, onAction: () -> Unit = {}) {
    Row(
        modifier = modifier.fillMaxWidth().padding(horizontal = 20.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(title, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis)
        if (action != null) {
            Text(
                action,
                color = C.Accent,
                fontSize = 13.sp,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier
                    .clip(RoundedCornerShape(8.dp))
                    .clickable(onClick = onAction)
                    .padding(horizontal = 6.dp, vertical = 4.dp),
            )
        }
    }
}

@Composable
fun ScreenTitle(title: String, subtitle: String? = null, modifier: Modifier = Modifier) {
    Column(modifier) {
        Text(title, color = C.Text, fontSize = 28.sp, fontWeight = FontWeight.ExtraBold)
        if (subtitle != null) Text(subtitle, color = C.TextMuted, fontSize = 13.sp)
    }
}

@Composable
fun shimmerBrush(): Brush {
    val t = rememberInfiniteTransition(label = "shimmer")
    val x by t.animateFloat(-400f, 1200f, infiniteRepeatable(tween(1300, easing = LinearEasing), RepeatMode.Restart), label = "shimmerX")
    return Brush.linearGradient(listOf(C.Surface, C.SurfaceHigh, C.Surface), start = Offset(x, 0f), end = Offset(x + 400f, 400f))
}

@Composable
fun ShimmerBox(modifier: Modifier, corner: Dp = 14.dp) {
    Box(modifier.clip(RoundedCornerShape(corner)).background(shimmerBrush()))
}

// ---------- Кнопки ----------

/** Основная кнопка: заливка акцентом. */
@Composable
fun PrimaryButton(
    text: String,
    icon: ImageVector?,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    color: Color = C.Accent,
    contentColor: Color = Color.White,
) {
    Row(
        modifier = modifier
            .height(48.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(color)
            .clickable(onClick = onClick)
            .padding(horizontal = 18.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = contentColor, modifier = Modifier.size(20.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, color = contentColor, fontWeight = FontWeight.Bold, fontSize = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Второстепенная кнопка: тёмная с обводкой. */
@Composable
fun SecondaryButton(
    text: String,
    icon: ImageVector?,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    iconTint: Color = C.Text,
) {
    Row(
        modifier = modifier
            .height(48.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(C.Surface)
            .border(1.dp, C.Stroke, RoundedCornerShape(14.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = iconTint, modifier = Modifier.size(20.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, color = C.Text, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Круглая кнопка-иконка. */
@Composable
fun IconCircleButton(
    icon: ImageVector,
    desc: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    tint: Color = C.Text,
    background: Color = C.Surface,
    size: Dp = 42.dp,
) {
    Box(
        modifier
            .size(size)
            .clip(CircleShape)
            .background(background)
            .clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) { Icon(icon, desc, tint = tint, modifier = Modifier.size(size * 0.5f)) }
}

/** Фильтр-чип: выбранный — акцентный, остальные — нейтральные. */
@Composable
fun Chip(text: String, selected: Boolean, onClick: () -> Unit, icon: ImageVector? = null, iconTint: Color? = null) {
    val shape = RoundedCornerShape(50)
    Row(
        modifier = Modifier
            .clip(shape)
            .background(if (selected) C.Accent else C.Surface)
            .then(if (selected) Modifier else Modifier.border(1.dp, C.Stroke, shape))
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = if (selected) Color.White else (iconTint ?: C.TextDim), modifier = Modifier.size(16.dp))
            Spacer(Modifier.width(6.dp))
        }
        Text(text, color = if (selected) Color.White else C.TextDim, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
    }
}

@Composable
fun EmptyState(icon: ImageVector, title: String, text: String, modifier: Modifier = Modifier, action: (@Composable () -> Unit)? = null) {
    Column(modifier.fillMaxWidth().padding(vertical = 36.dp, horizontal = 24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Box(Modifier.size(64.dp).clip(CircleShape).background(C.Surface), contentAlignment = Alignment.Center) {
            Icon(icon, null, tint = C.TextDim, modifier = Modifier.size(30.dp))
        }
        Spacer(Modifier.height(14.dp))
        Text(title, color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(4.dp))
        Text(text, color = C.TextDim, fontSize = 13.sp, textAlign = TextAlign.Center)
        if (action != null) {
            Spacer(Modifier.height(16.dp))
            action()
        }
    }
}

@Composable
fun ErrorBox(message: String, onRetry: () -> Unit, modifier: Modifier = Modifier) {
    EmptyState(Icons.Filled.WifiOff, "Нет связи с сервером", message, modifier) {
        PrimaryButton("Повторить", Icons.Filled.Refresh, onRetry)
    }
}
