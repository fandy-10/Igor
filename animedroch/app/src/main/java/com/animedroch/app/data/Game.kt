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

/** Оформление титулов, рамок и аватарок (цвета и анимация — в ui/GameUi.kt). */
enum class CosmeticStyle { Plain, Blue, Pink, Mint, Purple, Fire, Ice, Toxic, Night, Blood, Emerald, Gold, Rainbow, Cosmic }

enum class ItemKind(val title: String) { Title("Титулы"), Frame("Рамки"), Avatar("Аватарки") }

/**
 * Предмет лавки: титул перед ником, рамка аватарки или готовая аватарка.
 * Покупается за монетки с нужного уровня, либо выдаётся за достижение (achievement) или уровень (giftLevel).
 */
data class ShopItem(
    val id: String,
    val kind: ItemKind,
    val name: String,
    val price: Int,
    val minLevel: Int,
    val style: CosmeticStyle,
    val achievement: String? = null,
    val giftLevel: Int? = null,
) {
    val purchasable: Boolean get() = achievement == null && giftLevel == null && price > 0
}

enum class Metric { Episodes, Minutes, Favorites, ListEntries, Level, NightOwl, Marathon, Streak, Account, Purchases, Avatar, Friends }

data class Achievement(
    val id: String,
    val title: String,
    val description: String,
    val metric: Metric,
    val goal: Int,
    val reward: Int,
)

/** Всплывающее событие: уровень, достижение, награда. coins — сколько монеток выдано. */
data class GameEvent(
    val title: String,
    val text: String,
    val kind: Kind,
    val coins: Int = 0,
    val id: Long = System.nanoTime(),
) {
    enum class Kind { Level, Achievement, Reward, Item }
}

/**
 * Уровни, опыт, монетки, достижения, титулы, рамки и аватарки.
 *
 * Опыт — только за реальное время просмотра (1 XP за 30 секунд воспроизведения, перемотка не считается)
 * и +30 XP за серию, которую действительно смотрели (не меньше половины её длины).
 * Монетки: +5 за такую серию, награды за уровни, достижения и ежедневный бонус.
 * Всё начисляется только с аккаунтом; данные синхронизируются с ним (внутри поля library).
 */
object Game {
    private const val DEFAULT_TITLE = "newbie"

