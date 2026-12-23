"""Tests of the application's build in android/, for a machine with no Android SDK.

The application has a build of its own, with Gradle and what Gradle downloads
(ADR 0021). The four checks do not run it: the application's workflow does.
These tests hold what can be read from the files alone. Every version is
pinned exactly, the build downloads from the hosts its settings name, the
part that holds the rules has nothing of Android in it, and the site's checks
and its publishing never wait for the application.
"""
from __future__ import annotations

import re
import tomllib
import unittest

from support import ROOT

ANDROID = ROOT / "android"
CATALOGUE = ANDROID / "gradle/libs.versions.toml"
WRAPPER = ANDROID / "gradle/wrapper/gradle-wrapper.properties"
WORKFLOWS = ROOT / ".github/workflows"
# A released version, written out: no range, no "+", and no release candidate or snapshot.
EXACT = re.compile(r"^\d+(\.\d+)+$")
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
            self.assertRegex(version, EXACT, name)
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
        # The application's own part is where the screens are to be, and it reads the rules.
        self.assertIn('project(":rules")', (ANDROID / "app/build.gradle.kts").read_text(encoding="utf-8"))

    def test_the_application_asks_for_no_permission(self) -> None:
        # ADR 0021: it asks no host for anything, and Android holds it to that while it has no permission to.
        manifests = sorted((ANDROID / "app/src").rglob("AndroidManifest.xml"))
        self.assertEqual([path.relative_to(ANDROID).as_posix() for path in manifests], ["app/src/main/AndroidManifest.xml"])
        self.assertNotIn("uses-permission", manifests[0].read_text(encoding="utf-8"))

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

    def test_the_applications_workflow_reads_and_holds_no_secret(self) -> None:
        # ADR 0022: the signing key is in an environment that only the release workflow names.
        text = workflow("android.yml")
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertEqual(text.count("permissions:"), 1)
        self.assertNotIn("secrets.", text)
        self.assertNotIn("environment:", text)
        self.assertNotIn("pull_request_target", text)


if __name__ == "__main__":
    unittest.main()
