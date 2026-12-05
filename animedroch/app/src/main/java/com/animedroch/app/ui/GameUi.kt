package com.animedroch.app.ui

import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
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
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.TrendingUp
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.CardGiftcard
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Diamond
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.LocalFireDepartment
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.MilitaryTech
import androidx.compose.material.icons.filled.Nightlight
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.WorkspacePremium
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.TileMode
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.R
import com.animedroch.app.data.Account
import com.animedroch.app.data.Achievement
import com.animedroch.app.data.CosmeticStyle
import com.animedroch.app.data.Game
import com.animedroch.app.data.GameEvent
import com.animedroch.app.data.ItemKind
import com.animedroch.app.data.ProfileMedia
import com.animedroch.app.data.ShopItem
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

val CoinGold = Color(0xFFF2C14E)
private val CoinDark = Color(0xFF6B4A00)

fun styleColors(style: CosmeticStyle): List<Color> = when (style) {
    CosmeticStyle.Plain -> listOf(Color(0xFF8E8E9A), Color(0xFFD4D4DC), Color(0xFF8E8E9A))
    CosmeticStyle.Blue -> listOf(Color(0xFF2563EB), Color(0xFF60A5FA), Color(0xFF93C5FD), Color(0xFF2563EB))
    CosmeticStyle.Pink -> listOf(Color(0xFFDB2777), Color(0xFFF472B6), Color(0xFFFFC2DA), Color(0xFFDB2777))
    CosmeticStyle.Mint -> listOf(Color(0xFF059669), Color(0xFF34D399), Color(0xFFA7F3D0), Color(0xFF059669))
    CosmeticStyle.Purple -> listOf(Color(0xFF7C3AED), Color(0xFFA78BFA), Color(0xFFE9D5FF), Color(0xFF7C3AED))
    CosmeticStyle.Fire -> listOf(Color(0xFFDC2626), Color(0xFFF97316), Color(0xFFFACC15), Color(0xFFF97316), Color(0xFFDC2626))
    CosmeticStyle.Ice -> listOf(Color(0xFF0EA5E9), Color(0xFFE0F2FE), Color(0xFF7DD3FC), Color(0xFFE0F2FE), Color(0xFF0EA5E9))
    CosmeticStyle.Toxic -> listOf(Color(0xFF65A30D), Color(0xFFD9F99D), Color(0xFF22C55E), Color(0xFFD9F99D), Color(0xFF65A30D))
    CosmeticStyle.Night -> listOf(Color(0xFF1E1B4B), Color(0xFF6366F1), Color(0xFFC7D2FE), Color(0xFF6366F1), Color(0xFF1E1B4B))
    CosmeticStyle.Blood -> listOf(Color(0xFF7F1D1D), Color(0xFFDC2626), Color(0xFFFCA5A5), Color(0xFFDC2626), Color(0xFF7F1D1D))
    CosmeticStyle.Emerald -> listOf(Color(0xFF064E3B), Color(0xFF10B981), Color(0xFFD1FAE5), Color(0xFF10B981), Color(0xFF064E3B))
    CosmeticStyle.Gold -> listOf(Color(0xFF9A6B00), Color(0xFFFFE08A), Color(0xFFF2C14E), Color(0xFFFFF4CC), Color(0xFF9A6B00))
    CosmeticStyle.Rainbow -> listOf(
        Color(0xFFF87171), Color(0xFFFBBF24), Color(0xFF4ADE80), Color(0xFF60A5FA), Color(0xFFA78BFA), Color(0xFFF472B6), Color(0xFFF87171),
    )
    CosmeticStyle.Cosmic -> listOf(Color(0xFF4338CA), Color(0xFFC084FC), Color(0xFF22D3EE), Color(0xFFF0ABFC), Color(0xFF4338CA))
}

/** Переливаются все, кроме самых простых. */
private fun animated(style: CosmeticStyle) = style.ordinal >= CosmeticStyle.Fire.ordinal

private fun styleIcon(style: CosmeticStyle): ImageVector? = when (style) {
    CosmeticStyle.Fire, CosmeticStyle.Blood -> Icons.Filled.LocalFireDepartment
    CosmeticStyle.Night -> Icons.Filled.Nightlight
    CosmeticStyle.Gold, CosmeticStyle.Emerald -> Icons.Filled.WorkspacePremium
    CosmeticStyle.Rainbow, CosmeticStyle.Cosmic -> Icons.Filled.Diamond
    CosmeticStyle.Ice, CosmeticStyle.Toxic -> Icons.Filled.AutoAwesome
    CosmeticStyle.Plain -> null
    else -> Icons.Filled.Star
}

