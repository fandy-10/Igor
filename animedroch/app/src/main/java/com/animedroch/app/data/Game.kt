package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale

/** Стиль префикса (цвет / анимация), отрисовывается в ui/GameUi.kt. */
enum class PrefixStyle { Plain, Blue, Pink, Mint, Purple, Fire, Ice, Toxic, Gold, Rainbow, Cosmic }

/**
 * Префикс перед никнеймом. Покупается за токены с нужного уровня или открывается достижением
 * (achievement != null — тогда price не нужен).
 */
data class Prefix(
    val id: String,
    val title: String,
    val price: Int,
    val minLevel: Int,
    val style: PrefixStyle,
    val achievement: String? = null,
)

enum class Metric { Episodes, Minutes, CompletedTitles, Favorites, ListEntries, Level, NightOwl, Marathon, Streak, Account, Purchases }

data class Achievement(
    val id: String,
    val title: String,
    val description: String,
    val metric: Metric,
    val goal: Int,
    val reward: Int,
)

/** Всплывающее событие: уровень, достижение, награда. */
data class GameEvent(val title: String, val text: String, val kind: Kind, val id: Long = System.nanoTime()) {
    enum class Kind { Level, Achievement, Reward }
}

/**
 * Уровни, опыт, токены, достижения и префиксы.
 *
 * Опыт: 1 XP за каждые 30 секунд просмотра, +30 XP за досмотренную серию, +100 XP за тайтл в «Просмотрено».
 * Токены: +5 за серию, +20 за тайтл, награда за уровень (25 × уровень), за достижения и ежедневный бонус.
 * Данные хранятся на телефоне и синхронизируются с аккаунтом (внутри поля library).
 */
object Game {
    val PREFIXES = listOf(
        Prefix("newbie", "Новичок", 0, 1, PrefixStyle.Plain),
        Prefix("viewer", "Зритель", 50, 2, PrefixStyle.Blue),
        Prefix("otaku", "Отаку", 150, 3, PrefixStyle.Pink),
        Prefix("kohai", "Кохай", 250, 4, PrefixStyle.Mint),
        Prefix("senpai", "Семпай", 400, 6, PrefixStyle.Purple),
        Prefix("tsundere", "Цундере", 600, 8, PrefixStyle.Fire),
        Prefix("night", "Ночной зритель", 0, 1, PrefixStyle.Ice, achievement = "night"),
        Prefix("marathon", "Марафонец", 0, 1, PrefixStyle.Toxic, achievement = "marathon"),
        Prefix("sensei", "Сенсей", 1200, 12, PrefixStyle.Gold),
        Prefix("legend", "Легенда", 2500, 20, PrefixStyle.Rainbow),
        Prefix("kami", "Ками", 5000, 30, PrefixStyle.Cosmic),
    )

    val ACHIEVEMENTS = listOf(
        Achievement("ep1", "Первая серия", "Досмотри первую серию", Metric.Episodes, 1, 20),
        Achievement("ep10", "Втянулся", "Досмотри 10 серий", Metric.Episodes, 10, 50),
        Achievement("ep50", "Сериальный марафон", "Досмотри 50 серий", Metric.Episodes, 50, 150),
        Achievement("ep100", "Сотня", "Досмотри 100 серий", Metric.Episodes, 100, 300),
        Achievement("ep500", "Живу в аниме", "Досмотри 500 серий", Metric.Episodes, 500, 1000),
        Achievement("h10", "10 часов", "Проведи 10 часов за просмотром", Metric.Minutes, 600, 100),
        Achievement("h50", "50 часов", "Проведи 50 часов за просмотром", Metric.Minutes, 3000, 300),
        Achievement("h100", "100 часов", "Проведи 100 часов за просмотром", Metric.Minutes, 6000, 600),
        Achievement("done1", "Финал", "Отметь тайтл как «Просмотрено»", Metric.CompletedTitles, 1, 50),
        Achievement("done10", "Коллекционер концовок", "10 тайтлов в «Просмотрено»", Metric.CompletedTitles, 10, 250),
        Achievement("done50", "Ветеран", "50 тайтлов в «Просмотрено»", Metric.CompletedTitles, 50, 800),
        Achievement("fav10", "Любимчики", "Добавь 10 тайтлов в «Любимое»", Metric.Favorites, 10, 50),
        Achievement("list25", "Планировщик", "25 тайтлов в списках", Metric.ListEntries, 25, 60),
        Achievement("night", "Ночной зритель", "Посмотри серию между полуночью и пятью утра", Metric.NightOwl, 1, 75),
        Achievement("marathon", "Марафон", "Досмотри 5 серий за один день", Metric.Marathon, 5, 100),
        Achievement("streak7", "Неделя с аниме", "Забирай ежедневную награду 7 дней подряд", Metric.Streak, 7, 150),
        Achievement("streak30", "Месяц с аниме", "Забирай ежедневную награду 30 дней подряд", Metric.Streak, 30, 700),
        Achievement("lvl5", "Уровень 5", "Достигни 5 уровня", Metric.Level, 5, 100),
        Achievement("lvl10", "Уровень 10", "Достигни 10 уровня", Metric.Level, 10, 250),
        Achievement("lvl25", "Уровень 25", "Достигни 25 уровня", Metric.Level, 25, 1000),
        Achievement("account", "Свой аккаунт", "Войди в аккаунт Animedroch", Metric.Account, 1, 30),
        Achievement("shop", "Первая покупка", "Купи префикс в магазине", Metric.Purchases, 1, 30),
    )

