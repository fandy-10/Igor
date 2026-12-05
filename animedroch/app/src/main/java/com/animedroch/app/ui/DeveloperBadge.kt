package com.animedroch.app.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Code
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.TileMode
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val GreenShades = listOf(
    Color(0xFF0F9D58),
    Color(0xFF34D399),
    Color(0xFFB9FBC0),
    Color(0xFF34D399),
    Color(0xFF0F9D58),
)

/** Название значка по коду из user_data.badge. */
fun badgeTitle(badge: String?): String? = when (badge) {
    "developer" -> "Разработчик"
    else -> null
}

/** Значок аккаунта: переливающийся зелёным «Разработчик». Для других кодов не показывается. */
@Composable
fun AccountBadge(badge: String?, modifier: Modifier = Modifier, fontSize: TextUnit = 13.sp) {
    val title = badgeTitle(badge) ?: return
    val transition = rememberInfiniteTransition(label = "badge")
    val shift by transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(2400, easing = LinearEasing), RepeatMode.Restart),
        label = "shift",
    )
    val glow by transition.animateFloat(
        initialValue = 0.35f,
        targetValue = 0.8f,
        animationSpec = infiniteRepeatable(tween(1200), RepeatMode.Reverse),
        label = "glow",
    )
    val span = 320f
    val start = -span + shift * span * 2f
    val brush = Brush.linearGradient(GreenShades, start = Offset(start, 0f), end = Offset(start + span, span / 4f), tileMode = TileMode.Mirror)
    val shape = RoundedCornerShape(50)
    Row(
        modifier
            .clip(shape)
            .background(Color(0xFF0B2A1C))
            .border(1.5.dp, brush, shape)
            .padding(horizontal = 12.dp, vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Code, null, tint = Color(0xFF34D399).copy(alpha = 0.6f + glow / 2.5f), modifier = Modifier.size((fontSize.value + 3).dp))
        Spacer(Modifier.width(6.dp))
        Text(title, style = TextStyle(brush = brush, fontSize = fontSize, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.6.sp))
    }
}
