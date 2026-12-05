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
enum class CosmeticStyle { Plain, Steel, Bronze, Silver, Blue, Pink, Mint, Purple, Fire, Ice, Toxic, Night, Blood, Emerald, Gold, Rainbow, Cosmic, Pandora, Vintage, Elder, Drunk }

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
    /** Особый предмет с сервера: "old" (первые 100), "grandpa" (первые 1000), "tg" (подписка на канал). */
    val special: String? = null,
) {
    val purchasable: Boolean get() = achievement == null && giftLevel == null && special == null && price > 0
}

enum class Metric { Episodes, Minutes, Favorites, ListEntries, Level, Nights, BestDay, Streak, Account, Purchases, Avatar, Friends, Completed, Chat, Telegram }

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
    val time: Long = System.currentTimeMillis(),
) {
    enum class Kind { Level, Achievement, Reward, Item }
}

/**
 * Уровни, опыт, монетки, достижения, титулы, рамки и аватарки.
 *
 * Опыт — только за реальное время просмотра (1 XP за 30 секунд воспроизведения, перемотка не считается)
 * и +30 XP за серию, которую действительно смотрели: не меньше 15 минут (короткие — 90% длины).
 * Монетки: +5 за такую серию, награды за уровни, достижения и ежедневный бонус.
 * Уровней 50 (пасс), каждые 5 уровней — подарок, внешний вид уровня меняется каждые 10.
 * Всё начисляется только с аккаунтом; данные синхронизируются с ним (внутри поля library).
 */
object Game {
    private const val DEFAULT_TITLE = "newbie"

    /** Последний уровень «пасса»: дальше опыт копится, но наград нет. */
    const val MAX_LEVEL = 50

