import com.android.build.api.artifact.SingleArtifact
import com.android.build.api.variant.HostTestBuilder
import groovy.json.JsonSlurper
import org.gradle.api.artifacts.component.ModuleComponentIdentifier
import org.gradle.api.artifacts.result.ResolvedComponentResult
import org.gradle.api.artifacts.result.ResolvedDependencyResult
import org.gradle.api.tasks.testing.logging.TestExceptionFormat

// The application's own part: its screens and its widget, and what is to be its timers. It packs
// the rules, the application's data and the libraries of its screens and its widget (ADR 0021).
// docs/components/application.md says what each task below is for.
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "io.github.vronnblom.recipes"
    // The platform that the Compose libraries ask for. It says what the code may call, and
    // nothing of the phones that the application runs on.
    compileSdk {
        version = release(37) { minorApiLevel = 1 }
    }

    defaultConfig {
        // A phone takes an application with another identifier for another application. It never changes.
        applicationId = "io.github.vronnblom.recipes"
        // Android 10.
        minSdk = 29
        targetSdk = 37
        // What a release is numbered by. A pull request raises both together with their section of
        // the CHANGELOG, and tools/release_check.py holds them to it (docs/components/releases.md).
        versionCode = 4
        versionName = "0.4.0"
        // What starts the tests that run on an emulator, in the application's workflow.
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        debug {
            // A build that is no release is another application to a phone: it installs beside
            // the released one, and can never take its place (ADR 0022).
            applicationIdSuffix = ".debug"
        }
    }

    buildFeatures {
        compose = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testOptions {
        unitTests {
            // The tests of the screens run on a plain JVM, and read the packed data and the
            // application's name as a phone would.
            isIncludeAndroidResources = true
        }
    }
}

// The Android that the tests of the screens run on, as one file of Robolectric's. Gradle fetches
// it as it fetches every library, from where the settings say, so that Robolectric fetches
// nothing by itself.
val robolectricAndroid: Configuration = configurations.create("robolectricAndroid") {
    isCanBeConsumed = false
}

dependencies {
    implementation(project(":rules"))
    implementation(libs.activity.compose)
    implementation(libs.compose.foundation)
    implementation(libs.compose.material3)
    implementation(libs.compose.ui)
    implementation(libs.core.remoteviews)
    // It reads the application's data, so it is packed. It is JetBrains's (ADR 0021).
    implementation(libs.kotlinx.serialization.json)

    // Only the tests use these. None is packed into the application.
    testImplementation(libs.kotlin.test.junit)
    testImplementation(libs.junit)
    testImplementation(libs.compose.ui.test.junit4)
    testImplementation(libs.robolectric)
    testImplementation(libs.roborazzi)
    robolectricAndroid(libs.robolectric.android) { isTransitive = false }
    androidTestImplementation(libs.junit)
    androidTestImplementation(libs.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.test.runner)
}

val noData = "The application's data is not built. Run this in the repository's root first: python3 tools/build_site.py --app"

/** Packs the application's data, which tools/build_site.py wrote, among the application's own files. */
abstract class PackData : DefaultTask() {
    @get:Internal
    abstract val data: DirectoryProperty

    // The build's own mark on the folder is no part of the data.
    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    val files: FileTree
        get() = data.asFileTree.matching { exclude(".*") }

    @get:Input
    abstract val missing: Property<String>

    @get:OutputDirectory
    abstract val assets: DirectoryProperty

    @get:Inject
    abstract val fileSystem: FileSystemOperations

    @TaskAction
    fun pack() {
        if (!data.get().file("data.json").asFile.isFile) {
            throw GradleException(missing.get())
        }
        val packed = files
        fileSystem.sync {
            from(packed)
            into(assets.dir("data"))
        }
    }
}

/**
 * Writes the two names that a phone shows of the application, each in every site language, as the
 * application's data has them (ADR 0021): the application's name under its icon, which is the
 * site's title, and the widget's name where a phone lists the widgets, which is the shopping
 * list's title. A phone in no site language gets the first one's.
 */
abstract class WriteName : DefaultTask() {
    /** The folder of the application's data: data.json, and a file for each site language. */
    @get:Internal
    abstract val data: DirectoryProperty

    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    val files: FileTree
        get() = data.asFileTree.matching { include("*.json") }

    /** What a build that is no release adds to its name, so that it is told from the released application. */
    @get:Input
    abstract val suffix: Property<String>

    @get:Input
    abstract val missing: Property<String>

    @get:OutputDirectory
    abstract val res: DirectoryProperty

    @TaskAction
    fun write() {
        val file = data.get().file("data.json").asFile
        if (!file.isFile) {
            throw GradleException(missing.get())
        }
        val languages = (JsonSlurper().parse(file) as Map<*, *>)["languages"] as List<*>
        val folder = res.get().asFile
        folder.deleteRecursively()
        languages.forEachIndexed { index, entry ->
            val language = entry as Map<*, *>
            val code = language["code"] as String
            val name = (language["title"] as String) + suffix.get()
            // The site text of the shopping list's title, which the widget's own heading shows too.
            val texts = (JsonSlurper().parse(data.get().file("$code.json").asFile) as Map<*, *>)["texts"] as Map<*, *>
            val widget = texts["list_title"] as String
            // Android names a language of three letters in another way than one of two.
            val named = if (code.length == 2) "values-$code" else "values-b+$code"
            for (values in if (index == 0) listOf("values", named) else listOf(named)) {
                val strings = folder.resolve("$values/strings.xml")
                strings.parentFile.mkdirs()
                strings.writeText(
                    "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<resources>\n" +
                        "    <string name=\"app_name\">${escaped(name)}</string>\n" +
                        "    <string name=\"widget_name\">${escaped(widget)}</string>\n</resources>\n",
                )
            }
        }
    }

