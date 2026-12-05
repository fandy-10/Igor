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
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.LocalFireDepartment
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.MilitaryTech
import androidx.compose.material.icons.filled.Nightlight
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.filled.Spa
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Water
import androidx.compose.material.icons.filled.WineBar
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

// Монетки Animedroch: прохладный сиренево-серебряный «кредит», а не ярко-золотой.
val CoinGold = Color(0xFFBCA9F5)
private val CoinDark = Color(0xFF3A2E66)

fun styleColors(style: CosmeticStyle): List<Color> = when (style) {
    CosmeticStyle.Plain -> listOf(Color(0xFF8E8E9A), Color(0xFFD4D4DC), Color(0xFF8E8E9A))
    CosmeticStyle.Steel -> listOf(Color(0xFF5B6270), Color(0xFFAEB6C4), Color(0xFF5B6270))
    CosmeticStyle.Bronze -> listOf(Color(0xFF7A4A22), Color(0xFFC98A4B), Color(0xFF7A4A22))
    CosmeticStyle.Silver -> listOf(Color(0xFF7C8494), Color(0xFFE3E8EF), Color(0xFF7C8494))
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
    CosmeticStyle.Pandora -> listOf(Color(0xFF2E1065), Color(0xFF9333EA), Color(0xFFFDE68A), Color(0xFF9333EA), Color(0xFF2E1065))
    CosmeticStyle.Vintage -> listOf(Color(0xFF78350F), Color(0xFFD97706), Color(0xFFFEF3C7), Color(0xFFD97706), Color(0xFF78350F))
    CosmeticStyle.Elder -> listOf(Color(0xFF44403C), Color(0xFFA8A29E), Color(0xFFF5F5F4), Color(0xFFA8A29E), Color(0xFF44403C))
    CosmeticStyle.Drunk -> listOf(Color(0xFF5B3A0E), Color(0xFFE0A531), Color(0xFF9ACD32), Color(0xFFE0A531), Color(0xFF5B3A0E))
}

/** Переливаются и светятся только редкие (сложные достижения, 30–50 уровни). */
internal fun animated(style: CosmeticStyle) = style in setOf(
    CosmeticStyle.Fire, CosmeticStyle.Ice, CosmeticStyle.Toxic, CosmeticStyle.Blood,
    CosmeticStyle.Emerald, CosmeticStyle.Gold, CosmeticStyle.Rainbow, CosmeticStyle.Cosmic,
    CosmeticStyle.Pandora, CosmeticStyle.Vintage, CosmeticStyle.Elder, CosmeticStyle.Drunk,
)

/** Скромные: одноцветная плашка без градиента. */
private fun muted(style: CosmeticStyle) = style in setOf(CosmeticStyle.Plain, CosmeticStyle.Steel, CosmeticStyle.Bronze, CosmeticStyle.Silver)

private fun styleIcon(style: CosmeticStyle): ImageVector? = when (style) {
    CosmeticStyle.Fire, CosmeticStyle.Blood -> Icons.Filled.LocalFireDepartment
    CosmeticStyle.Night -> Icons.Filled.Nightlight
    CosmeticStyle.Gold, CosmeticStyle.Emerald -> Icons.Filled.WorkspacePremium
    CosmeticStyle.Rainbow, CosmeticStyle.Cosmic -> Icons.Filled.Diamond
    CosmeticStyle.Ice, CosmeticStyle.Toxic, CosmeticStyle.Pandora -> Icons.Filled.AutoAwesome
    CosmeticStyle.Vintage, CosmeticStyle.Elder -> Icons.Filled.History
    CosmeticStyle.Drunk -> Icons.Filled.WineBar
    CosmeticStyle.Plain, CosmeticStyle.Steel -> null
    CosmeticStyle.Bronze, CosmeticStyle.Silver -> Icons.Filled.MilitaryTech
    else -> Icons.Filled.Star
}

/** Движущийся градиент (0…1, по кругу) для переливающихся предметов. */
@Composable
internal fun shimmerShift(enabled: Boolean, durationMs: Int = 2600): Float {
    if (!enabled) return 0f
    val t = rememberInfiniteTransition(label = "shine")
    val v by t.animateFloat(0f, 1f, infiniteRepeatable(tween(durationMs, easing = LinearEasing), RepeatMode.Restart), label = "shift")
    return v
}

