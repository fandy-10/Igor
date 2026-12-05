package com.animedroch.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.mutableStateListOf
import org.json.JSONArray

/** Недавние запросы и последний введённый текст поиска (сохраняются между запусками). */
object SearchHistory {
    private const val MAX = 12
    private var prefs: SharedPreferences? = null
    val recent = mutableStateListOf<String>()

    fun init(context: Context) {
        val p = context.getSharedPreferences("search", Context.MODE_PRIVATE)
        prefs = p
        recent.clear()
        runCatching {
            val a = JSONArray(p.getString("recent", "[]"))
            for (i in 0 until a.length()) a.optString(i).takeIf { it.isNotBlank() }?.let { recent += it }
        }
    }

    fun savedQuery(key: String): String = prefs?.getString("q_$key", null).orEmpty()

    fun saveQuery(key: String, query: String) {
        prefs?.edit()?.putString("q_$key", query)?.apply()
    }

    fun add(query: String) {
        val q = query.trim()
        if (q.length < 2) return
        recent.removeAll { it.equals(q, ignoreCase = true) }
        recent.add(0, q)
        while (recent.size > MAX) recent.removeAt(recent.lastIndex)
        store()
    }

    fun remove(query: String) {
        recent.remove(query)
        store()
    }

    fun clear() {
        recent.clear()
        store()
    }

    private fun store() {
        prefs?.edit()?.putString("recent", JSONArray(recent.toList()).toString())?.apply()
    }
}

/**
 * Нечёткий поиск: находит тайтл при опечатках, неправильной раскладке клавиатуры
 * («yfhenj» → «наруто») и по транслиту («naruto» ↔ «наруто»).
 */