    val ITEMS = listOf(
        // ----- Титулы -----
        ShopItem("newbie", ItemKind.Title, "Новичок", 0, 1, CosmeticStyle.Plain),
        ShopItem("viewer", ItemKind.Title, "Зритель", 60, 2, CosmeticStyle.Blue),
        ShopItem("otaku", ItemKind.Title, "Отаку", 150, 3, CosmeticStyle.Pink),
        ShopItem("kohai", ItemKind.Title, "Кохай", 250, 4, CosmeticStyle.Mint),
        ShopItem("senpai", ItemKind.Title, "Семпай", 400, 6, CosmeticStyle.Purple),
        ShopItem("tsundere", ItemKind.Title, "Цундере", 600, 8, CosmeticStyle.Fire),
        ShopItem("yandere", ItemKind.Title, "Яндере", 900, 10, CosmeticStyle.Blood),
        ShopItem("sensei", ItemKind.Title, "Сенсей", 1200, 12, CosmeticStyle.Gold),
        ShopItem("shogun", ItemKind.Title, "Сёгун", 1800, 15, CosmeticStyle.Emerald),
        ShopItem("legend", ItemKind.Title, "Легенда", 2500, 20, CosmeticStyle.Rainbow),
        ShopItem("kami", ItemKind.Title, "Ками", 5000, 30, CosmeticStyle.Cosmic),
        ShopItem("pioneer", ItemKind.Title, "Первооткрыватель", 0, 1, CosmeticStyle.Mint, achievement = "first_ep"),
        ShopItem("binger", ItemKind.Title, "Залипатель", 0, 1, CosmeticStyle.Blue, achievement = "hour1"),
        ShopItem("connoisseur", ItemKind.Title, "Ценитель", 0, 1, CosmeticStyle.Pink, achievement = "fav3"),
        ShopItem("planner", ItemKind.Title, "Планировщик", 0, 1, CosmeticStyle.Purple, achievement = "list5"),
        ShopItem("regular", ItemKind.Title, "Постоянный", 0, 1, CosmeticStyle.Ice, achievement = "daily3"),
        ShopItem("stylish", ItemKind.Title, "Стильный", 0, 1, CosmeticStyle.Fire, achievement = "avatar"),
        ShopItem("soul", ItemKind.Title, "Душа компании", 0, 1, CosmeticStyle.Emerald, achievement = "friend1"),
        ShopItem("night", ItemKind.Title, "Ночной зритель", 0, 1, CosmeticStyle.Night, achievement = "night"),
        ShopItem("marathon", ItemKind.Title, "Марафонец", 0, 1, CosmeticStyle.Toxic, achievement = "marathon"),
        ShopItem("rising", ItemKind.Title, "Восходящая звезда", 0, 1, CosmeticStyle.Gold, achievement = "lvl5"),
        ShopItem("spender", ItemKind.Title, "Транжира", 0, 1, CosmeticStyle.Gold, achievement = "shop"),
        ShopItem("veteran", ItemKind.Title, "Ветеран", 0, 1, CosmeticStyle.Blood, giftLevel = 10),
        ShopItem("starlord", ItemKind.Title, "Звёздный", 0, 1, CosmeticStyle.Cosmic, giftLevel = 20),
        // ----- Рамки аватарки -----
        ShopItem("frame_mint", ItemKind.Frame, "Мятная", 0, 1, CosmeticStyle.Mint, giftLevel = 5),
        ShopItem("frame_neon", ItemKind.Frame, "Неон", 200, 3, CosmeticStyle.Purple),
        ShopItem("frame_ice", ItemKind.Frame, "Лёд", 450, 5, CosmeticStyle.Ice),
        ShopItem("frame_gold", ItemKind.Frame, "Золото", 800, 8, CosmeticStyle.Gold),
        ShopItem("frame_fire", ItemKind.Frame, "Пламя", 1200, 10, CosmeticStyle.Fire),
        ShopItem("frame_rainbow", ItemKind.Frame, "Радуга", 2200, 15, CosmeticStyle.Rainbow),
        ShopItem("frame_cosmic", ItemKind.Frame, "Космос", 4000, 25, CosmeticStyle.Cosmic),
        ShopItem("frame_moon", ItemKind.Frame, "Лунная", 0, 1, CosmeticStyle.Night, achievement = "streak7"),
        // ----- Готовые аватарки (енот на фоне) -----
        ShopItem("avatar_sakura", ItemKind.Avatar, "Сакура", 0, 1, CosmeticStyle.Pink, giftLevel = 3),
        ShopItem("avatar_ocean", ItemKind.Avatar, "Океан", 120, 2, CosmeticStyle.Blue),
        ShopItem("avatar_mint", ItemKind.Avatar, "Мята", 180, 3, CosmeticStyle.Mint),
        ShopItem("avatar_neon", ItemKind.Avatar, "Неон", 300, 5, CosmeticStyle.Purple),
        ShopItem("avatar_toxic", ItemKind.Avatar, "Токсик", 500, 7, CosmeticStyle.Toxic),
        ShopItem("avatar_fire", ItemKind.Avatar, "Огонь", 800, 10, CosmeticStyle.Fire),
        ShopItem("avatar_gold", ItemKind.Avatar, "Золотой енот", 1500, 15, CosmeticStyle.Gold),
        ShopItem("avatar_cosmic", ItemKind.Avatar, "Космо-енот", 3000, 25, CosmeticStyle.Cosmic),
    )

