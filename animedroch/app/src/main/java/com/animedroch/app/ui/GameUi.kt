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
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.CardGiftcard
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.EmojiEvents
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.MilitaryTech
import androidx.compose.material.icons.filled.Paid
import androidx.compose.material.icons.filled.Storefront
import androidx.compose.material.icons.automirrored.filled.TrendingUp
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.TileMode
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Achievement
import com.animedroch.app.data.Game
import com.animedroch.app.data.GameEvent
import com.animedroch.app.data.Prefix
import com.animedroch.app.data.PrefixStyle
import kotlinx.coroutines.delay

val TokenGold = Color(0xFFF2C14E)

private fun styleColors(style: PrefixStyle): List<Color> = when (style) {
    PrefixStyle.Plain -> listOf(Color(0xFFA3A3AD), Color(0xFFD4D4DC))
    PrefixStyle.Blue -> listOf(Color(0xFF60A5FA), Color(0xFF93C5FD))
    PrefixStyle.Pink -> listOf(Color(0xFFF2638F), Color(0xFFFFA3C2))
    PrefixStyle.Mint -> listOf(Color(0xFF34D399), Color(0xFFA7F3D0))
    PrefixStyle.Purple -> listOf(Color(0xFFA78BFA), Color(0xFFE9D5FF))
    PrefixStyle.Fire -> listOf(Color(0xFFEF4444), Color(0xFFF97316), Color(0xFFFACC15), Color(0xFFF97316), Color(0xFFEF4444))
    PrefixStyle.Ice -> listOf(Color(0xFF38BDF8), Color(0xFFE0F2FE), Color(0xFF7DD3FC), Color(0xFFE0F2FE), Color(0xFF38BDF8))
    PrefixStyle.Toxic -> listOf(Color(0xFF84CC16), Color(0xFFD9F99D), Color(0xFF22C55E), Color(0xFFD9F99D), Color(0xFF84CC16))
    PrefixStyle.Gold -> listOf(Color(0xFFB8860B), Color(0xFFFFE08A), Color(0xFFF2C14E), Color(0xFFFFF4CC), Color(0xFFB8860B))
    PrefixStyle.Rainbow -> listOf(
        Color(0xFFF87171), Color(0xFFFBBF24), Color(0xFF4ADE80), Color(0xFF60A5FA), Color(0xFFA78BFA), Color(0xFFF472B6), Color(0xFFF87171),
    )
    PrefixStyle.Cosmic -> listOf(Color(0xFF6366F1), Color(0xFFC084FC), Color(0xFF22D3EE), Color(0xFFF0ABFC), Color(0xFF6366F1))
}

private fun animated(style: PrefixStyle) = style.ordinal >= PrefixStyle.Fire.ordinal

/** Префикс перед никнеймом: цветная плашка, у редких — переливается. */
@Composable
fun PrefixChip(prefix: Prefix, modifier: Modifier = Modifier, fontSize: TextUnit = 12.sp) {
    val colors = styleColors(prefix.style)
    val shift = if (animated(prefix.style)) {
        val t = rememberInfiniteTransition(label = "prefix")
        val v by t.animateFloat(0f, 1f, infiniteRepeatable(tween(2600, easing = LinearEasing), RepeatMode.Restart), label = "shift")
        v
    } else 0f
    val span = 300f
    val start = -span + shift * span * 2f
    val brush = Brush.linearGradient(colors, start = Offset(start, 0f), end = Offset(start + span, span / 5f), tileMode = TileMode.Mirror)
    val shape = RoundedCornerShape(50)
    Box(
        modifier
            .clip(shape)
            .background(colors.first().copy(alpha = 0.14f))
            .border(1.2.dp, brush, shape)
            .padding(horizontal = 11.dp, vertical = 4.dp),
    ) {
        Text(prefix.title, style = TextStyle(brush = brush, fontSize = fontSize, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.4.sp))
    }
}

/** Токены: золотая монета и число. */
@Composable
fun TokenAmount(amount: Int, modifier: Modifier = Modifier, fontSize: TextUnit = 14.sp) {
    Row(modifier, verticalAlignment = Alignment.CenterVertically) {
        Icon(Icons.Filled.Paid, "Токены", tint = TokenGold, modifier = Modifier.size((fontSize.value + 4).dp))
        Spacer(Modifier.width(4.dp))
        Text(formatTokens(amount), color = TokenGold, fontSize = fontSize, fontWeight = FontWeight.ExtraBold)
    }
}

