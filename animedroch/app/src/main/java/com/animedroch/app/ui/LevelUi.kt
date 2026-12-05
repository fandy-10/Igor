package com.animedroch.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.snapping.rememberSnapFlingBehavior
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.GenericShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.CardGiftcard
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.PlayCircle
import androidx.compose.material.icons.filled.WorkspacePremium
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Game
import kotlinx.coroutines.launch
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin

// ---------- Оформление уровней ----------
//
// Каждые 10 уровней значок становится наряднее: железо (1–9) → бронза → серебро → золото → рубин → космос (50).
// Форма: круг → шестигранник → щит. С золота — перелив и свечение, с рубина — вращающаяся обводка и искры,
// на 50-м — корона. Каждый 5-й уровень дополнительно обведён кольцом.

private val ShieldShape: Shape = GenericShape { size, _ ->
    val w = size.width
    val h = size.height
    moveTo(w * 0.5f, 0f)
    lineTo(w * 0.94f, h * 0.15f)
    lineTo(w * 0.94f, h * 0.5f)
    cubicTo(w * 0.94f, h * 0.76f, w * 0.74f, h * 0.9f, w * 0.5f, h)
    cubicTo(w * 0.26f, h * 0.9f, w * 0.06f, h * 0.76f, w * 0.06f, h * 0.5f)
    lineTo(w * 0.06f, h * 0.15f)
    close()
}

private val HexShape: Shape = GenericShape { size, _ ->
    val cx = size.width / 2f
    val cy = size.height / 2f
    val r = minOf(size.width, size.height) / 2f
    for (i in 0 until 6) {
        val a = PI / 3 * i - PI / 2
        val x = cx + (r * cos(a)).toFloat()
        val y = cy + (r * sin(a)).toFloat()
        if (i == 0) moveTo(x, y) else lineTo(x, y)
    }
    close()
}

/** Цвета ступени: заливка (тёмный → светлый → тёмный), обводка, цвет цифры. */
private data class TierLook(val fill: List<Color>, val rim: List<Color>, val text: Color, val glow: Color)

private fun tierLook(tier: Int, locked: Boolean): TierLook {
    if (locked) {
        return TierLook(
            listOf(Color(0xFF26262D), Color(0xFF34343D), Color(0xFF1E1E24)),
            listOf(Color(0xFF3A3A44), Color(0xFF4A4A55)), Color(0xFF6E6E7A), Color.Transparent,
        )
    }
    return when (tier) {
        0 -> TierLook(
            listOf(Color(0xFF3A3D46), Color(0xFF4B4F5A), Color(0xFF24262D)),
            listOf(Color(0xFF6B717E), Color(0xFF9AA1AE)), Color(0xFFD5D9E0), Color.Transparent,
        )
        1 -> TierLook(
            listOf(Color(0xFF5A3315), Color(0xFFB4773F), Color(0xFF6E4220)),
            listOf(Color(0xFFE0A86A), Color(0xFF7A4A22), Color(0xFFE0A86A)), Color(0xFFFFF1E0), Color(0xFFC98A4B),
        )
        2 -> TierLook(
            listOf(Color(0xFF6B7383), Color(0xFFE6EBF2), Color(0xFF8E97A8)),
            listOf(Color(0xFFFFFFFF), Color(0xFF8E97A8), Color(0xFFFFFFFF)), Color(0xFF1E2430), Color(0xFFCBD5E1),
        )
        3 -> TierLook(
            listOf(Color(0xFF9A6B00), Color(0xFFFFE08A), Color(0xFFF2C14E), Color(0xFFB8860B)),
            listOf(Color(0xFFFFF4CC), Color(0xFFB8860B), Color(0xFFFFF4CC)), Color(0xFF3B2600), Color(0xFFF2C14E),
        )
        4 -> TierLook(
            listOf(Color(0xFF7F1D1D), Color(0xFFF43F5E), Color(0xFFFDA4AF), Color(0xFF9F1239)),
            listOf(Color(0xFFFFE4E6), Color(0xFFF97316), Color(0xFFDC2626), Color(0xFFFFE4E6)), Color.White, Color(0xFFF43F5E),
        )
        else -> TierLook(
            listOf(Color(0xFF4338CA), Color(0xFFC084FC), Color(0xFF22D3EE), Color(0xFFF0ABFC), Color(0xFF4338CA)),
            listOf(Color(0xFFF87171), Color(0xFFFBBF24), Color(0xFF4ADE80), Color(0xFF60A5FA), Color(0xFFA78BFA), Color(0xFFF472B6), Color(0xFFF87171)),
            Color.White, Color(0xFFC084FC),
        )
    }
}