    val ACHIEVEMENTS = listOf(
        Achievement("account", "Добро пожаловать", "Войди в аккаунт Animedroch", Metric.Account, 1, 30),
        Achievement("first_ep", "Первая серия", "Посмотри серию целиком", Metric.Episodes, 1, 25),
        Achievement("fav3", "Ценитель", "Добавь 3 тайтла в «Любимое»", Metric.Favorites, 3, 20),
        Achievement("list5", "Планы на вечер", "Добавь 5 тайтлов в списки", Metric.ListEntries, 5, 20),
        Achievement("avatar", "Новый образ", "Поставь свою аватарку", Metric.Avatar, 1, 20),
        Achievement("friend1", "Не один", "Добавь друга", Metric.Friends, 1, 30),
        Achievement("hour1", "Первый час", "Смотри аниме 1 час", Metric.Minutes, 60, 40),
        Achievement("daily3", "Постоянный гость", "Забирай награду дня 3 дня подряд", Metric.Streak, 3, 40),
        Achievement("shop", "Первая покупка", "Купи что-нибудь в лавке", Metric.Purchases, 1, 30),
        Achievement("night", "Ночной зритель", "Смотри аниме между полуночью и пятью утра", Metric.NightOwl, 1, 50),
        Achievement("marathon", "Марафон", "Посмотри 3 серии за день", Metric.Marathon, 3, 60),
        Achievement("lvl5", "Уровень 5", "Достигни 5 уровня", Metric.Level, 5, 100),
        Achievement("ep10", "Втянулся", "Посмотри 10 серий", Metric.Episodes, 10, 60),
        Achievement("friends5", "Своя компания", "Добавь 5 друзей", Metric.Friends, 5, 100),
        Achievement("streak7", "Неделя с аниме", "Забирай награду дня 7 дней подряд", Metric.Streak, 7, 150),
        Achievement("h10", "10 часов", "Проведи 10 часов за просмотром", Metric.Minutes, 600, 120),
        Achievement("lvl10", "Уровень 10", "Достигни 10 уровня", Metric.Level, 10, 250),
        Achievement("ep50", "Сериальный марафон", "Посмотри 50 серий", Metric.Episodes, 50, 200),
        Achievement("h50", "50 часов", "Проведи 50 часов за просмотром", Metric.Minutes, 3000, 350),
        Achievement("ep100", "Сотня", "Посмотри 100 серий", Metric.Episodes, 100, 300),
        Achievement("streak30", "Месяц с аниме", "Забирай награду дня 30 дней подряд", Metric.Streak, 30, 700),
        Achievement("h100", "100 часов", "Проведи 100 часов за просмотром", Metric.Minutes, 6000, 700),
        Achievement("lvl25", "Уровень 25", "Достигни 25 уровня", Metric.Level, 25, 1000),
        Achievement("ep500", "Живу в аниме", "Посмотри 500 серий", Metric.Episodes, 500, 1000),
    )

    private var prefs: SharedPreferences? = null
    private var library: Library? = null

    var xp by mutableStateOf(0L)
        private set
    var coins by mutableStateOf(0)
        private set
    var episodes by mutableStateOf(0)
        private set
    var watchSeconds by mutableStateOf(0L)
        private set
    var activeTitle by mutableStateOf<String?>(DEFAULT_TITLE)
        private set
    var activeFrame by mutableStateOf<String?>(null)
        private set
    var dailyStreak by mutableStateOf(0)
        private set
    private var dailyLast by mutableStateOf("")
    var friends by mutableStateOf(0)
        private set

    val achievements = mutableStateListOf<String>()
    val owned = mutableStateListOf(DEFAULT_TITLE)
    private val completedKeys = HashSet<String>()
    private var purchases = 0
    private var nightOwl = false
    private var avatarSet = false
    private var dayKey = ""
    private var dayEpisodes = 0
    private var xpRemainder = 0L
    private var updatedAt = 0L

    /** Очередь всплывающих уведомлений (показывает GameToastHost). */
    val events = mutableStateListOf<GameEvent>()

    /** Изменение для синхронизации с аккаунтом. */
    var onChange: (() -> Unit)? = null

    private val active: Boolean get() = Account.loggedIn

    // ---------- Уровни ----------

    /** Опыт, нужный для перехода с уровня [level] на следующий. */
    fun xpToNext(level: Int): Long = 100L + (level - 1) * 60L

    /** Сколько всего опыта нужно, чтобы достичь уровня [level]. */
    fun totalXpFor(level: Int): Long = (1 until level).sumOf { xpToNext(it) }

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
    val levelXp: Long get() = xp - totalXpFor(level)

