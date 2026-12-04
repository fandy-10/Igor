package com.animedroch.app.data

data class Anime(
    val id: Int,
    val title: String,
    val altTitle: String?,
    val imageUrl: String?,
    val score: Double?,
    val episodes: Int?,
    val type: String?,
    val year: Int?,
    val status: String?,
    val synopsis: String?,
    val genres: List<String>,
    val studios: List<String> = emptyList(),
    val rank: Int? = null,
    val members: Int? = null,
    val duration: String? = null,
    val rating: String? = null,
    val url: String? = null,
    val trailerUrl: String? = null,
    val sections: List<String> = emptyList(),
    val local: Boolean = false,
)
