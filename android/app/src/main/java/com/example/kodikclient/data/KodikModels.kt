package com.example.kodikclient.data

import com.google.gson.annotations.SerializedName

data class SearchResponse(
    @SerializedName("results") val results: List<VideoResult>?,
    @SerializedName("error") val error: String?
)

data class VideoResult(
    @SerializedName("id") val id: String,
    @SerializedName("title") val title: String?,
    @SerializedName("link") val link: String?,
    @SerializedName("translation") val translation: Translation?,
    @SerializedName("seasons") val seasons: Map<String, Season>?
)

data class Translation(
    @SerializedName("id") val id: Int,
    @SerializedName("title") val title: String?
)

data class Season(
    @SerializedName("episodes") val episodes: Map<String, String>?
)
