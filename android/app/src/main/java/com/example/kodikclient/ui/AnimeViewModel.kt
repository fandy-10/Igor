package com.example.kodikclient.ui

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.kodikclient.BuildConfig
import com.example.kodikclient.data.ApiClient
import com.example.kodikclient.data.Episode
import com.example.kodikclient.data.Studio
import com.example.kodikclient.data.groupByStudio
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import retrofit2.HttpException
import java.io.IOException

data class AnimeUiState(
    val isLoading: Boolean = false,
    val error: String? = null,
    val missingToken: Boolean = false,
    val studios: List<Studio> = emptyList(),
    val selectedStudio: Int = 0,
    val playingUrl: String? = null,
    val searched: Boolean = false
) {
    val episodes: List<Episode>
        get() = studios.getOrNull(selectedStudio)?.episodes.orEmpty()
}

class AnimeViewModel : ViewModel() {

    private val api = ApiClient.api
    private val token = BuildConfig.KODIK_TOKEN

    private val _state = MutableStateFlow(AnimeUiState())
    val state: StateFlow<AnimeUiState> = _state.asStateFlow()

    private var searchJob: Job? = null

    fun search(title: String) {
        val query = title.trim()
        if (query.isEmpty()) return
        if (token.isBlank()) {
            _state.value = AnimeUiState(missingToken = true)
            return
        }

        searchJob?.cancel()
        searchJob = viewModelScope.launch {
            _state.update { it.copy(isLoading = true, error = null) }
            try {
                val response = api.search(token, query)
                val error = response.error
                if (error != null) {
                    _state.value = AnimeUiState(error = error, searched = true)
                } else {
                    _state.value = AnimeUiState(
                        studios = groupByStudio(response.results.orEmpty()),
                        searched = true
                    )
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: HttpException) {
                _state.value = AnimeUiState(error = "Ошибка сервера: HTTP ${e.code()}", searched = true)
            } catch (e: IOException) {
                _state.value = AnimeUiState(error = "Нет соединения: ${e.message}", searched = true)
            } catch (e: Exception) {
                _state.value = AnimeUiState(error = "Ошибка: ${e.message}", searched = true)
            }
        }
    }

    fun selectStudio(index: Int) {
        _state.update { if (it.selectedStudio == index) it else it.copy(selectedStudio = index) }
    }

    fun play(episode: Episode) {
        _state.update { it.copy(playingUrl = episode.url) }
    }
}
