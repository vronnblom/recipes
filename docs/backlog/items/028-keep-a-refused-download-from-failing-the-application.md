# 028. Keep a refused download from failing the application's workflows

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-25

The workflows `android` and `release` fetch every library from Maven Central on each run, and Maven Central sometimes refuses GitHub's machine with "Too Many Requests" (429). Gradle then stops, before any test has run, and the check fails on a change that has nothing wrong with it. A download that failed stopped four runs on 2026-12-24 and 2026-12-25: three of the workflow `android` for a pull request, and one of the workflow `release`, which could not fetch the Kotlin plugin and stopped in its job `build`, before anything was signed. Which answer that one got is not on record. The last of them, for the pull request of 2026-12-25 that raised the version to 1.0.1, could not fetch `nativeruntime-dist-compat` of Robolectric.

A run that is started again has passed each time. Until then a pull request looks broken, and a release waits: the release workflow refuses a commit whose `android` run on `main` did not pass ([releases](../../components/releases.md)).

Ways to close it, for whoever takes the item to weigh:

- the workflow `android` keeps Gradle's downloaded libraries between runs, by a cache of GitHub's. A cache that a pull request can write must never be read by the workflow that makes a release ([ADR 0022](../../adr/0022-releases-of-this-repository-carry-the-application-signed.md));
- a workflow tries a build again that stopped on a download, and never one that stopped on a test;
- a copy of Maven Central answers in its place. `android/` names Maven Central itself today, by choice ([Set up the Android build](../../guides/set-up-the-android-build.md#6-when-maven-central-answers-too-many-requests)).

**What would close it:** a refused download no longer fails a run by itself, in both workflows. `tests/test_android.py` and `tests/test_release.py` hold how, and that the release reads nothing that a pull request could have written. Troubleshooting says what is left for the owner to do.
