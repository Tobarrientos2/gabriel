// MVP GABRIEL - Build cavernícola
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.grabriel.assistant"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.grabriel.assistant"
        minSdk = 26 // Wear OS 5 = API 34 pero funciona desde 26
        targetSdk = 34
        versionCode = 1
        versionName = "0.1-mvp"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation("androidx.core:core-ktx:1.12.0")
    implementation("androidx.wear:wear:1.3.0")
    implementation("androidx.wear.compose:compose-material:1.3.0")
    // Porcupine para ey gabriel - agregar después
    // implementation("ai.picovoice:porcupine-android:3.0.3")
    implementation("androidx.lifecycle:lifecycle-service:2.7.0")
}
