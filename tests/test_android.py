"""Tests of the application's build in android/, for a machine with no Android SDK.

The application has a build of its own, with Gradle and what Gradle downloads
(ADR 0021). The four checks do not run it: the application's workflow does.
These tests hold what can be read from the files alone. Every version is
pinned exactly, the build downloads from the hosts its settings name, the
part that holds the rules has nothing of Android in it, and the site's checks
and its publishing never wait for the application. The screens read the
version of the application's data that the build script writes, name only
site texts that the data holds, and have the site's own colours.
"""
from __future__ import annotations

import re
import tomllib
import unittest

from support import ROOT

from tools import build_site, recipe_check

ANDROID = ROOT / "android"
CATALOGUE = ANDROID / "gradle/libs.versions.toml"
WRAPPER = ANDROID / "gradle/wrapper/gradle-wrapper.properties"
WORKFLOWS = ROOT / ".github/workflows"
# A released version, written out: no range, no "+", and no release candidate or snapshot.
EXACT = re.compile(r"^\d+(\.\d+)+$")
# The one version that is no row of numbers: Robolectric's name for the Android it runs tests on.
# It is as exact as the others: one file, named by Android's version and the build it was made from.
ANDROID_FOR_TESTS = re.compile(r"^\d+-robolectric-\d+(-\d+)?-i\d+$")
APP = ANDROID / "app/src"
RULES = ANDROID / "rules/src/main/kotlin/io/github/vronnblom/recipes/rules"
SCRIPT = ROOT / "site/static/shopping-list.js"
SOURCES = APP / "main/kotlin/io/github/vronnblom/recipes"
# The module of a library with a version after it, as a build file could write one past the catalogue.
COORDINATES = re.compile(r"""["'][\w.-]+:[\w.-]+:[^"']+["']""")


def build_files() -> list:
    return sorted(ANDROID.glob("*.gradle.kts")) + sorted(ANDROID.glob("*/*.gradle.kts"))