/** Движущийся градиент (0…1, по кругу) для переливающихся предметов. */
@Composable
private fun shimmerShift(enabled: Boolean, durationMs: Int = 2600): Float {
    if (!enabled) return 0f
    val t = rememberInfiniteTransition(label = "shine")
    val v by t.animateFloat(0f, 1f, infiniteRepeatable(tween(durationMs, easing = LinearEasing), RepeatMode.Restart), label = "shift")
    return v
}

private fun movingBrush(colors: List<Color>, shift: Float, span: Float = 320f): Brush {
    val start = -span + shift * span * 2f
    return Brush.linearGradient(colors, start = Offset(start, 0f), end = Offset(start + span, span / 4f), tileMode = TileMode.Mirror)
}

// ---------- Титулы ----------

/** Титул перед ником: градиентная плашка с иконкой; у редких — переливается и светится. */
@Composable
fun TitleChip(item: ShopItem, modifier: Modifier = Modifier, fontSize: TextUnit = 12.sp) {
    val colors = styleColors(item.style)
    val anim = animated(item.style)
    val shift = shimmerShift(anim)
    val brush = movingBrush(colors, shift)
    val shape = RoundedCornerShape(50)
    val glow = colors[colors.size / 2]
    val icon = styleIcon(item.style)
    Row(
        modifier
            .then(if (anim) Modifier.shadow(8.dp, shape, ambientColor = glow, spotColor = glow) else Modifier)
            .clip(shape)
            .background(Brush.linearGradient(listOf(colors.first().copy(alpha = 0.32f), Color(0xFF15151A), colors.last().copy(alpha = 0.32f))))
            .border(1.4.dp, brush, shape)
            .drawWithContent {
                drawContent()
                if (anim) {
                    // Блик, пробегающий по плашке.
                    val x = -size.width + shift * size.width * 3f
                    drawRect(
                        Brush.linearGradient(
                            listOf(Color.Transparent, Color.White.copy(alpha = 0.22f), Color.Transparent),
                            start = Offset(x, 0f), end = Offset(x + size.height * 2f, size.height),
                        ),
                    )
                }
            }
            .padding(horizontal = 10.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (icon != null) {
            Icon(icon, null, tint = colors[1], modifier = Modifier.size((fontSize.value + 2).dp))
            Spacer(Modifier.width(4.dp))
        }
        Text(
            item.name,
            style = TextStyle(
                brush = brush, fontSize = fontSize, fontWeight = FontWeight.Black, letterSpacing = 0.5.sp,
                shadow = if (anim) Shadow(glow.copy(alpha = 0.8f), blurRadius = 10f) else null,
            ),
            maxLines = 1,
        )
    }
}

// ---------- Рамки и готовые аватарки ----------

/** Рамка вокруг аватарки (вращающийся градиент у редких). */
@Composable
fun FrameRing(item: ShopItem?, size: Dp, modifier: Modifier = Modifier) {
    val colors = item?.let { styleColors(it.style) } ?: listOf(C.Accent, C.Accent)
    val anim = item != null && animated(item.style)
    val angle = if (anim) {
        val t = rememberInfiniteTransition(label = "ring")
        val v by t.animateFloat(0f, 360f, infiniteRepeatable(tween(4000, easing = LinearEasing)), label = "angle")
        v
    } else 0f
    val width = if (item == null) size * 0.025f else size * 0.055f
    Box(
        modifier
            .size(size)
            .rotate(angle)
            .drawWithContent {
                val w = width.toPx()
                drawCircle(
                    Brush.sweepGradient(colors + colors.first()),
                    radius = this.size.minDimension / 2f - w / 2f,
                    style = Stroke(w),
                )
            },
    )
}

/** Готовая аватарка из лавки: енот на фирменном фоне. */
@Composable
fun PresetAvatar(item: ShopItem, modifier: Modifier = Modifier) {
    val colors = styleColors(item.style)
    val shift = shimmerShift(animated(item.style), 5000)
    Box(
        modifier.background(movingBrush(colors, shift, 600f)),
        contentAlignment = Alignment.Center,
    ) {
        Image(
            painterResource(R.drawable.ic_launcher_foreground), item.name,
            modifier = Modifier.fillMaxSize().graphicsLayer {
                scaleX = 1.45f
                scaleY = 1.45f
            },
        )
    }
}

// ---------- Монетки ----------

/**
 * Монетка Animedroch: золотой ободок и енот в очках. Если задан [amount], число подписано прямо
 * на монетке под енотом (+38, 150 …).
 */
@Composable
fun RaccoonCoin(size: Dp, modifier: Modifier = Modifier, amount: Int? = null, plus: Boolean = false) {
    Box(modifier.size(size), contentAlignment = Alignment.Center) {
        Box(
            Modifier
                .fillMaxSize()
                .clip(CircleShape)
                .background(Brush.radialGradient(listOf(Color(0xFFFFF1B8), CoinGold, Color(0xFFB8860B))))
                .border(size * 0.05f, Brush.linearGradient(listOf(Color(0xFFFFF4CC), Color(0xFF9A6B00))), CircleShape),
        )
        Box(
            Modifier
                .size(size * 0.78f)
                .clip(CircleShape)
                .background(Brush.verticalGradient(listOf(Color(0xFF3A3546), Color(0xFF1C1A22))))
                .border(size * 0.025f, Color(0xFF9A6B00), CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Image(
                painterResource(R.drawable.ic_launcher_foreground), "Монетка",
                modifier = Modifier.requiredSize(size * 1.2f).offset(y = if (amount != null) -size * 0.08f else 0.dp),
            )
            if (amount != null) {
                Text(
                    (if (plus) "+" else "") + formatCoins(amount),
                    color = Color(0xFFFFE08A),
                    fontSize = (size.value * if (amount >= 1000) 0.17f else 0.22f).sp,
                    fontWeight = FontWeight.Black,
                    lineHeight = (size.value * 0.24f).sp,
                    textAlign = TextAlign.Center,
                    maxLines = 1,
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .padding(bottom = size * 0.06f)
                        .clip(RoundedCornerShape(50))
                        .background(Color(0xCC1C1A22))
                        .padding(horizontal = size * 0.05f),
                    style = TextStyle(shadow = Shadow(Color.Black, blurRadius = 4f)),
                )
            }
        }
    }
}

/** Монетка и число рядом (баланс, цены). */
@Composable
fun CoinAmount(amount: Int, modifier: Modifier = Modifier, fontSize: TextUnit = 14.sp, color: Color = CoinGold) {
    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        RaccoonCoin((fontSize.value + 8).dp)
        Spacer(Modifier.width(5.dp))
        Text(formatCoins(amount), color = color, fontSize = fontSize, fontWeight = FontWeight.ExtraBold)
    }
}

fun formatCoins(n: Int): String = "%,d".format(n).replace(',', ' ')

// ---------- Уровень ----------

/** Значок уровня возле ника. */
@Composable
fun LevelBadge(level: Int, modifier: Modifier = Modifier, onClick: (() -> Unit)? = null) {
    Row(
        modifier
            .clip(RoundedCornerShape(50))
            .background(Brush.linearGradient(listOf(C.Accent, Color(0xFF8B5CF6))))
            .then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier)
            .padding(horizontal = 9.dp, vertical = 3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Star, null, tint = Color.White, modifier = Modifier.size(12.dp))
        Spacer(Modifier.width(3.dp))
        Text("$level", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Black)
    }
}