    val ITEMS = listOf(
        // ----- Титулы: в лавке — только скромные; яркие — за сложные достижения и 30–50 уровни -----
        ShopItem("newbie", ItemKind.Title, "Новичок", 0, 1, CosmeticStyle.Plain),
        ShopItem("viewer", ItemKind.Title, "Зритель", 400, 3, CosmeticStyle.Steel),
        ShopItem("otaku", ItemKind.Title, "Отаку", 900, 6, CosmeticStyle.Bronze),
        ShopItem("kohai", ItemKind.Title, "Кохай", 1600, 9, CosmeticStyle.Silver),
        ShopItem("senpai", ItemKind.Title, "Семпай", 2600, 13, CosmeticStyle.Blue),
        ShopItem("tsundere", ItemKind.Title, "Цундере", 3800, 17, CosmeticStyle.Pink),
        ShopItem("yandere", ItemKind.Title, "Яндере", 5200, 21, CosmeticStyle.Purple),
        ShopItem("sensei", ItemKind.Title, "Сенсей", 7000, 26, CosmeticStyle.Mint),
        // За достижения
        ShopItem("t_binger", ItemKind.Title, "Залипатель", 0, 1, CosmeticStyle.Steel, achievement = "h10"),
        ShopItem("t_planner", ItemKind.Title, "Планировщик", 0, 1, CosmeticStyle.Bronze, achievement = "list25"),
        ShopItem("t_connoisseur", ItemKind.Title, "Ценитель", 0, 1, CosmeticStyle.Bronze, achievement = "fav10"),
        ShopItem("t_regular", ItemKind.Title, "Постоянный", 0, 1, CosmeticStyle.Silver, achievement = "streak7"),
        ShopItem("t_soul", ItemKind.Title, "Душа компании", 0, 1, CosmeticStyle.Blue, achievement = "friends10"),
        ShopItem("t_night", ItemKind.Title, "Ночной зритель", 0, 1, CosmeticStyle.Night, achievement = "night5"),
        ShopItem("t_hundred", ItemKind.Title, "Сотник", 0, 1, CosmeticStyle.Purple, achievement = "ep100"),
        ShopItem("t_expert", ItemKind.Title, "Знаток", 0, 1, CosmeticStyle.Mint, achievement = "h50"),
        ShopItem("t_marathon", ItemKind.Title, "Марафонец", 0, 1, CosmeticStyle.Toxic, achievement = "marathon12"),
        ShopItem("t_loyal", ItemKind.Title, "Верный", 0, 1, CosmeticStyle.Ice, achievement = "streak30"),
        ShopItem("t_living", ItemKind.Title, "Живу в аниме", 0, 1, CosmeticStyle.Blood, achievement = "ep500"),
        ShopItem("t_hikki", ItemKind.Title, "Хикикомори", 0, 1, CosmeticStyle.Emerald, achievement = "h300"),
        ShopItem("t_immortal", ItemKind.Title, "Бессмертный", 0, 1, CosmeticStyle.Fire, achievement = "ep1000"),
        ShopItem("t_collector", ItemKind.Title, "Коллекционер", 0, 1, CosmeticStyle.Silver, achievement = "list100"),
        ShopItem("t_finisher", ItemKind.Title, "Финалист", 0, 1, CosmeticStyle.Mint, achievement = "done50"),
        ShopItem("t_chatter", ItemKind.Title, "Болтун", 0, 1, CosmeticStyle.Pink, achievement = "chat100"),
        ShopItem("t_owl", ItemKind.Title, "Сова", 0, 1, CosmeticStyle.Night, achievement = "night20"),
        ShopItem("t_sleepless", ItemKind.Title, "Без сна", 0, 1, CosmeticStyle.Blood, achievement = "marathon24"),
        ShopItem("t_unbreakable", ItemKind.Title, "Несгибаемый", 0, 1, CosmeticStyle.Gold, achievement = "streak100"),
        // Особые: выдаёт сервер
        ShopItem("t_pandora", ItemKind.Title, "Ящик пандоры", 0, 1, CosmeticStyle.Pandora, special = "tg"),
        ShopItem("t_old", ItemKind.Title, "Олд", 0, 1, CosmeticStyle.Vintage, special = "old"),
        ShopItem("t_grandpa", ItemKind.Title, "Дедушка", 0, 1, CosmeticStyle.Elder, special = "grandpa"),
        ShopItem("t_drunk", ItemKind.Title, "В запое", 0, 1, CosmeticStyle.Drunk, special = "drunk"),
        // За уровни
        ShopItem("t_veteran", ItemKind.Title, "Ветеран", 0, 1, CosmeticStyle.Silver, giftLevel = 10),
        ShopItem("t_shogun", ItemKind.Title, "Сёгун", 0, 1, CosmeticStyle.Gold, giftLevel = 30),
        ShopItem("t_legend", ItemKind.Title, "Легенда", 0, 1, CosmeticStyle.Rainbow, giftLevel = 40),
        ShopItem("t_kami", ItemKind.Title, "Ками", 0, 1, CosmeticStyle.Cosmic, giftLevel = 50),
        // ----- Рамки аватарки -----
        ShopItem("frame_steel", ItemKind.Frame, "Сталь", 300, 2, CosmeticStyle.Steel),
        ShopItem("frame_neon", ItemKind.Frame, "Неон", 1200, 8, CosmeticStyle.Purple),
        ShopItem("frame_mint", ItemKind.Frame, "Мятная", 2000, 12, CosmeticStyle.Mint),
        ShopItem("frame_ice", ItemKind.Frame, "Лёд", 6000, 22, CosmeticStyle.Ice),
        ShopItem("frame_fire", ItemKind.Frame, "Пламя", 9000, 28, CosmeticStyle.Fire),
        ShopItem("frame_bronze", ItemKind.Frame, "Бронза", 0, 1, CosmeticStyle.Bronze, giftLevel = 15),
        ShopItem("frame_silver", ItemKind.Frame, "Серебро", 0, 1, CosmeticStyle.Silver, giftLevel = 20),
        ShopItem("frame_gold", ItemKind.Frame, "Золото", 0, 1, CosmeticStyle.Gold, giftLevel = 35),
        ShopItem("frame_cosmic", ItemKind.Frame, "Космос", 0, 1, CosmeticStyle.Cosmic, giftLevel = 45),
        ShopItem("frame_moon", ItemKind.Frame, "Лунная", 0, 1, CosmeticStyle.Night, achievement = "lvl25"),
        // ----- Готовые аватарки (енот на фоне) -----
        ShopItem("avatar_sakura", ItemKind.Avatar, "Сакура", 0, 1, CosmeticStyle.Pink, giftLevel = 5),
        ShopItem("avatar_ocean", ItemKind.Avatar, "Океан", 250, 2, CosmeticStyle.Blue),
        ShopItem("avatar_mint", ItemKind.Avatar, "Мята", 500, 4, CosmeticStyle.Mint),
        ShopItem("avatar_toxic", ItemKind.Avatar, "Токсик", 1500, 10, CosmeticStyle.Toxic),
        ShopItem("avatar_fire", ItemKind.Avatar, "Огонь", 3000, 16, CosmeticStyle.Fire),
        ShopItem("avatar_neon", ItemKind.Avatar, "Неон-енот", 0, 1, CosmeticStyle.Purple, giftLevel = 25),
        ShopItem("avatar_gold", ItemKind.Avatar, "Золотой енот", 8000, 30, CosmeticStyle.Gold),
        ShopItem("avatar_cosmic", ItemKind.Avatar, "Космо-енот", 0, 1, CosmeticStyle.Cosmic, giftLevel = 50),
    )