def workflow(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


class Versions(unittest.TestCase):
    def test_every_version_is_pinned_exactly(self) -> None:
        catalogue = tomllib.loads(CATALOGUE.read_text(encoding="utf-8"))
        self.assertTrue(catalogue["versions"])
        for name, version in catalogue["versions"].items():
            self.assertIsInstance(version, str, name)
            self.assertRegex(version, ANDROID_FOR_TESTS if name == "robolectric-android" else EXACT, name)
        # A library or a plugin takes its version from the list above, so that the list is all of them.
        for kind in ("libraries", "plugins"):
            self.assertTrue(catalogue[kind], kind)
            for name, entry in catalogue[kind].items():
                self.assertIsInstance(entry, dict, name)
                self.assertEqual(sorted(entry), sorted(["module" if kind == "libraries" else "id", "version"]), name)
                self.assertEqual(list(entry["version"]), ["ref"], name)
                self.assertIn(entry["version"]["ref"], catalogue["versions"], name)
        used = {entry["version"]["ref"] for kind in ("libraries", "plugins") for entry in catalogue[kind].values()}
        self.assertEqual(sorted(used), sorted(catalogue["versions"]))

    def test_no_build_file_writes_a_version_of_its_own(self) -> None:
        self.assertGreater(len(build_files()), 2)
        for path in build_files():
            text = path.read_text(encoding="utf-8")
            where = path.relative_to(ROOT).as_posix()
            self.assertIsNone(COORDINATES.search(text), where)
            self.assertNotRegex(text, r"\bversion\s*[(\"']", where)
            # A plugin is named through the catalogue, where its version is.
            self.assertNotRegex(text, r"\bid\s*\(", where)

    def test_the_wrapper_names_one_gradle_and_its_checksum(self) -> None:
        settings = dict(line.split("=", 1) for line in WRAPPER.read_text(encoding="utf-8").splitlines() if "=" in line)
        found = re.fullmatch(r"https\\://services\.gradle\.org/distributions/gradle-(.+)-bin\.zip", settings["distributionUrl"])
        self.assertIsNotNone(found, settings["distributionUrl"])
        self.assertRegex(found.group(1), EXACT)
        # Gradle's wrapper checks what it downloads against this, so the download can't be swapped.
        self.assertRegex(settings["distributionSha256Sum"], r"^[0-9a-f]{64}$")
        self.assertTrue((ANDROID / "gradle/wrapper/gradle-wrapper.jar").is_file())
        self.assertTrue((ANDROID / "gradlew").is_file())

    def test_the_build_downloads_from_the_hosts_its_settings_name(self) -> None:
        settings = (ANDROID / "settings.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("RepositoriesMode.FAIL_ON_PROJECT_REPOS", settings)
        named = set(re.findall(r"^\s*(\w+)\s*(?:\(\)|\{)\s*$", settings.split("rootProject.name")[0], re.M))
        self.assertEqual(named - {"pluginManagement", "dependencyResolutionManagement", "repositories", "content"},
                         {"google", "mavenCentral"})
        self.assertNotRegex(settings, r"\b(maven|ivy|mavenLocal|flatDir)\s*[({]|\burl\b|https?:")
        for path in build_files():
            if path.name != "settings.gradle.kts":
                self.assertNotIn("repositories", path.read_text(encoding="utf-8"), path.name)


class Parts(unittest.TestCase):
    def test_the_two_parts_are_the_ones_the_settings_include(self) -> None:
        settings = (ANDROID / "settings.gradle.kts").read_text(encoding="utf-8")
        self.assertEqual(sorted(re.findall(r'include\("\:(\w+)"\)', settings)), ["app", "rules"])
        for part in ("app", "rules"):
            self.assertTrue((ANDROID / part / "build.gradle.kts").is_file(), part)

    def test_the_rules_have_nothing_of_android_in_them(self) -> None:
        # ADR 0021: no rule that exists twice is written into a screen, and a plain JVM runs their tests.
        build = "\n".join(line for line in (ANDROID / "rules/build.gradle.kts").read_text(encoding="utf-8").splitlines()
                          if not line.lstrip().startswith("//"))
        self.assertIn("libs.plugins.kotlin.jvm", build)
        self.assertNotIn("android", build.lower())
        self.assertNotIn("project(", build)
        sources = sorted((ANDROID / "rules/src").rglob("*.kt"))
        self.assertGreater(len(sources), 3)
        for path in sources:
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("import "):
                    self.assertNotRegex(line, r"^import\s+(android|androidx|com\.google\.android)\b",
                                        path.relative_to(ROOT).as_posix())
        # The application's own part is where the screens are, and it reads the rules.
        self.assertIn('project(":rules")', (ANDROID / "app/build.gradle.kts").read_text(encoding="utf-8"))

    def test_the_application_asks_for_what_the_timers_need_and_never_for_the_network(self) -> None:
        # ADR 0021: it asks no host for anything, and Android holds it to that while it has no permission to.
        # It asks for what the timers need and for no other: to show a notification, and to ring at the right
        # minute, which Android 12 knows by one name and Android 13 and later by another.
        # A test of the application reads the same from the built file, with what a library adds.
        manifests = sorted((ANDROID / "app/src").rglob("AndroidManifest.xml"))
        self.assertEqual([path.relative_to(ANDROID).as_posix() for path in manifests], ["app/src/main/AndroidManifest.xml"])
        manifest = re.sub(r"<!--.*?-->", "", manifests[0].read_text(encoding="utf-8"), flags=re.S)
        asked = re.findall(r"<uses-permission\b([^>]*)/>", manifest)
        self.assertEqual(manifest.count("uses-permission"), len(asked))
        self.assertEqual([re.findall(r'android:(\w+)="([^"]*)"', one) for one in asked], [
            [("name", "android.permission.POST_NOTIFICATIONS")],
            [("name", "android.permission.SCHEDULE_EXACT_ALARM"), ("maxSdkVersion", "32")],
            [("name", "android.permission.USE_EXACT_ALARM")],
        ])
        self.assertNotIn("INTERNET", manifest)
        self.assertNotIn("NETWORK", manifest)

    def test_nothing_a_reader_keeps_goes_into_androids_backup(self) -> None:
        # ADR 0021: the backup would send the reader's list to a Google account, which is another host.
        manifest = (APP / "main/AndroidManifest.xml").read_text(encoding="utf-8")
        self.assertIn('android:allowBackup="false"', manifest)
        self.assertIn('android:fullBackupContent="false"', manifest)
        self.assertIn('android:dataExtractionRules="@xml/data_extraction_rules"', manifest)
        rules = (APP / "main/res/xml/data_extraction_rules.xml").read_text(encoding="utf-8")
        rules = re.sub(r"<!--.*?-->", "", rules, flags=re.S)
        self.assertEqual(len(re.findall(r'<exclude domain="\w+" />', rules)), 9)
        self.assertNotIn("<include", rules)
        # A move from phone to phone takes everything: no rule leaves anything out of one.
        self.assertNotIn("device-transfer", rules)

    def test_other_applications_start_the_one_window_and_nothing_else(self) -> None:
        manifest = (APP / "main/AndroidManifest.xml").read_text(encoding="utf-8")
        manifest = re.sub(r"<!--.*?-->", "", manifest, flags=re.S)
        # The window, and the two receivers, which are closed. The phone itself asks the widget's to draw
        # the widget, and a press on the widget comes back as the application's own message. The timers' gets
        # the phone's alarm and the button of a timer's notification, which are the application's own too (ADR 0021).
        parts = re.findall(r'<(activity|service|receiver|provider)\b[^>]*?android:name="([^"]+)"[^>]*?android:exported="(\w+)"', manifest, flags=re.S)
        self.assertEqual(parts, [("activity", ".MainActivity", "true"), ("receiver", ".ListWidget", "false"), ("receiver", ".TimerBell", "false")])
        self.assertEqual(len(re.findall(r"<(activity|service|receiver|provider)\b", manifest)), len(parts))
        self.assertEqual(manifest.count("android:exported="), len(parts))
        window, receiver, bell = manifest.split("<receiver")
        # The timers' receiver names no action: nobody but the application can send to it.
        self.assertNotIn("<action", bell)
        self.assertNotIn("intent-filter", bell)
        # The window is started from the phone's list of applications, and by Android's share menu, which
        # hands it a text: the application reads a list's link from it (ADR 0021).
        self.assertEqual(re.findall(r'<action android:name="([^"]+)"', window),
                         ["android.intent.action.MAIN", "android.intent.action.SEND"])
        # The phone asks the receiver for the widget, and tells it of a new language. Nothing else is named,
        # and the receiver asks no sender for a permission: a closed receiver has none to ask.
        self.assertEqual(re.findall(r'<action android:name="([^"]+)"', receiver),
                         ["android.appwidget.action.APPWIDGET_UPDATE", "android.intent.action.LOCALE_CHANGED"])
        self.assertIn('android:name="android.appwidget.provider"', receiver)
        self.assertIn('android:resource="@xml/list_widget"', receiver)
        # A link that is tapped in a message opens in the browser (ADR 0021): the window takes a text, and
        # no address of any scheme or host.
        self.assertEqual(re.findall(r"<data\b([^>]*)/>", manifest), [' android:mimeType="text/plain" '])
        self.assertNotRegex(manifest, r"android:(scheme|host|path\w*|port)=|action\.VIEW|BROWSABLE")

    def test_the_identifier_is_the_decided_one_and_a_build_that_is_no_release_has_another(self) -> None:
        # ADR 0021: the identifier never changes. ADR 0022: a build that is no release installs beside the
        # released application, and never over it. The application's workflow makes such a build.
        build = (ANDROID / "app/build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn('applicationId = "io.github.vronnblom.recipes"\n', build)
        self.assertIn('namespace = "io.github.vronnblom.recipes"\n', build)
        self.assertRegex(build, r'debug \{\n(\s*//.*\n)*\s*applicationIdSuffix = "\.debug"\n')
        self.assertEqual(build.count("applicationIdSuffix"), 1)
        # Android 10.
        self.assertIn("minSdk = 29\n", build)

    def test_what_gradle_writes_is_ignored(self) -> None:
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        for line in ("/android/.gradle/", "/android/.kotlin/", "/android/build/", "/android/*/build/",
                     "/android/local.properties"):
            self.assertIn(line, ignored)


class Rules(unittest.TestCase):
    """What the rules in Kotlin must agree on with the site, read without building them.

    The tables of cases hold the rules themselves, and only Gradle runs the Kotlin on them. These hold
    what a change to the site alone would break, on a machine with no SDK.
    """

    def rule(self, name: str) -> str:
        return (RULES / name).read_text(encoding="utf-8")

    def test_the_stored_list_and_the_link_have_the_sites_version(self) -> None:
        # ADR 0021: raised on the site alone, the application refuses every link from a browser.
        script = SCRIPT.read_text(encoding="utf-8")
        version = re.findall(r"^  var VERSION = (\d+);$", script, re.M)
        self.assertEqual(len(version), 1)
        self.assertEqual(re.findall(r"^const val LIST_VERSION = (\d+)$", self.rule("ShoppingList.kt"), re.M), version)
        # Both read the same earlier versions, each named beside the current one.
        earlier = re.findall(r"^  var READ = \[(.*), VERSION\];$", script, re.M)
        self.assertEqual(len(earlier), 1)
        self.assertEqual(re.findall(r"^internal val READ = listOf\((.*), LIST_VERSION\)$", self.rule("Stored.kt"), re.M), earlier)
        # The first version with a store is where both start to read one.
        self.assertIn("if (stored.v >= 3) {", script)
        self.assertIn("if (Number(version) >= 3) {", script)
        self.assertIn("internal const val FIRST_WITH_A_STORE = 3\n", self.rule("Stored.kt"))

    def test_the_day_a_store_was_checked_is_written_out_for_each_site_language(self) -> None:
        # The site's script asks the browser for the day in the page's language. The Kotlin writes it
        # out, so a new site language needs its line there, or its readers get the day as the data has it.
        languages = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))["languages"]
        written = re.findall(r'^    "([a-z-]+)" to \{ year, month, day -> ', self.rule("StoreDay.kt"), re.M)
        self.assertEqual(sorted(written), sorted(languages))


class Screens(unittest.TestCase):
    """What the application's own part must agree on with the site, read without building it."""

    def sources(self) -> dict:
        found = {path.relative_to(SOURCES).as_posix(): path.read_text(encoding="utf-8") for path in sorted(SOURCES.rglob("*.kt"))}
        self.assertGreater(len(found), 5)
        return found

    def test_the_code_reads_the_version_of_the_data_that_the_build_writes(self) -> None:
        # The contract's Versioning: one commit writes the data and reads it. A raise of one alone
        # fails here, on a machine with no SDK, and in the application's own tests.
        found = re.findall(r"^const val DATA_VERSION = (\d+)$", self.sources()["Data.kt"], re.M)
        self.assertEqual(found, [str(build_site.APP_VERSION)])

    def test_a_screen_names_only_site_texts_that_the_data_holds(self) -> None:
        # AD-7: the data's `texts` hold every site text but those the build fills in or a browser alone shows.
        held = {key for key in build_site.TEXT_KEYS if key not in build_site.APP_WRITTEN and key not in build_site.SITE_ONLY}
        named = set()
        for name, text in self.sources().items():
            # A screen has what it shows in a language as `shown`, and asks it for a text by the text's key.
            for key in re.findall(r'\bshown\.text\("(\w+)"\)', text):
                self.assertIn(key, held, f"{name} names the site text {key}")
                named.add(key)
        for key in ("site_title", "servings", "ingredients", "optional", "one_of", "method", "notes", "source", "list_fewer",
                    "list_more", "active_time", "total_time", "no_recipes", "language_switcher",
                    # The search (ADR 0012), the estimate with its headings (ADR 0023), and the ingredients' figures with
                    # how a recipe's figures are estimated and whose the figures are (ADR 0017).
                    "search_label", "search_tags", "search_shown", "search_reset", "search_none",
                    "estimate_title", "estimate_per_serving", "estimate_whole_recipe", "estimate_more",
                    "nutrition_title", "nutrition_intro", "nutrition_how", "nutrition_how_sum", "nutrition_how_left_out",
                    "nutrition_how_estimate", "nutrition_sources", "nutrition_sources_text", "nutrition_edition",
                    "nutrition_licence", "nutrition_per_100g", "nutrition_none",
                    # The shopping list (ADR 0008): the buttons that pick a recipe, the list's screen with a chosen
                    # store (ADR 0020), what is left off (ADR 0016), and what a link did.
                    "list_title", "list_add", "list_drop", "list_recipes", "list_empty", "list_browse", "list_to_buy",
                    "list_remove", "list_store", "list_store_none", "list_store_checked", "list_store_rest", "list_shelf",
                    "list_off", "list_off_hint", "list_put_on", "list_copy_link", "list_copy_text", "list_copied",
                    "list_copy_manual", "list_clear", "list_clear_confirm", "list_link_found", "list_link_use",
                    "list_link_keep", "list_link_unreadable"):
            self.assertIn(key, named)
        # The timers (ADR 0021): a step's button, what is left, the list of timers, and why none can ring.
        for key in ("app_timer_start", "app_timer_left", "app_timer_stop", "app_timer_step", "app_timer_up", "app_timers",
                    "app_timers_ring", "app_timer_silent"):
            self.assertIn(key, named)
        # A timer's notification is in site texts too: its recipe's title is the data's, and the rest is these.
        bell = set(re.findall(r'\bshown\.text\("(\w+)"\)', self.sources()["TimerBell.kt"]))
        self.assertEqual(bell, {"site_title", "app_timer_step", "app_timer_up", "app_timer_stop", "app_timers", "app_timers_ring"})
        # The widget (ADR 0021) says its heading, a shelf, and why it shows no item, in site texts too.
        widget = set(re.findall(r'\bshown\.text\("(\w+)"\)', self.sources()["ListWidget.kt"]))
        self.assertEqual(widget, {"list_title", "list_empty", "list_shelf", "app_widget_done"})
        # A sentence for each place that a store's shelves come from, as the list's page of the site has (RF-36).
        for source in recipe_check.SHELVES_FROM:
            self.assertIn(f"list_store_from_{source}", named)
        # A text of the application alone is one that a screen names, and that no page of the site shows.
        own = {key for key in build_site.TEXT_KEYS if key.startswith("app_")}
        self.assertTrue(own)
        self.assertEqual(sorted(own - named), [])
        pages = "".join(path.read_text(encoding="utf-8") for path in sorted((ROOT / "site").rglob("*")) if path.suffix in (".html", ".js"))
        for key in own:
            self.assertNotIn(key, pages)

    def test_the_screens_and_the_icon_have_the_sites_own_colours(self) -> None:
        # ADR 0021: the application looks as the site does, on a light and on a dark phone.
        css = (ROOT / "site/static/site.css").read_text(encoding="utf-8")
        light, dark = (dict(re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6});", block)) for block in
                       (css.split(":root {", 1)[1].split("}", 1)[0], css.split("prefers-color-scheme: dark", 1)[1].split("}\n}", 1)[0]))
        self.assertEqual(sorted(light), sorted(dark))
        self.assertEqual(sorted(light), ["accent", "accent-ink", "ink", "line", "muted", "paper", "surface"])
        theme = self.sources()["screens/Theme.kt"]
        for name, colours in (("LightColours", light), ("DarkColours", dark)):
            block = theme.split(f"val {name} = Colours(", 1)[1].split(")\n", 1)[0]
            written = {key: f"#{value.lower()}" for key, value in re.findall(r"(\w+) = Color\(0xFF([0-9A-Fa-f]{6})", block)}
            self.assertEqual(written, {key.replace("-ink", "Ink"): value for key, value in colours.items()}, name)

        def colour(rel: str, name: str) -> str:
            text = (APP / "main/res" / rel).read_text(encoding="utf-8")
            return re.search(rf'<color name="{name}">(#[0-9A-Fa-f]{{6}})</color>', text).group(1).lower()

        # The window before the first screen is drawn, and the icon: the site's accent behind shapes in the site's paper.
        self.assertEqual(colour("values/themes.xml", "paper"), light["paper"])
        self.assertEqual(colour("values-night/themes.xml", "paper"), dark["paper"])
        self.assertEqual(colour("values/icon.xml", "icon_background"), light["accent"])
        # The widget, which a home screen draws from the application's files and never from Theme.kt.
        for folder, colours in (("values", light), ("values-night", dark)):
            for name in ("ink", "muted", "line"):
                self.assertEqual(colour(f"{folder}/widget.xml", f"widget_{name}"), colours[name], f"{folder}: {name}")
        used = set()
        for path in sorted((APP / "main/res").rglob("widget*.xml")):
            text = path.read_text(encoding="utf-8")
            # No colour is written into a layout or a shape of the widget: each is one of the site's, by its name.
            self.assertNotRegex(re.sub(r"<!--.*?-->", "", text, flags=re.S).replace('<color name="widget_', ""), r'"#[0-9A-Fa-f]{3,8}"', path.name)
            used |= set(re.findall(r"@color/(\w+)", text))
        self.assertEqual(used, {"paper", "widget_ink", "widget_muted", "widget_line"})
        drawn = set(re.findall(r'android:(?:fill|stroke)Color="(#[0-9A-Fa-f]{6})"', (APP / "main/res/drawable/ic_launcher_foreground.xml").read_text(encoding="utf-8")))
        self.assertEqual({value.lower() for value in drawn}, {light["paper"]})

    def test_each_picture_of_a_screen_is_one_that_a_test_takes(self) -> None:
        # A picture that no test takes is compared with nothing, and one that is not committed fails in the workflow.
        test = (APP / "test/kotlin/io/github/vronnblom/recipes/PicturesTest.kt").read_text(encoding="utf-8")
        taken = sorted(re.findall(r'take\("([\w-]+)"\)', test))
        self.assertGreater(len(taken), 5)
        self.assertEqual(len(taken), len(set(taken)))
        self.assertEqual(sorted(path.name for path in (APP / "test/pictures").iterdir()), sorted(f"{name}.png" for name in taken))
        # One recipe in each site language.
        for language in tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))["languages"]:
            self.assertIn(f"recipe-{language}", taken)

    def test_the_licence_of_what_is_packed_is_committed_whole(self) -> None:
        text = (APP / "main/assets/licences/apache-2.0.txt").read_text(encoding="utf-8")
        self.assertIn("Apache License", text.splitlines()[0])
        self.assertIn("Version 2.0, January 2004", text)
        self.assertIn("END OF TERMS AND CONDITIONS", text)
        # The LICENSE says whose it is, and that the application shows it.
        self.assertIn("android/app/src/main/assets/licences/apache-2.0.txt", (ROOT / "LICENSE").read_text(encoding="utf-8"))


