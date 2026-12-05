package com.animedroch.app.ui

import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.SystemUpdate
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.animedroch.app.data.Account
import com.animedroch.app.data.Game
import com.animedroch.app.data.Perks
import com.animedroch.app.data.Updates
import kotlinx.coroutines.launch

private val TgBlue = Color(0xFF2AABEE)

/** Переливающийся сине-фиолетовый свет премиума. */
val PremiumColors = listOf(Color(0xFF6D5BFF), Color(0xFF8B5CF6), Color(0xFF38BDF8), Color(0xFF6D5BFF))

/** Значок «Премиум» — минималистичный, с сине-фиолетовым переливом. */
@Composable
fun PremiumBadge(modifier: Modifier = Modifier, fontSize: TextUnit = 11.sp) {
    val shift = shimmerShift(true, 3400)
    Row(
        modifier.clip(RoundedCornerShape(50))
            .border(1.dp, movingBrush(PremiumColors, shift, 150f), RoundedCornerShape(50))
            .background(Color(0x1A6D5BFF))
            .padding(horizontal = 9.dp, vertical = 3.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(Icons.Filled.Bolt, null, tint = Color(0xFF9FB4FF), modifier = Modifier.size(fontSize.value.dp + 2.dp))
        Spacer(Modifier.width(3.dp))
        Text("PREMIUM", color = Color(0xFFCBD6FF), fontSize = fontSize, fontWeight = FontWeight.ExtraBold, letterSpacing = 0.5.sp)
    }
}

/** Окно награды за Telegram-канал: открыть канал → забрать титул «Ящик пандоры» и 10 дней премиума. */
@Composable
fun TelegramRewardDialog(onDismiss: () -> Unit, onLogin: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var opened by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    Dialog(onDismissRequest = onDismiss) {
        Column(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(C.Surface).padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box(Modifier.size(64.dp).clip(CircleShape).background(TgBlue), contentAlignment = Alignment.Center) {
                Icon(Icons.AutoMirrored.Filled.Send, null, tint = Color.White, modifier = Modifier.size(30.dp))
            }
            Spacer(Modifier.height(12.dp))
            Text("Наш Telegram-канал", color = C.Text, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(4.dp))
            Text("Новости, обновления и APK первыми", color = C.TextMuted, fontSize = 13.sp, textAlign = TextAlign.Center)
            Spacer(Modifier.height(14.dp))
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.SurfaceHigh).padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text("Награда за подписку", color = C.TextDim, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                Game.ITEMS.firstOrNull { it.special == "tg" }?.let { TitleChip(it, fontSize = 13.sp) }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    PremiumBadge()
                    Spacer(Modifier.width(8.dp))
                    Text("${Perks.TG_PREMIUM_DAYS} дней: опыт ×1.5, награда дня ×2", color = C.TextDim, fontSize = 12.sp)
                }
            }
            Spacer(Modifier.height(16.dp))
            when {
                !Account.loggedIn -> PrimaryButton("Войти, чтобы получить", null, onClick = { onDismiss(); onLogin() }, modifier = Modifier.fillMaxWidth())
                Perks.tgClaimed -> {
                    Text("Награда уже получена ✓", color = C.Accent, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(10.dp))
                    SecondaryButton("Открыть канал", null, onClick = { openTelegram(context) }, modifier = Modifier.fillMaxWidth())
                }
                else -> {
                    Box(
                        Modifier.fillMaxWidth().height(48.dp).clip(RoundedCornerShape(14.dp)).background(TgBlue)
                            .clickable { opened = true; openTelegram(context) },
                        contentAlignment = Alignment.Center,
                    ) { Text("1. Подписаться на канал", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold) }
                    Spacer(Modifier.height(8.dp))
                    PrimaryButton(
                        if (busy) "Проверяем…" else "2. Я подписался — забрать",
                        null,
                        onClick = {
                            if (!opened) {
                                Toast.makeText(context, "Сначала открой канал и подпишись", Toast.LENGTH_SHORT).show()
                            } else if (!busy) {
                                busy = true
                                scope.launch {
                                    val msg = Perks.claimTelegram()
                                    busy = false
                                    Toast.makeText(context, msg, Toast.LENGTH_LONG).show()
                                }
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
        }
    }
}

/** Окно «Вышло обновление» со ссылкой на канал. */
@Composable
fun UpdateDialog(version: String) {
    val context = LocalContext.current
    Dialog(onDismissRequest = { Updates.dismiss() }) {
        Column(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(C.Surface)
                .border(1.dp, C.Accent.copy(alpha = 0.35f), RoundedCornerShape(24.dp)).padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box(
                Modifier.size(64.dp).clip(CircleShape).background(Brush.linearGradient(listOf(C.Accent, Color(0xFFB45CF0)))),
                contentAlignment = Alignment.Center,
            ) { Icon(Icons.Filled.SystemUpdate, null, tint = Color.White, modifier = Modifier.size(30.dp)) }
            Spacer(Modifier.height(12.dp))
            Text("Вышло обновление $version", color = C.Text, fontSize = 20.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
            Spacer(Modifier.height(6.dp))
            Text("Что нового и свежий APK — в нашем Telegram-канале", color = C.TextDim, fontSize = 14.sp, textAlign = TextAlign.Center)
            Spacer(Modifier.height(16.dp))
            Box(
                Modifier.fillMaxWidth().height(48.dp).clip(RoundedCornerShape(14.dp)).background(TgBlue)
                    .clickable { Updates.dismiss(); openTelegram(context) },
                contentAlignment = Alignment.Center,
            ) { Text("Открыть канал", color = Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold) }
            Spacer(Modifier.height(8.dp))
            Text(
                "Позже", color = C.TextMuted, fontSize = 14.sp,
                modifier = Modifier.clip(RoundedCornerShape(10.dp)).clickable { Updates.dismiss() }.padding(horizontal = 16.dp, vertical = 8.dp),
            )
        }
    }
}
