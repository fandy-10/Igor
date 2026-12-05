package com.animedroch.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material.icons.filled.VideocamOff
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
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
import com.animedroch.app.data.Kodik
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.animedroch.app.data.Anime
import com.animedroch.app.data.Catalog
import com.animedroch.app.data.Episode
import com.animedroch.app.data.EpisodeProgress
import com.animedroch.app.data.EpisodeSource
import com.animedroch.app.data.Episodes
import com.animedroch.app.data.WatchProgress

/** С какой серии продолжить: недосмотренная, иначе следующая после досмотренной, иначе первая. */
fun resumeEpisode(animeId: Int, progress: WatchProgress): Episode? {
    val list = Episodes.get(animeId)?.episodes ?: return null
    val last = progress.last(animeId) ?: return list.firstOrNull()
    val cur = list.firstOrNull { it.number == last.episode } ?: return list.firstOrNull()
    return if (last.watched) list.firstOrNull { it.number > cur.number } ?: list.first() else cur
}

fun watchLabel(anime: Anime, progress: WatchProgress): String {
    val list = Episodes.get(anime.id)?.episodes ?: return "Смотреть"
    val last = progress.last(anime.id)
    val ep = resumeEpisode(anime.id, progress) ?: return "Смотреть"
    val single = list.size <= 1
    return when {
        last == null -> if (single) "Смотреть" else "Смотреть · серия 1"
        last.watched && ep.number <= last.episode -> "Пересмотреть"
        last.watched -> "Смотреть серию ${ep.number}"
        else -> if (single) "Продолжить" else "Продолжить · серия ${ep.number}"
    }
}

private data class ContinueItem(val anime: Anime, val episode: Episode, val p: EpisodeProgress?)