/** Опорные цвета уровней 1 → 50: серый → бронза → серебро → золото → рубин → космос. */
private val LEVEL_ANCHORS = listOf(
    Color(0xFF9AA1AE), Color(0xFFC98A4B), Color(0xFFCBD5E1), Color(0xFFF2C14E), Color(0xFFF43F5E), Color(0xFFC084FC),
)

private fun lerpColor(a: Color, b: Color, t: Float): Color {
    val k = t.coerceIn(0f, 1f)
    return Color(a.red + (b.red - a.red) * k, a.green + (b.green - a.green) * k, a.blue + (b.blue - a.blue) * k, 1f)
}

/**
 * Цвет уровня плавно меняется с каждым уровнем: внутри ступени оттенок смещается к следующей,
 * поэтому чем выше уровень — тем наряднее и «дороже» выглядит значок.
 */
fun tierColor(level: Int): Color {
    val pos = ((level - 1).coerceIn(0, Game.MAX_LEVEL - 1)).toFloat() / (Game.MAX_LEVEL - 1) * (LEVEL_ANCHORS.size - 1)
    val i = pos.toInt().coerceIn(0, LEVEL_ANCHORS.size - 2)
    return lerpColor(LEVEL_ANCHORS[i], LEVEL_ANCHORS[i + 1], pos - i)
}

