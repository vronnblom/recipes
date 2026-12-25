"""Tests of how the Android application is released (ADR 0022).

No session starts the release workflow, and no test can run it: it holds the
signing key. So these tests read the workflow's file and hold it to the
decision. Only it names the environment that has the key, it starts by hand
alone, it asks what the checks said of the commit before it builds, and the
job that holds the key runs no code of the build. The questions it asks before
it builds are a script, `tools/release_check.py`, which is tested here on
planted faults, and on the repository's own version and CHANGELOG.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import subprocess
import unittest

from support import ROOT, Tree

import release_check

WORKFLOWS = ROOT / ".github/workflows"
RELEASE = "release.yml"
ENVIRONMENT = "release"
GUIDE = ROOT / "docs/guides/make-a-release.md"
PAGE = ROOT / "docs/components/releases.md"
COMMIT = "95c215811437a471c49db38725eefcea45c8f35b"

BUILD_FILE = """android {
    defaultConfig {
        applicationId = "io.github.vronnblom.recipes"
        versionCode = 2
        versionName = "0.2.0"
    }
}
"""

CHANGELOG = """# Changelog

What each release changed.

## [Unreleased]

### Added

- Something that no release has yet ([guide](docs/guides/use-the-site.md)).

## [0.2.0] - 2026-12-25

### Added

