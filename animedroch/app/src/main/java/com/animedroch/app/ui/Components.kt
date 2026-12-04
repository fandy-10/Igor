package com.animedroch.app.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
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
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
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
import java.io.File
import java.util.Locale

// ---------- Фон ----------

/** Цветные «северные сияния» за контентом: медленно плавающие пятна. */
@Composable
fun AuroraBackground(modifier: Modifier = Modifier) {
    val t = rememberInfiniteTransition(label = "aurora")
    val p by t.animateFloat(0f, 1f, infiniteRepeatable(tween(14000, easing = LinearEasing), RepeatMode.Reverse), label = "p")
    Box(
        modifier
            .fillMaxSize()
            .drawBehind {
                drawRect(C.Bg)
                val w = size.width
                val h = size.height
                fun blob(color: Color, cx: Float, cy: Float, r: Float) {
                    drawCircle(
                        Brush.radialGradient(listOf(color, Color.Transparent), center = Offset(cx, cy), radius = r),
                        radius = r,
                        center = Offset(cx, cy),
                    )
                }
                blob(C.Pink.copy(alpha = 0.30f), w * (0.05f + 0.15f * p), h * 0.06f, w * 0.75f)
                blob(C.Cyan.copy(alpha = 0.20f), w * (0.95f - 0.12f * p), h * (0.18f + 0.05f * p), w * 0.7f)
                blob(C.Purple.copy(alpha = 0.28f), w * 0.5f, h * (0.48f + 0.06f * p), w * 0.8f)
                blob(C.Orange.copy(alpha = 0.12f), w * (0.1f + 0.2f * p), h * 0.85f, w * 0.6f)
                blob(C.Blue.copy(alpha = 0.18f), w * 0.9f, h * (0.78f - 0.05f * p), w * 0.6f)
            },
    )
}

// ---------- Логотип ----------

/** Эмблема: белая кошачья мордочка с кнопкой «play» на фирменном градиенте. */
@Composable
fun LogoEmblem(size: Dp, modifier: Modifier = Modifier) {
    Canvas(
        modifier
            .size(size)
            .shadow(size / 3, RoundedCornerShape(size * 0.3f), ambientColor = C.Pink, spotColor = C.Magenta),
    ) {
        val w = this.size.width
        drawRoundRect(BrandBrush, cornerRadius = CornerRadius(w * 0.3f))
        // блик
        drawRoundRect(
            Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.28f), Color.Transparent), endY = w * 0.5f),
            cornerRadius = CornerRadius(w * 0.3f),
        )
        val ears = Path().apply {
            moveTo(w * 0.20f, w * 0.52f); lineTo(w * 0.25f, w * 0.15f); lineTo(w * 0.47f, w * 0.33f); close()
            moveTo(w * 0.80f, w * 0.52f); lineTo(w * 0.75f, w * 0.15f); lineTo(w * 0.53f, w * 0.33f); close()
        }
        drawPath(ears, Color.White)
        drawCircle(Color.White, radius = w * 0.30f, center = Offset(w * 0.5f, w * 0.57f))
        val play = Path().apply {
            moveTo(w * 0.43f, w * 0.44f); lineTo(w * 0.43f, w * 0.70f); lineTo(w * 0.65f, w * 0.57f); close()
        }
        drawPath(play, Brush.linearGradient(listOf(C.Pink, C.Purple), start = Offset(w * 0.43f, w * 0.44f), end = Offset(w * 0.65f, w * 0.70f)))
        // искорка
        val s = w * 0.075f
        val cx = w * 0.86f
        val cy = w * 0.16f
        val spark = Path().apply {
            moveTo(cx, cy - s); lineTo(cx + s * 0.3f, cy - s * 0.3f); lineTo(cx + s, cy); lineTo(cx + s * 0.3f, cy + s * 0.3f)
            lineTo(cx, cy + s); lineTo(cx - s * 0.3f, cy + s * 0.3f); lineTo(cx - s, cy); lineTo(cx - s * 0.3f, cy - s * 0.3f); close()
        }
        drawPath(spark, Color.White)
    }
}

