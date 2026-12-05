package com.example.kodikclient.data

data class Episode(
    val title: String,
    val season: Int,
    val number: Int,
    val url: String
) {
    val isMovie: Boolean get() = season == 0
}

data class Studio(
    val id: Int?,
    val title: String,
    val episodes: List<Episode>
)

private const val UNKNOWN_STUDIO = "Без названия"

fun String.toAbsoluteUrl(): String = if (startsWith("//")) "https:$this" else this

fun VideoResult.toEpisodes(): List<Episode> {
    val name = title.orEmpty()
    val seasonMap = seasons
    if (seasonMap.isNullOrEmpty()) {
        return link?.let { listOf(Episode(name, season = 0, number = 1, url = it.toAbsoluteUrl())) }.orEmpty()
    }
    return seasonMap.flatMap { (seasonKey, season) ->
        val seasonNumber = seasonKey.toIntOrNull() ?: return@flatMap emptyList()
        season.episodes.orEmpty().mapNotNull { (episodeKey, url) ->
            episodeKey.toIntOrNull()?.let { Episode(name, seasonNumber, it, url.toAbsoluteUrl()) }
        }
    }
}

fun groupByStudio(results: List<VideoResult>): List<Studio> =
    results
        .groupBy { it.translation?.title?.takeIf(String::isNotBlank) ?: UNKNOWN_STUDIO }
        .map { (studioTitle, items) ->
            Studio(
                id = items.firstNotNullOfOrNull { it.translation?.id },
                title = studioTitle,
                episodes = items
                    .flatMap { it.toEpisodes() }
                    .distinctBy { it.url }
                    .sortedWith(compareBy<Episode>({ it.title }, { it.season }, { it.number }))
            )
        }
        .filter { it.episodes.isNotEmpty() }
        .sortedBy { it.title.lowercase() }
