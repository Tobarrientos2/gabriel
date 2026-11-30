plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.grabriel.assistant"
    compileSdk = 34
    defaultConfig {
        applicationId = "com.grabriel.assistant"
        minSdk = 26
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
    implementation("androidx.lifecycle:lifecycle-service:2.7.0")
}