    fun rank(level: Int = this.level): String = when {
        level >= 30 -> "Легенда"
        level >= 20 -> "Сенсей"
        level >= 15 -> "Знаток"
        level >= 10 -> "Отаку"
        level >= 6 -> "Любитель"
        level >= 3 -> "Зритель"
        else -> "Новичок"
    }

    /** Монетки за достижение уровня. */
    fun levelCoins(level: Int): Int = 25 * level

    /** Подарки за уровень (выдаются автоматически). */
    fun levelGifts(level: Int): List<ShopItem> = ITEMS.filter { it.giftLevel == level }

    /** Что открывается в лавке с этого уровня. */
    fun levelUnlocks(level: Int): List<ShopItem> = ITEMS.filter { it.purchasable && it.minLevel == level }

    fun item(id: String?): ShopItem? = ITEMS.firstOrNull { it.id == id }

    fun title(id: String? = activeTitle): ShopItem? = item(id)?.takeIf { it.kind == ItemKind.Title }

    fun frame(id: String? = activeFrame): ShopItem? = item(id)?.takeIf { it.kind == ItemKind.Frame }

    // ---------- Запуск ----------

    fun init(context: Context, library: Library) {
        this.library = library
        val p = context.getSharedPreferences("game", Context.MODE_PRIVATE)
        prefs = p
        p.getString("state", null)?.let { raw -> runCatching { load(JSONObject(raw)) } }
    }

    /** Смена аккаунта / выход: всё обнуляется, данные нового аккаунта придут при синхронизации. */
    fun reset() {
        load(JSONObject())
        events.clear()
        prefs?.edit()?.remove("state")?.apply()
    }

    // ---------- События ----------

    /** Реальное время воспроизведения (секунды): 1 XP за каждые 30 секунд. */
    fun addWatchTime(seconds: Int) {
        if (!active || seconds <= 0) return
        val before = level
        watchSeconds += seconds
        xpRemainder += seconds
        if (xpRemainder >= 30) {
            xp += xpRemainder / 30
            xpRemainder %= 30
        }
        val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
        if (hour in 0..4) nightOwl = true
        afterChange(before)
    }

    /**
     * Серия досмотрена до конца. Награда — только если её действительно смотрели не меньше половины
     * длины (перемотка в конец ничего не даёт) и только один раз за серию.
     */
    fun onEpisodeFinished(key: String, watchedSec: Int, durationSec: Int) {
        if (!active || durationSec <= 0) return
        if (watchedSec < maxOf(durationSec / 2, 60)) return
        if (!completedKeys.add(key)) return
        val before = level
        episodes++
        xp += 30
        coins += 5
        val today = today()
        if (dayKey != today) {
            dayKey = today
            dayEpisodes = 0
        }
        dayEpisodes++
        events += GameEvent("Серия просмотрена", "+30 XP", GameEvent.Kind.Reward, coins = 5)
        afterChange(before)
    }

    /** Списки изменились — перепроверить достижения (опыт и монетки за списки не даются). */
    fun onLibraryChanged() {
        if (!active) return
        refresh()
    }

    /** Поставлена своя аватарка. */
    fun onAvatarSet() {
        if (!active) return
        avatarSet = true
        refresh()
    }

    /** Количество друзей (для достижений). */
    fun onFriends(count: Int) {
        if (!active || count <= friends) return
        friends = count
        refresh()
    }

    /** Вход в аккаунт и т. п. — просто перепроверить достижения. */
    fun refresh() {
        if (!active) return
        afterChange(level)
    }

    // ---------- Ежедневная награда ----------

    val dailyAvailable: Boolean get() = active && dailyLast != today()

    /** Награда за следующий день серии: 10, 15, 20 … 40 монеток, на 7-й день +50. */
    fun nextDailyReward(): Int {
        val streak = if (dailyLast == yesterday()) dailyStreak + 1 else 1
        return 10 + 5 * ((streak - 1) % 7).coerceAtMost(6) + if (streak % 7 == 0) 50 else 0
    }

