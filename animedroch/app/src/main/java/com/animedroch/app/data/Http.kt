package com.animedroch.app.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/** Небольшой HTTP-клиент для JSON API источников серий (без сторонних библиотек). */
object Http {
    const val USER_AGENT = "Animedroch/4.6 (Android)"

    /** GET: JSONObject / JSONArray при 200, null при 404, исключение при прочих ошибках. */
    suspend fun getJson(url: String, headers: Map<String, String> = emptyMap()): Any? = request(url, null, headers)

    /** POST application/x-www-form-urlencoded. */
    suspend fun postJson(url: String, form: Map<String, String>): Any? {
        val body = form.entries.joinToString("&") { (k, v) ->
            URLEncoder.encode(k, "UTF-8") + "=" + URLEncoder.encode(v, "UTF-8")
        }
        return request(url, body, emptyMap())
    }

    private suspend fun request(url: String, formBody: String?, headers: Map<String, String>): Any? = withContext(Dispatchers.IO) {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 10_000
        c.readTimeout = 15_000
        c.setRequestProperty("Accept", "application/json")
        c.setRequestProperty("User-Agent", USER_AGENT)
        headers.forEach { (k, v) -> c.setRequestProperty(k, v) }
        if (formBody != null) {
            c.requestMethod = "POST"
            c.doOutput = true
            c.setRequestProperty("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
            c.outputStream.use { it.write(formBody.toByteArray(Charsets.UTF_8)) }
        }
        try {
            when (val code = c.responseCode) {
                200 -> {
                    val text = c.inputStream.bufferedReader().use { it.readText() }.trim()
                    if (text.startsWith("[")) JSONArray(text) else JSONObject(text)
                }
                404 -> null
                else -> throw IOException("HTTP $code")
            }
        } finally {
            c.disconnect()
        }
    }
}
