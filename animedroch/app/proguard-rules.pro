# Данные разбираются вручную через org.json, рефлексии нет.
-dontwarn org.slf4j.**

# Мост JS -> Kotlin для YouTube-плеера во WebView.
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes JavascriptInterface
