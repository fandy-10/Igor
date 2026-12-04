package com.animedroch.app.data

data class Anime(
    val id: Int,
    val title: String,
    val titleJapanese: String?,
    val imageUrl: String?,
    val bannerUrl: String?,
    val score: Double?,
    val episodes: Int?,
    val type: String?,
    val year: Int?,
    val status: String?,
    val synopsis: String?,
    val genres: List<String>,
    val studios: List<String>,
    val rank: Int?,
    val members: Int?,
    val duration: String?,
    val rating: String?,
    val url: String? = null,
    val trailerUrl: String? = null,
)

data class Genre(val id: Int, val name: String)

/** Жанры MyAnimeList с русскими подписями (id совпадают с Jikan). */
val Genres = listOf(
    Genre(1, "Экшен"),
    Genre(2, "Приключения"),
    Genre(4, "Комедия"),
    Genre(8, "Драма"),
    Genre(10, "Фэнтези"),
    Genre(22, "Романтика"),
    Genre(24, "Фантастика"),
    Genre(36, "Повседневность"),
    Genre(14, "Ужасы"),
    Genre(7, "Детектив"),
    Genre(30, "Спорт"),
    Genre(37, "Сверхъестественное"),
    Genre(62, "Исекай"),
    Genre(19, "Музыка"),
)