class Workflows(unittest.TestCase):
    def test_the_sites_checks_and_its_publishing_name_nothing_of_the_application(self) -> None:
        # ADR 0021: the site never waits for the application. A library that fails to download must not
        # stop a recipe from being published, and the four checks install nothing.
        for name in ("docs.yml", "pages.yml"):
            text = workflow(name).lower()
            for word in ("android", "gradle", "java", "kotlin"):
                self.assertNotIn(word, text, f"{name} names {word}")
        hook = (ROOT / ".claude/hooks/stop_check.py").read_text(encoding="utf-8").lower()
        self.assertNotIn("gradle", hook)

    def test_the_applications_workflow_builds_the_data_and_then_runs_the_wrapper(self) -> None:
        text = workflow("android.yml")
        data = text.index("python3 tools/build_site.py --app")
        gradle = text.index("./gradlew ")
        self.assertLess(data, gradle)
        self.assertIn("working-directory: android\n", text)
        # The machine's own Gradle is never run: the wrapper fetches the version that is pinned.
        self.assertNotRegex(text, r"(?m)^\s*(run:\s*)?gradle\s")
        # The wrapper's small file is run before anything checks the build, so it is held to Gradle's own checksum first.
        check = text.index("gradle-wrapper.jar")
        self.assertIn("-wrapper.jar.sha256", text)
        self.assertLess(check, gradle)

    def test_the_applications_workflow_has_node_for_the_comparison(self) -> None:
        # ADR 0021: one test adds up the repository's own recipes with the site's script, which Node runs,
        # and with the Kotlin. The machine's own Node may be any: the site's checks pin theirs.
        job = workflow("android.yml").split("\n  emulator:\n")[0]
        node = re.findall(r'uses: actions/setup-node@v4\n\s+with:\n\s+node-version: "(\d+)"', job)
        self.assertEqual(node, re.findall(r'node-version: "(\d+)"', workflow("docs.yml")))
        self.assertEqual(len(node), 1)
        self.assertLess(job.index("actions/setup-node@"), job.index("./gradlew "))

    def test_the_applications_workflow_reads_and_holds_no_secret(self) -> None:
        # ADR 0022: the signing key is in an environment that only the release workflow names.
        text = workflow("android.yml")
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertEqual(text.count("permissions:"), 1)
        self.assertNotIn("secrets.", text)
        self.assertNotIn("environment:", text)
        self.assertNotIn("pull_request_target", text)

    def test_the_applications_workflow_keeps_the_build_that_is_no_release_and_no_other(self) -> None:
        # ADR 0022: a pull request's checks make a build under another identifier, signed with a key that
        # is thrown away. The file of a release is made by the release workflow alone, which signs it.
        text = workflow("android.yml")
        kept = re.findall(r"^\s+path: (\S+)$", text, re.M)
        self.assertEqual(kept, ["android/app/build/outputs/apk/debug/app-debug.apk", "android/app/build/outputs/roborazzi"])
        self.assertNotIn("release", "".join(kept))
        self.assertNotRegex(text, r"(?i)keystore|signing")


if __name__ == "__main__":
    unittest.main()
