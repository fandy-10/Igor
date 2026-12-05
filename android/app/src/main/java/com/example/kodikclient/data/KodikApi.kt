package com.example.kodikclient.data

import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

interface KodikApi {
    @GET("search")
    suspend fun search(
        @Query("token") token: String,
        @Query("title") title: String,
        @Query("with_episodes") withEpisodes: Boolean = true,
        @Query("limit") limit: Int = 100
    ): SearchResponse
}

object ApiClient {
    private const val BASE_URL = "https://kodikapi.com/"

    private val okHttp: OkHttpClient by lazy {
        OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(20, TimeUnit.SECONDS)
            .build()
    }

    val api: KodikApi by lazy {
        Retrofit.Builder()
            .baseUrl(BASE_URL)
            .client(okHttp)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(KodikApi::class.java)
    }
}