- The search ([guide](docs/guides/use-the-site.md#2-find-a-recipe), [ADR 0012](docs/adr/0012-search.md)).
- A link that is whole already: [the site](https://example.test/recipes/), and one [on this page](#fixed).

### Fixed

- A line that was wrong.

## [0.1.0] - 2026-12-24

### Added

- The first application.
"""


UNRELEASED_ENTRY = "### Added\n\n- Something that no release has yet ([guide](docs/guides/use-the-site.md)).\n\n"


def workflow(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def jobs(text: str) -> dict:
    """The jobs of a workflow, each as its own lines. A job is a key two spaces in, under `jobs:`."""
    body = text.split("\njobs:\n", 1)[1]
    found: dict = {}
    name = None
    for line in body.splitlines():
        head = re.fullmatch(r"  ([\w-]+):", line)
        if head:
            name = head.group(1)
            found[name] = []
        elif name is not None:
            found[name].append(line)
    return {name: "\n" + "\n".join(lines) + "\n" for name, lines in found.items()}


def steps(job: str) -> list:
    """The steps of a job, each as its own lines."""
    return [step for step in re.split(r"(?m)^      - ", job.split("\n    steps:\n", 1)[1]) if step.strip()]


def code(text: str) -> str:
    """A workflow's lines without its comments: what it does, and not what it says of itself."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#")) + "\n"


class Workflow(unittest.TestCase):
    """The release workflow, read as a file."""

    def setUp(self) -> None:
        self.text = code(workflow(RELEASE))
        self.jobs = jobs(self.text)

    def test_it_has_one_job_that_builds_and_one_that_signs(self) -> None:
        self.assertEqual(list(self.jobs), ["build", "sign"])
        self.assertIn("\n    needs: build\n", self.jobs["sign"])

    def test_a_release_starts_by_hand_and_in_no_other_way(self) -> None:
        # ADR 0022: the owner starts it. No push, no merge and no schedule makes a release.
        on = self.text.split("\non:\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(on.strip(), "workflow_dispatch:")
        for name in sorted(path.name for path in WORKFLOWS.glob("*.yml")):
            # No other workflow starts this one, or is started by a release.
            other = code(workflow(name))
            self.assertNotIn("workflow_run", other, name)
            self.assertNotIn("workflow_call", other, name)
            self.assertNotIn("pull_request_target", other, name)
            self.assertNotRegex(other, r"(?m)^\s+release:\s*$", name)
            self.assertNotIn("gh workflow run", other, name)

    def test_only_the_release_workflow_names_the_environment_that_has_the_key(self) -> None:
        # ADR 0022: a workflow that runs for a pull request or a push never sees the key.
        named = {}
        for path in sorted(WORKFLOWS.glob("*.yml")):
            text = code(path.read_text(encoding="utf-8"))
            for job, body in jobs(text).items():
                found = re.findall(r"(?m)^    environment:[ \t]*(\S*)$", body)
                if found:
                    named[f"{path.name}:{job}"] = found
                if (path.name, job) != (RELEASE, "sign"):
                    self.assertNotIn("secrets.", body, f"{path.name}:{job}")
                    self.assertNotIn("vars.", body, f"{path.name}:{job}")
                    self.assertNotIn(f"environment: {ENVIRONMENT}", body, f"{path.name}:{job}")
        # The Pages workflow has an environment of its own, written over two lines, which holds no secret.
        self.assertEqual(named, {"pages.yml:deploy": [""], f"{RELEASE}:sign": [ENVIRONMENT]})
        self.assertIn("name: github-pages", workflow("pages.yml"))

    def test_both_jobs_refuse_another_branch_than_main(self) -> None:
        # ADR 0022: a release is built from main. The environment's own setting says the same, and is the owner's to keep.
        for name, job in self.jobs.items():
            first = steps(job)[0]
            self.assertIn("if: github.ref != 'refs/heads/main'", first, name)
            self.assertIn("exit 1", first, name)

    def test_it_asks_what_the_checks_said_before_it_builds(self) -> None:
        build = self.jobs["build"]
        asked = build.index("actions/runs?head_sha=$GITHUB_SHA")
        check = build.index("python3 tools/release_check.py")
        self.assertLess(asked, check)
        for later in ("actions/setup-java", "tools/build_site.py", "./gradlew "):
            self.assertLess(check, build.index(later), later)
        command = build[check:].split("\n      - ", 1)[0]
        for argument in ('--commit "$GITHUB_SHA"', "--runs ", "--tags ", "--notes ", "--repository "):
            self.assertIn(argument, command)
        # A check that fails stops the step: nothing swallows its exit code.
        self.assertNotIn("|| true", build)
        self.assertNotIn("continue-on-error", self.text)
        # The checks it asks about are the two that a pull request must pass, as the script names them.
        self.assertEqual(release_check.CHECKS, (".github/workflows/docs.yml", ".github/workflows/android.yml"))
        for path in release_check.CHECKS:
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertRegex(workflow(path.rsplit("/", 1)[1]), r"(?m)^on:\n  push:\n")

    def test_the_job_that_builds_holds_no_secret_and_may_write_nothing(self) -> None:
        build = self.jobs["build"]
        self.assertNotIn("secrets.", build)
        self.assertNotIn("vars.", build)
        self.assertNotIn("environment:", build)
        self.assertIn("    permissions:\n      contents: read\n      actions: read\n", build)
        self.assertIn("\npermissions:\n  contents: read\n", self.text)
        # The token that asks GitHub is in one step's own setting, and is not left in the checkout for Gradle to find.
        self.assertEqual(build.count("github.token"), 1)
        self.assertIn("persist-credentials: false", build)
        token = next(step for step in steps(build) if "github.token" in step)
        self.assertNotIn("gradlew", token)
        # It runs the wrapper, after the data is written, and builds the release's file alone.
        self.assertLess(build.index("python3 tools/build_site.py --app"), build.index("./gradlew "))
        self.assertIn("./gradlew --no-daemon :app:assembleRelease\n", build)
        self.assertNotRegex(build, r"(?i)keystore|apksigner|SIGNING")

    def test_the_job_that_signs_runs_no_code_of_the_build(self) -> None:
        # ADR 0022: no library that the build downloads runs where the key is. The job has no checkout, so it
        # has nothing of the repository to run, and it runs no file that the other job handed it.
        sign = self.jobs["sign"]
        used = re.findall(r"uses:\s*(\S+)", sign)
        self.assertEqual([name.split("@")[0] for name in used], ["actions/download-artifact"])
        for word in ("checkout", "gradle", "python", "pip ", "npm", "node ", "curl", "wget", "setup-", "apt-get", "apt ", "sdkmanager",
                     "upload-artifact", "bash ", "sh ", "source ", "chmod", "eval", "docker", "java -jar"):
            self.assertNotIn(word, sign, word)
        # What it runs is the machine's own: the signing tool of the Android SDK, and GitHub's tool for the release.
        self.assertIn('"$tools/apksigner" sign ', sign)
        self.assertIn('"$tools/apksigner" verify ', sign)
        self.assertIn('tools="$(ls -d "$ANDROID_HOME"/build-tools/*/', sign)
        # The version and the kind of release come from the other job as text, and are read as nothing else.
        self.assertIn(r'[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]', sign)
        self.assertRegex(sign, r'case "\$PRERELEASE" in\n\s+true\) .*\n\s+false\) .*\n\s+\*\) .*exit 1')

    def test_the_key_is_in_one_step_and_is_never_printed_or_kept(self) -> None:
        sign = self.jobs["sign"]
        self.assertIn(f"\n    environment: {ENVIRONMENT}\n", sign)
        holding = [step for step in steps(sign) if "secrets." in step]
        self.assertEqual(len(holding), 1)
        step = holding[0]
        self.assertEqual(sorted(re.findall(r"\$\{\{ secrets\.(\w+) \}\}", sign)), ["SIGNING_KEYSTORE", "SIGNING_PASSWORD"])
        self.assertEqual(re.findall(r"\$\{\{ vars\.(\w+) \}\}", sign), ["SIGNING_CERTIFICATE"])
        # A secret reaches the step through its own setting, never through a command's text, which a log shows.
        script = step.split("        run: |\n", 1)[1]
        self.assertNotIn("${{", script)
        # The password is read by the signing tool from the step's setting, and is on no command line.
        self.assertIn("--ks-pass env:SIGNING_PASSWORD", script)
        self.assertNotRegex(script, r"(?m)(echo|printf '%s\\n'|cat)[^\n|]*\$\{?SIGNING_(KEYSTORE|PASSWORD)\}?[^\n|]*$")
        self.assertNotRegex(sign, r"set -\w*x|xtrace")
        self.assertNotIn("ACTIONS_STEP_DEBUG", sign)
        # The key's file is on the machine for the signing alone, and is in no folder that is attached to anything.
        self.assertIn('key="$RUNNER_TEMP/key"', script)
        self.assertIn("""trap 'rm -f "$key"' EXIT""", script)
        self.assertLess(script.index("trap "), script.index("base64 --decode"))
        # Nothing else reads it: a line that prints the file would put the key into the log, where GitHub hides
        # the secrets' own text and not what is decoded from them.
        self.assertEqual([line.strip() for line in script.splitlines() if re.search(r"\$\{?key\b", line)], [
            """trap 'rm -f "$key"' EXIT""",
            """(umask 077 && printf '%s' "$SIGNING_KEYSTORE" | base64 --decode --ignore-garbage > "$key") \\""",
            """"$tools/apksigner" sign --ks "$key" --ks-pass env:SIGNING_PASSWORD --in "$RUNNER_TEMP/release/unsigned.apk" --out "$signed" \\""",
            """rm -f "$key\"""",
        ])
        self.assertNotIn("$RUNNER_TEMP/signed/key", sign)
        self.assertNotIn("$RUNNER_TEMP/release/key", sign)
        # The step that publishes has the token that may write, and no secret.
        publishing = [step for step in steps(sign) if "gh release create" in step]
        self.assertEqual(len(publishing), 1)
        self.assertNotIn("SIGNING", publishing[0])
        self.assertNotIn("github.token", step)

    def test_a_file_signed_with_another_key_is_not_released(self) -> None:
        # ADR 0022: a release installs over the last one, which Android allows only when both are signed with one key.
        sign = self.jobs["sign"]
        script = next(step for step in steps(sign) if "secrets." in step)
        self.assertIn('apksigner" verify --print-certs "$signed" | ', script)
        # A file that names no certificate, or two that differ, is not compared at all.
        self.assertRegex(script, r'\[\[ "\$certificate" =~ \^\[0-9a-f\]\{64\}\$ \]\] \|\| fail ')
        self.assertLess(script.index('[[ "$certificate" =~'), script.index('[ "$certificate" = "$wanted" ]'))
        self.assertRegex(script, r'\[ "\$certificate" = "\$wanted" \] \|\| fail ')
        self.assertLess(sign.index('[ "$certificate" = "$wanted" ]'), sign.index("gh release create"))
        # Each of the three must be there: an empty one is named, and nothing is signed with half of them.
        self.assertIn("for name in SIGNING_KEYSTORE SIGNING_PASSWORD SIGNING_CERTIFICATE; do", script)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("sed"), "needs bash and sed, as the workflow's machine has")
    def test_the_certificate_is_read_however_the_signing_tool_words_it(self) -> None:
        # The job signs with the newest build tools of GitHub's machine, and each version of the signing tool
        # words the line of a certificate in its own way. Version 37 stopped the first release: it names no
        # "Signer #1". These are the words of versions 36, 37 and 38, with a made-up certificate.
        script = next(step for step in steps(self.jobs["sign"]) if "secrets." in step)
        reading = re.search(r'apksigner" verify --print-certs "\$signed" \| (.+)\)"$', script, re.M).group(1)
        one, other = "0a5b" * 16, "f00d" * 16
        lines = ("certificate DN: CN=io.github.vronnblom.recipes", "certificate SHA-256 digest: {}",
                 "certificate SHA-1 digest: 416b702a11226256558a2781202e1104f1782c6b", "certificate MD5 digest: fc5653318cd81c35118074dab04b1e48")

        def read(*signers: tuple) -> str:
            said = "".join(f"{head}{line.format(digest)}\n" for head, digest in signers for line in lines)
            done = subprocess.run(["bash", "-c", f"set -euo pipefail; {reading}"], input=said, capture_output=True, text=True, check=True)
            return done.stdout

        for head in ("Signer #1 ", "V3.0 Signer: ", "V3.0 Signer: (minSdkVersion=24, maxSdkVersion=2147483647) "):
            self.assertEqual(read((head, one)), one + "\n", head)
        # A file that says one certificate twice, for two ranges of Android, has one certificate.
        self.assertEqual(read(("V3.0 Signer: ", one), ("V3.1 Signer: (minSdkVersion=33, maxSdkVersion=2147483647) ", one)), one + "\n")
        # Two certificates are two lines, which the step then refuses: it compares one.
        self.assertEqual(read(("Signer #1 ", one), ("Signer #2 ", other)).split(), sorted([one, other]))
        # No line of a certificate, or one that is cut short, reads as none.
        self.assertEqual(read(), "")
        self.assertEqual(read(("Signer #1 ", one[:40])), "")

    def test_the_signed_file_is_attached_to_a_release_of_this_commit(self) -> None:
        sign = self.jobs["sign"]
        self.assertIn("    permissions:\n      contents: write\n", sign)
        self.assertEqual(self.text.count("contents: write"), 1)
        publish = next(step for step in steps(sign) if "gh release create" in step)
        for part in ('gh release create "v$VERSION" "$RUNNER_TEMP/signed/recipes-$VERSION.apk"', '--target "$GITHUB_SHA"',
                     '--repo "$GITHUB_REPOSITORY"', '--notes-file "$RUNNER_TEMP/release/notes.md"', '--title "$VERSION"'):
            self.assertIn(part, publish)
        # An unfinished application is a pre-release (ADR 0022). The script says which a version is.
        self.assertIn("true) kind=--prerelease ;;", publish)
        self.assertNotIn("--draft", publish)
        self.assertNotIn("--generate-notes", publish)

    def test_every_action_is_pinned_to_a_commit(self) -> None:
        # ADR 0022: a tag of an action can be moved to other code. A commit can't.
        used = re.findall(r"uses:\s*(.+)", workflow(RELEASE))
        self.assertGreater(len(used), 4)
        for action in used:
            self.assertRegex(action, r"^actions/[\w-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+$")

    def test_one_release_is_made_at_a_time(self) -> None:
        self.assertIn("\nconcurrency:\n  group: release\n  cancel-in-progress: false\n", self.text)

    def test_the_other_workflows_keep_no_file_of_a_release_and_may_write_nothing(self) -> None:
        for name in ("android.yml", "docs.yml"):
            text = code(workflow(name))
            self.assertNotIn("contents: write", text, name)
            self.assertNotRegex(text, r"(?i)keystore|apksigner|SIGNING_|gh release", name)

    def test_the_names_of_the_secrets_are_documented(self) -> None:
        # ADR 0022: the names are documented, and the values are nowhere but in the environment and with the owner.
        names = sorted(set(re.findall(r"\b(?:secrets|vars)\.(\w+)", self.text)))
        self.assertEqual(names, ["SIGNING_CERTIFICATE", "SIGNING_KEYSTORE", "SIGNING_PASSWORD"])
        for path in (GUIDE, PAGE, ROOT / "SECURITY.md"):
            text = path.read_text(encoding="utf-8")
            for name in names:
                self.assertIn(f"`{name}`", text, f"{path.name} does not name {name}")
            self.assertIn(f"`{ENVIRONMENT}`", text, path.name)
            # No page names a secret that the workflow does not read.
            self.assertEqual(sorted(set(re.findall(r"`(SIGNING_\w+)`", text))), names, path.name)


class Repository(unittest.TestCase):
    """The repository's own version and CHANGELOG, as a pull request leaves them."""

    def test_the_version_and_the_changelog_agree(self) -> None:
        self.assertEqual(release_check.problems(ROOT), [])

    def test_the_notes_of_the_version_are_its_section_of_the_changelog(self) -> None:
        code_, name = release_check.build_version(ROOT)[:2]
        self.assertGreaterEqual(code_, 1)
        notes = release_check.notes(ROOT, "https://github.com/vronnblom/recipes")
        self.assertIn("- ", notes)
        self.assertNotIn("## [", notes)
        # A link of the CHANGELOG leads into the repository, and a release's page is not in it.
        for target in re.findall(r"\]\(([^)\s]+)\)", notes):
            self.assertRegex(target, r"^(https?://|#)", target)
        self.assertIn(f"https://github.com/vronnblom/recipes/blob/v{name}/docs/", notes)

    def test_a_version_below_one_is_a_pre_release(self) -> None:
        self.assertTrue(release_check.prerelease("0.1.0"))
        self.assertTrue(release_check.prerelease("0.12.3"))
        self.assertFalse(release_check.prerelease("1.0.0"))
        self.assertFalse(release_check.prerelease("10.0.0"))

    def test_the_build_file_writes_the_version_once(self) -> None:
        build = (ROOT / release_check.BUILD).read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"\bversionCode\b", build)), 1)
        self.assertEqual(len(re.findall(r"\bversionName\b", build)), 1)
        # A build that is no release has the version of the release it was branched from, and another identifier.
        self.assertNotIn("versionNameSuffix", build)