/** Компактная полоса прогресса: опыт до следующего уровня. */
@Composable
fun XpBar(modifier: Modifier = Modifier) {
    val level = Game.level
    val need = Game.xpToNext(level)
    val fraction by animateFloatAsState((Game.levelXp.toFloat() / need).coerceIn(0f, 1f), tween(600), label = "xp")
    Box(modifier.height(6.dp).clip(RoundedCornerShape(3.dp)).background(C.Stroke)) {
        Box(
            Modifier.fillMaxHeight().fillMaxWidth(fraction).clip(RoundedCornerShape(3.dp))
                .background(Brush.horizontalGradient(listOf(C.Accent, Color(0xFFA78BFA)))),
        )
    }
}

// ---------- Уровни и награды ----------

@Composable
fun LevelsScreen(onClose: () -> Unit, onShop: () -> Unit) {
    BackHandler { onClose() }
    val level = Game.level
    val state = rememberLazyListState(initialFirstVisibleItemIndex = (level - 1).coerceAtLeast(0))
    OverlayPage(
        "Уровни", "Опыт — только за время просмотра", onClose,
        trailing = { CoinAmount(Game.coins, fontSize = 16.sp) },
        state = state,
        header = {
            Column(
                Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth().clip(RoundedCornerShape(20.dp))
                    .background(Brush.linearGradient(listOf(Color(0xFF2A1621), C.Surface, Color(0xFF16182A))))
                    .border(1.dp, C.Stroke, RoundedCornerShape(20.dp)).padding(16.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    LevelCircle(level, 54.dp)
                    Spacer(Modifier.width(14.dp))
                    Column(Modifier.weight(1f)) {
                        Text(Game.rank(level), color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
                        Text("${Game.levelXp} / ${Game.xpToNext(level)} XP до ${level + 1} уровня", color = C.TextDim, fontSize = 12.sp)
                    }
                }
                Spacer(Modifier.height(12.dp))
                XpBar(Modifier.fillMaxWidth())
                Spacer(Modifier.height(12.dp))
                DailyRewardButton()
                Text(
                    "1 XP за каждые 30 секунд просмотра · +30 XP и 5 монеток за серию, просмотренную хотя бы наполовину",
                    color = C.TextMuted, fontSize = 11.sp, modifier = Modifier.padding(top = 10.dp),
                )
            }
        },
    ) {
        items((1..50).toList(), key = { it }) { l -> LevelRow(l, level, onShop) }
    }
}

@Composable
private fun LevelCircle(level: Int, size: Dp, locked: Boolean = false) {
    Box(
        Modifier.size(size).clip(CircleShape)
            .background(if (locked) Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh)) else Brush.linearGradient(listOf(C.Accent, Color(0xFF8B5CF6)))),
        contentAlignment = Alignment.Center,
    ) {
        Text("$level", color = if (locked) C.TextMuted else Color.White, fontSize = (size.value * 0.38f).sp, fontWeight = FontWeight.Black)
    }
}

