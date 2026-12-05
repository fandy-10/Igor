package com.example.kodikclient.ui

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.ActivityInfo
import android.net.Uri
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.FrameLayout
import androidx.activity.OnBackPressedCallback
import androidx.activity.viewModels
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.core.view.isVisible
import androidx.core.view.updatePadding
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import androidx.recyclerview.widget.LinearLayoutManager
import com.example.kodikclient.R
import com.example.kodikclient.databinding.ActivityAnimeBinding
import kotlinx.coroutines.launch

class AnimeActivity : AppCompatActivity() {

    private lateinit var binding: ActivityAnimeBinding
    private val viewModel: AnimeViewModel by viewModels()
    private val episodeAdapter = EpisodeAdapter { viewModel.play(it) }

    private var studioNames: List<String> = emptyList()
    private var loadedUrl: String? = null

    private var fullscreenView: View? = null
    private var fullscreenCallback: WebChromeClient.CustomViewCallback? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityAnimeBinding.inflate(layoutInflater)
        setContentView(binding.root)

        ViewCompat.setOnApplyWindowInsetsListener(binding.content) { v, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())
            v.updatePadding(left = bars.left, top = bars.top, right = bars.right, bottom = bars.bottom)
            insets
        }

        setupWebView()
        setupSearch()
        setupStudios()

        binding.episodeList.layoutManager = LinearLayoutManager(this)
        binding.episodeList.adapter = episodeAdapter

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (fullscreenView != null) {
                    exitFullscreen()
                } else {
                    isEnabled = false
                    onBackPressedDispatcher.onBackPressed()
                }
            }
        })

        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.state.collect(::render)
            }
        }

        val initialTitle = intent.getStringExtra(EXTRA_TITLE)
        if (savedInstanceState == null && !initialTitle.isNullOrBlank()) {
            binding.searchInput.setText(initialTitle)
            viewModel.search(initialTitle)
        }
    }

    // ---------- WebView ----------

    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() = with(binding.webView) {
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.mediaPlaybackRequiresUserGesture = false
        settings.loadWithOverviewMode = true
        settings.useWideViewPort = true
        settings.setSupportMultipleWindows(false)
        setBackgroundColor(0xFF000000.toInt())

        webViewClient = object : WebViewClient() {
            // Внутри плеера можно ходить по его страницам; переходы на чужие домены (реклама, всплывашки) блокируются.
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                if (!request.isForMainFrame) return false
                val playerHost = loadedUrl?.let { Uri.parse(it).host } ?: return false
                return request.url.host != playerHost
            }
        }

        webChromeClient = object : WebChromeClient() {
            override fun onShowCustomView(view: View, callback: CustomViewCallback) {
                enterFullscreen(view, callback)
            }

            override fun onHideCustomView() {
                exitFullscreen()
            }
        }
    }

    private fun loadEpisode(url: String) {
        if (url == loadedUrl) return
        loadedUrl = url
        binding.playerPlaceholder.isVisible = false
        binding.webView.loadUrl(url)
    }

    private fun enterFullscreen(view: View, callback: WebChromeClient.CustomViewCallback) {
        if (fullscreenView != null) {
            callback.onCustomViewHidden()
            return
        }
        fullscreenView = view
        fullscreenCallback = callback

        binding.fullscreenContainer.addView(
            view,
            FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
        )
        binding.fullscreenContainer.isVisible = true
        binding.content.isVisible = false

        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        WindowCompat.getInsetsController(window, window.decorView).apply {
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
            hide(WindowInsetsCompat.Type.systemBars())
        }
    }

    private fun exitFullscreen() {
        val view = fullscreenView ?: return
        binding.fullscreenContainer.removeView(view)
        binding.fullscreenContainer.isVisible = false
        binding.content.isVisible = true

        fullscreenView = null
        fullscreenCallback?.onCustomViewHidden()
        fullscreenCallback = null

        requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
        WindowCompat.getInsetsController(window, window.decorView)
            .show(WindowInsetsCompat.Type.systemBars())
    }

    // ---------- Поиск и студии ----------

    private fun setupSearch() {
        binding.searchButton.setOnClickListener { submitSearch() }
        binding.searchInput.setOnEditorActionListener { _, actionId, _ ->
            if (actionId == EditorInfo.IME_ACTION_SEARCH) {
                submitSearch(); true
            } else false
        }
    }

    private fun submitSearch() {
        val imm = getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(binding.searchInput.windowToken, 0)
        binding.searchInput.clearFocus()
        viewModel.search(binding.searchInput.text?.toString().orEmpty())
    }

    private fun setupStudios() {
        binding.studioSpinner.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
                viewModel.selectStudio(position)
            }

            override fun onNothingSelected(parent: AdapterView<*>?) = Unit
        }
    }

    // ---------- Render ----------

    private fun render(state: AnimeUiState) {
        binding.progress.isVisible = state.isLoading

        val names = state.studios.map { "${it.title} (${it.episodes.size})" }
        if (names != studioNames) {
            studioNames = names
            binding.studioSpinner.adapter =
                ArrayAdapter(this, android.R.layout.simple_spinner_item, names).apply {
                    setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item)
                }
        }
        binding.studioSpinner.isVisible = names.isNotEmpty()
        if (names.isNotEmpty() && binding.studioSpinner.selectedItemPosition != state.selectedStudio) {
            binding.studioSpinner.setSelection(state.selectedStudio, false)
        }

        episodeAdapter.submitList(state.episodes)
        episodeAdapter.playingUrl = state.playingUrl

        val status = when {
            state.isLoading -> null
            state.missingToken -> getString(R.string.no_token)
            state.error != null -> state.error
            state.searched && state.studios.isEmpty() -> getString(R.string.empty_results)
            else -> null
        }
        binding.statusText.text = status
        binding.statusText.isVisible = status != null

        state.playingUrl?.let(::loadEpisode)
    }

    // ---------- Lifecycle ----------

    override fun onResume() {
        super.onResume()
        binding.webView.onResume()
    }

    override fun onPause() {
        binding.webView.onPause()
        super.onPause()
    }

    override fun onDestroy() {
        binding.webView.apply {
            stopLoading()
            (parent as? ViewGroup)?.removeView(this)
            destroy()
        }
        super.onDestroy()
    }

    companion object {
        const val EXTRA_TITLE = "extra_title"

        fun newIntent(context: Context, title: String): Intent =
            Intent(context, AnimeActivity::class.java).putExtra(EXTRA_TITLE, title)
    }
}
