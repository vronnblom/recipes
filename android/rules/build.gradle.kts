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
    // The stored list and the data file that a list adds up from are JSON, and the rules read both
    // with it. It is JetBrains's, and the application packs it already (ADR 0021).
    implementation(libs.kotlinx.serialization.json)

    testImplementation(libs.kotlin.test.junit)
    testImplementation(libs.junit)
}

tasks.test {
    // The tables of cases are the site's, in tests/ of the repository. They are named as an input,
    // or Gradle takes the tests for up to date when only a table has changed.
    val tables = rootDir.resolve("../tests")
    inputs.files(fileTree(tables) { include("*.json") })
        .withPropertyName("tablesOfCases")
        .withPathSensitivity(PathSensitivity.NAME_ONLY)
    systemProperty("recipes.tables", tables.path)
    // The comparison on the repository's own recipes adds them up with the site's script, which
    // Node runs, and with the Kotlin. Both read the application's data, which tools/build_site.py
    // wrote into _app/ of the repository. Each file that decides the result is an input.
    val repository = rootDir.resolve("..")
    inputs.files(fileTree(repository.resolve("_app")) { include("*.json") })
        .withPropertyName("applicationsData")
        .withPathSensitivity(PathSensitivity.NAME_ONLY)
    inputs.files(repository.resolve("site/static/shopping-list.js"), repository.resolve("tests/js/own-recipes.js"))
        .withPropertyName("sitesScript")
        .withPathSensitivity(PathSensitivity.NAME_ONLY)
    systemProperty("recipes.data", repository.resolve("_app").path)
    systemProperty("recipes.repository", repository.path)
    testLogging {
        events("failed")
        showStandardStreams = true
    }
}