/** Логотип-надпись: эмблема + ANIME (белым) DROCH (градиентом) с неоновым свечением. */
@Composable
fun AppLogo(modifier: Modifier = Modifier, emblem: Dp = 42.dp, textSize: TextUnit = 22.sp, tagline: Boolean = true) {
    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        LogoEmblem(emblem)
        Spacer(Modifier.width(10.dp))
        Column {
            Row {
                Text(
                    "ANIME",
                    style = TextStyle(
                        color = Color.White,
                        fontSize = textSize,
                        fontWeight = FontWeight.Black,
                        fontStyle = FontStyle.Italic,
                        letterSpacing = 0.5.sp,
                        shadow = Shadow(C.Pink.copy(alpha = 0.8f), Offset.Zero, 22f),
                    ),
                )
                Text(
                    "DROCH",
                    style = TextStyle(
                        brush = Brush.horizontalGradient(listOf(C.Pink, C.Magenta, C.Cyan)),
                        fontSize = textSize,
                        fontWeight = FontWeight.Black,
                        fontStyle = FontStyle.Italic,
                        letterSpacing = 0.5.sp,
                        shadow = Shadow(C.Magenta.copy(alpha = 0.8f), Offset.Zero, 22f),
                    ),
                )
            }
            if (tagline) {
                Text(
                    "АНИМЕ · КАТАЛОГ · СПИСКИ",
                    style = TextStyle(brush = RainbowBrush, fontSize = 9.sp, fontWeight = FontWeight.Bold, letterSpacing = 2.sp),
                )
            }
        }
    }
}

// ---------- Текст и аватар ----------

@Composable
fun GradientText(
    text: String,
    modifier: Modifier = Modifier,
    size: TextUnit = 22.sp,
    weight: FontWeight = FontWeight.Black,
    brush: Brush = BrandBrush,
    letterSpacing: TextUnit = 0.sp,
) {
    Text(
        text = text,
        modifier = modifier,
        style = TextStyle(brush = brush, fontSize = size, fontWeight = weight, letterSpacing = letterSpacing),
    )
}

/** Аватар пользователя: своё фото или картинка с логотипа, в радужном кольце. */
@Composable
fun UserAvatar(path: String?, size: Dp, modifier: Modifier = Modifier, ring: Dp = 3.dp) {
    Box(
        modifier
            .size(size)
            .clip(CircleShape)
            .background(RainbowBrush)
            .padding(ring)
            .clip(CircleShape)
            .background(C.Bg)
            .padding(2.dp)
            .clip(CircleShape),
    ) {
        if (path != null) {
            AsyncImage(
                model = File(path),
                contentDescription = "Аватар",
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
            )
        } else {
            Image(
                painterResource(R.drawable.ic_launcher_face),
                contentDescription = "Аватар",
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
            )
        }
    }
}

// ---------- Постеры и карточки ----------

/** Постер; пока картинка грузится или её нет — цветная заглушка с первой буквой названия. */
@Composable
fun Poster(url: String?, title: String, modifier: Modifier = Modifier, corner: Dp = 16.dp) {
    val context = LocalContext.current
    val accent = accentFor(title)
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(corner))
            .background(accent.brush),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            title.take(1).uppercase(),
            color = Color.White.copy(alpha = 0.55f),
            fontSize = 44.sp,
            fontWeight = FontWeight.Black,
        )
        if (url != null) {
            AsyncImage(
                model = ImageRequest.Builder(context).data(url).crossfade(true).build(),
                contentDescription = title,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
            )
        }
    }
}

/** Постер тайтла; для каталога без картинки в APK подгружает ссылку из сети. */
@Composable
fun AnimePoster(anime: Anime, modifier: Modifier = Modifier, corner: Dp = 16.dp) {
    var url by remember(anime.id, anime.imageUrl) {
        mutableStateOf(anime.imageUrl ?: (if (anime.local) PosterResolver.cached(anime.id) else null))
    }
    if (url == null && anime.local) {
        LaunchedEffect(anime.id) { url = PosterResolver.resolve(anime.id) }
    }
    Poster(url, anime.title, modifier, corner)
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
    "ONA" -> "ONA"
    "OVA" -> "OVA"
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
            .clip(RoundedCornerShape(10.dp))
            .background(Brush.horizontalGradient(listOf(C.Gold, C.Orange)))
            .padding(horizontal = 7.dp, vertical = 3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Star, null, tint = Color(0xFF2B1600), modifier = Modifier.size(12.dp))
        Spacer(Modifier.width(2.dp))
        Text(formatScore(score), color = Color(0xFF2B1600), fontSize = 11.sp, fontWeight = FontWeight.Black)
    }
}