    // A text of a resource file: what XML reads as markup, and what Android reads as its own.
    private fun escaped(text: String): String = text
        .replace("&", "&amp;").replace("<", "&lt;")
        .replace("\\", "\\\\").replace("'", "\\'").replace("\"", "\\\"")
        .let { if (it.startsWith("@") || it.startsWith("?")) "\\$it" else it }
}

/** Lists every library that the application packs, for the screen that shows their licences. */
abstract class ListPacked : DefaultTask() {
    @get:Input
    abstract val root: Property<ResolvedComponentResult>

    @get:OutputDirectory
    abstract val assets: DirectoryProperty

    @TaskAction
    fun list() {
        val seen = LinkedHashSet<ResolvedComponentResult>()
        val left = ArrayDeque(listOf(root.get()))
        while (left.isNotEmpty()) {
            val component = left.removeFirst()
            if (seen.add(component)) {
                component.dependencies.filterIsInstance<ResolvedDependencyResult>().forEach { left.add(it.selected) }
            }
        }
        val modules = seen.mapNotNull { it.id as? ModuleComponentIdentifier }.sortedWith(compareBy({ it.group }, { it.module }))
            .map { "${it.group}:${it.module}:${it.version}" }
        val list = assets.get().file("licences/packed.txt").asFile
        list.parentFile.mkdirs()
        list.writeText(modules.joinToString("\n", postfix = "\n"))
    }
}

// The application's data is in _app/ of the repository, where the build script writes it.
val appData = rootDir.resolve("../_app")

androidComponents {
    // The tests are the same for both kinds of build, and are run once.
    beforeVariants(selector().withBuildType("release")) { it.hostTests[HostTestBuilder.UNIT_TEST_TYPE]?.enable = false }

    onVariants { variant ->
        val named = variant.name.replaceFirstChar { it.uppercase() }
        val pack = tasks.register<PackData>("pack${named}Data") {
            data.set(appData)
            missing.set(noData)
        }
        variant.sources.assets?.addGeneratedSourceDirectory(pack, PackData::assets)
        val name = tasks.register<WriteName>("write${named}Name") {
            data.set(appData)
            suffix.set(if (variant.buildType == "release") "" else " (${variant.buildType})")
            missing.set(noData)
        }
        variant.sources.res?.addGeneratedSourceDirectory(name, WriteName::res)
        val list = tasks.register<ListPacked>("list${named}Packed") {
            root.set(variant.runtimeConfiguration.incoming.resolutionResult.rootComponent)
        }
        variant.sources.assets?.addGeneratedSourceDirectory(list, ListPacked::assets)

        // A test reads each built file as a phone would get it: its identifier, its permissions
        // and its setting for Android's backup. The release's file is read before anything signs it.
        val built = variant.artifacts.get(SingleArtifact.APK)
        tasks.withType<Test>().configureEach {
            inputs.dir(built).withPropertyName("built$named").withPathSensitivity(PathSensitivity.RELATIVE)
            systemProperty("recipes.built.${variant.name}", built.get().asFile.path)
        }
    }
}

val androidForTests = tasks.register<Sync>("androidForTests") {
    from(robolectricAndroid)
    into(layout.buildDirectory.dir("robolectric"))
}

tasks.withType<Test>().configureEach {
    dependsOn(androidForTests)
    systemProperty("robolectric.offline", "true")
    systemProperty("robolectric.dependency.dir", layout.buildDirectory.dir("robolectric").get().asFile.path)
    // The tool of the Android SDK that reads a built file.
    systemProperty("recipes.aapt2", androidComponents.sdkComponents.aapt2.get().executable.get().asFile.path)
    // The pictures of the screens are committed beside their tests. A test fails on a screen
    // that no longer looks like its picture, and -Precipes.pictures=record takes them anew.
    val record = providers.gradleProperty("recipes.pictures").orNull == "record"
    systemProperty(if (record) "roborazzi.test.record" else "roborazzi.test.verify", "true")
    inputs.dir(layout.projectDirectory.dir("src/test/pictures")).withPropertyName("pictures").withPathSensitivity(PathSensitivity.RELATIVE)
    // The tables of cases are the site's, in tests/ of the repository. The tests of the screens hold
    // a screen to them. They are named as an input, or a changed table would run no test.
    val tables = rootDir.resolve("../tests")
    inputs.files(fileTree(tables) { include("*.json") }).withPropertyName("tablesOfCases").withPathSensitivity(PathSensitivity.NAME_ONLY)
    systemProperty("recipes.tables", tables.path)
    testLogging {
        events("failed")
        showStandardStreams = true
        exceptionFormat = TestExceptionFormat.FULL
    }
}
