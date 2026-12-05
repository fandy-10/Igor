package com.animedroch.app.data.kodik

import com.animedroch.app.BuildConfig
import com.animedroch.app.data.Http
import com.google.gson.annotations.SerializedName
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

// ---------- Модели ответа /search ----------
// Поля nullable: Gson создаёт объекты без конструктора и не подставляет значения по умолчанию.

data class KodikSearchResponse(
    @SerializedName("total") val total: Int?,
    /** Kodik отвечает {"error": "..."} при неверном токене или параметрах. */
    @SerializedName("error") val error: String?,
    @SerializedName("results") val results: List<KodikResult>?,
)

data class KodikResult(
    @SerializedName("id") val id: String?,
    @SerializedName("type") val type: String?,
    @SerializedName("title") val title: String?,
    @SerializedName("title_orig") val titleOrig: String?,
    @SerializedName("year") val year: Int?,
    @SerializedName("link") val link: String?,
    @SerializedName("shikimori_id") val shikimoriId: String?,
    @SerializedName("translation") val translation: KodikTranslation?,
    @SerializedName("seasons") val seasons: Map<String, KodikSeason>?,
)

data class KodikTranslation(
    @SerializedName("id") val id: Int?,
    @SerializedName("title") val title: String?,
    @SerializedName("type") val type: String?,
)

data class KodikSeason(
    @SerializedName("link") val link: String?,
    /** Номер серии -> ссылка на веб-плеер (iframe), например "//kodik.info/seria/…". */
    @SerializedName("episodes") val episodes: Map<String, String>?,
)

// ---------- Retrofit ----------

interface KodikService {
    @GET("search")
    suspend fun search(
        @Query("token") token: String,
        @Query("title") title: String? = null,
        @Query("shikimori_id") shikimoriId: Int? = null,
        @Query("with_episodes") withEpisodes: Boolean = true,
        @Query("limit") limit: Int = 100,
    ): KodikSearchResponse
}

object ApiClient {
    private const val BASE_URL = "https://kodikapi.com/"

    val TOKEN: String get() = BuildConfig.KODIK_TOKEN

    private val okHttp: OkHttpClient by lazy {
        OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(15, TimeUnit.SECONDS)
            .addInterceptor { chain ->
                chain.proceed(chain.request().newBuilder().header("User-Agent", Http.USER_AGENT).build())
            }
            .build()
    }

    val kodik: KodikService by lazy {
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .client(okHttp)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(KodikService::class.java)
    }
}

// ---------- Группировка по студиям ----------

/** Серия Kodik: ссылка ведёт на веб-плеер, её открываем во WebView. */
data class KodikEpisode(val season: Int, val number: Int, val link: String)

/** "//kodik.info/…" -> "https://kodik.info/…". */
fun String.withHttps(): String = when {
    startsWith("//") -> "https:$this"
    startsWith("http://") -> "https://" + removePrefix("http://")
    else -> this
}

/** Все серии результата; у фильма сезонов нет — одна «серия» с общей ссылкой. */
fun KodikResult.episodeList(): List<KodikEpisode> {
    val s = seasons.orEmpty()
    if (s.isEmpty()) return link?.takeIf { it.isNotBlank() }?.let { listOf(KodikEpisode(1, 1, it.withHttps())) }.orEmpty()
    return s.flatMap { (seasonKey, season) ->
        val sn = seasonKey.toIntOrNull() ?: return@flatMap emptyList<KodikEpisode>()
        season.episodes.orEmpty().mapNotNull { (epKey, url) ->
            val n = epKey.toIntOrNull() ?: return@mapNotNull null
            if (url.isBlank()) null else KodikEpisode(sn, n, url.withHttps())
        }
    }
}

/**
 * Группирует результаты по названию студии (translation.title) и собирает серии из seasons.
 * Студии отсортированы по числу серий (самые полные — первыми).
 */
fun groupByStudio(results: List<KodikResult>): Map<String, List<KodikEpisode>> =
    results
        .filter { !it.translation?.title.isNullOrBlank() }
        .groupBy { it.translation!!.title!!.trim() }
        .mapValues { (_, items) ->
            items.flatMap { it.episodeList() }
                .distinctBy { it.season to it.number }
                .sortedWith(compareBy({ it.season }, { it.number }))
        }
        .filterValues { it.isNotEmpty() }
        .entries
        .sortedByDescending { it.value.size }
        .associate { it.key to it.value }