@Composable
private fun LevelRow(l: Int, current: Int, onShop: () -> Unit) {
    val reached = l <= current
    val isCurrent = l == current
    val gifts = Game.levelGifts(l)
    val unlocks = Game.levelUnlocks(l)
    Row(
        Modifier
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(if (isCurrent) C.SurfaceHigh else C.Surface)
            .then(if (isCurrent) Modifier.border(1.dp, C.Accent.copy(alpha = 0.7f), RoundedCornerShape(16.dp)) else Modifier)
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        LevelCircle(l, 40.dp, locked = !reached)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(
                if (l == 1) "Старт" else "${Game.totalXpFor(l)} XP всего",
                color = if (reached) C.Text else C.TextDim, fontSize = 14.sp, fontWeight = FontWeight.Bold,
            )
            Text(Game.rank(l), color = C.TextMuted, fontSize = 11.sp)
            if (gifts.isNotEmpty() || unlocks.isNotEmpty()) {
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
                    gifts.forEach { g ->
                        Icon(Icons.Filled.CardGiftcard, "Подарок", tint = CoinGold, modifier = Modifier.size(14.dp))
                        ItemPreview(g, small = true)
                    }
                    if (unlocks.isNotEmpty()) {
                        Icon(Icons.Filled.ShoppingBag, "В лавке", tint = C.TextMuted, modifier = Modifier.size(14.dp))
                        Text(
                            unlocks.joinToString { it.name }, color = C.TextMuted, fontSize = 11.sp, maxLines = 1,
                            modifier = Modifier.clickable(onClick = onShop),
                        )
                    }
                }
            }
        }
        if (l > 1) {
            Box(contentAlignment = Alignment.Center) {
                RaccoonCoin(46.dp, amount = Game.levelCoins(l), plus = true)
                if (reached) Icon(Icons.Filled.CheckCircle, "Получено", tint = C.Accent, modifier = Modifier.size(16.dp).align(Alignment.TopEnd).background(C.Bg, CircleShape))
            }
        }
    }
}