@Composable
fun ContinueWatchingRow(progress: WatchProgress, onPlay: (Anime, Episode) -> Unit) {
    val items = progress.continueWatching().mapNotNull { p ->
        val anime = Catalog.get(p.animeId) ?: return@mapNotNull null
        val list = Episodes.get(anime.id)?.episodes ?: return@mapNotNull null
        if (!p.watched) {
            list.firstOrNull { it.number == p.episode }?.let { ContinueItem(anime, it, p) }
        } else {
            list.firstOrNull { it.number > p.episode }?.let { ContinueItem(anime, it, null) }
        }
    }.take(12)
    if (items.isEmpty()) return

    Column {
        Spacer(Modifier.height(28.dp))
        SectionHeader("Продолжить просмотр")
        Spacer(Modifier.height(12.dp))
        LazyRow(contentPadding = PaddingValues(horizontal = 20.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            items(items, key = { it.anime.id }) { item -> ContinueCard(item) { onPlay(item.anime, item.episode) } }
        }
    }
}

@Composable
private fun ContinueCard(item: ContinueItem, onClick: () -> Unit) {
    Column(Modifier.width(240.dp).clickable(onClick = onClick)) {
        Box(Modifier.fillMaxWidth().height(135.dp).clip(RoundedCornerShape(14.dp)).background(C.Surface)) {
            AnimePoster(item.anime, Modifier.fillMaxSize(), corner = 0.dp)
            Box(Modifier.fillMaxSize().background(Brush.verticalGradient(0.4f to Color.Transparent, 1f to Color(0xCC0E0E11))))
            Box(
                Modifier.align(Alignment.Center).size(44.dp).clip(CircleShape).background(C.Scrim),
                contentAlignment = Alignment.Center,
            ) {
                Icon(Icons.Filled.PlayArrow, "Смотреть", tint = Color.White, modifier = Modifier.size(26.dp))
            }
            val p = item.p
            if (p != null && p.fraction > 0f) {
                Box(Modifier.align(Alignment.BottomStart).fillMaxWidth().height(3.dp).background(Color(0x55FFFFFF))) {
                    Box(Modifier.fillMaxWidth(p.fraction).fillMaxHeight().background(C.Accent))
                }
            }
        }
        Spacer(Modifier.height(8.dp))
        Text(item.anime.title, color = C.Text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        val p = item.p
        val left = if (p != null && p.durationSec > 0) ((p.durationSec - p.positionSec) / 60).coerceAtLeast(1) else null
        Text(
            "Серия ${item.episode.number}" + if (left != null) " · осталось $left мин" else " · новая",
            color = C.TextMuted,
            fontSize = 12.sp,
        )
    }
}

/** Блок «Серии» на странице тайтла. */
@Composable
fun EpisodesBlock(anime: Anime, progress: WatchProgress, onPlay: (Episode) -> Unit) {
    val source = Episodes.get(anime.id)
    if ((source == null || source.episodes.isEmpty()) && Episodes.isLoading(anime.id)) {
        Column {
            ShimmerBox(Modifier.fillMaxWidth().height(46.dp), 12.dp)
            Spacer(Modifier.height(6.dp))
            ShimmerBox(Modifier.fillMaxWidth().height(46.dp), 12.dp)
        }
        return
    }
    if (source == null || source.episodes.isEmpty()) {
        Row(
            Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(C.Surface).padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(Icons.Filled.VideocamOff, null, tint = C.TextMuted, modifier = Modifier.size(24.dp))
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text("Серий пока нет", color = C.Text, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                Text(
                    "Не нашли серии ни в официальных источниках, ни в озвучках AniLibria, AnimeVost и Kodik. Загляните позже.",
                    color = C.TextMuted,
                    fontSize = 12.sp,
                    lineHeight = 17.sp,
                )
                Kodik.status[anime.id]?.let { Text(it, color = C.Gold, fontSize = 12.sp, lineHeight = 17.sp, modifier = Modifier.padding(top = 4.dp)) }
            }
        }
        return
    }

    var showAll by remember(anime.id) { mutableStateOf(false) }
    val current = resumeEpisode(anime.id, progress)
    val list = if (showAll) source.episodes else source.episodes.take(6)
    Column {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(if (source.official) Icons.Filled.Verified else Icons.Filled.Mic, null, tint = C.TextMuted, modifier = Modifier.size(15.dp))
            Spacer(Modifier.width(6.dp))
            Text(sourceLabel(source), color = C.TextMuted, fontSize = 12.sp)
        }
        DubSwitcher(anime.id, Modifier.padding(top = 10.dp))
        when {
            Kodik.loading[anime.id] == true && Kodik.get(anime.id).isEmpty() ->
                Text("Kodik: ищем озвучки…", color = C.TextMuted, fontSize = 12.sp, modifier = Modifier.padding(top = 8.dp))
            Kodik.get(anime.id).isEmpty() -> Kodik.status[anime.id]?.let {
                Text(it, color = C.Gold, fontSize = 12.sp, lineHeight = 17.sp, modifier = Modifier.padding(top = 8.dp))
            }
        }
        Spacer(Modifier.height(8.dp))
        list.forEach { e ->
            EpisodeRow(e, progress.get(anime.id, e.number), selected = progress.last(anime.id) != null && e.number == current?.number) { onPlay(e) }
        }
        if (source.episodes.size > 6) {
            Text(
                if (showAll) "Свернуть" else "Показать все ${source.episodes.size}",
                color = C.Accent,
                fontSize = 13.sp,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier.padding(top = 8.dp).clickable { showAll = !showAll },
            )
        }
    }
}

/** Подпись источника серий: официальный канал или сторонняя озвучка. */
fun sourceLabel(source: EpisodeSource): String =
    when {
        source.official -> "Официально: ${source.source} · YouTube"
        source.provider.isNotEmpty() -> "Озвучка ${source.source} · ${source.provider}"
        else -> "Озвучка ${source.source}"
    }

/** Переключатель озвучки / источника серий. Показывается, если у тайтла больше одного источника. */
@Composable
fun DubSwitcher(animeId: Int, modifier: Modifier = Modifier, onSwitch: (EpisodeSource) -> Unit = {}) {
    val all = Episodes.all(animeId)
    val (kodik, own) = all.partition { it.provider == Kodik.PROVIDER }
    // Ряд Kodik показываем всегда, когда есть студии; свои источники — если их больше одного или есть Kodik.
    if (all.size < 2 && kodik.isEmpty()) return
    val current = Episodes.get(animeId)?.source
    Column(modifier) {
        if (own.isNotEmpty()) DubChipsRow("Озвучка", own, current, animeId, onSwitch)
        if (kodik.isNotEmpty()) {
            if (own.isNotEmpty()) Spacer(Modifier.height(8.dp))
            DubChipsRow("Kodik (${kodik.size})", kodik, current, animeId, onSwitch)
        }
    }
}

@Composable
private fun DubChipsRow(title: String, list: List<EpisodeSource>, current: String?, animeId: Int, onSwitch: (EpisodeSource) -> Unit) {
    Row(
        Modifier.horizontalScroll(rememberScrollState()),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text(title, color = C.TextMuted, fontSize = 13.sp, modifier = Modifier.padding(end = 4.dp))
        list.forEach { src ->
            val label = if (src.official) "${src.source} (офиц.)" else src.source
            SelectChip(label, selected = src.source == current) {
                Episodes.select(animeId, src.source)
                onSwitch(src)
            }
        }
    }
}

/** Компактная кнопка-переключатель (озвучка, качество). */
@Composable
fun SelectChip(label: String, selected: Boolean, onClick: () -> Unit) {
    Text(
        label,
        color = if (selected) Color.White else C.TextDim,
        fontSize = 13.sp,
        fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal,
        maxLines = 1,
        modifier = Modifier
            .clip(RoundedCornerShape(50))
            .background(if (selected) C.Accent else C.Surface)
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 7.dp),
    )
}