/** Значок уровня. С каждой ступенью — новая форма, цвета и эффекты. */
@Composable
fun LevelEmblem(level: Int, size: Dp, modifier: Modifier = Modifier, locked: Boolean = false) {
    val tier = Game.tier(level)
    val look = tierLook(tier, locked)
    val milestone = level % 5 == 0
    val shimmer = shimmerShift(!locked && tier >= 3, 3200)
    val shape = when (tier) {
        0 -> CircleShape
        1 -> HexShape
        else -> ShieldShape
    }
    val spin = if (!locked && tier >= 4) {
        val t = rememberInfiniteTransition(label = "emblem")
        val v by t.animateFloat(0f, 360f, infiniteRepeatable(tween(if (tier >= 5) 3500 else 6000, easing = LinearEasing)), label = "spin")
        v
    } else 0f
    val pulse = if (!locked && tier >= 3) {
        val t = rememberInfiniteTransition(label = "pulse")
        val v by t.animateFloat(0.85f, 1.1f, infiniteRepeatable(tween(1400), RepeatMode.Reverse), label = "glow")
        v
    } else 1f
    val fill = if (!locked && tier >= 3) movingBrush(look.fill, shimmer, size.value * 3f) else Brush.linearGradient(look.fill)
    val rim = if (!locked && tier >= 3) movingBrush(look.rim, shimmer, size.value * 2f) else Brush.linearGradient(look.rim)

    Box(modifier.size(size), contentAlignment = Alignment.Center) {
        // Свечение под значком (с серебра).
        if (!locked && tier >= 2) {
            Box(
                Modifier.size(size * 0.9f).scale(pulse).clip(CircleShape)
                    .background(Brush.radialGradient(listOf(look.glow.copy(alpha = 0.55f), Color.Transparent))),
            )
        }
        // Вращающееся кольцо (рубин, космос) или кольцо круглого уровня.
        if (!locked && tier >= 4) {
            Box(
                Modifier.size(size * 0.98f).rotate(spin)
                    .border(size * 0.035f, Brush.sweepGradient(look.rim + look.rim.first()), CircleShape),
            )
        } else if (milestone) {
            Box(Modifier.size(size * 0.98f).border(size * 0.03f, rim, CircleShape))
        } else if (!locked && tier in 1..2) {
            // Тонкое кольцо цвета уровня — оттенок заметно отличается на соседних уровнях.
            Box(Modifier.size(size * 0.99f).border(size * 0.018f, tierColor(level).copy(alpha = 0.6f), CircleShape))
        }
        val inner = if (tier == 0) 0.72f else 0.8f
        Box(
            Modifier
                .size(size * inner)
                .then(if (!locked && tier >= 2) Modifier.shadow(size * 0.08f, shape, ambientColor = look.glow, spotColor = look.glow) else Modifier)
                .clip(shape)
                .background(fill)
                .border(size * (if (tier >= 3) 0.045f else 0.035f), rim, shape),
            contentAlignment = Alignment.Center,
        ) {
            // Блик сверху.
            Box(
                Modifier.fillMaxSize().background(
                    Brush.verticalGradient(0f to Color.White.copy(alpha = if (locked) 0.04f else 0.22f), 0.45f to Color.Transparent),
                ),
            )
            Text(
                levelLabel(level),
                style = TextStyle(
                    color = look.text,
                    fontSize = (size.value * (if (level >= 10) 0.27f else 0.32f)).sp,
                    fontWeight = FontWeight.Black,
                    shadow = if (look.text == Color.White) Shadow(Color.Black.copy(alpha = 0.6f), Offset(0f, 2f), 6f) else null,
                ),
                modifier = Modifier.offset(y = if (shape === ShieldShape) -size * 0.03f else 0.dp),
            )
        }
        // Искры у рубина и космоса.
        if (!locked && tier >= 4) {
            val sparkle = shimmerShift(true, 1800)
            listOf(Offset(-0.38f, -0.3f), Offset(0.4f, -0.12f), Offset(-0.3f, 0.36f)).forEachIndexed { i, o ->
                val a = ((sparkle + i / 3f) % 1f)
                Icon(
                    Icons.Filled.AutoAwesome, null, tint = Color.White.copy(alpha = (1f - abs(a - 0.5f) * 2f).coerceIn(0f, 1f)),
                    modifier = Modifier.size(size * 0.16f).offset(x = size * o.x, y = size * o.y),
                )
            }
        }
        // Корона на 50-м.
        if (!locked && tier >= 5) {
            Icon(
                Icons.Filled.WorkspacePremium, null, tint = Color(0xFFFFE08A),
                modifier = Modifier.size(size * 0.3f).align(Alignment.TopCenter).offset(y = -size * 0.08f),
            )
        }
    }
}

private fun levelLabel(level: Int) = "$level"

/** Значок уровня возле ника: мини-эмблема, «Ур. N» и сколько процентов до следующего. */
@Composable
fun LevelBadge(level: Int, modifier: Modifier = Modifier, percent: Int? = null, onClick: (() -> Unit)? = null) {
    val c = tierColor(level)
    val shape = RoundedCornerShape(50)
    Row(
        modifier
            .clip(shape)
            .background(Brush.horizontalGradient(listOf(c.copy(alpha = 0.22f), Color(0xFF15151A))))
            .border(1.dp, c.copy(alpha = 0.55f), shape)
            .then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier)
            .padding(start = 3.dp, end = 10.dp, top = 2.dp, bottom = 2.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        LevelEmblem(level, 26.dp)
        Spacer(Modifier.width(4.dp))
        Text(
            "УР. $level" + (percent?.let { " · $it%" } ?: ""),
            color = c, fontSize = 12.sp, fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace,
        )
    }
}

/** Процент пути до следующего уровня (на 50-м — 100). */
fun levelPercent(): Int =
    if (Game.level >= Game.MAX_LEVEL) 100 else (Game.levelXp * 100 / Game.xpToNext(Game.level)).toInt().coerceIn(0, 99)

// ---------- Экран уровней ----------

/**
 * Уровни: сверху компактная карточка прогресса и полоса ступеней (Железо → Космос),
 * ниже — путь по всем 50 уровням, сгруппированный по ступеням; текущий уровень подсвечен.
 */