    val ACHIEVEMENTS = listOf(
        Achievement("account", "Добро пожаловать", "Войди в аккаунт Animedroch", Metric.Account, 1, 20),
        Achievement("first_ep", "Первая серия", "Посмотри серию (от 15 минут просмотра)", Metric.Episodes, 1, 15),
        Achievement("avatar", "Новый образ", "Поставь свою аватарку", Metric.Avatar, 1, 15),
        Achievement("friend1", "Не один", "Добавь друга", Metric.Friends, 1, 20),
        Achievement("shop", "Первая покупка", "Купи что-нибудь в лавке", Metric.Purchases, 1, 20),
        Achievement("ep10", "Втянулся", "Посмотри 10 серий", Metric.Episodes, 10, 40),
        Achievement("h10", "10 часов", "Проведи 10 часов за просмотром", Metric.Minutes, 600, 80),
        Achievement("list25", "Планы на год", "Добавь 25 тайтлов в списки", Metric.ListEntries, 25, 60),
        Achievement("fav10", "Любимая десятка", "Заполни все 10 мест в «Любимом»", Metric.Favorites, 10, 60),
        Achievement("streak7", "Неделя с аниме", "Забирай награду дня 7 дней подряд", Metric.Streak, 7, 120),
        Achievement("friends10", "Своя компания", "Добавь 10 друзей", Metric.Friends, 10, 150),
        Achievement("night5", "Ночной зритель", "Смотри аниме после полуночи 5 разных ночей", Metric.Nights, 5, 150),
        Achievement("lvl10", "Уровень 10", "Достигни 10 уровня", Metric.Level, 10, 200),
        Achievement("ep100", "Сотня", "Посмотри 100 серий", Metric.Episodes, 100, 300),
        Achievement("h50", "50 часов", "Проведи 50 часов за просмотром", Metric.Minutes, 3000, 300),
        Achievement("marathon12", "Марафон", "Посмотри 12 серий за один день", Metric.BestDay, 12, 400),
        Achievement("lvl25", "Уровень 25", "Достигни 25 уровня", Metric.Level, 25, 600),
        Achievement("streak30", "Месяц с аниме", "Забирай награду дня 30 дней подряд", Metric.Streak, 30, 700),
        Achievement("ep500", "Живу в аниме", "Посмотри 500 серий", Metric.Episodes, 500, 1200),
        Achievement("h300", "300 часов", "Проведи 300 часов за просмотром", Metric.Minutes, 18000, 1500),
        Achievement("lvl50", "Предел", "Достигни 50 уровня", Metric.Level, 50, 3000),
        Achievement("ep1000", "Бессмертный", "Посмотри 1000 серий", Metric.Episodes, 1000, 3000),
        // 5.5
        Achievement("tg", "Свой человек", "Подпишись на наш Telegram-канал", Metric.Telegram, 1, 100),
        Achievement("chat1", "Привет всем", "Напиши в общий чат", Metric.Chat, 1, 20),
        Achievement("done1", "До финала", "Отметь первый тайтл как просмотренный", Metric.Completed, 1, 20),
        Achievement("ep25", "Четверть сотни", "Посмотри 25 серий", Metric.Episodes, 25, 80),
        Achievement("shop5", "Шопоголик", "Сделай 5 покупок в лавке", Metric.Purchases, 5, 200),
        Achievement("done10", "Десять историй", "Досмотри 10 тайтлов", Metric.Completed, 10, 200),
        Achievement("streak14", "Две недели", "Забирай награду дня 14 дней подряд", Metric.Streak, 14, 300),
        Achievement("chat100", "Болтун", "Отправь 100 сообщений в чат", Metric.Chat, 100, 300),
        Achievement("list100", "Коллекционер", "Добавь 100 тайтлов в списки", Metric.ListEntries, 100, 400),
        Achievement("friends25", "Звезда тусовки", "Добавь 25 друзей", Metric.Friends, 25, 500),
        Achievement("night20", "Сова", "Смотри аниме после полуночи 20 разных ночей", Metric.Nights, 20, 500),
        Achievement("ep250", "Четверть тысячи", "Посмотри 250 серий", Metric.Episodes, 250, 700),
        Achievement("h100", "100 часов", "Проведи 100 часов за просмотром", Metric.Minutes, 6000, 800),
        Achievement("done50", "Финалист", "Досмотри 50 тайтлов", Metric.Completed, 50, 800),
        Achievement("marathon24", "Без сна", "Посмотри 24 серии за один день", Metric.BestDay, 24, 900),
        Achievement("lvl40", "Уровень 40", "Достигни 40 уровня", Metric.Level, 40, 1500),
        Achievement("streak100", "Сто дней", "Забирай награду дня 100 дней подряд", Metric.Streak, 100, 2500),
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
    private val nights = HashSet<String>()
    private var bestDay = 0
    private var avatarSet = false
    private var chatMessages = 0
    private var tgJoined = false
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
            while (lvl < MAX_LEVEL && left >= xpToNext(lvl)) {
                left -= xpToNext(lvl)
                lvl++
            }
            return lvl
        }