internal fun movingBrush(colors: List<Color>, shift: Float, span: Float = 320f): Brush {
    val start = -span + shift * span * 2f
    return Brush.linearGradient(colors, start = Offset(start, 0f), end = Offset(start + span, span / 4f), tileMode = TileMode.Mirror)
}

// ---------- Титулы ----------

/**
 * Титул: скромные — одноцветная плашка; средние — градиент; редкие (сложные достижения и 30–50 уровни) —
 * переливаются, светятся и по ним пробегает блик.
 */
@Composable
fun TitleChip(item: ShopItem, modifier: Modifier = Modifier, fontSize: TextUnit = 12.sp) {
    val colors = styleColors(item.style)
    val anim = animated(item.style)
    val plain = muted(item.style)
    val shift = shimmerShift(anim)
    val brush = movingBrush(colors, shift)
    val shape = RoundedCornerShape(50)
    val glow = colors[colors.size / 2]
    val icon = styleIcon(item.style)
    Row(
        modifier
            .then(if (anim) Modifier.shadow(8.dp, shape, ambientColor = glow, spotColor = glow) else Modifier)
            .clip(shape)
            .background(
                if (plain) Brush.linearGradient(listOf(Color(0xFF1C1C22), Color(0xFF1C1C22)))
                else Brush.linearGradient(listOf(colors.first().copy(alpha = 0.32f), Color(0xFF15151A), colors.last().copy(alpha = 0.32f))),
            )
            .border(if (plain) 1.dp else 1.4.dp, if (plain) Brush.linearGradient(listOf(colors[0], colors[0])) else brush, shape)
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
            // «В запое» — бокал вверх дном.
            val iconMod = Modifier.size((fontSize.value + 2).dp).then(if (item.style == CosmeticStyle.Drunk) Modifier.rotate(180f) else Modifier)
            Icon(icon, null, tint = colors[1], modifier = iconMod)
            Spacer(Modifier.width(4.dp))
        }
        if (plain) {
            Text(item.name, color = colors[1], fontSize = fontSize, fontWeight = FontWeight.Bold, letterSpacing = 0.3.sp, maxLines = 1)
        } else {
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
}

// ---------- Рамки и готовые аватарки ----------

/**
 * Рамка вокруг аватарки: у скромных — простое кольцо; у средних и редких добавляются детали
 * (тонкое внутреннее кольцо и «камни» по сторонам), у редких всё это ещё и медленно вращается.
 */
@Composable
fun FrameRing(item: ShopItem?, size: Dp, modifier: Modifier = Modifier) {
    val colors = item?.let { styleColors(it.style) } ?: listOf(C.Accent, C.Accent)
    val anim = item != null && animated(item.style)
    val fancy = item != null && !muted(item.style)
    val angle = if (anim) {
        val t = rememberInfiniteTransition(label = "ring")
        val v by t.animateFloat(0f, 360f, infiniteRepeatable(tween(9000, easing = LinearEasing)), label = "angle")
        v
    } else 0f
    val width = if (item == null) size * 0.025f else size * 0.06f
    val gem = colors[colors.size / 2]
    Box(
        modifier
            .size(size)
            .rotate(angle)
            .drawWithContent {
                val w = width.toPx()
                val r = this.size.minDimension / 2f - w / 2f
                drawCircle(Brush.sweepGradient(colors + colors.first()), radius = r, style = Stroke(w))
                if (fancy) {
                    drawCircle(gem.copy(alpha = 0.55f), radius = r - w * 1.25f, style = Stroke(w * 0.3f))
                    val count = if (anim) 8 else 4
                    val gemR = w * 0.62f
                    for (i in 0 until count) {
                        val a = (i * 2.0 * Math.PI / count).toFloat()
                        val px = center.x + r * kotlin.math.cos(a)
                        val py = center.y + r * kotlin.math.sin(a)
                        drawCircle(colors[i % colors.size], radius = gemR, center = Offset(px, py))
                        drawCircle(Color.White.copy(alpha = 0.7f), radius = gemR * 0.38f, center = Offset(px - gemR * 0.22f, py - gemR * 0.22f))
                    }
                }
            },
    )
}

/** Мотив готовой аватарки по стилю: у части стилей — тематический знак, у остальных — фирменный енот (null). */
private fun avatarGlyph(style: CosmeticStyle): ImageVector? = when (style) {
    CosmeticStyle.Pink, CosmeticStyle.Mint, CosmeticStyle.Emerald -> Icons.Filled.Spa
    CosmeticStyle.Blue, CosmeticStyle.Ice -> Icons.Filled.Water
    CosmeticStyle.Fire, CosmeticStyle.Blood -> Icons.Filled.LocalFireDepartment
    CosmeticStyle.Purple, CosmeticStyle.Night -> Icons.Filled.Nightlight
    CosmeticStyle.Toxic -> Icons.Filled.AutoAwesome
    CosmeticStyle.Gold -> Icons.Filled.WorkspacePremium
    CosmeticStyle.Cosmic, CosmeticStyle.Rainbow -> Icons.Filled.Diamond
    else -> null
}

/** Готовая аватарка из лавки: тематический знак или фирменный енот на переливающемся фоне. */
@Composable
fun PresetAvatar(item: ShopItem, modifier: Modifier = Modifier) {
    val colors = styleColors(item.style)
    val shift = shimmerShift(animated(item.style), 5000)
    val glyph = avatarGlyph(item.style)
    Box(
        modifier.background(movingBrush(colors, shift, 600f)),
        contentAlignment = Alignment.Center,
    ) {
        if (glyph == null) {
            Image(
                painterResource(R.drawable.ic_launcher_foreground), item.name,
                modifier = Modifier.fillMaxSize().graphicsLayer {
                    scaleX = 1.45f
                    scaleY = 1.45f
                },
            )
        } else {
            Icon(
                glyph, item.name, tint = Color.White.copy(alpha = 0.95f),
                modifier = Modifier.fillMaxSize(0.54f).graphicsLayer { shadowElevation = 0f },
            )
        }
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
                .background(Brush.radialGradient(listOf(Color(0xFFF1ECFF), Color(0xFFBCA9F5), Color(0xFF6D5BD0))))
                .border(size * 0.05f, Brush.linearGradient(listOf(Color(0xFFE7E0FF), Color(0xFF4B3C8F))), CircleShape),
        )
        Box(
            Modifier
                .size(size * 0.78f)
                .clip(CircleShape)
                .background(Brush.verticalGradient(listOf(Color(0xFF342F45), Color(0xFF1C1A26))))
                .border(size * 0.025f, Color(0xFF5B4CA0), CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Image(
                painterResource(R.drawable.ic_launcher_foreground), "Монетка",
                modifier = Modifier.requiredSize(size * 1.2f).offset(y = if (amount != null) -size * 0.08f else 0.dp),
            )
            if (amount != null) {
                Text(
                    (if (plus) "+" else "") + formatCoins(amount),
                    color = Color(0xFFE3DAFF),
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
                            .then(if (selected) Modifier.background(Brush.linearGradient(listOf(C.Accent, Color(0xFFA78BFA)))) else Modifier)
                            .clickable { tab = k },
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
            val rare = animated(p.style)
            val rareTint = styleColors(p.style)[styleColors(p.style).size / 2]
            Row(
                Modifier
                    .padding(horizontal = 16.dp, vertical = 4.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(16.dp))
                    .background(
                        when {
                            active -> Brush.linearGradient(listOf(C.SurfaceHigh, C.SurfaceHigh))
                            rare -> Brush.linearGradient(listOf(rareTint.copy(alpha = 0.12f), C.Surface))
                            else -> Brush.linearGradient(listOf(C.Surface, C.Surface))
                        },
                    )
                    .then(
                        when {
                            active -> Modifier.border(1.dp, C.Accent.copy(alpha = 0.6f), RoundedCornerShape(16.dp))
                            rare -> Modifier.border(1.dp, rareTint.copy(alpha = 0.4f), RoundedCornerShape(16.dp))
                            else -> Modifier
                        },
                    )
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
                            p.special == "tg" -> "За подписку на Telegram-канал"
                            p.special == "old" -> "Первым 100 пользователям"
                            p.special == "grandpa" -> "Первым 1000 пользователям"
                            p.special == "drunk" -> "Особый именной титул"
                            p.special != null -> "Особый титул"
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
