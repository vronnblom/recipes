<!-- last_reviewed: 2026-12-24; review_every: 180 -->
# Releases

How the Android [application](application.md) gets from `main` to a file that a reader installs: a release of this repository on GitHub, made by a workflow that the owner starts by hand, with the file signed by a key that is in the secrets of a GitHub environment ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). [Make a release](../guides/make-a-release.md) is the owner's guide. The workflow must never be started by anything but the owner, must never name the key outside its signing job, and must never run code of the build where the key is. No Claude Code session makes a release, starts the workflow or is given the key.

## How it works

```text
a pull request raises the version          android/app/build.gradle.kts, CHANGELOG.md
        │  merged into main, and the checks pass on the commit
        ▼
the owner starts the workflow `release`    .github/workflows/release.yml
        │
        ▼
job `build`, with no secret                tools/release_check.py ──► ./gradlew :app:assembleRelease
        │  the artifact `unsigned`: unsigned.apk, notes.md
        ▼
job `sign`, in the environment `release`   apksigner sign ──► apksigner verify ──► gh release create
        │
        ▼
the release v<version>, with recipes-<version>.apk
```

**The version.** `versionCode` and `versionName` in `android/app/build.gradle.kts` are the version of a release. A pull request raises both, and moves the entries under Unreleased in the [CHANGELOG](../../CHANGELOG.md) to a section for the version, in one change:

- `versionName` is three numbers, such as `1.1.0`. It is the newest version of the CHANGELOG. The [guide](../guides/make-a-release.md#5-raise-the-version) says which of the three rises.
- `versionCode` is the number of versions that the CHANGELOG has, so it rises by one with each. Android compares the codes: a phone refuses a release whose code is below the installed one's.
- A version below `1.0.0` is published as a pre-release, which GitHub marks as one. From `1.0.0` on the workflow publishes a release as the latest one, and the address of the newest release leads to it.

`tools/release_check.py` holds the three, and a test runs it on every pull request.

**One release is made at a time.** A second start of the workflow waits for the first, and then finds its version released.

**The job `build`** holds no secret and may write nothing. Its first step refuses a run that was started from another branch than `main`, and so does the first step of the job `sign`. Before it builds, it asks the script whether the commit may be released:

1. The checks passed on the commit: the workflows `docs` and `android` each ran for the push of that commit to `main`, and the last run of each succeeded. The job asks GitHub for the commit's runs.
2. Nothing stands under Unreleased in the CHANGELOG. An entry there is a change that the release's notes would leave out.
3. The version and the CHANGELOG agree, as above.
4. The version has no tag yet, and is above every version that has one.

Then it writes the [application's data](../reference/application-data.md), builds the release's file with Gradle and hands it on with the release's notes. The notes are the version's section of the CHANGELOG, with each link into the repository written whole.

**The job `sign`** is the only place that names the environment `release`, where the key is. It has no checkout, so it has nothing of the repository to run, and it runs nothing that the first job handed it. Its steps:

1. It fetches the unsigned file and the notes.
2. It writes the key's file from the secret, signs the file with `apksigner` of the machine's own Android SDK, and deletes the key's file.
3. It reads the certificate from the signed file, and refuses a file that names none or more than one, and a file that is signed with another key than the environment's `SIGNING_CERTIFICATE` names. A phone would not take such a file as an update.
4. It makes the release `v<version>` at the commit, with the notes and the file `recipes-<version>.apk`.

**A release's file is not shrunk.** It packs the libraries whole, and is about 26 MB. Shrinking would rewrite the code after every test has run, on a JVM and on the emulator, which gets a build that is no release. Only a phone would see what a reader gets.

## Settings

| Setting | Where | Meaning |
|---|---|---|
| `versionCode`, `versionName` | `android/app/build.gradle.kts` | The version of a release. A pull request raises both, with the version's section of the CHANGELOG. |
| `CHECKS` | `tools/release_check.py` | The workflows that must have passed on a commit before it is released: `docs.yml` and `android.yml` |
| `BRANCH` | `tools/release_check.py` | `main`: the checks count for a push to it. The workflow refuses a run from any other branch. |
| The environment `release` | The repository's settings on GitHub | Where the key is. Only `main` may use it, and only the job `sign` names it. |
| `SIGNING_KEYSTORE` | A secret of the environment `release` | The signing key's file, written as base64 |
| `SIGNING_PASSWORD` | A secret of the environment `release` | The password of that file and of the key in it |
| `SIGNING_CERTIFICATE` | A variable of the environment `release` | The SHA-256 fingerprint of the key's certificate. It is no secret: every released file shows it. With or without colons, in either case. |
| The actions | `.github/workflows/release.yml` | Each is pinned to a commit, with its version in a comment. A tag of an action can be moved to other code. |
| `retention-days` | `.github/workflows/release.yml` | `1`: how long GitHub keeps the unsigned file. No phone takes it. |

The values of the two secrets are in the environment and in the owner's own copy, and nowhere else ([SECURITY.md](../../SECURITY.md#the-signing-key)).

## The script

```bash
python3 tools/release_check.py
```

With no argument it holds the version to the CHANGELOG, and prints the version, its code and whether it is a pre-release. The workflow gives it more:

| Argument | Meaning |
|---|---|
| `--commit SHA --runs FILE` | The commit, and GitHub's list of its workflow runs as JSON. The script fails unless each workflow of `CHECKS` passed for a push of the commit to `main`, and when an entry stands under Unreleased. |
| `--tags FILE` | The repository's tags, one `refs/tags/…` to a line. The script fails when the version has a tag, or is below one that has. |
| `--root FOLDER` | Another repository than the script's own. The tests give it a folder that they wrote. |
| `--notes FILE --repository ADDRESS` | Writes the version's section of the CHANGELOG to the file. A link into the repository becomes a link to the file as the release's tag has it, under the address. |

It prints a line for each thing that is wrong, and ends with 1. On GitHub's machine each line stands at the top of the run's page. It asks no host for anything: the workflow asks GitHub, and hands it the answers.

## Files

| Path | What |
|---|---|
| `.github/workflows/release.yml` | The release workflow, with its two jobs |
| `tools/release_check.py` | What the workflow asks before it builds |
| `tests/test_release.py` | The workflow's file held to ADR 0022, the script on planted faults, and the repository's own version held to its CHANGELOG |
| `android/app/build.gradle.kts` | `versionCode` and `versionName` |
| `CHANGELOG.md` | What each version changed. A version's section is the notes of its release. |

## Pitfalls

- **No session can run the workflow, and no test can.** `tests/test_release.py` reads its file. What a step's script does can be tried on a machine with the Android SDK: copy the script out of the file, give it the settings that GitHub would, and sign with a key made for the trial outside the repository. Never commit such a key, and delete it after.
- **A step in the job `sign` that builds, installs or downloads something runs beside the key.** The test fails on a checkout, on Gradle, and on any action but the one that fetches the unsigned file.
- **The workflow can't tell a secret of the environment from one of the repository.** GitHub gives a job that names an environment both. A key that was saved as a secret of the repository signs a release as well, and is also given to every other workflow. No test sees GitHub's settings: the [guide](../guides/make-a-release.md#4-make-the-environment-on-github) has the owner look.
- **A release can be downloaded only while the repository is public** (ADR 0022). The workflow still makes one in a private repository, and no reader can get it.
- **The site's link leads to the newest release that is no pre-release.** `application` in `site.toml` names that address (RF-40), and the [guide to installing](../guides/install-the-application.md#2-find-the-newest-release) names it too. GitHub passes over a pre-release there, and answers "Not Found" when there is no other release.
- **A reader learns of a release from the owner, or by looking.** The application asks no host for anything, so no phone is told ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- **The application is not registered with Google** (ADR 0022). Google is bringing in a rule that a phone installs an application only from a developer who registered. When the rule covers a file that a reader downloads, where the readers are, the owner chooses between registering and leading the readers through the phone's own switch. [status.md](../roadmap/status.md#decisions-pending) holds the open choice, and when Google's pages were last read. Registering needs a new ADR.
- **The environment is named in one job of one workflow.** Named in a workflow that a pull request starts, it would let a change in a pull request read the key. The test reads every workflow.
- **A secret reaches a step through the step's own setting,** never through a command's text. `apksigner` reads the password as `env:SIGNING_PASSWORD`, so it is on no command line.
- **What the first job hands over is read, never run.** The version is used only when it is three numbers, and the kind of release only when it is `true` or `false`.
- **The checks count only for a push to `main`.** A run for a pull request has another commit. A check that failed and was run again counts by its last run.
- **Start the workflow once the checks have finished.** They take a few minutes after a merge. Until then the workflow refuses, and says which check it waits for.
- **A tag that the workflow makes starts no workflow.** GitHub starts none for what a workflow's own token did.
- **The certificate is read from a line of `apksigner`'s words,** and each version of the tool words it in its own way: `Signer #1 certificate SHA-256 digest:` in the build tools 36, and `V3.0 Signer: certificate SHA-256 digest:` in 37. The job knows the line by its end, `certificate SHA-256 digest:` and 64 letters and digits, and a test holds it to the words of the versions 36 to 38. A file that names no such line, or two certificates, fails the job before anything is published.
- **The job signs with the newest build tools that GitHub's machine has.** No step installs any.
- **The key's file holds one key.** The job names no alias, and `apksigner` takes the only key there is.
- **A build that is no release has the version of the last raise too.** It differs by its identifier and its name ([application](application.md#what-a-phone-lets-it-do)).
- **An old release keeps what it packed.** A store's shelves that are taken away are still in the files of the older releases until the owner deletes them ([guide](../guides/make-a-release.md#when-a-stores-shelves-are-taken-away)).
- **Raising an action:** read the commit of the new version's tag with `git ls-remote --tags https://github.com/actions/<name>`, and write the commit with the version in the comment after it. A tag that is listed a second time with `^{}` names its commit on that line.