    private var prefs: SharedPreferences? = null
    private var library: Library? = null

    var xp by mutableStateOf(0L)
        private set
    var tokens by mutableStateOf(0)
        private set
    var episodes by mutableStateOf(0)
        private set
    var watchSeconds by mutableStateOf(0L)
        private set
    var activePrefix by mutableStateOf<String?>("newbie")
        private set
    var dailyStreak by mutableStateOf(0)
        private set
    private var dailyLast by mutableStateOf("")

    val achievements = mutableStateListOf<String>()
    val owned = mutableStateListOf("newbie")
    private val awardedTitles = HashSet<Int>()
    private var purchases = 0
    private var nightOwl = false
    private var dayKey = ""
    private var dayEpisodes = 0
    private var xpRemainder = 0L
    private var updatedAt = 0L

    /** Очередь всплывающих уведомлений (показывает GameToastHost). */
    val events = mutableStateListOf<GameEvent>()

    /** Изменение для синхронизации с аккаунтом. */
    var onChange: (() -> Unit)? = null

    // ---------- Уровни ----------

    /** Опыт, нужный для перехода с уровня [level] на следующий. */
    fun xpToNext(level: Int): Long = 100L + (level - 1) * 60L

    val level: Int
        get() {
            var lvl = 1
            var left = xp
            while (left >= xpToNext(lvl)) {
                left -= xpToNext(lvl)
                lvl++
            }
            return lvl
        }

    /** Опыт внутри текущего уровня. */
    val levelXp: Long
        get() {
            var lvl = 1
            var left = xp
            while (left >= xpToNext(lvl)) {
                left -= xpToNext(lvl)
                lvl++
            }
            return left
        }

    fun rank(level: Int = this.level): String = when {
        level >= 30 -> "Легенда"
        level >= 20 -> "Сенсей"
        level >= 15 -> "Знаток"
        level >= 10 -> "Отаку"
        level >= 6 -> "Любитель"
        level >= 3 -> "Зритель"
        else -> "Новичок"
    }

    fun prefix(id: String?): Prefix? = PREFIXES.firstOrNull { it.id == id }

    // ---------- Запуск ----------

    fun init(context: Context, library: Library, progress: WatchProgress) {
        this.library = library
        val p = context.getSharedPreferences("game", Context.MODE_PRIVATE)
        prefs = p
        val raw = p.getString("state", null)
        if (raw != null) {
            runCatching { load(JSONObject(raw)) }
        } else {
            // Первый запуск с уровнями: начисляем опыт за то, что уже посмотрено.
            val watched = progress.items.values.count { it.watched }
            val seconds = progress.items.values.sumOf { it.positionSec.toLong() }
            episodes = watched
            watchSeconds = seconds
            xp = seconds / 30 + watched * 30L
            tokens = watched * 5
            if (xp > 0) events += GameEvent("Опыт за прошлые просмотры", "+$xp XP и +$tokens токенов", GameEvent.Kind.Reward)
            evaluate(silent = false)
            save()
        }
    }

    // ---------- События ----------