@Composable
fun LevelsScreen(onClose: () -> Unit, onShop: () -> Unit) {
    BackHandler { onClose() }
    val level = Game.level
    val accent = tierColor(level)
    // Позиция текущего уровня в списке: 4 элемента шапки + заголовки ступеней до него.
    val headerItems = 4
    val currentIndex = headerItems + (level - 1) + (Game.tier(level) + 1)
    val list = rememberLazyListState()
    LaunchedEffect(Unit) { list.scrollToItem((currentIndex - 2).coerceAtLeast(0)) }

    Box(
        Modifier.fillMaxSize().background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
    ) {
        LazyColumn(state = list, modifier = Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 40.dp)) {
            item {
                Row(
                    Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose)
                    Spacer(Modifier.width(12.dp))
                    Text("Путь отаку", color = C.Text, fontSize = 20.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
                    CoinAmount(Game.coins, fontSize = 15.sp)
                }
            }
            item { LevelHero(level, accent) }
            item { TierStrip(level) }
            item {
                Column(Modifier.padding(horizontal = 16.dp, vertical = 10.dp)) {
                    DailyRewardButton(Modifier.fillMaxWidth())
                    Spacer(Modifier.height(10.dp))
                    Text(
                        "1 XP — за 30 с просмотра · +30 XP и 5 монет — за серию от 15 мин" + if (com.animedroch.app.data.Perks.premium) " · премиум: опыт ×1.5" else "",
                        color = C.TextMuted, fontSize = 12.sp, lineHeight = 16.sp,
                    )
                }
            }
            for (t in 0..5) {
                val range = when (t) {
                    0 -> 1..9
                    5 -> 50..50
                    else -> (t * 10)..(t * 10 + 9)
                }
                item(key = "tier$t") { TierHeader(t, range, level) }
                items(range.toList(), key = { it }) { l -> LevelRow(l, level, onShop) }
            }
        }
    }
}

@Composable
private fun LevelHero(level: Int, accent: Color) {
    val need = Game.xpToNext(level)
    val frac by animateFloatAsState((Game.levelXp.toFloat() / need).coerceIn(0f, 1f), tween(700), label = "lvl")
    Row(
        Modifier.padding(horizontal = 16.dp).fillMaxWidth().clip(RoundedCornerShape(20.dp))
            .background(Brush.linearGradient(listOf(accent.copy(alpha = 0.22f), C.Surface, C.Surface)))
            .border(1.dp, accent.copy(alpha = 0.35f), RoundedCornerShape(20.dp)).padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        LevelEmblem(level, 104.dp)
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text("${Game.tierName(level).uppercase()} · ${Game.rank(level)}", color = accent, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp)
            Text("Уровень $level", color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
            Spacer(Modifier.height(6.dp))
            Box(Modifier.fillMaxWidth().height(6.dp).clip(RoundedCornerShape(3.dp)).background(C.Stroke)) {
                Box(Modifier.fillMaxHeight().fillMaxWidth(frac).clip(RoundedCornerShape(3.dp)).background(accent))
            }
            Spacer(Modifier.height(4.dp))
            Text(
                if (level >= Game.MAX_LEVEL) "Предел достигнут" else "${formatCoins(Game.levelXp.toInt())} / ${formatCoins(need.toInt())} XP · след. +${formatCoins(Game.levelCoins(level + 1))} мон.",
                color = C.TextDim, fontSize = 11.sp, maxLines = 1,
            )
        }
    }
}

/** Шесть ступеней оформления одной полосой: пройденные — цветом, текущая — с отметкой. */
@Composable
private fun TierStrip(level: Int) {
    val current = Game.tier(level)
    Row(Modifier.padding(horizontal = 16.dp, vertical = 12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        for (t in 0..5) {
            val startLevel = if (t == 0) 1 else t * 10
            val c = tierColor(startLevel)
            val reached = t <= current
            Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                Box(
                    Modifier.fillMaxWidth().height(if (t == current) 6.dp else 4.dp).clip(RoundedCornerShape(3.dp))
                        .background(if (reached) c else C.Stroke),
                )
                Spacer(Modifier.height(4.dp))
                Text(
                    Game.tierName(startLevel), color = if (t == current) c else if (reached) C.TextDim else C.TextMuted,
                    fontSize = 10.sp, fontWeight = if (t == current) FontWeight.Bold else FontWeight.Normal, maxLines = 1,
                )
            }
        }
    }
}

