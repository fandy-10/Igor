package com.animedroch.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Account
import com.animedroch.app.data.CloudSync
import kotlinx.coroutines.launch

/** Вход и регистрация в аккаунте Animedroch. */
@Composable
fun AccountScreen(onClose: () -> Unit) {
    val scope = rememberCoroutineScope()
    var register by rememberSaveable { mutableStateOf(false) }
    var username by rememberSaveable { mutableStateOf("") }
    var email by rememberSaveable { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var password2 by remember { mutableStateOf("") }
    var showPassword by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var info by remember { mutableStateOf<String?>(null) }

    BackHandler(enabled = !busy) { onClose() }

    // Вход через Google завершается в MainActivity (возврат из браузера) — закрываем экран,
    // когда вошли в новый аккаунт (при «Добавить аккаунт» текущий уже есть).
    val context = androidx.compose.ui.platform.LocalContext.current
    val startId = remember { Account.user?.id }
    androidx.compose.runtime.LaunchedEffect(Account.user?.id) {
        val id = Account.user?.id
        if (id != null && id != startId) onClose()
    }

    fun google() {
        if (busy) return
        error = null
        info = null
        try {
            val url = Account.googleSignInUrl()
            // Текущий аккаунт (если добавляем ещё один) — сначала сохраняем его данные.
            if (Account.loggedIn) scope.launch { runCatching { CloudSync.pushNow() } }
            context.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url)))
        } catch (e: Account.AuthException) {
            error = e.message
        } catch (_: android.content.ActivityNotFoundException) {
            error = "Не найден браузер для входа через Google"
        }
    }

    fun validate(): String? {
        val mail = email.trim()
        if (register) {
            Account.usernameProblem(username)?.let { return it }
            if (!android.util.Patterns.EMAIL_ADDRESS.matcher(mail).matches()) return "Введите корректную почту"
        } else if ('@' in mail) {
            if (!android.util.Patterns.EMAIL_ADDRESS.matcher(mail).matches()) return "Введите корректную почту"
        } else {
            Account.usernameProblem(mail)?.let { return "Введите почту или юзернейм" }
        }
        if (password.length < 6) return "Пароль — минимум 6 символов"
        if (register && password != password2) return "Пароли не совпадают"
        return null
    }

    fun submit() {
        if (busy) return
        error = validate()
        info = null
        if (error != null) return
        busy = true
        scope.launch {
            try {
                val previous = Account.user?.id
                if (previous != null) runCatching { CloudSync.pushNow() }
                if (register) {
                    when (val r = Account.signUp(email, username, password)) {
                        Account.SignUpResult.LoggedIn -> {
                            CloudSync.afterLogin(previous)
                            onClose()
                        }
                        is Account.SignUpResult.ConfirmEmail -> {
                            info = "Мы отправили письмо на ${r.email}. Перейдите по ссылке из письма, затем войдите."
                            register = false
                            password2 = ""
                        }
                    }
                } else {
                    Account.signIn(email, password)
                    CloudSync.afterLogin(previous)
                    onClose()
                }
            } catch (e: kotlinx.coroutines.CancellationException) {
                throw e
            } catch (e: Account.AuthException) {
                error = e.message
            } catch (_: Exception) {
                error = "Не удалось связаться с сервером. Проверьте интернет."
            } finally {
                busy = false
            }
        }
    }

    val fieldColors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = C.Accent,
        unfocusedBorderColor = C.Stroke,
        focusedLabelColor = C.Accent,
        unfocusedLabelColor = C.TextMuted,
        cursorColor = C.Accent,
        focusedTextColor = C.Text,
        unfocusedTextColor = C.Text,
    )

    Box(
        Modifier
            .fillMaxSize()
            .background(C.Bg)
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
    ) {
        Column(
            Modifier
                .fillMaxSize()
                .statusBarsPadding()
                .navigationBarsPadding()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp),
        ) {
            Row(Modifier.padding(vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                IconCircleButton(Icons.AutoMirrored.Filled.ArrowBack, "Назад", { if (!busy) onClose() })
            }
            Spacer(Modifier.height(12.dp))
            Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { RaccoonEmblem(88.dp) }
            Spacer(Modifier.height(14.dp))
            Text(
                if (register) "Создать аккаунт" else "Вход в аккаунт",
                color = C.Text, fontSize = 26.sp, fontWeight = FontWeight.ExtraBold,
                modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Center,
            )
            Text(
                if (Account.loggedIn) "Добавь ещё один аккаунт — переключаться можно в «Меню»"
                else "Аккаунт нужен, чтобы смотреть аниме, получать уровни, монетки и титулы, добавлять друзей",
                color = C.TextDim, fontSize = 13.sp, textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(top = 6.dp, start = 8.dp, end = 8.dp),
            )
            Spacer(Modifier.height(20.dp))

            // Переключатель «Вход / Регистрация»
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(C.Surface).padding(4.dp),
                horizontalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                listOf(false to "Вход", true to "Регистрация").forEach { (isReg, label) ->
                    val selected = register == isReg
                    Box(
                        Modifier
                            .weight(1f)
                            .height(40.dp)
                            .clip(RoundedCornerShape(11.dp))
                            .background(if (selected) C.Accent else Color.Transparent)
                            .clickable(enabled = !busy) { register = isReg; error = null; info = null },
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(label, color = if (selected) Color.White else C.TextDim, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
            Spacer(Modifier.height(16.dp))

            if (!Account.configured) {
                Text(
                    "Сервер аккаунтов не подключён в этой сборке. Добавьте секреты SUPABASE_URL и SUPABASE_ANON_KEY в GitHub и пересоберите APK.",
                    color = C.Gold, fontSize = 13.sp,
                    modifier = Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(C.Surface).padding(12.dp),
                )
                Spacer(Modifier.height(12.dp))
            }

            if (register) {
                OutlinedTextField(
                    username, { username = it.trim().take(Account.USER_MAX) },
                    label = { Text("Юзернейм") }, singleLine = true, colors = fieldColors,
                    prefix = { Text("@", color = C.TextMuted) },
                    supportingText = {
                        Text("Логин для входа и поиска друзей: от ${Account.USER_MIN} символов, латиница, цифры, _ и .  Ник выдадим случайный — сменишь в профиле", color = C.TextMuted, fontSize = 11.sp)
                    },
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next),
                    modifier = Modifier.fillMaxWidth(),
                )
                Spacer(Modifier.height(10.dp))
            }
            OutlinedTextField(
                email, { email = it.trim().take(120) },
                label = { Text(if (register) "Почта" else "Почта или юзернейм") }, singleLine = true, colors = fieldColors,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next),
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(Modifier.height(10.dp))
            OutlinedTextField(
                password, { password = it.take(72) },
                label = { Text("Пароль") }, singleLine = true, colors = fieldColors,
                visualTransformation = if (showPassword) VisualTransformation.None else PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = if (register) ImeAction.Next else ImeAction.Done),
                trailingIcon = {
                    IconButton(onClick = { showPassword = !showPassword }) {
                        Icon(
                            if (showPassword) Icons.Filled.VisibilityOff else Icons.Filled.Visibility,
                            if (showPassword) "Скрыть пароль" else "Показать пароль",
                            tint = C.TextMuted,
                        )
                    }
                },
                modifier = Modifier.fillMaxWidth(),
            )
            if (register) {
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    password2, { password2 = it.take(72) },
                    label = { Text("Повторите пароль") }, singleLine = true, colors = fieldColors,
                    visualTransformation = if (showPassword) VisualTransformation.None else PasswordVisualTransformation(),
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
                    modifier = Modifier.fillMaxWidth(),
                )
            }

            (error ?: Account.oauthError)?.let {
                Text(it, color = Color(0xFFF87171), fontSize = 13.sp, modifier = Modifier.padding(top = 12.dp))
            }
            info?.let {
                Text(it, color = Color(0xFF4ADE80), fontSize = 13.sp, modifier = Modifier.padding(top = 12.dp))
            }
            Spacer(Modifier.height(18.dp))

            if (busy) {
                Box(Modifier.fillMaxWidth().height(48.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator(color = C.Accent, strokeWidth = 3.dp, modifier = Modifier.size(28.dp))
                }
            } else {
                PrimaryButton(
                    if (register) "Создать аккаунт" else "Войти", null,
                    onClick = { submit() },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            Spacer(Modifier.height(14.dp))
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.weight(1f).height(1.dp).background(C.Stroke))
                Text("или", color = C.TextMuted, fontSize = 12.sp, modifier = Modifier.padding(horizontal = 12.dp))
                Box(Modifier.weight(1f).height(1.dp).background(C.Stroke))
            }
            Spacer(Modifier.height(14.dp))
            GoogleButton(enabled = !busy, onClick = { google() })
            Spacer(Modifier.height(12.dp))
            Text(
                if (register) "Уже есть аккаунт? Войти" else "Нет аккаунта? Зарегистрироваться",
                color = C.Accent, fontSize = 14.sp, fontWeight = FontWeight.SemiBold,
                textAlign = TextAlign.Center,
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(10.dp))
                    .clickable(enabled = !busy) { register = !register; error = null; info = null }
                    .padding(vertical = 10.dp),
            )
            Spacer(Modifier.height(24.dp))
        }
    }
}

/** Кнопка «Войти через Google»: белая, с синей буквой G. */
@Composable
private fun GoogleButton(enabled: Boolean, onClick: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .height(48.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(Color.White)
            .clickable(enabled = enabled, onClick = onClick),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        Text("G", color = Color(0xFF4285F4), fontSize = 20.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.size(10.dp))
        Text("Войти через Google", color = Color(0xFF1F1F1F), fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
    }
}
