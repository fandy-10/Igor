package com.animedroch.app.data

import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/**
 * Есть ли у телефона доступ в интернет. Сеть считается рабочей, когда система подтвердила
 * выход в интернет (NET_CAPABILITY_VALIDATED), а не просто подключилась к Wi-Fi.
 */
object NetworkMonitor {
    var online by mutableStateOf(true)
        private set

    private var cm: ConnectivityManager? = null
    private val main = Handler(Looper.getMainLooper())

    fun init(context: Context) {
        if (cm != null) return
        val manager = context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        cm = manager
        update()
        runCatching {
            manager.registerDefaultNetworkCallback(object : ConnectivityManager.NetworkCallback() {
                override fun onAvailable(network: Network) = update()
                override fun onCapabilitiesChanged(network: Network, caps: NetworkCapabilities) = update()
                override fun onLost(network: Network) = update()
            })
        }
    }

    /** Перепроверить вручную (кнопка «Повторить»). */
    fun recheck() {
        online = check()
    }

    private val confirmOffline = Runnable { if (!check()) online = false }

    /**
     * Сеть появилась — сразу «онлайн». Пропала — ждём пару секунд: при возврате в приложение
     * Android ненадолго сообщает «нет сети», и заглушка не должна мигать.
     */
    private fun update() {
        main.post {
            if (check()) {
                main.removeCallbacks(confirmOffline)
                online = true
            } else {
                main.removeCallbacks(confirmOffline)
                main.postDelayed(confirmOffline, OFFLINE_GRACE_MS)
            }
        }
    }

    private const val OFFLINE_GRACE_MS = 2_500L

    private fun check(): Boolean {
        val manager = cm ?: return true
        val caps = manager.getNetworkCapabilities(manager.activeNetwork) ?: return false
        return caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) &&
            caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
    }
}