fun formatTokens(n: Int): String = "%,d".format(n).replace(',', ' ')

/** Карточка уровня в Профиле: уровень, звание, опыт, токены, ежедневная награда, магазин и достижения. */
@Composable
fun LevelCard(onShop: () -> Unit, onAchievements: () -> Unit, modifier: Modifier = Modifier) {
    val level = Game.level
    val inLevel = Game.levelXp
    val need = Game.xpToNext(level)
    val fraction by animateFloatAsState((inLevel.toFloat() / need).coerceIn(0f, 1f), tween(600), label = "xp")
    Column(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(20.dp))
            .background(Brush.linearGradient(listOf(Color(0xFF2A1621), C.Surface, Color(0xFF16182A))))
            .border(1.dp, C.Stroke, RoundedCornerShape(20.dp))
            .padding(16.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier.size(54.dp).clip(CircleShape).background(Brush.linearGradient(listOf(C.Accent, Color(0xFF8B5CF6)))),
                contentAlignment = Alignment.Center,
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text("$level", color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Black, lineHeight = 20.sp)
                    Text("LVL", color = Color.White.copy(alpha = 0.8f), fontSize = 9.sp, fontWeight = FontWeight.Bold, lineHeight = 9.sp)
                }
            }
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text(Game.rank(level), color = C.Text, fontSize = 17.sp, fontWeight = FontWeight.ExtraBold)
                Text("$inLevel / $need XP до ${level + 1} уровня", color = C.TextDim, fontSize = 12.sp)
            }
            TokenAmount(Game.tokens, fontSize = 16.sp)
        }
        Spacer(Modifier.height(12.dp))
        Box(Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)).background(C.Stroke)) {
            Box(
                Modifier.fillMaxHeight().fillMaxWidth(fraction).clip(RoundedCornerShape(4.dp))
                    .background(Brush.horizontalGradient(listOf(C.Accent, Color(0xFFA78BFA)))),
            )
        }
        Spacer(Modifier.height(14.dp))
        if (Game.dailyAvailable) {
            val reward = Game.nextDailyReward()
            PrimaryButton(
                "Забрать ежедневную награду · +$reward", Icons.Filled.CardGiftcard,
                onClick = { Game.claimDaily() },
                modifier = Modifier.fillMaxWidth(),
                color = TokenGold, contentColor = Color(0xFF2B1D00),
            )
        } else {
            Text(
                "Ежедневная награда получена · серия ${Game.dailyStreak} дн. Возвращайся завтра!",
                color = C.TextMuted, fontSize = 12.sp, modifier = Modifier.fillMaxWidth(),
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            SecondaryButton("Префиксы", Icons.Filled.Storefront, onClick = onShop, modifier = Modifier.weight(1f))
            SecondaryButton(
                "Достижения ${Game.achievements.size}/${Game.ACHIEVEMENTS.size}", Icons.Filled.EmojiEvents,
                onClick = onAchievements, modifier = Modifier.weight(1f), iconTint = TokenGold,
            )
        }
        Text(
            "Опыт — за просмотр серий, токены — за серии, уровни, достижения и ежедневные награды",
            color = C.TextMuted, fontSize = 11.sp, modifier = Modifier.padding(top = 10.dp),
        )
    }
}

// ---------- Магазин префиксов ----------