/** Кнопка «Награда дня» (или текст, если уже получена). */
@Composable
fun DailyRewardButton(modifier: Modifier = Modifier) {
    if (!Account.loggedIn) return
    if (Game.dailyAvailable) {
        Row(
            modifier.fillMaxWidth().height(48.dp).clip(RoundedCornerShape(14.dp)).background(CoinGold)
                .clickable { Game.claimDaily() }.padding(horizontal = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.Center,
        ) {
            Icon(Icons.Filled.CardGiftcard, null, tint = Color(0xFF2B1D00), modifier = Modifier.size(20.dp))
            Spacer(Modifier.width(8.dp))
            Text("Забрать награду дня", color = Color(0xFF2B1D00), fontSize = 15.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.width(8.dp))
            RaccoonCoin(36.dp, amount = Game.nextDailyReward(), plus = true)
        }
    } else {
        Text(
            "Награда дня получена · ${Game.dailyStreak} дн. подряд. Возвращайся завтра!",
            color = C.TextMuted, fontSize = 12.sp, modifier = modifier.fillMaxWidth(),
        )
    }
}

// ---------- Лавка ----------

/** Предпросмотр предмета: титул, рамка на аватарке или аватарка. */
@Composable
fun ItemPreview(item: ShopItem, small: Boolean = false) {
    when (item.kind) {
        ItemKind.Title -> TitleChip(item, fontSize = if (small) 10.sp else 14.sp)
        ItemKind.Frame -> {
            val s = if (small) 22.dp else 56.dp
            Box(contentAlignment = Alignment.Center) {
                Box(Modifier.size(s * 0.8f).clip(CircleShape).background(C.SurfaceHigh))
                FrameRing(item, s)
            }
        }
        ItemKind.Avatar -> PresetAvatar(item, Modifier.size(if (small) 22.dp else 56.dp).clip(CircleShape))
    }
}

@Composable
fun ShopScreen(onClose: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    BackHandler { onClose() }
    var tab by rememberSaveable { mutableStateOf(ItemKind.Title) }
    OverlayPage(
        "Лавка", "Титулы, рамки и аватарки за монетки", onClose,
        trailing = { CoinAmount(Game.coins, fontSize = 16.sp) },
        header = {
            Row(
                Modifier.padding(horizontal = 16.dp, vertical = 6.dp).fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface).padding(4.dp),
                horizontalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                ItemKind.entries.forEach { k ->
                    val selected = tab == k
                    Box(
                        Modifier.weight(1f).height(38.dp).clip(RoundedCornerShape(11.dp))
                            .background(if (selected) C.Accent else Color.Transparent).clickable { tab = k },
                        contentAlignment = Alignment.Center,
                    ) { Text(k.title, color = if (selected) Color.White else C.TextDim, fontSize = 14.sp, fontWeight = FontWeight.SemiBold) }
                }
            }
            if (!Account.loggedIn) {
                Text(
                    "Покупки доступны после входа в аккаунт", color = CoinGold, fontSize = 13.sp,
                    modifier = Modifier.padding(horizontal = 20.dp, vertical = 6.dp),
                )
            }
        },
    ) {
        if (tab != ItemKind.Avatar) {
            item {
                val none = if (tab == ItemKind.Title) Game.activeTitle == null else Game.activeFrame == null
                Row(
                    Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface)
                        .clickable { if (tab == ItemKind.Title) Game.equipTitle(null) else Game.equipFrame(null) }.padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(if (tab == ItemKind.Title) "Без титула" else "Без рамки", color = C.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
                    if (none) Icon(Icons.Filled.CheckCircle, null, tint = C.Accent)
                }
            }
        }
        items(Game.ITEMS.filter { it.kind == tab }, key = { it.id }) { p ->
            val owned = p.id in Game.owned
            val active = when (p.kind) {
                ItemKind.Title -> Game.activeTitle == p.id
                ItemKind.Frame -> Game.activeFrame == p.id
                ItemKind.Avatar -> false
            }
            val achievement = p.achievement?.let { id -> Game.ACHIEVEMENTS.firstOrNull { it.id == id } }
            Row(
                Modifier
                    .padding(horizontal = 16.dp, vertical = 4.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(16.dp))
                    .background(if (active) C.SurfaceHigh else C.Surface)
                    .then(if (active) Modifier.border(1.dp, C.Accent.copy(alpha = 0.6f), RoundedCornerShape(16.dp)) else Modifier)
                    .padding(14.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                if (p.kind != ItemKind.Title) {
                    ItemPreview(p)
                    Spacer(Modifier.width(14.dp))
                }
                Column(Modifier.weight(1f)) {
                    if (p.kind == ItemKind.Title) ItemPreview(p) else Text(p.name, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(6.dp))
                    Text(
                        when {
                            owned -> if (active) "Надет" else "Есть"
                            achievement != null -> "За достижение «${achievement.title}»"
                            p.giftLevel != null -> "Подарок за ${p.giftLevel} уровень"
                            Game.level < p.minLevel -> "С ${p.minLevel} уровня"
                            else -> "Можно купить"
                        },
                        color = C.TextMuted, fontSize = 12.sp,
                    )
                }
                when {
                    active -> Icon(Icons.Filled.CheckCircle, "Надет", tint = C.Accent)
                    owned -> SmallAction("Надеть", C.Accent) {
                        when (p.kind) {
                            ItemKind.Title -> Game.equipTitle(p.id)
                            ItemKind.Frame -> Game.equipFrame(p.id)
                            ItemKind.Avatar -> scope.launch {
                                runCatching { ProfileMedia.setPreset(p.id) }
                                    .onSuccess { Toast.makeText(context, "Аватарка «${p.name}» поставлена", Toast.LENGTH_SHORT).show() }
                                    .onFailure { Toast.makeText(context, it.message ?: "Не удалось поставить аватарку", Toast.LENGTH_LONG).show() }
                            }
                        }
                    }
                    !p.purchasable -> Icon(Icons.Filled.Lock, null, tint = C.TextMuted)
                    else -> {
                        val canBuy = Account.loggedIn && Game.level >= p.minLevel && Game.coins >= p.price
                        Row(
                            Modifier.clip(RoundedCornerShape(50)).background(if (canBuy) CoinGold else C.SurfaceHigh).clickable {
                                when (val r = Game.buy(p.id)) {
                                    Game.BuyResult.Ok -> Unit
                                    is Game.BuyResult.Fail -> Toast.makeText(context, r.reason, Toast.LENGTH_SHORT).show()
                                }
                            }.padding(start = 4.dp, end = 12.dp, top = 4.dp, bottom = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RaccoonCoin(24.dp)
                            Spacer(Modifier.width(5.dp))
                            if (Game.level < p.minLevel) Icon(Icons.Filled.Lock, null, tint = C.TextMuted, modifier = Modifier.size(13.dp).padding(end = 2.dp))
                            Text(formatCoins(p.price), color = if (canBuy) Color(0xFF2B1D00) else C.TextDim, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SmallAction(text: String, color: Color, onClick: () -> Unit) {
    Text(
        text, color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.clip(RoundedCornerShape(50)).background(color).clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 7.dp),
    )
}

// ---------- Достижения ----------

@Composable
fun AchievementsScreen(onClose: () -> Unit) {
    BackHandler { onClose() }
    OverlayPage(
        "Достижения", "Открыто ${Game.unlockedCount} из ${Game.ACHIEVEMENTS.size} · за многие дают титулы", onClose,
        trailing = { CoinAmount(Game.coins, fontSize = 16.sp) },
    ) {
        val sorted = Game.ACHIEVEMENTS.sortedBy { if (it.id in Game.achievements) 1 else 0 }
        items(sorted, key = { it.id }) { a -> AchievementRow(a) }
    }
}

@Composable
private fun AchievementRow(a: Achievement) {
    val unlocked = a.id in Game.achievements
    val progress = Game.progressOf(a)
    Row(
        Modifier
            .padding(horizontal = 16.dp, vertical = 4.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(if (unlocked) Brush.linearGradient(listOf(Color(0xFF2B2410), C.Surface)) else Brush.linearGradient(listOf(C.Surface, C.Surface)))
            .padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier.size(46.dp).clip(CircleShape).background(if (unlocked) CoinGold.copy(alpha = 0.2f) else C.SurfaceHigh),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                if (unlocked) Icons.Filled.EmojiEvents else Icons.Filled.MilitaryTech, null,
                tint = if (unlocked) CoinGold else C.TextMuted, modifier = Modifier.size(24.dp),
            )
        }
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text(a.title, color = if (unlocked) C.Text else C.TextDim, fontSize = 15.sp, fontWeight = FontWeight.Bold)
            Text(a.description, color = C.TextMuted, fontSize = 12.sp)
            if (!unlocked && a.goal > 1) {
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.weight(1f).height(5.dp).clip(RoundedCornerShape(3.dp)).background(C.Stroke)) {
                        Box(Modifier.fillMaxHeight().fillMaxWidth((progress.toFloat() / a.goal).coerceIn(0f, 1f)).background(C.Accent))
                    }
                    Spacer(Modifier.width(8.dp))
                    Text("$progress/${a.goal}", color = C.TextMuted, fontSize = 11.sp)
                }
            }
            Game.ITEMS.firstOrNull { it.achievement == a.id }?.let { p ->
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        when (p.kind) {
                            ItemKind.Title -> "Титул "
                            ItemKind.Frame -> "Рамка "
                            ItemKind.Avatar -> "Аватарка "
                        },
                        color = C.TextMuted, fontSize = 11.sp,
                    )
                    ItemPreview(p, small = true)
                }
            }
        }
        Spacer(Modifier.width(8.dp))
        Box(contentAlignment = Alignment.Center) {
            RaccoonCoin(44.dp, amount = a.reward, plus = true)
            if (unlocked) Icon(Icons.Filled.CheckCircle, "Получено", tint = C.Accent, modifier = Modifier.size(16.dp).align(Alignment.TopEnd).background(C.Bg, CircleShape))
        }
    }
}

/** Полноэкранная страница поверх приложения: шапка с «назад» и список. */
@Composable
internal fun OverlayPage(
    title: String,
    subtitle: String?,
    onClose: () -> Unit,
    trailing: @Composable () -> Unit = {},
    state: androidx.compose.foundation.lazy.LazyListState = rememberLazyListState(),
    header: @Composable () -> Unit = {},
    content: LazyListScope.() -> Unit,
) {
    Box(
        Modifier.fillMaxSize().background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
    ) {
        LazyColumn(Modifier.fillMaxSize(), state = state, contentPadding = PaddingValues(bottom = 32.dp)) {
            item {
                Row(
                    Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text(title, color = C.Text, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)
                        if (subtitle != null) Text(subtitle, color = C.TextMuted, fontSize = 12.sp)
                    }
                    trailing()
                }
            }
            item { header() }
            content()
            item { Spacer(Modifier.navigationBarsPadding()) }
        }
    }
}

// ---------- Всплывающие уведомления ----------

/** Показывает события Game.events по одному сверху экрана. */
@Composable
fun GameToastHost(modifier: Modifier = Modifier) {
    val event = Game.events.firstOrNull()
    LaunchedEffect(event?.id) {
        if (event != null) {
            delay(3400)
            Game.events.remove(event)
        }
    }
    AnimatedVisibility(
        visible = event != null,
        enter = slideInVertically { -it } + fadeIn(),
        exit = slideOutVertically { -it } + fadeOut(),
        modifier = modifier,
    ) {
        val e = event ?: return@AnimatedVisibility
        val (icon, tint) = when (e.kind) {
            GameEvent.Kind.Level -> Icons.AutoMirrored.Filled.TrendingUp to C.Accent
            GameEvent.Kind.Achievement -> Icons.Filled.EmojiEvents to CoinGold
            GameEvent.Kind.Reward -> Icons.Filled.CardGiftcard to CoinGold
            GameEvent.Kind.Item -> Icons.Filled.ShoppingBag to C.Accent
        }
        Row(
            Modifier
                .statusBarsPadding()
                .padding(horizontal = 16.dp, vertical = 8.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(18.dp))
                .background(Brush.linearGradient(listOf(Color(0xF02A1621), Color(0xF017171B))))
                .border(1.dp, tint.copy(alpha = 0.5f), RoundedCornerShape(18.dp))
                .clickable { Game.events.remove(e) }
                .padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (e.coins > 0) {
                RaccoonCoin(50.dp, amount = e.coins, plus = true)
            } else {
                Box(Modifier.size(46.dp).clip(CircleShape).background(tint.copy(alpha = 0.18f)), contentAlignment = Alignment.Center) {
                    Icon(icon, null, tint = tint, modifier = Modifier.size(24.dp))
                }
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(e.title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.ExtraBold)
                Text(e.text, color = C.TextDim, fontSize = 13.sp)
            }
        }
    }
}