@Composable
private fun TierHeader(t: Int, range: IntRange, level: Int) {
    val c = tierColor(range.first)
    val done = range.count { it <= level }
    Row(
        Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp, top = 18.dp, bottom = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(10.dp).clip(HexShape).background(c))
        Spacer(Modifier.width(8.dp))
        Text(Game.tierName(range.first), color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.width(8.dp))
        Text(if (range.first == range.last) "уровень ${range.first}" else "${range.first}–${range.last}", color = C.TextMuted, fontSize = 12.sp, modifier = Modifier.weight(1f))
        Text("$done/${range.count()}", color = if (done == range.count()) c else C.TextMuted, fontSize = 12.sp, fontWeight = FontWeight.Bold)
    }
}

/** Строка уровня на пути: значок, монетки, подарок или что откроется в лавке. */
@Composable
private fun LevelRow(l: Int, current: Int, onShop: () -> Unit) {
    val reached = l <= current
    val isCurrent = l == current
    val c = tierColor(l)
    val gift = Game.levelGifts(l).firstOrNull()
    val unlocks = Game.levelUnlocks(l)
    Row(Modifier.fillMaxWidth().height(androidx.compose.foundation.layout.IntrinsicSize.Min).padding(horizontal = 16.dp)) {
        // Линия пути слева.
        Box(Modifier.width(40.dp).fillMaxHeight(), contentAlignment = Alignment.Center) {
            Box(Modifier.width(2.dp).fillMaxHeight().background(if (l < current) c.copy(alpha = 0.6f) else C.Stroke))
            LevelEmblem(l, if (isCurrent || gift != null) 38.dp else 30.dp, locked = !reached)
        }
        Spacer(Modifier.width(10.dp))
        Row(
            Modifier.weight(1f).padding(vertical = 3.dp).clip(RoundedCornerShape(14.dp))
                .background(if (isCurrent) c.copy(alpha = 0.14f) else if (gift != null) C.Surface else Color.Transparent)
                .then(if (isCurrent) Modifier.border(1.dp, c.copy(alpha = 0.5f), RoundedCornerShape(14.dp)) else Modifier)
                .clickable(enabled = unlocks.isNotEmpty(), onClick = onShop)
                .padding(horizontal = 12.dp, vertical = if (gift != null) 10.dp else 7.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text(
                    "Уровень $l" + if (isCurrent) " · ты здесь" else "",
                    color = if (reached) C.Text else C.TextDim, fontSize = 14.sp, fontWeight = if (isCurrent) FontWeight.Bold else FontWeight.SemiBold,
                )
                when {
                    gift != null -> Text("Подарок: " + when (gift.kind) { com.animedroch.app.data.ItemKind.Title -> "титул"; com.animedroch.app.data.ItemKind.Frame -> "рамка"; com.animedroch.app.data.ItemKind.Avatar -> "аватарка" } + " «${gift.name}»", color = CoinGold, fontSize = 11.sp, maxLines = 1)
                    unlocks.isNotEmpty() -> Text("В лавке: " + unlocks.joinToString { it.name }, color = C.TextMuted, fontSize = 11.sp, maxLines = 1)
                }
            }
            if (gift != null) {
                ItemPreview(gift, small = true)
                Spacer(Modifier.width(8.dp))
            }
            if (l > 1) {
                Text(
                    "+${formatCoins(Game.levelCoins(l))}", color = if (reached) CoinGold else C.TextMuted, fontSize = 12.sp, fontWeight = FontWeight.Bold,
                )
            }
            Spacer(Modifier.width(6.dp))
            Icon(
                if (reached) Icons.Filled.CheckCircle else Icons.Filled.Lock, null,
                tint = if (reached) c else C.TextMuted, modifier = Modifier.size(15.dp),
            )
        }
    }
}