    /** Просмотр: deltaSec — сколько секунд прошло с прошлой отметки, completed — серия только что досмотрена. */
    fun onWatch(deltaSec: Int, completed: Boolean) {
        val before = level
        if (deltaSec > 0) {
            watchSeconds += deltaSec
            xpRemainder += deltaSec
            if (xpRemainder >= 30) {
                xp += xpRemainder / 30
                xpRemainder %= 30
            }
            val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
            if (hour in 0..4) nightOwl = true
        }
        if (completed) {
            episodes++
            xp += 30
            tokens += 5
            val today = today()
            if (dayKey != today) {
                dayKey = today
                dayEpisodes = 0
            }
            dayEpisodes++
        }
        afterChange(before)
    }

    /** Списки изменились: тайтлы в «Просмотрено» дают опыт один раз. */
    fun onLibraryChanged() {
        val lib = library ?: return
        val before = level
        lib.list(ListStatus.COMPLETED).forEach { e ->
            if (awardedTitles.add(e.anime.id)) {
                xp += 100
                tokens += 20
            }
        }
        afterChange(before)
    }

    /** Вход в аккаунт и т. п. — просто перепроверить достижения. */
    fun refresh() = afterChange(level)

    // ---------- Ежедневная награда ----------

    val dailyAvailable: Boolean get() = dailyLast != today()

    /** Награда за следующий день серии: 10, 15, 20 … 40 токенов, на 7-й день +50. */
    fun nextDailyReward(): Int {
        val streak = if (dailyLast == yesterday()) dailyStreak + 1 else 1
        return 10 + 5 * ((streak - 1) % 7).coerceAtMost(6) + if (streak % 7 == 0) 50 else 0
    }

    fun claimDaily(): Int {
        if (!dailyAvailable) return 0
        val reward = nextDailyReward()
        dailyStreak = if (dailyLast == yesterday()) dailyStreak + 1 else 1
        dailyLast = today()
        tokens += reward
        events += GameEvent("Ежедневная награда", "+$reward токенов · день $dailyStreak", GameEvent.Kind.Reward)
        afterChange(level)
        return reward
    }

    // ---------- Магазин ----------

    sealed class BuyResult {
        object Ok : BuyResult()
        data class Fail(val reason: String) : BuyResult()
    }

    fun buy(id: String): BuyResult {
        val p = prefix(id) ?: return BuyResult.Fail("Префикс не найден")
        if (id in owned) return BuyResult.Fail("Уже куплен")
        if (p.achievement != null) return BuyResult.Fail("Открывается достижением")
        if (level < p.minLevel) return BuyResult.Fail("Нужен ${p.minLevel} уровень")
        if (tokens < p.price) return BuyResult.Fail("Не хватает ${p.price - tokens} токенов")
        tokens -= p.price
        owned += id
        purchases++
        activePrefix = id
        events += GameEvent("Новый префикс", "«${p.title}» куплен и надет", GameEvent.Kind.Reward)
        afterChange(level)
        return BuyResult.Ok
    }

    fun equip(id: String?) {
        if (id != null && id !in owned) return
        activePrefix = id
        touch()
    }

    // ---------- Достижения ----------

    fun progressOf(a: Achievement): Int {
        val lib = library
        return when (a.metric) {
            Metric.Episodes -> episodes
            Metric.Minutes -> (watchSeconds / 60).toInt()
            Metric.CompletedTitles -> lib?.count(ListStatus.COMPLETED) ?: 0
            Metric.Favorites -> lib?.favoriteCount() ?: 0
            Metric.ListEntries -> lib?.entries?.values?.count { it.status != null } ?: 0
            Metric.Level -> level
            Metric.NightOwl -> if (nightOwl) 1 else 0
            Metric.Marathon -> if (dayKey == today()) dayEpisodes else 0
            Metric.Streak -> dailyStreak
            Metric.Account -> if (Account.loggedIn) 1 else 0
            Metric.Purchases -> purchases
        }.coerceAtMost(a.goal)
    }

    private fun evaluate(silent: Boolean) {
        var changed = true
        while (changed) {
            changed = false
            ACHIEVEMENTS.forEach { a ->
                if (a.id !in achievements && progressOf(a) >= a.goal) {
                    achievements += a.id
                    tokens += a.reward
                    // Достижение открывает префикс с тем же id.
                    PREFIXES.firstOrNull { it.achievement == a.id }?.let { if (it.id !in owned) owned += it.id }
                    if (!silent) events += GameEvent("Достижение: ${a.title}", "+${a.reward} токенов", GameEvent.Kind.Achievement)
                    changed = true
                }
            }
        }
    }