    /** Опыт внутри текущего уровня (на 50-м — полный). */
    val levelXp: Long get() = if (level >= MAX_LEVEL) xpToNext(MAX_LEVEL) else xp - totalXpFor(level)

    /** Доля пути до 50 уровня (0…1). */
    val passProgress: Float get() = (xp.toFloat() / totalXpFor(MAX_LEVEL)).coerceIn(0f, 1f)

    /** Ступень оформления уровня: 0 (1–9) … 5 (50). Чем выше, тем наряднее значок. */
    fun tier(level: Int): Int = when {
        level >= 50 -> 5
        level >= 40 -> 4
        level >= 30 -> 3
        level >= 20 -> 2
        level >= 10 -> 1
        else -> 0
    }

    fun tierName(level: Int): String = when (tier(level)) {
        0 -> "Железо"
        1 -> "Бронза"
        2 -> "Серебро"
        3 -> "Золото"
        4 -> "Рубин"
        else -> "Космос"
    }

    /** Порог «серия просмотрена»: 15 минут реального просмотра, у коротких серий — 90% длины. */
    fun episodeThreshold(durationSec: Int): Int = minOf(15 * 60, durationSec * 9 / 10).coerceAtLeast(30)

    fun rank(level: Int = this.level): String = when {
        level >= 50 -> "Ками"
        level >= 40 -> "Легенда"
        level >= 30 -> "Сёгун"
        level >= 20 -> "Сенсей"
        level >= 15 -> "Знаток"
        level >= 10 -> "Отаку"
        level >= 6 -> "Любитель"
        level >= 3 -> "Зритель"
        else -> "Новичок"
    }