object Fuzzy {
    private const val EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`"
    private const val RU = "йцукенгшщзхъфывапролджэячсмитьбюё"

    private val TRANSLIT = mapOf(
        'а' to "a", 'б' to "b", 'в' to "v", 'г' to "g", 'д' to "d", 'е' to "e", 'ё' to "e", 'ж' to "zh", 'з' to "z",
        'и' to "i", 'й' to "y", 'к' to "k", 'л' to "l", 'м' to "m", 'н' to "n", 'о' to "o", 'п' to "p", 'р' to "r",
        'с' to "s", 'т' to "t", 'у' to "u", 'ф' to "f", 'х' to "h", 'ц' to "ts", 'ч' to "ch", 'ш' to "sh", 'щ' to "sch",
        'ъ' to "", 'ы' to "y", 'ь' to "", 'э' to "e", 'ю' to "yu", 'я' to "ya",
    )

    fun normalize(s: String): String =
        s.lowercase().replace('ё', 'е')
            .map { if (it.isLetterOrDigit()) it else ' ' }
            .joinToString("")
            .trim()
            .replace(Regex("\\s+"), " ")

    /** Текст, набранный не в той раскладке. */
    fun layoutSwap(s: String): String = s.lowercase().map { c ->
        val i = EN.indexOf(c)
        val j = RU.indexOf(c)
        when {
            i >= 0 -> RU[i]
            j >= 0 -> EN[j]
            else -> c
        }
    }.joinToString("")

    fun translit(s: String): String = buildString { s.lowercase().forEach { c -> append(TRANSLIT[c] ?: c.toString()) } }

    /** Расстояние Дамерау — Левенштейна (с перестановкой соседних букв). */
    fun distance(a: String, b: String): Int {
        if (a == b) return 0
        if (a.isEmpty()) return b.length
        if (b.isEmpty()) return a.length
        val d = Array(a.length + 1) { IntArray(b.length + 1) }
        for (i in 0..a.length) d[i][0] = i
        for (j in 0..b.length) d[0][j] = j
        for (i in 1..a.length) {
            for (j in 1..b.length) {
                val cost = if (a[i - 1] == b[j - 1]) 0 else 1
                var v = minOf(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
                if (i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1]) v = minOf(v, d[i - 2][j - 2] + 1)
                d[i][j] = v
            }
        }
        return d[a.length][b.length]
    }

    /** Похожесть слова запроса на слово названия (0…1); недописанное слово тоже подходит. */
    private fun wordSimilarity(q: String, t: String): Double {
        if (t.startsWith(q) && q.length >= 2) return 1.0
        if (q.length <= 2) return if (q == t) 1.0 else 0.0
        val full = distance(q, t)
        val prefix = if (t.length > q.length) distance(q, t.take(q.length)) else full
        val d = minOf(full, prefix)
        val allowed = when {
            q.length <= 4 -> 1
            q.length <= 8 -> 2
            else -> 3
        }
        if (d > allowed) return 0.0
        return 1.0 - d.toDouble() / (q.length + 1)
    }

    private fun scoreOne(qn: String, cn: String): Double {
        if (qn.isEmpty() || cn.isEmpty()) return 0.0
        if (cn.contains(qn)) return 1.0
        val qc = qn.replace(" ", "")
        val cc = cn.replace(" ", "")
        if (qc.length >= 3 && cc.contains(qc)) return 0.97
        val qt = qn.split(' ').filter { it.isNotEmpty() }
        val ct = cn.split(' ').filter { it.isNotEmpty() }
        var total = 0.0
        var weight = 0.0
        qt.forEach { w ->
            val best = ct.maxOfOrNull { wordSimilarity(w, it) } ?: 0.0
            total += best * w.length
            weight += w.length
        }
        val tokens = if (weight > 0) total / weight else 0.0
        // Слитное сравнение — когда в запросе пропущен или лишний пробел.
        val joined = if (qc.length >= 4) wordSimilarity(qc, cc) * 0.95 else 0.0
        return maxOf(tokens, joined)
    }

    /** Насколько названия подходят под запрос (0…1). */
    fun score(query: String, names: List<String>): Double {
        val variants = queryForms(query)
        var best = 0.0
        names.forEach { name ->
            val n = normalize(name)
            val nLat = normalize(translit(name))
            variants.forEach { v ->
                best = maxOf(best, scoreOne(v, n), scoreOne(v, nLat))
            }
        }
        return best
    }

    /** Запрос как есть, в другой раскладке и транслитом. */
    fun queryForms(query: String): List<String> {
        val q = normalize(query)
        if (q.isEmpty()) return emptyList()
        return listOf(q, normalize(layoutSwap(q)), normalize(translit(q))).filter { it.isNotEmpty() }.distinct()
    }

    /** Упрощённые запросы для онлайн-поиска: другая раскладка и «корни» слов. */
    fun relaxedQueries(query: String): List<String> {
        val q = normalize(query)
        if (q.isEmpty()) return emptyList()
        val words = q.split(' ').filter { it.isNotEmpty() }
        val stems = words.joinToString(" ") { w -> if (w.length <= 4) w else w.take(maxOf(4, (w.length * 0.6).toInt())) }
        val longest = words.maxByOrNull { it.length }?.let { w -> if (w.length <= 4) w else w.take(maxOf(4, (w.length * 0.6).toInt())) }
        val swapped = normalize(layoutSwap(q))
        return listOfNotNull(swapped.takeIf { it != q }, stems.takeIf { it != q }, longest?.takeIf { it != stems && it.length >= 3 })
            .distinct()
    }
}

/** Поиск по встроенному каталогу и онлайн с учётом опечаток. */
object SmartSearch {
    private const val THRESHOLD = 0.72

    fun local(query: String): List<Anime> {
        if (query.isBlank()) return emptyList()
        return Catalog.all
            .map { it to Fuzzy.score(query, listOfNotNull(it.title, it.altTitle)) }
            .filter { it.second >= THRESHOLD }
            .sortedByDescending { it.second }
            .map { it.first }
    }

    /** Онлайн-поиск: если по запросу как есть мало результатов — пробуем исправленные варианты. */
    suspend fun online(query: String): List<Anime> {
        val direct = OnlineCatalog.search(query)
        if (direct.size >= 6) return direct
        val variants = (Fuzzy.relaxedQueries(query) + local(query).take(2).mapNotNull { it.altTitle ?: it.title }).distinct()
        val found = LinkedHashMap<Int, Anime>()
        for (v in variants) {
            if (found.size >= 24) break
            val list = try {
                OnlineCatalog.search(v)
            } catch (e: kotlinx.coroutines.CancellationException) {
                throw e
            } catch (_: Exception) {
                emptyList()
            }
            list.forEach { if (it.id !in found) found[it.id] = it }
        }
        val directIds = direct.map { it.id }.toSet()
        val ranked = found.values
            .filter { it.id !in directIds }
            .map { it to Fuzzy.score(query, listOfNotNull(it.title, it.altTitle)) }
            .filter { it.second >= 0.6 }
            .sortedByDescending { it.second }
            .map { it.first }
        return direct + ranked
    }
}