    fun claimDaily(): Int {
        if (!dailyAvailable) return 0
        val reward = nextDailyReward()
        dailyStreak = if (dailyLast == yesterday()) dailyStreak + 1 else 1
        dailyLast = today()
        coins += reward
        events += GameEvent("Награда дня", "День $dailyStreak подряд", GameEvent.Kind.Reward, coins = reward)
        afterChange(level)
        return reward
    }

    // ---------- Лавка ----------

    sealed class BuyResult {
        object Ok : BuyResult()
        data class Fail(val reason: String) : BuyResult()
    }

    fun buy(id: String): BuyResult {
        if (!active) return BuyResult.Fail("Войдите в аккаунт")
        val p = item(id) ?: return BuyResult.Fail("Предмет не найден")
        if (id in owned) return BuyResult.Fail("Уже есть")
        if (p.achievement != null) return BuyResult.Fail("Открывается достижением")
        if (p.giftLevel != null) return BuyResult.Fail("Подарок за ${p.giftLevel} уровень")
        if (level < p.minLevel) return BuyResult.Fail("Нужен ${p.minLevel} уровень")
        if (coins < p.price) return BuyResult.Fail("Не хватает ${p.price - coins} монеток")
        coins -= p.price
        owned += id
        purchases++
        when (p.kind) {
            ItemKind.Title -> activeTitle = id
            ItemKind.Frame -> activeFrame = id
            ItemKind.Avatar -> Unit
        }
        events += GameEvent("Покупка", "«${p.name}» — ${p.kind.title.lowercase()}", GameEvent.Kind.Item)
        afterChange(level)
        return BuyResult.Ok
    }

    fun equipTitle(id: String?) {
        if (id != null && (id !in owned || title(id) == null)) return
        activeTitle = id
        touch()
    }

    fun equipFrame(id: String?) {
        if (id != null && (id !in owned || frame(id) == null)) return
        activeFrame = id
        touch()
    }

    fun ownedOf(kind: ItemKind): List<ShopItem> = ITEMS.filter { it.kind == kind && it.id in owned }

    // ---------- Достижения ----------

    fun progressOf(a: Achievement): Int {
        val lib = library
        return when (a.metric) {
            Metric.Episodes -> episodes
            Metric.Minutes -> (watchSeconds / 60).toInt()
            Metric.Favorites -> lib?.favoriteCount() ?: 0
            Metric.ListEntries -> lib?.entries?.values?.count { it.status != null } ?: 0
            Metric.Level -> level
            Metric.NightOwl -> if (nightOwl) 1 else 0
            Metric.Marathon -> if (dayKey == today()) dayEpisodes else 0
            Metric.Streak -> dailyStreak
            Metric.Account -> if (Account.loggedIn) 1 else 0
            Metric.Purchases -> purchases
            Metric.Avatar -> if (avatarSet) 1 else 0
            Metric.Friends -> friends
        }.coerceAtMost(a.goal)
    }

    val unlockedCount: Int get() = ACHIEVEMENTS.count { it.id in achievements }

    private fun evaluate() {
        var changed = true
        while (changed) {
            changed = false
            ACHIEVEMENTS.forEach { a ->
                if (a.id !in achievements && progressOf(a) >= a.goal) {
                    achievements += a.id
                    coins += a.reward
                    val prize = ITEMS.firstOrNull { it.achievement == a.id }
                    if (prize != null && prize.id !in owned) owned += prize.id
                    val text = prize?.let { "${kindWord(it.kind)} «${it.name}»" } ?: a.description
                    events += GameEvent("Достижение: ${a.title}", text, GameEvent.Kind.Achievement, coins = a.reward)
                    changed = true
                }
            }
        }
    }

    private fun kindWord(kind: ItemKind) = when (kind) {
        ItemKind.Title -> "Титул"
        ItemKind.Frame -> "Рамка"
        ItemKind.Avatar -> "Аватарка"
    }