@Composable
fun ShopScreen(onClose: () -> Unit) {
    val context = LocalContext.current
    BackHandler { onClose() }
    OverlayPage("Префиксы", "Покупай за токены или открывай достижениями", onClose, trailing = { TokenAmount(Game.tokens, fontSize = 16.sp) }) {
        item {
            Row(
                Modifier.padding(horizontal = 16.dp, vertical = 4.dp).fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface)
                    .clickable { Game.equip(null) }.padding(14.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text("Без префикса", color = C.Text, fontSize = 15.sp, modifier = Modifier.weight(1f))
                if (Game.activePrefix == null) Icon(Icons.Filled.CheckCircle, null, tint = C.Accent)
            }
        }
        items(Game.PREFIXES, key = { it.id }) { p ->
            val owned = p.id in Game.owned
            val active = Game.activePrefix == p.id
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
                Column(Modifier.weight(1f)) {
                    PrefixChip(p, fontSize = 14.sp)
                    Spacer(Modifier.height(6.dp))
                    Text(
                        when {
                            owned -> if (active) "Надет" else "Куплен"
                            achievement != null -> "Достижение «${achievement.title}»"
                            Game.level < p.minLevel -> "С ${p.minLevel} уровня"
                            else -> "Доступен"
                        },
                        color = C.TextMuted, fontSize = 12.sp,
                    )
                }
                when {
                    active -> Icon(Icons.Filled.CheckCircle, "Надет", tint = C.Accent)
                    owned -> SmallAction("Надеть", C.Accent) { Game.equip(p.id) }
                    achievement != null -> Icon(Icons.Filled.Lock, null, tint = C.TextMuted)
                    else -> {
                        val canBuy = Game.level >= p.minLevel && Game.tokens >= p.price
                        Row(
                            Modifier.clip(RoundedCornerShape(50)).background(if (canBuy) TokenGold else C.SurfaceHigh).clickable {
                                when (val r = Game.buy(p.id)) {
                                    Game.BuyResult.Ok -> Unit
                                    is Game.BuyResult.Fail -> Toast.makeText(context, r.reason, Toast.LENGTH_SHORT).show()
                                }
                            }.padding(horizontal = 12.dp, vertical = 7.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            if (Game.level < p.minLevel) Icon(Icons.Filled.Lock, null, tint = C.TextMuted, modifier = Modifier.size(14.dp).padding(end = 2.dp))
                            Icon(Icons.Filled.Paid, null, tint = if (canBuy) Color(0xFF2B1D00) else TokenGold, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(4.dp))
                            Text(formatTokens(p.price), color = if (canBuy) Color(0xFF2B1D00) else C.TextDim, fontSize = 13.sp, fontWeight = FontWeight.Bold)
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
    val done = Game.ACHIEVEMENTS.count { it.id in Game.achievements }
    OverlayPage("Достижения", "Открыто $done из ${Game.ACHIEVEMENTS.size}", onClose, trailing = { TokenAmount(Game.tokens, fontSize = 16.sp) }) {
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
            Modifier.size(46.dp).clip(CircleShape).background(if (unlocked) TokenGold.copy(alpha = 0.2f) else C.SurfaceHigh),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                if (unlocked) Icons.Filled.EmojiEvents else Icons.Filled.MilitaryTech, null,
                tint = if (unlocked) TokenGold else C.TextMuted, modifier = Modifier.size(24.dp),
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
            Game.PREFIXES.firstOrNull { it.achievement == a.id }?.let { p ->
                Spacer(Modifier.height(6.dp))
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Префикс ", color = C.TextMuted, fontSize = 11.sp)
                    PrefixChip(p, fontSize = 10.sp)
                }
            }
        }
        Spacer(Modifier.width(8.dp))
        if (unlocked) Icon(Icons.Filled.CheckCircle, "Получено", tint = TokenGold)
        else TokenAmount(a.reward, fontSize = 13.sp)
    }
}

/** Полноэкранная страница поверх приложения: шапка с «назад» и список. */
@Composable
private fun OverlayPage(
    title: String,
    subtitle: String,
    onClose: () -> Unit,
    trailing: @Composable () -> Unit = {},
    content: androidx.compose.foundation.lazy.LazyListScope.() -> Unit,
) {
    Box(
        Modifier.fillMaxSize().background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
    ) {
        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 32.dp)) {
            item {
                Row(
                    Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", onClose)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text(title, color = C.Text, fontSize = 22.sp, fontWeight = FontWeight.ExtraBold)
                        Text(subtitle, color = C.TextMuted, fontSize = 12.sp)
                    }
                    trailing()
                }
            }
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
            delay(3200)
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
            GameEvent.Kind.Achievement -> Icons.Filled.EmojiEvents to TokenGold
            GameEvent.Kind.Reward -> Icons.Filled.Paid to TokenGold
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
                .padding(14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(Modifier.size(42.dp).clip(CircleShape).background(tint.copy(alpha = 0.18f)), contentAlignment = Alignment.Center) {
                Icon(icon, null, tint = tint, modifier = Modifier.size(24.dp))
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(e.title, color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.ExtraBold)
                Text(e.text, color = C.TextDim, fontSize = 13.sp)
            }
        }
    }
}
