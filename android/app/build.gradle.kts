// The application's own part: where the screens, the widget and the timers are to be.
// It has none yet, and packs the rules alone (ADR 0021).
plugins {
    alias(libs.plugins.android.application)
}

android {
    namespace = "io.github.vronnblom.recipes"
    compileSdk = 37

    defaultConfig {
        // A phone takes an application with another identifier for another application. It never changes.
        applicationId = "io.github.vronnblom.recipes"
        // Android 10.
        minSdk = 29
        targetSdk = 37
        versionCode = 1
        versionName = "0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    implementation(project(":rules"))
}