    private fun afterChange(levelBefore: Int) {
        val after = level
        if (after > levelBefore) {
            var reward = 0
            val gifts = mutableListOf<String>()
            for (l in (levelBefore + 1)..after) {
                reward += levelCoins(l)
                levelGifts(l).forEach { g ->
                    if (g.id !in owned) {
                        owned += g.id
                        gifts += "${kindWord(g.kind)} «${g.name}»"
                    }
                }
            }
            coins += reward
            val text = (listOf(rank(after)) + gifts).joinToString(" · ")
            events += GameEvent("Новый уровень: $after", text, GameEvent.Kind.Level, coins = reward)
        }
        evaluate()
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
        .put("tokens", coins)
        .put("episodes", episodes)
        .put("watchSeconds", watchSeconds)
        .put("xpRemainder", xpRemainder)
        .put("prefix", activeTitle ?: "")
        .put("frame", activeFrame ?: "")
        .put("owned", JSONArray(owned.toList()))
        .put("achievements", JSONArray(achievements.toList()))
        .put("completed", JSONArray(completedKeys.toList()))
        .put("purchases", purchases)
        .put("night", nightOwl)
        .put("avatarSet", avatarSet)
        .put("friends", friends)
        .put("dayKey", dayKey)
        .put("dayEpisodes", dayEpisodes)
        .put("dailyLast", dailyLast)
        .put("dailyStreak", dailyStreak)
        .put("updatedAt", updatedAt)

    private fun load(o: JSONObject) {
        xp = o.optLong("xp")
        coins = o.optInt("tokens")
        episodes = o.optInt("episodes")
        watchSeconds = o.optLong("watchSeconds")
        xpRemainder = o.optLong("xpRemainder")
        activeTitle = if (o.has("prefix")) o.optString("prefix").ifBlank { null } else DEFAULT_TITLE
        activeFrame = o.optString("frame").ifBlank { null }
        owned.clear()
        owned += DEFAULT_TITLE
        o.optJSONArray("owned").strings().forEach { if (it !in owned) owned += it }
        achievements.clear()
        achievements += o.optJSONArray("achievements").strings()
        // 5.2: «ep1» → «first_ep» (без повторной награды).
        if ("ep1" in achievements && "first_ep" !in achievements) achievements += "first_ep"
        completedKeys.clear()
        completedKeys += o.optJSONArray("completed").strings()
        purchases = o.optInt("purchases")
        nightOwl = o.optBoolean("night")
        avatarSet = o.optBoolean("avatarSet")
        friends = o.optInt("friends")
        dayKey = o.optString("dayKey")
        dayEpisodes = o.optInt("dayEpisodes")
        dailyLast = o.optString("dailyLast")
        dailyStreak = o.optInt("dailyStreak")
        updatedAt = o.optLong("updatedAt")
        // Достижение открывает свой предмет, даже если он появился в новой версии.
        ITEMS.filter { it.achievement != null && it.achievement in achievements && it.id !in owned }.forEach { owned += it.id }
    }

    /** Слияние с аккаунтом: за основу берётся состояние с большим опытом, предметы и достижения объединяются. */
    fun mergeJson(remote: JSONObject?) {
        if (remote == null) return
        val local = exportJson()
        val base = if (remote.optLong("xp") > xp || (remote.optLong("xp") == xp && remote.optLong("updatedAt") > updatedAt)) remote else local
        val ownedAll = owned.toSet() + remote.optJSONArray("owned").strings()
        val achAll = achievements.toSet() + remote.optJSONArray("achievements").strings()
        val doneAll = completedKeys + remote.optJSONArray("completed").strings()
        load(base)
        ownedAll.forEach { if (it !in owned) owned += it }
        achAll.forEach { if (it !in achievements) achievements += it }
        completedKeys += doneAll
        save()
    }

    private fun save() {
        prefs?.edit()?.putString("state", exportJson().toString())?.apply()
    }

    private fun JSONArray?.strings(): Set<String> =
        if (this == null) emptySet() else (0 until length()).mapNotNull { optString(it).takeIf { s -> s.isNotBlank() } }.toSet()

    private fun today(): String = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())

    private fun yesterday(): String =
        SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date(System.currentTimeMillis() - 24L * 3600 * 1000))
}
