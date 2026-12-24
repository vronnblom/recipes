package io.github.vronnblom.recipes

import java.io.File
import kotlin.test.assertContains
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue
import kotlin.test.fail
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner

/**
 * The files that the build makes, read as a phone gets them: the release before anything signs
 * it, and the build that is no release. What a phone lets the application do is decided here
 * and nowhere else, so each is read from the file itself, with the SDK's own tool (ADR 0021, ADR 0022).
 */
@RunWith(RobolectricTestRunner::class)
class BuiltFileTest {
    /**
     * Every permission of Android's that the built file may ask for: what the timers need, and no
     * other (ADR 0021). The first shows the notification that a timer rings by. The other two are
     * one thing under two names, to ring at the right minute: Android 12 knows the one, which is
     * asked of no later Android, and Android 13 and later know the other. The network is not among
     * them, so Android refuses the application every connection.
     */
    private val timers = listOf("android.permission.POST_NOTIFICATIONS", "android.permission.SCHEDULE_EXACT_ALARM", "android.permission.USE_EXACT_ALARM")

    /**
     * The one permission of the application's own. It lets the application alone send to its own
     * receivers. AndroidX adds it to every application, under the application's own identifier,
     * and it reaches nothing outside (ADR 0025). Another permission is a decision before it is a
     * line here.
     */
    private val allowed = listOf("DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION")

    private val identifier = "io.github.vronnblom.recipes"

    private fun built(kind: String): File {
        val folder = File(System.getProperty("recipes.built.$kind") ?: fail("recipes.built.$kind is not set: run the tests with Gradle"))
        return folder.listFiles { file -> file.extension == "apk" }.orEmpty().singleOrNull() ?: fail("$folder holds not one built file")
    }

    private fun aapt2(vararg arguments: String): String {
        val tool = System.getProperty("recipes.aapt2") ?: fail("recipes.aapt2 is not set: run the tests with Gradle")
        val process = ProcessBuilder(tool, *arguments).redirectErrorStream(true).start()
        val said = process.inputStream.bufferedReader().readText()
        assertEquals(0, process.waitFor(), said)
        return said
    }

    private fun badging(kind: String): String = aapt2("dump", "badging", built(kind).path)

    private fun manifest(kind: String): String = aapt2("dump", "xmltree", "--file", "AndroidManifest.xml", built(kind).path)

    /** The file that a resource is in the built file: a release names its files anew, and shorter. */
    private fun file(kind: String, resource: String): String =
        aapt2("dump", "resources", built(kind).path).substringAfter(" $resource\n", "").lineSequence().first().all("""\(file\) (\S+)""").singleOrNull()
            ?: fail("$kind has no $resource")

    /** The elements of the manifest with one name, each with all that stands in it. */
    private fun elements(kind: String, name: String): List<String> =
        manifest(kind).split(Regex("^\\s*E: ", RegexOption.MULTILINE)).filter { it.startsWith("$name ") }

    private fun String.all(pattern: String): List<String> = Regex(pattern, RegexOption.MULTILINE).findAll(this).map { it.groupValues[1] }.toList()

    @Test
    fun `the release has the decided identifier, and a build that is no release has another`() {
        assertEquals(listOf(identifier), badging("release").all("^package: name='([^']*)'"))
        assertEquals(listOf("$identifier.debug"), badging("debug").all("^package: name='([^']*)'"))
    }

