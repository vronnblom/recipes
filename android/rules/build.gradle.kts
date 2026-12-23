import org.jetbrains.kotlin.gradle.dsl.JvmTarget

// The rules that follow from what a reader does, with nothing of Android in them,
// so that a plain JVM runs their tests (ADR 0021).
plugins {
    alias(libs.plugins.kotlin.jvm)
}

// The level the application's own part is built for. The JDK that runs the build may be newer.
java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

kotlin {
    compilerOptions {
        jvmTarget = JvmTarget.JVM_17
    }
}

dependencies {
    testImplementation(libs.kotlin.test.junit)
    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.serialization.json)
}

tasks.test {
    // The tables of cases are the site's, in tests/ of the repository. They are named as an input,
    // or Gradle takes the tests for up to date when only a table has changed.
    val tables = rootDir.resolve("../tests")
    inputs.files(fileTree(tables) { include("*.json") })
        .withPropertyName("tablesOfCases")
        .withPathSensitivity(PathSensitivity.NAME_ONLY)
    systemProperty("recipes.tables", tables.path)
    testLogging {
        events("failed")
        showStandardStreams = true
    }
}