    /** Монетки за достижение уровня (на круглых уровнях — больше). */
    fun levelCoins(level: Int): Int = 20 * level + when {
        level % 10 == 0 -> 300
        level % 5 == 0 -> 100
        else -> 0
    }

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
        // Премиум: опыт за просмотр ×1.5.
        xpRemainder += if (Perks.premium) seconds * 3 / 2 else seconds
        if (xpRemainder >= 30) {
            xp += xpRemainder / 30
            xpRemainder %= 30
        }
        val hour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY)
        if (hour in 0..4) nights += today()
        afterChange(before)
    }

    /**
     * Серия просмотрена: засчитывается только по таймеру реального просмотра (не меньше 15 минут,
     * у коротких — 90% длины), перемотка ничего не даёт. Один раз за серию.
     */
    fun onEpisodeFinished(key: String, watchedSec: Int, durationSec: Int) {
        if (!active || durationSec <= 0) return
        if (watchedSec < episodeThreshold(durationSec)) return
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
        bestDay = maxOf(bestDay, dayEpisodes)
        events += GameEvent("Серия засчитана", "+30 XP", GameEvent.Kind.Reward, coins = 5)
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
        val base = 10 + 5 * ((streak - 1) % 7).coerceAtMost(6) + if (streak % 7 == 0) 50 else 0
        return if (Perks.premium) base * 2 else base
    }

    // ---------- Сервер: особые титулы, чат, Telegram ----------

    /** Выдаёт особый предмет (с сервера). Повторно не выдаётся. */
    fun grantSpecial(special: String) {
        if (!active) return
        val item = ITEMS.firstOrNull { it.special == special } ?: return
        if (special == "tg") tgJoined = true
        if (item.id in owned) {
            refresh()
            return
        }
        owned += item.id
        val why = when (special) {
            "old" -> "Ты среди первых 100 пользователей Animedroch"
            "grandpa" -> "Ты среди первых 1000 пользователей Animedroch"
            "drunk" -> "Особый титул"
            else -> "Спасибо за подписку на канал"
        }
        emit(GameEvent("Титул «${item.name}»", why, GameEvent.Kind.Item))
        afterChange(level)
    }

    /** Отправлено сообщение в чат. */
    fun onChatMessage() {
        if (!active) return
        chatMessages++
        refresh()
    }

    fun claimDaily(): Int {
        if (!dailyAvailable) return 0
        val reward = nextDailyReward()
        dailyStreak = if (dailyLast == yesterday()) dailyStreak + 1 else 1
        dailyLast = today()
        coins += reward
        emit(GameEvent("Награда дня", "День $dailyStreak подряд", GameEvent.Kind.Reward, coins = reward))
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
        if (p.special != null) return BuyResult.Fail("Особый титул")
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
        emit(GameEvent("Покупка", "«${p.name}» — ${p.kind.title.lowercase()}", GameEvent.Kind.Item))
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
            Metric.Nights -> nights.size
            Metric.BestDay -> bestDay
            Metric.Streak -> dailyStreak
            Metric.Account -> if (Account.loggedIn) 1 else 0
            Metric.Purchases -> purchases
            Metric.Avatar -> if (avatarSet) 1 else 0
            Metric.Friends -> friends
            Metric.Completed -> lib?.entries?.values?.count { it.status == ListStatus.COMPLETED } ?: 0
            Metric.Chat -> chatMessages
            Metric.Telegram -> if (tgJoined) 1 else 0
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
                    emit(GameEvent("Достижение: ${a.title}", text, GameEvent.Kind.Achievement, coins = a.reward))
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
            for (l in (levelBefore + 1)..minOf(after, MAX_LEVEL)) {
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
            emit(GameEvent("Новый уровень: $after", text, GameEvent.Kind.Level, coins = reward))
        }
        evaluate()
        touch()
    }

    /** Всплывающее уведомление + запись в «Уведомления». */
    private fun emit(e: GameEvent) {
        events += e
        Notifications.log(e)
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
        .put("nights", JSONArray(nights.toList()))
        .put("bestDay", bestDay)
        .put("avatarSet", avatarSet)
        .put("friends", friends)
        .put("chat", chatMessages)
        .put("tg", tgJoined)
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
        o.optJSONArray("owned").strings().forEach { if (it !in owned && item(it) != null) owned += it }
        achievements.clear()
        achievements += o.optJSONArray("achievements").strings()
        // 5.2: «ep1» → «first_ep» (без повторной награды).
        if ("ep1" in achievements && "first_ep" !in achievements) achievements += "first_ep"
        completedKeys.clear()
        completedKeys += o.optJSONArray("completed").strings()
        purchases = o.optInt("purchases")
        nights.clear()
        nights += o.optJSONArray("nights").strings()
        // До 5.4 хранился только факт ночного просмотра.
        if (nights.isEmpty() && o.optBoolean("night")) nights += "legacy"
        bestDay = o.optInt("bestDay", o.optInt("dayEpisodes"))
        avatarSet = o.optBoolean("avatarSet")
        friends = o.optInt("friends")
        chatMessages = o.optInt("chat")
        tgJoined = o.optBoolean("tg")
        dayKey = o.optString("dayKey")
        dayEpisodes = o.optInt("dayEpisodes")
        dailyLast = o.optString("dailyLast")
        dailyStreak = o.optInt("dailyStreak")
        updatedAt = o.optLong("updatedAt")
        // Достижение открывает свой предмет, даже если он появился в новой версии; уровень — подарки.
        ITEMS.filter { it.achievement != null && it.achievement in achievements && it.id !in owned }.forEach { owned += it.id }
        val lvl = level
        ITEMS.filter { it.giftLevel != null && it.giftLevel <= lvl && it.id !in owned }.forEach { owned += it.id }
        // Предметы, убранные в 5.4, снимаются.
        if (title(activeTitle) == null || activeTitle !in owned) activeTitle = DEFAULT_TITLE
        if (activeFrame != null && (frame(activeFrame) == null || activeFrame !in owned)) activeFrame = null
    }

    /** Слияние с аккаунтом: за основу берётся состояние с большим опытом, предметы и достижения объединяются. */
    fun mergeJson(remote: JSONObject?) {
        if (remote == null) return
        val local = exportJson()
        val base = if (remote.optLong("xp") > xp || (remote.optLong("xp") == xp && remote.optLong("updatedAt") > updatedAt)) remote else local
        val ownedAll = owned.toSet() + remote.optJSONArray("owned").strings()
        val achAll = achievements.toSet() + remote.optJSONArray("achievements").strings()
        val doneAll = completedKeys + remote.optJSONArray("completed").strings()
        val nightsAll = nights + remote.optJSONArray("nights").strings()
        val best = maxOf(bestDay, remote.optInt("bestDay"))
        val chatMax = maxOf(chatMessages, remote.optInt("chat"))
        val tgAny = tgJoined || remote.optBoolean("tg")
        load(base)
        chatMessages = chatMax
        tgJoined = tgAny
        ownedAll.forEach { if (it !in owned && item(it) != null) owned += it }
        achAll.forEach { if (it !in achievements) achievements += it }
        completedKeys += doneAll
        nights += nightsAll
        bestDay = maxOf(bestDay, best)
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