    @Test
    fun `the built file asks for no permission outside the written list, and never for the network`() {
        for ((kind, own) in listOf("release" to identifier, "debug" to "$identifier.debug")) {
            val asked = badging(kind).all("^uses-permission[^:]*: name='([^']*)'")
            assertEquals(timers + allowed.map { "$own.$it" }, asked, kind)
            // The manifest itself says the same, in each of the ways it can ask.
            val elements = listOf("uses-permission", "uses-permission-sdk-23", "uses-permission-sdk-m").flatMap { elements(kind, it) }
            val names = elements.map { it.all("""android:name\([^)]*\)="([^"]*)"""").first() }
            assertEquals(timers + allowed.map { "$own.$it" }, names, kind)
            assertFalse("INTERNET" in manifest(kind), kind)
            // The older name of the two is asked of Android 12 alone: on a later Android the phone
            // would ask the reader to allow it in its settings, and the newer name needs no asking.
            assertEquals(
                listOf("android.permission.SCHEDULE_EXACT_ALARM" to "32"),
                elements.filter { "maxSdkVersion" in it }.map { it.all("""android:name\([^)]*\)="([^"]*)"""").first() to it.all("""android:maxSdkVersion\([^)]*\)=(\d+)""").first() },
                kind,
            )
        }
    }

    @Test
    fun `the timers' receiver is closed to other applications, and names no action that another could send`() {
        // ADR 0021: a timer rings by the phone's alarm, and is stopped from its notification. Both come to
        // the receiver as the application's own messages, by its name.
        for (kind in listOf("release", "debug")) {
            val receiver = elements(kind, "receiver").single { "$identifier.TimerBell\"" in it }
            assertContains(receiver, Regex("""android:exported\([^)]*\)=false"""), kind)
            assertFalse("android:permission(" in receiver, kind)
            assertFalse("intent-filter" in receiver, kind)
            assertFalse("action" in receiver.substringAfter("TimerBell"), kind)
            // No service: nothing of the application's runs while a timer counts, and it asks for no
            // permission to run in the foreground, to keep the phone awake or to start with the phone.
            val asked = badging(kind)
            for (never in listOf("FOREGROUND_SERVICE", "WAKE_LOCK", "RECEIVE_BOOT_COMPLETED", "USE_FULL_SCREEN_INTENT", "VIBRATE")) {
                assertFalse(never in asked, "$kind: $never")
            }
        }
    }

    @Test
    fun `nothing a reader keeps goes into Android's backup`() {
        for (kind in listOf("release", "debug")) {
            val manifest = manifest(kind)
            // Android 10 and 11 go by allowBackup, and Android 12 and later by the rules of dataExtractionRules.
            assertEquals(listOf("false"), manifest.all("""android:allowBackup\([^)]*\)=(\S+)"""), kind)
            assertEquals(listOf("false"), manifest.all("""android:fullBackupContent\([^)]*\)=(\S+)"""), kind)
            assertEquals(1, manifest.all("""android:(dataExtractionRules)\(""").size, kind)
            val rules = aapt2("dump", "xmltree", "--file", file(kind, "xml/data_extraction_rules"), built(kind).path)
            val backup = rules.substringAfter("E: cloud-backup", "").substringBefore("E: device-transfer")
            val left = backup.all("""A: domain="([^"]*)"""")
            assertEquals(listOf("root", "file", "database", "sharedpref", "external", "device_root", "device_file", "device_database", "device_sharedpref"), left, kind)
            assertFalse("E: include" in rules, kind)
            assertFalse("E: device-transfer" in rules, kind)
        }
    }

    @Test
    fun `it runs on Android 10, and has an icon`() {
        for (kind in listOf("release", "debug")) {
            val badging = badging(kind)
            assertEquals(listOf("29"), badging.all("^(?:sdkVersion|minSdkVersion):'([^']*)'"), kind)
            // The one icon, which a phone draws at any size: its shapes over the site's green.
            val icons = badging.all("^application-icon-\\d+:'([^']*)'")
            assertTrue(icons.isNotEmpty(), kind)
            assertEquals(setOf(file(kind, "mipmap/ic_launcher")), icons.toSet(), kind)
            val icon = aapt2("dump", "xmltree", "--file", file(kind, "mipmap/ic_launcher"), built(kind).path)
            for (layer in listOf("background", "foreground", "monochrome")) {
                assertContains(icon, "E: $layer", message = kind)
            }
        }
    }

    @Test
    fun `its name is the site's title in each site language, and a build that is no release says so`() {
        val languages = tree("data.json").objects("languages")
        for ((kind, suffix) in listOf("release" to "", "debug" to " (debug)")) {
            val badging = badging(kind)
            // A phone in no site language gets the first site language's name.
            assertEquals(listOf(languages.first().text("title") + suffix), badging.all("^application-label:'([^']*)'"), kind)
            for (language in languages) {
                assertEquals(listOf(language.text("title") + suffix), badging.all("^application-label-${language.text("code")}:'([^']*)'"), kind)
            }
        }
    }

    @Test
    fun `the phone starts the one window, and no other application starts anything else`() {
        for (kind in listOf("release", "debug")) {
            assertEquals(listOf("$identifier.MainActivity"), badging(kind).all("^launchable-activity: name='([^']*)'"), kind)
            // Everything else that the file names of its own is closed to other applications.
            val own = listOf("activity", "activity-alias", "service", "receiver", "provider").flatMap { elements(kind, it) }
            val exported = own.filter { """android:exported\([^)]*\)=true""".toRegex().containsMatchIn(it) }
            val open = exported.map { it.all("""android:name\([^)]*\)="([^"]*)"""").first() }
            assertContains(open, "$identifier.MainActivity", kind)
            for (name in open - "$identifier.MainActivity") {
                // AndroidX's own receiver, which only the phone's shell may send to: it asks for a permission that no application holds.
                assertEquals("androidx.profileinstaller.ProfileInstallReceiver", name, kind)
            }
        }
    }

    @Test
    fun `the window takes a text that is shared with it, and no address`() {
        // ADR 0021: a link reaches the application through Android's share menu, as a text. A link that is
        // tapped in a message opens in the browser: the window names no address that it opens.
        for (kind in listOf("release", "debug")) {
            val manifest = manifest(kind)
            // The actions of AndroidX's own receiver are not the window's: only the phone's shell may send them.
            val actions = elements(kind, "action").map { it.all("""android:name\([^)]*\)="([^"]*)"""").first() }.filterNot { it.startsWith("androidx.profileinstaller.action.") }
            // The first two are the window's. The other two are the widget's receiver's, which the phone alone sends.
            assertEquals(listOf("android.intent.action.MAIN", "android.intent.action.SEND", "android.appwidget.action.APPWIDGET_UPDATE", "android.intent.action.LOCALE_CHANGED"), actions, kind)
            assertEquals(listOf("android.intent.category.LAUNCHER", "android.intent.category.DEFAULT"), elements(kind, "category").map { it.all("""android:name\([^)]*\)="([^"]*)"""").first() }, kind)
            val data = elements(kind, "data")
            assertEquals(1, data.size, kind)
            assertEquals(listOf("text/plain"), data.single().all("""android:mimeType\([^)]*\)="([^"]*)""""), kind)
            for (part in listOf("scheme", "host", "path", "pathPrefix", "pathPattern", "port")) {
                assertFalse("android:$part(" in manifest, "$kind: $part")
            }
            assertFalse("android.intent.action.VIEW" in manifest, kind)
        }
    }

    @Test
    fun `the widget's receiver is closed to other applications, and tells the phone its name and its sizes`() {
        // ADR 0021: the shopping list is a widget on the home screen. The phone itself asks the receiver to
        // draw it, and a press on the widget comes back as the application's own message.
        val languages = tree("data.json").objects("languages")
        for (kind in listOf("release", "debug")) {
            val receiver = elements(kind, "receiver").single { "$identifier.ListWidget\"" in it }
            assertContains(receiver, Regex("""android:exported\([^)]*\)=false"""), kind)
            assertFalse("android:permission(" in receiver, kind)
            // The service that hands the widget's lines to a home screen of Android 10, 11 and 12 is the library's
            // own. Only the phone itself may ask it: no application holds the permission it asks for.
            val services = elements(kind, "service")
            assertEquals(listOf("androidx.core.widget.RemoteViewsCompatService"), services.map { it.all("""android:name\([^)]*\)="([^"]*)"""").first() }, kind)
            assertEquals(listOf("android.permission.BIND_REMOTEVIEWS"), services.single().all("""android:permission\([^)]*\)="([^"]*)""""), kind)
            assertFalse("android:exported(" in services.single(), kind)

            // What the phone knows of the widget before it is placed.
            val provider = elements(kind, "meta-data").single { "\"android.appwidget.provider\"" in it }
            assertContains(provider, "android:resource(", message = kind)
            val widget = aapt2("dump", "xmltree", "--file", file(kind, "xml/list_widget"), built(kind).path)
            fun setting(name: String): String = widget.all("""android:$name\([^)]*\)=(\S+)""").singleOrNull() ?: fail("$kind: the widget has no $name")
            // Nothing wakes it by the clock: the application draws it anew when the list changes.
            assertEquals("0", setting("updatePeriodMillis"), kind)
            // It is placed on a home screen, and on no lock screen.
            assertEquals("0x00000001", setting("widgetCategory"), kind)
            // A reader may make it wider and taller, down to two cells by two.
            assertEquals("0x00000003", setting("resizeMode"), kind)
            assertEquals(listOf("3", "3"), listOf(setting("targetCellWidth"), setting("targetCellHeight")), kind)
            assertEquals(listOf("180.000000dp", "180.000000dp"), listOf(setting("minWidth"), setting("minHeight")), kind)
            assertEquals(listOf("110.000000dp", "110.000000dp"), listOf(setting("minResizeWidth"), setting("minResizeHeight")), kind)
            // Before it is drawn the first time, and where the phone shows what it looks like, it is its own layout.
            assertEquals(setting("initialLayout"), setting("previewLayout"), kind)

            // Its name where a phone lists the widgets is the shopping list's title, in each site language,
            // and the first site language's on a phone in no site language.
            assertContains(receiver, "android:label(", message = kind)
            val names = aapt2("dump", "resources", built(kind).path).substringAfter(" string/widget_name\n", "").substringBefore("resource ")
            fun title(language: String) = tree("$language.json").siteText("list_title")
            val first = languages.first().text("code")
            assertEquals(
                (listOf("" to title(first)) + languages.map { it.text("code") to title(it.text("code")) }).toSet(),
                Regex("""\((\w*)\) "([^"]*)"""").findAll(names).map { it.groupValues[1] to it.groupValues[2] }.toSet(),
                kind,
            )
        }
    }
}
