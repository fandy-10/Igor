package com.animedroch.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBackIos
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.CollectionsBookmark
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.AnimeCollection

private val ColAccent = Color(0xFFA78BFA)

/** Карточка подборки в списке: мини-коллаж обложек, имя и количество. */
@Composable
fun CollectionRow(c: AnimeCollection, onOpen: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(Brush.linearGradient(listOf(ColAccent.copy(alpha = 0.12f), C.Surface)))
            .border(1.dp, ColAccent.copy(alpha = 0.28f), RoundedCornerShape(16.dp))
            .clickable(onClick = onOpen)
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Collage(c)
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text(c.name, color = C.Text, fontSize = 16.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Spacer(Modifier.height(2.dp))
            Text(countWord(c.items.size), color = C.TextMuted, fontSize = 12.sp)
        }
        Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = C.TextMuted)
    }
}

@Composable
private fun Collage(c: AnimeCollection) {
    Box(Modifier.size(width = 72.dp, height = 72.dp).clip(RoundedCornerShape(12.dp)).background(C.SurfaceHigh)) {
        val posters = c.items.take(4)
        if (posters.isEmpty()) {
            Icon(Icons.Filled.CollectionsBookmark, null, tint = C.TextMuted, modifier = Modifier.size(28.dp).align(Alignment.Center))
        } else if (posters.size == 1) {
            AnimePoster(posters[0], Modifier.fillMaxWidth().height(72.dp), corner = 12.dp)
        } else {
            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                for (rowStart in listOf(0, 2)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                        for (j in rowStart until rowStart + 2) {
                            val a = posters.getOrNull(j)
                            if (a != null) AnimePoster(a, Modifier.size(35.dp), corner = 0.dp)
                            else Box(Modifier.size(35.dp).background(C.Surface))
                        }
                    }
                }
            }
        }
    }
}

/** Плитка «Создать подборку». */
@Composable
fun CreateCollectionTile(onClick: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .border(1.dp, ColAccent.copy(alpha = 0.5f), RoundedCornerShape(16.dp))
            .clickable(onClick = onClick)
            .padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(40.dp).clip(RoundedCornerShape(13.dp)).background(ColAccent.copy(alpha = 0.18f)), contentAlignment = Alignment.Center) {
            Icon(Icons.Filled.Add, null, tint = ColAccent, modifier = Modifier.size(22.dp))
        }
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text("Создать подборку", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.Bold)
            Text("Свой тематический список аниме", color = C.TextMuted, fontSize = 12.sp)
        }
    }
}

/** Шапка открытой подборки: назад, имя, переименовать, удалить. */
@Composable
fun CollectionHeader(name: String, count: Int, onBack: () -> Unit, onRename: () -> Unit, onDelete: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().padding(top = 4.dp, bottom = 2.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(34.dp).clip(RoundedCornerShape(11.dp)).background(C.Surface).clickable(onClick = onBack), contentAlignment = Alignment.Center) {
            Icon(Icons.AutoMirrored.Filled.ArrowBackIos, "Назад", tint = C.Text, modifier = Modifier.size(15.dp))
        }
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text(name, color = C.Text, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(countWord(count), color = C.TextMuted, fontSize = 12.sp)
        }
        Box(Modifier.size(34.dp).clip(RoundedCornerShape(11.dp)).background(C.Surface).clickable(onClick = onRename), contentAlignment = Alignment.Center) {
            Icon(Icons.Filled.Edit, "Переименовать", tint = C.TextDim, modifier = Modifier.size(17.dp))
        }
        Spacer(Modifier.width(8.dp))
        Box(Modifier.size(34.dp).clip(RoundedCornerShape(11.dp)).background(C.Surface).clickable(onClick = onDelete), contentAlignment = Alignment.Center) {
            Icon(Icons.Filled.Delete, "Удалить", tint = Color(0xFFF87171), modifier = Modifier.size(17.dp))
        }
    }
}

@Composable
fun CreateCollectionDialog(onDismiss: () -> Unit, onConfirm: (String) -> Unit) =
    CollectionNameDialog("Новая подборка", "", onDismiss, onConfirm)

@Composable
fun RenameCollectionDialog(current: String, onDismiss: () -> Unit, onConfirm: (String) -> Unit) =
    CollectionNameDialog("Переименовать подборку", current, onDismiss, onConfirm)

@Composable
private fun CollectionNameDialog(title: String, initial: String, onDismiss: () -> Unit, onConfirm: (String) -> Unit) {
    var name by remember { mutableStateOf(initial) }
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = C.Surface,
        title = { Text(title, color = C.Text, fontWeight = FontWeight.Bold) },
        text = {
            OutlinedTextField(
                name, { name = it.take(40) },
                label = { Text("Название") }, singleLine = true,
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = ColAccent,
                    unfocusedBorderColor = C.Stroke,
                    focusedLabelColor = ColAccent,
                    cursorColor = ColAccent,
                    focusedTextColor = C.Text,
                    unfocusedTextColor = C.Text,
                ),
            )
        },
        confirmButton = {
            TextButton(enabled = name.isNotBlank(), onClick = { onConfirm(name.trim()) }) {
                Text("Готово", color = if (name.isNotBlank()) ColAccent else C.TextMuted, fontWeight = FontWeight.Bold)
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Отмена", color = C.TextDim) } },
    )
}

private fun countWord(n: Int): String {
    val mod10 = n % 10
    val mod100 = n % 100
    val word = when {
        mod10 == 1 && mod100 != 11 -> "тайтл"
        mod10 in 2..4 && mod100 !in 12..14 -> "тайтла"
        else -> "тайтлов"
    }
    return "$n $word"
}
