plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "com.animedroch.app"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.animedroch.app"
        minSdk = 24
        targetSdk = 35
        versionCode = 22
        versionName = "5.7.1"

        // Сервер аккаунтов (Supabase). Значения берутся из секретов GitHub Actions
        // SUPABASE_URL и SUPABASE_ANON_KEY, если они заданы, иначе — из gradle.properties.
        // anon key — публичный ключ клиента, доступ к данным ограничен политиками RLS.
        val supabaseUrl = (System.getenv("SUPABASE_URL")?.takeIf { it.isNotBlank() } ?: providers.gradleProperty("SUPABASE_URL").orNull ?: "").trim().trimEnd('/')
        val supabaseKey = (System.getenv("SUPABASE_ANON_KEY")?.takeIf { it.isNotBlank() } ?: providers.gradleProperty("SUPABASE_ANON_KEY").orNull ?: "").trim()
        buildConfigField("String", "SUPABASE_URL", "\"$supabaseUrl\"")
        buildConfigField("String", "SUPABASE_ANON_KEY", "\"$supabaseKey\"")

        // Токен Kodik API: секрет GitHub Actions KODIK_TOKEN, иначе значение из gradle.properties.
        val kodikToken = (System.getenv("KODIK_TOKEN")?.takeIf { it.isNotBlank() } ?: providers.gradleProperty("KODIK_TOKEN").orNull ?: "").trim()
        buildConfigField("String", "KODIK_TOKEN", "\"$kodikToken\"")
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            // Подписываем debug-ключом, чтобы APK можно было сразу поставить на телефон.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
}

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(composeBom)
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.9.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")

    // Kodik API: Retrofit + Gson.
    implementation("com.squareup.retrofit2:retrofit:2.11.0")
    implementation("com.squareup.retrofit2:converter-gson:2.11.0")
    implementation("com.google.code.gson:gson:2.11.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("io.coil-kt:coil-compose:2.7.0")
    implementation("io.coil-kt:coil-gif:2.7.0")
    implementation("io.coil-kt:coil-video:2.7.0")
    // Размытие шапки профиля при прокрутке (на Android 12+ — настоящий blur, ниже — затемнение).
    implementation("dev.chrisbanes.haze:haze:1.1.1")

    // Плеер для прямых ссылок (MP4/HLS) на собственные или лицензированные видео.
    val media3 = "1.4.1"
    implementation("androidx.media3:media3-exoplayer:$media3")
    implementation("androidx.media3:media3-exoplayer-hls:$media3")
    implementation("androidx.media3:media3-ui:$media3")
}
