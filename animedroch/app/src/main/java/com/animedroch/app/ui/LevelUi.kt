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
import androidx.compose.foundation.lazy.LazyRow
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

/** Основной цвет ступени (для подсветки и полосок). */
fun tierColor(level: Int): Color = when (Game.tier(level)) {
    0 -> Color(0xFF9AA1AE)
    1 -> Color(0xFFC98A4B)
    2 -> Color(0xFFCBD5E1)
    3 -> Color(0xFFF2C14E)
    4 -> Color(0xFFF43F5E)
    else -> Color(0xFFC084FC)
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

@OptIn(androidx.compose.foundation.ExperimentalFoundationApi::class)
@Composable
fun LevelsScreen(onClose: () -> Unit, onShop: () -> Unit) {
    BackHandler { onClose() }
    val level = Game.level
    val accent = tierColor(level)
    val scope = rememberCoroutineScope()
    val levels = (1..Game.MAX_LEVEL).toList()
    val track = rememberLazyListState(initialFirstVisibleItemIndex = (level - 1).coerceAtLeast(0))
    val centered by remember {
        derivedStateOf {
            val info = track.layoutInfo
            val center = (info.viewportStartOffset + info.viewportEndOffset) / 2
            info.visibleItemsInfo.minByOrNull { abs(it.offset + it.size / 2 - center) }?.index ?: (level - 1)
        }
    }
    val received = (2..level).count()

    Box(
        Modifier.fillMaxSize().background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
    ) {
        // Фоновое свечение цвета текущей ступени.
        Box(
            Modifier.fillMaxWidth().height(420.dp)
                .background(Brush.radialGradient(listOf(accent.copy(alpha = 0.22f), Color.Transparent), center = Offset(540f, 260f), radius = 900f)),
        )
        Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
            Row(
                Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose)
                Spacer(Modifier.width(12.dp))
                Text("Уровни", color = C.Text, fontSize = 24.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))
                CoinAmount(Game.coins, fontSize = 16.sp)
            }

            // ----- Текущий уровень -----
            Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                LevelEmblem(level, 132.dp)
                Spacer(Modifier.height(6.dp))
                Text("Уровень $level", color = C.Text, fontSize = 28.sp, fontWeight = FontWeight.Black)
                Text("${Game.tierName(level)} · ${Game.rank(level)}", color = accent, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(14.dp))
                val need = Game.xpToNext(level)
                val frac by animateFloatAsState((Game.levelXp.toFloat() / need).coerceIn(0f, 1f), tween(700), label = "lvl")
                Box(Modifier.fillMaxWidth().height(10.dp).clip(RoundedCornerShape(5.dp)).background(C.Stroke)) {
                    Box(
                        Modifier.fillMaxHeight().fillMaxWidth(frac).clip(RoundedCornerShape(5.dp))
                            .background(Brush.horizontalGradient(listOf(accent.copy(alpha = 0.7f), accent))),
                    )
                }
                Spacer(Modifier.height(6.dp))
                Row(Modifier.fillMaxWidth()) {
                    Text(
                        if (level >= Game.MAX_LEVEL) "Максимальный уровень" else "${formatCoins(Game.levelXp.toInt())} / ${formatCoins(need.toInt())} XP",
                        color = C.TextDim, fontSize = 12.sp, fontFamily = FontFamily.Monospace, modifier = Modifier.weight(1f),
                    )
                    Text("${levelPercent()}%", color = accent, fontSize = 12.sp, fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace)
                }
            }

            Spacer(Modifier.height(14.dp))
            Row(Modifier.padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                val left = (Game.totalXpFor(Game.MAX_LEVEL) - Game.xp).coerceAtLeast(0)
                InfoTile("До ${Game.MAX_LEVEL} уровня", if (left > 0) "${formatCoins(left.toInt())} XP" else "Пройдено", Modifier.weight(1f))
                InfoTile("Путь к пределу", "%.1f%%".format(Game.passProgress * 100), Modifier.weight(1f))
            }
            Spacer(Modifier.height(10.dp))
            Row(
                Modifier.padding(horizontal = 16.dp).fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface)
                    .border(1.dp, C.Stroke, RoundedCornerShape(16.dp)).padding(14.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                RaccoonCoin(38.dp)
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("+20 МОНЕТОК ЗА КАЖДЫЙ УРОВЕНЬ", color = C.TextMuted, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp)
                    if (level < Game.MAX_LEVEL) {
                        Text("следующий даст ${formatCoins(Game.levelCoins(level + 1))} · каждые 5 — подарок", color = C.Text, fontSize = 14.sp, fontFamily = FontFamily.Monospace)
                    } else {
                        Text("все награды получены", color = C.Text, fontSize = 14.sp, fontFamily = FontFamily.Monospace)
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
            DailyRewardButton(Modifier.padding(horizontal = 16.dp))

            // ----- Награды за уровни -----
            Spacer(Modifier.height(24.dp))
            Text("Награды за уровни", color = C.Text, fontSize = 22.sp, fontWeight = FontWeight.Black, modifier = Modifier.padding(horizontal = 16.dp))
            Text(
                "получено $received из ${Game.MAX_LEVEL - 1} · листай или нажми на уровень",
                color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(horizontal = 16.dp),
            )
            Spacer(Modifier.height(12.dp))
            val milestones = listOf(1) + (5..Game.MAX_LEVEL step 5).toList()
            val activeMilestone = milestones.lastOrNull { it <= centered + 1 } ?: 1
            LazyRow(contentPadding = PaddingValues(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                itemsIndexed(milestones) { _, m ->
                    val sel = m == activeMilestone
                    val c = tierColor(m)
                    Text(
                        "$m",
                        color = if (sel) C.Text else C.TextDim, fontSize = 14.sp, fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace,
                        modifier = Modifier.clip(RoundedCornerShape(50))
                            .background(if (sel) c.copy(alpha = 0.25f) else C.Surface)
                            .border(1.dp, if (sel) c else C.Stroke, RoundedCornerShape(50))
                            .clickable { scope.launch { track.animateScrollToItem(m - 1) } }
                            .padding(horizontal = 16.dp, vertical = 8.dp),
                    )
                }
            }
            Spacer(Modifier.height(10.dp))
            BoxWithConstraints(Modifier.fillMaxWidth()) {
                val itemWidth = 168.dp
                val side = ((maxWidth - itemWidth) / 2).coerceAtLeast(0.dp)
                LazyRow(
                    state = track,
                    contentPadding = PaddingValues(horizontal = side),
                    flingBehavior = rememberSnapFlingBehavior(track),
                ) {
                    itemsIndexed(levels, key = { _, l -> l }) { i, l ->
                        LevelCard(l, level, selected = i == centered, width = itemWidth) {
                            scope.launch { track.animateScrollToItem(i) }
                        }
                    }
                }
            }

            Spacer(Modifier.height(20.dp))
            Column(
                Modifier.padding(horizontal = 16.dp).fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(14.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Filled.PlayCircle, null, tint = accent, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("Как получать опыт", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                }
                Spacer(Modifier.height(6.dp))
                Text(
                    "• 1 XP за каждые 30 секунд реального просмотра — перемотка не считается\n" +
                        "• +30 XP и 5 монеток за серию, которую смотрел не меньше 15 минут\n" +
                        "• монетки за уровни, достижения и награду дня — на них покупаются титулы в лавке",
                    color = C.TextDim, fontSize = 13.sp, lineHeight = 19.sp,
                )
                Spacer(Modifier.height(10.dp))
                Text(
                    "Открыть лавку", color = accent, fontSize = 14.sp, fontWeight = FontWeight.Bold,
                    modifier = Modifier.clip(RoundedCornerShape(8.dp)).clickable(onClick = onShop).padding(vertical = 4.dp),
                )
            }
            Spacer(Modifier.height(32.dp))
            Spacer(Modifier.navigationBarsPadding())
        }
    }
}

@Composable
private fun InfoTile(label: String, value: String, modifier: Modifier = Modifier) {
    Column(modifier.clip(RoundedCornerShape(16.dp)).background(C.Surface).border(1.dp, C.Stroke, RoundedCornerShape(16.dp)).padding(14.dp)) {
        Text(label.uppercase(), color = C.TextMuted, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp, maxLines = 1)
        Spacer(Modifier.height(4.dp))
        Text(value, color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace, maxLines = 1)
    }
}

/** Уровень на дорожке: значок на линии и карточка с наградой. Выбранный (по центру) — крупнее. */
@Composable
private fun LevelCard(l: Int, current: Int, selected: Boolean, width: Dp, onClick: () -> Unit) {
    val reached = l <= current
    val c = tierColor(l)
    val scale by animateFloatAsState(if (selected) 1f else 0.86f, tween(220), label = "card")
    val gifts = Game.levelGifts(l)
    val unlocks = Game.levelUnlocks(l)
    Column(Modifier.width(width).clickable(interactionSource = remember { MutableInteractionSource() }, indication = null, onClick = onClick), horizontalAlignment = Alignment.CenterHorizontally) {
        Box(Modifier.fillMaxWidth().height(86.dp), contentAlignment = Alignment.Center) {
            // Линия пути: пройденная часть — цветом ступени.
            Box(
                Modifier.fillMaxWidth().height(3.dp)
                    .background(if (reached) Brush.horizontalGradient(listOf(c.copy(alpha = 0.5f), c)) else Brush.horizontalGradient(listOf(C.Stroke, C.Stroke))),
            )
            LevelEmblem(l, if (selected) 80.dp else 54.dp, locked = !reached)
        }
        Column(
            Modifier
                .padding(horizontal = 6.dp)
                .fillMaxWidth()
                .graphicsLayer {
                    scaleX = scale
                    scaleY = scale
                }
                .clip(RoundedCornerShape(20.dp))
                .background(if (selected) Brush.verticalGradient(listOf(c.copy(alpha = 0.16f), C.Surface)) else Brush.verticalGradient(listOf(C.Surface, C.Surface)))
                .border(1.dp, if (selected) c.copy(alpha = 0.6f) else C.Stroke, RoundedCornerShape(20.dp))
                .padding(vertical = 14.dp, horizontal = 10.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text("$l", color = if (reached) C.Text else C.TextDim, fontSize = 30.sp, fontWeight = FontWeight.Black)
            Text("УРОВЕНЬ", color = C.TextMuted, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
            Spacer(Modifier.height(8.dp))
            if (l > 1) {
                RaccoonCoin(46.dp, amount = Game.levelCoins(l), plus = true)
            } else {
                Text("старт", color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.height(46.dp).padding(top = 12.dp))
            }
            Spacer(Modifier.height(8.dp))
            Box(Modifier.height(70.dp), contentAlignment = Alignment.Center) {
                val gift = gifts.firstOrNull()
                if (gift != null) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        ItemPreview(gift, small = false)
                        Spacer(Modifier.height(4.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Filled.CardGiftcard, null, tint = CoinGold, modifier = Modifier.size(12.dp))
                            Spacer(Modifier.width(3.dp))
                            Text("«${gift.name}»", color = C.TextDim, fontSize = 11.sp, maxLines = 1)
                        }
                    }
                } else if (unlocks.isNotEmpty()) {
                    Text(
                        "В лавке: " + unlocks.joinToString { it.name }, color = C.TextMuted, fontSize = 11.sp,
                        textAlign = TextAlign.Center, maxLines = 3,
                    )
                }
            }
            Spacer(Modifier.height(6.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(
                    if (reached) Icons.Filled.CheckCircle else Icons.Filled.Lock, null,
                    tint = if (reached) c else C.TextMuted, modifier = Modifier.size(14.dp),
                )
                Spacer(Modifier.width(4.dp))
                Text(
                    when {
                        l == current -> "текущий"
                        reached -> "получено"
                        else -> "закрыто"
                    },
                    color = if (reached) c else C.TextMuted, fontSize = 12.sp,
                )
            }
        }
    }
}