@Composable
fun StatusBadge(status: ListStatus?, favorite: Boolean, modifier: Modifier = Modifier) {
    if (status == null && !favorite) return
    Row(modifier, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        if (status != null) {
            Text(
                status.emoji,
                fontSize = 11.sp,
                modifier = Modifier
                    .clip(CircleShape)
                    .background(statusAccent(status).brush)
                    .padding(horizontal = 5.dp, vertical = 2.dp),
            )
        }
        if (favorite) {
            Text(
                "❤",
                fontSize = 11.sp,
                color = Color.White,
                modifier = Modifier
                    .clip(CircleShape)
                    .background(FavoriteAccent.brush)
                    .padding(horizontal = 6.dp, vertical = 2.dp),
            )
        }
    }
}

@Composable
fun PosterCard(
    anime: Anime,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    width: Dp? = 132.dp,
    accent: Accent = accentFor(anime.title),
    status: ListStatus? = null,
    favorite: Boolean = false,
) {
    Column(
        modifier = modifier
            .then(if (width != null) Modifier.width(width) else Modifier.fillMaxWidth())
            .clip(RoundedCornerShape(18.dp))
            .clickable(onClick = onClick),
    ) {
        Box(
            Modifier
                .fillMaxWidth()
                .aspectRatio(0.7f)
                .clip(RoundedCornerShape(18.dp))
                .background(accent.brush)
                .padding(2.dp),
        ) {
            AnimePoster(anime, Modifier.fillMaxSize(), corner = 16.dp)
            ScoreBadge(anime.score, Modifier.align(Alignment.TopStart).padding(6.dp))
            StatusBadge(status, favorite, Modifier.align(Alignment.BottomEnd).padding(6.dp))
        }
        Spacer(Modifier.height(7.dp))
        Text(
            anime.title,
            color = C.Text,
            fontSize = 13.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
            lineHeight = 16.sp,
        )
        Spacer(Modifier.height(2.dp))
        Text(anime.subtitle(), color = accent.a, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Широкая карточка каталога: постер + название + жанры + описание. */
@Composable
fun WideAnimeCard(
    anime: Anime,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    status: ListStatus? = null,
    favorite: Boolean = false,
) {
    val accent = anime.sections.firstOrNull()?.let { sectionAccent(it) } ?: accentFor(anime.title)
    Row(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(22.dp))
            .background(accent.soft)
            .border(1.dp, accent.brush, RoundedCornerShape(22.dp))
            .clickable(onClick = onClick)
            .padding(10.dp),
    ) {
        Box(Modifier.width(104.dp).aspectRatio(0.7f)) {
            AnimePoster(anime, Modifier.fillMaxSize(), corner = 16.dp)
            ScoreBadge(anime.score, Modifier.align(Alignment.TopStart).padding(5.dp))
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(anime.title, color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.ExtraBold, maxLines = 2, overflow = TextOverflow.Ellipsis, lineHeight = 19.sp)
            anime.altTitle?.let {
                Text(it, color = C.TextMuted, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.height(4.dp))
            Text(anime.subtitle(), color = accent.a, fontSize = 12.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                anime.genres.take(2).forEach { MiniGenre(it) }
                StatusBadge(status, favorite)
            }
            Spacer(Modifier.height(6.dp))
            Text(
                anime.synopsis ?: "",
                color = C.TextDim,
                fontSize = 12.sp,
                lineHeight = 16.sp,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
fun MiniGenre(name: String) {
    val a = accentFor(name)
    Text(
        name,
        color = a.a,
        fontSize = 10.sp,
        fontWeight = FontWeight.Bold,
        maxLines = 1,
        modifier = Modifier
            .clip(RoundedCornerShape(50))
            .background(a.a.copy(alpha = 0.16f))
            .padding(horizontal = 8.dp, vertical = 3.dp),
    )
}

@Composable
fun SectionHeader(
    title: String,
    emoji: String,
    accent: Accent,
    modifier: Modifier = Modifier,
    action: String? = null,
    onAction: () -> Unit = {},
) {
    Row(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = 20.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(34.dp)
                .clip(RoundedCornerShape(11.dp))
                .background(accent.brush),
            contentAlignment = Alignment.Center,
        ) { Text(emoji, fontSize = 17.sp) }
        Spacer(Modifier.width(10.dp))
        Text(title, color = C.Text, fontSize = 19.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f), maxLines = 1, overflow = TextOverflow.Ellipsis)
        if (action != null) {
            Text(
                action,
                style = TextStyle(brush = accent.horizontal, fontSize = 13.sp, fontWeight = FontWeight.Bold),
                modifier = Modifier
                    .clip(RoundedCornerShape(50))
                    .clickable(onClick = onAction)
                    .padding(horizontal = 8.dp, vertical = 4.dp),
            )
        }
    }
}

@Composable
fun shimmerBrush(): Brush {
    val t = rememberInfiniteTransition(label = "shimmer")
    val x by t.animateFloat(
        initialValue = -400f,
        targetValue = 1200f,
        animationSpec = infiniteRepeatable(tween(1300, easing = LinearEasing), RepeatMode.Restart),
        label = "shimmerX",
    )
    return Brush.linearGradient(
        colors = listOf(C.Surface, C.SurfaceHigh, C.Surface),
        start = Offset(x, 0f),
        end = Offset(x + 400f, 400f),
    )
}

@Composable
fun ShimmerBox(modifier: Modifier, corner: Dp = 16.dp) {
    Box(modifier.clip(RoundedCornerShape(corner)).background(shimmerBrush()))
}

// ---------- Кнопки и чипы ----------

@Composable
fun GradientButton(
    text: String,
    icon: ImageVector?,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    brush: Brush = PinkPurpleBrush,
    textColor: Color = Color.White,
) {
    Row(
        modifier = modifier
            .height(50.dp)
            .clip(RoundedCornerShape(16.dp))
            .background(brush)
            .clickable(onClick = onClick)
            .padding(horizontal = 18.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = textColor, modifier = Modifier.size(21.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, color = textColor, fontWeight = FontWeight.ExtraBold, fontSize = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
fun OutlineButton(
    text: String,
    icon: ImageVector?,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    tint: Color = C.Text,
    borderBrush: Brush = Brush.linearGradient(listOf(C.Stroke, C.Stroke)),
) {
    Row(
        modifier = modifier
            .height(50.dp)
            .clip(RoundedCornerShape(16.dp))
            .background(C.Surface)
            .border(1.5.dp, borderBrush, RoundedCornerShape(16.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = tint, modifier = Modifier.size(20.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, color = C.Text, fontWeight = FontWeight.Bold, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Цветной чип: у каждого жанра/раздела свой градиент. */
@Composable
fun ColorChip(text: String, accent: Accent, selected: Boolean, onClick: () -> Unit) {
    val shape = RoundedCornerShape(50)
    Box(
        modifier = Modifier
            .clip(shape)
            .then(
                if (selected) Modifier.background(accent.brush)
                else Modifier.background(accent.a.copy(alpha = 0.13f)).border(1.dp, accent.a.copy(alpha = 0.55f), shape),
            )
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
    ) {
        Text(
            text,
            color = if (selected) Color.White else accent.a,
            fontSize = 13.sp,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
        )
    }
}

@Composable
fun ErrorBox(message: String, onRetry: () -> Unit, modifier: Modifier = Modifier) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .padding(20.dp)
            .clip(RoundedCornerShape(22.dp))
            .background(C.Surface)
            .border(1.dp, Brush.linearGradient(listOf(C.Red, C.Orange)), RoundedCornerShape(22.dp))
            .padding(22.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("📡", fontSize = 34.sp)
        Spacer(Modifier.height(8.dp))
        Text("Нет связи с сервером", color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(4.dp))
        Text(message, color = C.TextDim, fontSize = 13.sp)
        Spacer(Modifier.height(14.dp))
        GradientButton("Повторить", Icons.Filled.Refresh, onRetry, brush = Brush.horizontalGradient(listOf(C.Red, C.Orange)))
    }
}
