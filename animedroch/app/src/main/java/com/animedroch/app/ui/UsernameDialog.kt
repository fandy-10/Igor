package com.animedroch.app.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.DialogProperties
import com.animedroch.app.data.Account
import com.animedroch.app.data.CloudSync
import kotlinx.coroutines.launch

/**
 * Выбор юзернейма (уникальный логин, задаётся один раз). Показывается после входа через Google
 * и для старых аккаунтов — закрыть окно без юзернейма можно только выходом из аккаунта.
 */
@Composable
fun UsernameDialog(onDismiss: () -> Unit) {
    val scope = rememberCoroutineScope()
    var name by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }

    fun save() {
        if (busy) return
        error = Account.usernameProblem(name)
        if (error != null) return
        busy = true
        scope.launch {
            try {
                CloudSync.setUsername(name)
                CloudSync.syncNow()
                onDismiss()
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

    AlertDialog(
        onDismissRequest = {},
        properties = DialogProperties(dismissOnBackPress = false, dismissOnClickOutside = false),
        containerColor = C.Surface,
        title = { Text("Придумайте юзернейм", color = C.Text, fontWeight = FontWeight.Bold) },
        text = {
            Column {
                Text(
                    "Юзернейм — уникальный логин: по нему тебя найдут друзья и по нему можно входить вместо почты. " +
                        "От ${Account.USER_MIN} до ${Account.USER_MAX} символов: латинские буквы, цифры, _ и . — потом его не поменять.",
                    color = C.TextDim, fontSize = 13.sp,
                )
                Spacer(Modifier.height(12.dp))
                OutlinedTextField(
                    name, { name = it.trim().take(Account.USER_MAX); error = null },
                    label = { Text("Юзернейм") }, singleLine = true,
                    prefix = { Text("@", color = C.TextMuted) },
                    isError = error != null,
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedBorderColor = C.Accent,
                        unfocusedBorderColor = C.Stroke,
                        focusedLabelColor = C.Accent,
                        cursorColor = C.Accent,
                        focusedTextColor = C.Text,
                        unfocusedTextColor = C.Text,
                    ),
                )
                error?.let { Text(it, color = Color(0xFFF87171), fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp)) }
            }
        },
        confirmButton = {
            if (busy) {
                CircularProgressIndicator(color = C.Accent, strokeWidth = 3.dp, modifier = Modifier.size(24.dp))
            } else {
                TextButton(onClick = { save() }) { Text("Сохранить", color = C.Accent, fontWeight = FontWeight.Bold) }
            }
        },
        dismissButton = {
            TextButton(
                enabled = !busy,
                onClick = {
                    scope.launch { CloudSync.signOut() }
                    onDismiss()
                },
            ) { Text("Выйти из аккаунта", color = C.TextDim) }
        },
    )
}