class Planted(unittest.TestCase):
    """The script on a version and a CHANGELOG that a test wrote."""

    def setUp(self) -> None:
        self.tree = Tree()
        self.addCleanup(self.tree.close)
        self.tree.write(release_check.BUILD, BUILD_FILE)
        self.tree.write(release_check.CHANGELOG, CHANGELOG)

    def problems(self) -> list:
        return release_check.problems(self.tree.root)

    def one(self, words: str) -> None:
        found = self.problems()
        self.assertEqual(len(found), 1, found)
        self.assertIn(words, found[0])

    def test_the_planted_files_pass(self) -> None:
        self.assertEqual(self.problems(), [])
        self.assertEqual(release_check.build_version(self.tree.root), (2, "0.2.0", []))

    def test_a_version_of_another_form_is_refused(self) -> None:
        for written in ('"0.2"', '"v0.2.0"', '"0.2.0-beta"', '"00.2.0"', "0.2.0", '"0.2.0" + suffix'):
            with self.subTest(written):
                self.tree.write(release_check.BUILD, BUILD_FILE.replace('"0.2.0"', written))
                self.assertTrue(any("versionName is" in problem and "must be three numbers" in problem for problem in self.problems()), self.problems())

    def test_a_code_that_is_no_whole_number_above_zero_is_refused(self) -> None:
        for written in ("0", "-1", "2.0", '"2"', "code", "02"):
            with self.subTest(written):
                self.tree.write(release_check.BUILD, BUILD_FILE.replace("versionCode = 2", f"versionCode = {written}"))
                self.assertTrue(any("versionCode is" in problem and "must be a whole number" in problem for problem in self.problems()), self.problems())

    def test_a_version_written_twice_or_not_at_all_is_refused(self) -> None:
        self.tree.write(release_check.BUILD, BUILD_FILE.replace("        versionCode = 2\n", ""))
        self.one("versionCode")
        self.tree.write(release_check.BUILD, BUILD_FILE + '        versionName = "0.3.0"\n')
        self.one("versionName")

    def test_a_raised_version_without_its_section_is_refused(self) -> None:
        self.tree.replace(release_check.BUILD, '"0.2.0"', '"0.3.0"')
        self.one("the newest version of the CHANGELOG is 0.2.0")

    def test_a_new_section_without_the_raised_version_is_refused(self) -> None:
        self.tree.replace(release_check.CHANGELOG, "## [Unreleased]\n", "## [Unreleased]\n\n## [0.3.0] - 2026-12-26\n\n### Added\n\n- The tags.\n")
        found = self.problems()
        self.assertEqual(len(found), 2, found)
        self.assertIn("versionName is 0.2.0", found[0])
        self.assertIn("versionCode is 2, and the CHANGELOG has 3 versions", found[1])

    def test_a_code_that_is_not_the_number_of_versions_is_refused(self) -> None:
        # The code is what Android compares: a phone refuses a release whose code is below the installed one's.
        for written in ("1", "3"):
            self.tree.write(release_check.BUILD, BUILD_FILE.replace("versionCode = 2", f"versionCode = {written}"))
            self.one(f"versionCode is {written}, and the CHANGELOG has 2 versions")

    def test_versions_that_do_not_fall_down_the_page_are_refused(self) -> None:
        self.tree.replace(release_check.CHANGELOG, "## [0.1.0] - 2026-12-24", "## [0.2.1] - 2026-12-24")
        self.one("[0.2.1] stands under [0.2.0]")
        self.tree.write(release_check.CHANGELOG, CHANGELOG.replace("## [0.1.0] - 2026-12-24", "## [0.2.0] - 2026-12-24"))
        self.one("[0.2.0] stands under [0.2.0]")
        # Numbers, not text: 0.10.0 is above 0.9.0.
        self.tree.write(release_check.BUILD, BUILD_FILE.replace("0.2.0", "0.10.0"))
        self.tree.write(release_check.CHANGELOG, CHANGELOG.replace("[0.2.0]", "[0.10.0]").replace("[0.1.0]", "[0.9.0]"))
        self.assertEqual(self.problems(), [])

    def test_a_heading_that_is_no_version_or_has_no_day_is_refused(self) -> None:
        for heading, words in (("## [0.1] - 2026-12-24", "is no version"), ("## [0.1.0]", "has no day"), ("## [0.1.0] - 24.12.2026", "is no day"),
                               ("## [0.1.0] - 2026-02-30", "is no day"), ("## 0.1.0 - 2026-12-24", "is no heading of a version")):
            with self.subTest(heading):
                self.tree.write(release_check.CHANGELOG, CHANGELOG.replace("## [0.1.0] - 2026-12-24", heading))
                self.assertTrue(any(words in problem for problem in self.problems()), self.problems())

    def test_unreleased_is_the_first_section_and_stands_once(self) -> None:
        self.tree.write(release_check.CHANGELOG, CHANGELOG.replace("## [Unreleased]\n", "## [Unreleased] - 2026-12-26\n"))
        self.one("[Unreleased] has a day")
        self.tree.write(release_check.CHANGELOG, CHANGELOG.replace("## [Unreleased]\n\n### Added\n\n- Something that no release has yet ([guide](docs/guides/use-the-site.md)).\n\n", ""))
        self.one("the first section is not [Unreleased]")
        self.tree.write(release_check.CHANGELOG, CHANGELOG + "\n## [Unreleased]\n")
        self.one("[Unreleased] stands twice")

    def test_a_version_with_no_entry_is_refused(self) -> None:
        self.tree.write(release_check.CHANGELOG, CHANGELOG.replace(CHANGELOG.split("## [0.2.0] - 2026-12-25\n", 1)[1].split("## [0.1.0]", 1)[0], "\n### Added\n\n"))
        self.one("[0.2.0] has no entry")

    def test_the_notes_are_the_newest_versions_section(self) -> None:
        notes = release_check.notes(self.tree.root, "https://github.com/example/recipes")
        self.assertTrue(notes.startswith("### Added\n\n- The search ("))
        self.assertTrue(notes.endswith("- A line that was wrong.\n"))
        self.assertNotIn("no release has yet", notes)
        self.assertNotIn("The first application", notes)
        # A link into the repository leads to the file as the release's tag has it.
        self.assertIn("[guide](https://github.com/example/recipes/blob/v0.2.0/docs/guides/use-the-site.md#2-find-a-recipe)", notes)
        self.assertIn("[ADR 0012](https://github.com/example/recipes/blob/v0.2.0/docs/adr/0012-search.md)", notes)
        self.assertIn("[the site](https://example.test/recipes/)", notes)
        self.assertIn("[on this page](#fixed)", notes)

    def test_the_checks_must_have_passed_on_the_commit(self) -> None:
        def run(path: str, **keys: object) -> dict:
            return {"path": f".github/workflows/{path}", "head_sha": COMMIT, "event": "push", "head_branch": "main", "status": "completed",
                    "conclusion": "success", "run_number": 7, "run_attempt": 1, **keys}

        def checked(*runs: dict) -> list:
            return release_check.checked({"total_count": len(runs), "workflow_runs": list(runs)}, COMMIT)

        self.assertEqual(checked(run("docs.yml"), run("android.yml"), run("pages.yml", conclusion="failure")), [])
        # Each of the two must be there.
        self.assertEqual(len(checked(run("docs.yml"))), 1)
        self.assertIn("android.yml has not run", checked(run("docs.yml"))[0])
        self.assertEqual(len(checked()), 2)
        # A run that has not finished, and one that failed, was stopped or was passed over.
        self.assertIn("docs.yml has not finished", checked(run("docs.yml", status="in_progress", conclusion=None), run("android.yml"))[0])
        self.assertIn("docs.yml has not finished", checked(run("docs.yml", status="queued", conclusion=None), run("android.yml"))[0])
        for conclusion in ("failure", "cancelled", "skipped", "timed_out", "neutral", None):
            found = checked(run("docs.yml"), run("android.yml", conclusion=conclusion))
            self.assertEqual(len(found), 1, conclusion)
            self.assertIn("android.yml did not pass", found[0])
        # A run for another commit, another branch or a pull request says nothing of this commit on main.
        for keys in ({"head_sha": "0" * 40}, {"head_branch": "ccr-branch"}, {"event": "pull_request"}, {"event": "workflow_dispatch"}):
            found = checked(run("docs.yml", **keys), run("android.yml"))
            self.assertEqual(len(found), 1, keys)
            self.assertIn("docs.yml has not run", found[0])
        # The last run counts: a check that was run again and passed, and one that was run again and failed.
        self.assertEqual(checked(run("docs.yml", conclusion="failure", run_number=7), run("docs.yml", run_number=8), run("android.yml")), [])
        self.assertEqual(len(checked(run("docs.yml", run_number=8, conclusion="failure"), run("docs.yml", run_number=7), run("android.yml"))), 1)
        # An answer that is not all of the runs, or is none, passes nothing.
        self.assertEqual(len(release_check.checked({"total_count": 101, "workflow_runs": [run("docs.yml"), run("android.yml")]}, COMMIT)), 1)
        for answer in ({}, [], {"message": "Not Found"}, {"workflow_runs": "none"}, None):
            self.assertEqual(len(release_check.checked(answer, COMMIT)), 1, answer)

    def test_a_version_is_released_once_and_only_rises(self) -> None:
        self.assertEqual(release_check.released("", "0.1.0"), [])
        self.assertEqual(release_check.released("refs/tags/v0.1.0\n", "0.2.0"), [])
        self.assertEqual(release_check.released("refs/tags/v0.1.0\nrefs/tags/v0.9.0\n", "0.10.0"), [])
        found = release_check.released("refs/tags/v0.1.0\nrefs/tags/v0.2.0\n", "0.2.0")
        self.assertEqual(len(found), 1)
        self.assertIn("0.2.0 has a release already", found[0])
        found = release_check.released("refs/tags/v0.1.0\nrefs/tags/v0.3.0\n", "0.2.0")
        self.assertEqual(len(found), 1)
        self.assertIn("0.2.0 is below 0.3.0", found[0])
        # The highest tag is the highest by its numbers: 0.10.0 is above 0.9.1, in whatever order the tags come.
        for tags in ("refs/tags/v0.9.0\nrefs/tags/v0.10.0\n", "refs/tags/v0.10.0\nrefs/tags/v0.9.0\n"):
            found = release_check.released(tags, "0.9.1")
            self.assertEqual(len(found), 1, tags)
            self.assertIn("0.9.1 is below 0.10.0", found[0])
        # As `git ls-remote` writes a tag too, and a tag that is no version is passed over.
        self.assertEqual(len(release_check.released(f"{COMMIT}\trefs/tags/v0.2.0\n{COMMIT}\trefs/tags/v0.2.0^{{}}\n", "0.2.0")), 1)
        self.assertEqual(release_check.released("refs/tags/vnext\nrefs/tags/v2\nrefs/heads/v9.9.9\nrefs/tags/x-v9.9.9\n", "0.2.0"), [])

    def run_script(self, *arguments: str) -> tuple:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = release_check.main(["--root", str(self.tree.root), *arguments])
        return status, out.getvalue(), err.getvalue()

    def answers(self, conclusion: str = "success", tags: str = "refs/tags/v0.1.0\n", waiting: bool = False) -> tuple:
        # A commit that is released has nothing under Unreleased: the version's section holds all of it.
        if not waiting and UNRELEASED_ENTRY in self.tree.read(release_check.CHANGELOG):
            self.tree.replace(release_check.CHANGELOG, UNRELEASED_ENTRY, "")
        runs = [{"path": path, "head_sha": COMMIT, "event": "push", "head_branch": "main", "status": "completed", "conclusion": conclusion,
                 "run_number": 1, "run_attempt": 1} for path in release_check.CHECKS]
        self.tree.write("answers/runs.json", json.dumps({"total_count": len(runs), "workflow_runs": runs}))
        self.tree.write("answers/tags.txt", tags)
        return "--commit", COMMIT, "--runs", str(self.tree.path("answers/runs.json")), "--tags", str(self.tree.path("answers/tags.txt"))

    def test_the_script_says_what_the_release_is_made_of(self) -> None:
        self.assertEqual(self.run_script(), (0, "version=0.2.0\ncode=2\nprerelease=true\n", ""))
        notes = self.tree.path("answers/notes.md")
        status, out, err = self.run_script(*self.answers(), "--notes", str(notes), "--repository", "https://github.com/example/recipes")
        self.assertEqual((status, out, err), (0, "version=0.2.0\ncode=2\nprerelease=true\n", ""))
        self.assertEqual(notes.read_text(encoding="utf-8"), release_check.notes(self.tree.root, "https://github.com/example/recipes"))
        self.tree.write(release_check.BUILD, BUILD_FILE.replace("0.2.0", "1.0.0"))
        self.tree.replace(release_check.CHANGELOG, "[0.2.0]", "[1.0.0]")
        self.assertEqual(self.run_script()[1], "version=1.0.0\ncode=2\nprerelease=false\n")

    def test_a_commit_with_an_entry_that_no_version_holds_is_not_released(self) -> None:
        # ADR 0022: a release says what changed. An entry under Unreleased is a change that the notes would leave out.
        self.assertIn(UNRELEASED_ENTRY, CHANGELOG)
        self.assertEqual(self.run_script()[0], 0)
        status, out, err = self.run_script(*self.answers(waiting=True))
        self.assertEqual((status, out), (1, ""))
        self.assertIn("[Unreleased] has an entry", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        # A heading with nothing under it holds no change.
        self.tree.replace(release_check.CHANGELOG, UNRELEASED_ENTRY, "### Added\n\n")
        self.assertEqual(self.run_script(*self.answers(waiting=True))[0], 0)

    def test_the_script_refuses_and_writes_nothing_for_the_workflow_to_read(self) -> None:
        notes = self.tree.path("answers/notes.md")
        for answers, words in (({"conclusion": "failure"}, "did not pass"), ({"tags": "refs/tags/v0.2.0\n"}, "has a release already")):
            status, out, err = self.run_script(*self.answers(**answers), "--notes", str(notes), "--repository", "https://github.com/example/recipes")
            self.assertEqual((status, out), (1, ""))
            self.assertIn(words, err)
            self.assertFalse(notes.exists())
        self.tree.replace(release_check.BUILD, "versionCode = 2", "versionCode = 5")
        status, out, err = self.run_script()
        self.assertEqual((status, out), (1, ""))
        self.assertIn("versionCode is 5", err)
        # The runs are asked about for one commit, and notes are written with links that lead somewhere.
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            release_check.main(["--root", str(self.tree.root), "--runs", str(self.tree.path("answers/runs.json"))])
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            release_check.main(["--root", str(self.tree.root), "--notes", str(notes)])


if __name__ == "__main__":
    unittest.main()