    private fun afterChange(levelBefore: Int) {
        val after = level
        if (after > levelBefore) {
            var reward = 0
            for (l in (levelBefore + 1)..after) reward += 25 * l
            tokens += reward
            events += GameEvent("Новый уровень: $after", "${rank(after)} · +$reward токенов", GameEvent.Kind.Level)
        }
        evaluate(silent = false)
        touch()
    }

    private fun touch() {
        updatedAt = System.currentTimeMillis()
        save()
        onChange?.invoke()
    }

    // ---------- Хранение и синхронизация ----------

    fun exportJson(): JSONObject = JSONObject()
        .put("xp", xp)
        .put("tokens", tokens)
        .put("episodes", episodes)
        .put("watchSeconds", watchSeconds)
        .put("prefix", activePrefix ?: "")
        .put("owned", JSONArray(owned.toList()))
        .put("achievements", JSONArray(achievements.toList()))
        .put("titles", JSONArray(awardedTitles.toList()))
        .put("purchases", purchases)
        .put("night", nightOwl)
        .put("dayKey", dayKey)
        .put("dayEpisodes", dayEpisodes)
        .put("dailyLast", dailyLast)
        .put("dailyStreak", dailyStreak)
        .put("updatedAt", updatedAt)

    private fun load(o: JSONObject) {
        xp = o.optLong("xp")
        tokens = o.optInt("tokens")
        episodes = o.optInt("episodes")
        watchSeconds = o.optLong("watchSeconds")
        activePrefix = o.optString("prefix").ifBlank { null }
        owned.clear()
        owned += "newbie"
        o.optJSONArray("owned")?.let { a -> for (i in 0 until a.length()) a.optString(i).takeIf { it.isNotBlank() && it !in owned }?.let { owned += it } }
        achievements.clear()
        o.optJSONArray("achievements")?.let { a -> for (i in 0 until a.length()) a.optString(i).takeIf { it.isNotBlank() }?.let { achievements += it } }
        awardedTitles.clear()
        o.optJSONArray("titles")?.let { a -> for (i in 0 until a.length()) awardedTitles += a.optInt(i) }
        purchases = o.optInt("purchases")
        nightOwl = o.optBoolean("night")
        dayKey = o.optString("dayKey")
        dayEpisodes = o.optInt("dayEpisodes")
        dailyLast = o.optString("dailyLast")
        dailyStreak = o.optInt("dailyStreak")
        updatedAt = o.optLong("updatedAt")
    }

    /** Слияние с аккаунтом: за основу берётся состояние с большим опытом, достижения и префиксы объединяются. */
    fun mergeJson(remote: JSONObject?) {
        if (remote == null) return
        val local = exportJson()
        val base = if (remote.optLong("xp") > xp || (remote.optLong("xp") == xp && remote.optLong("updatedAt") > updatedAt)) remote else local
        val ownedAll = (owned.toSet() + remote.optJSONArray("owned").strings()).toList()
        val achAll = (achievements.toSet() + remote.optJSONArray("achievements").strings()).toList()
        val titlesAll = awardedTitles + remote.optJSONArray("titles").ints()
        load(base)
        owned.clear(); owned += ownedAll.ifEmpty { listOf("newbie") }
        if ("newbie" !in owned) owned += "newbie"
        achievements.clear(); achievements += achAll
        awardedTitles.clear(); awardedTitles += titlesAll
        save()
    }

    private fun save() {
        prefs?.edit()?.putString("state", exportJson().toString())?.apply()
    }

    private fun JSONArray?.strings(): Set<String> =
        if (this == null) emptySet() else (0 until length()).mapNotNull { optString(it).takeIf { s -> s.isNotBlank() } }.toSet()

    private fun JSONArray?.ints(): Set<Int> =
        if (this == null) emptySet() else (0 until length()).map { optInt(it) }.toSet()

    private fun today(): String = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())

    private fun yesterday(): String =
        SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date(System.currentTimeMillis() - 24L * 3600 * 1000))
}
