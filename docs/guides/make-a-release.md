<!-- last_reviewed: 2026-12-24; review_every: 180 -->
# Make a release

Publish the Android [application](../components/application.md) as a file that a reader installs: a release of this repository on GitHub, with the file signed by your key ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). This guide is for the repository's owner. Steps 1 to 4 are done once, and steps 5 to 7 for each release. [Releases](../components/releases.md) says what the workflow does.

No Claude Code session makes a release, starts the workflow or is given the key. Do steps 1 to 4 and step 6 yourself, with no session watching, and never type or paste the key, its file or its password into a session, a pull request, an issue or a commit.

## 1. Make the signing key

Android installs an update only when it is signed with the key of the application that is already on the phone. So there is one key, for as long as the application lives.

Make it on your own computer, in a folder outside the repository. `keytool` comes with Java:

```bash
keytool -genkeypair -keystore recipes-release.p12 -storetype PKCS12 -alias recipes -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=io.github.vronnblom.recipes"
```

- **It asks for a password, twice.** Choose a long one, and let the place where you keep your passwords make it. It is not written on the command line, where the computer would keep it.
- **`-dname` is the name inside the key's certificate.** Everyone who has a released file can read it. Leave it as it is: it names the application, and nothing of you.
- **`-validity` is 10000 days, about 27 years.** Android's page on [signing an application](https://developer.android.com/studio/publish/app-signing) advises 25 years or longer.
- **The file holds this one key.** The workflow takes the only key there is, and names no alias.

## 2. Keep your own copy

Put `recipes-release.p12` and its password where you keep your passwords, as a file attached to the entry.

GitHub shows a secret to nobody, you among them. Your copy is what keeps a lost secret from being a lost key. Never delete it because GitHub has the key: GitHub gives no secret back.

## 3. Read the key's fingerprint

```bash
keytool -list -v -keystore recipes-release.p12
```

It asks for the password, and prints a line that starts with `SHA256:`, then 32 pairs of letters and digits with colons between them. That is the fingerprint of the key's certificate. It is no secret: every released file shows it. The workflow uses it to refuse a file that was signed with another key.

## 4. Make the environment on GitHub

The key goes into the secrets of an environment that only `main` may use, and into no other place on GitHub. GitHub may name its settings otherwise than this step does. What must hold is under each point.

1. **Open the repository's settings on GitHub, then Environments, and make a new environment named `release`.** The name must be exactly that: the workflow names it.
2. **Let only `main` use it.** Under the environment's deployment branches and tags, choose selected branches, and add `main`. A workflow that runs for any other branch then gets no secret of the environment.
3. **Write the key's file as text.** A secret holds text, and the file is not text. On Linux:

   ```bash
   base64 -w 0 recipes-release.p12 > recipes-release.txt
   ```

   On a Mac:

   ```bash
   base64 -i recipes-release.p12 -o recipes-release.txt
   ```

   On Windows, in PowerShell:

   ```text
   [Convert]::ToBase64String([IO.File]::ReadAllBytes("recipes-release.p12")) | Set-Content recipes-release.txt
   ```

4. **Add the environment secret `SIGNING_KEYSTORE`.** Its value is everything in `recipes-release.txt`. Then delete `recipes-release.txt`.
5. **Add the environment secret `SIGNING_PASSWORD`.** Its value is the key's password, with no space or line break after it.
6. **Add the environment variable `SIGNING_CERTIFICATE`.** Its value is the fingerprint of step 3, with or without its colons. It is a variable and not a secret, so that you can read it later and hold your own copy of the key to it.

- **Both secrets are secrets of the environment, not of the repository.** A secret of the repository is given to every workflow, also to one that runs for a branch that is not `main`. The release workflow can't tell the two apart, so look yourself: the repository's own secrets for Actions must hold no `SIGNING_KEYSTORE` and no `SIGNING_PASSWORD`.
- **Delete `recipes-release.p12` from the folder you made it in** once your copy of step 2 is in its place and the secrets are saved.

## 5. Raise the version

A release is made from a commit of `main` whose version has no release yet. Raising the version is a pull request, and a Claude Code session can write it: ask for the next release to be prepared. It changes two files:

- **`android/app/build.gradle.kts`:** `versionCode` rises by one, and `versionName` becomes the new version, such as `1.1.0`.
- **[CHANGELOG.md](../../CHANGELOG.md):** the entries under Unreleased move to a new section under it, headed by the version and the day of the pull request, such as `## [1.1.0] - 2027-01-10`. That section is what the release's page will say.

A version has three numbers, and says by which of them it rises what a reader gets:

- **The last number** rises for a release that corrects something, or brings new or corrected recipes, or takes one away: `1.0.0` becomes `1.0.1`. A recipe gets no entry in the CHANGELOG when it is added, and a release must say what it changed. So a release that brings recipes has one entry that says so, and may name them.
- **The middle number** rises when the application does something that it did not do before, and the last becomes 0: `1.1.0`.
- **The first number** rises for a release that does not install over the one before it, because the [key was replaced](#when-the-key-is-lost-or-someone-else-may-know-it): `2.0.0`.

A version below `1.0.0` would be published as a pre-release, which the site's link passes over.

This command says whether the two files agree:

```bash
python3 tools/release_check.py
```

Merge the pull request, and wait until the checks have passed on the commit that `main` then has: both `docs` and `android` show a green tick on it.

Make the release before the next pull request with a CHANGELOG entry is merged. The workflow refuses a commit with an entry under Unreleased, because the release would not say that change. After such a merge the version is raised again, and the version in between gets no release.

## 6. Start the workflow

On GitHub, open the repository's Actions, choose the workflow `release`, and run it from `main`. It takes a few minutes.

It refuses when the checks did not pass on the commit, when an entry stands under Unreleased, when the version has a release already, and when the environment lacks the key. Each refusal says what is missing at the top of the run's page. [Troubleshooting](../operations/troubleshooting.md#releases) has each of them.

## 7. Look at the release

The repository's Releases now has a release named by the version, under the tag `v` and the version, with the file `recipes-<version>.apk` and the CHANGELOG's section as its text. The first page of the site leads to the newest release, in each language.

A reader can download the file only while the repository is public (ADR 0022).

Install the file on a phone, as a reader does: [Install the application](install-the-application.md). It installs over the release before it, and the application opens as before, with its list.

- **A release never reaches a phone by itself.** The application asks no host for anything, so it can't ask whether there is a release ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). Tell your readers.
- **A build from a pull request's checks is another application to the phone,** with ` (debug)` after its name. It stands beside the released one ([Try a change on a phone](../components/application.md#try-a-change-on-a-phone)).

## When the key is lost, or someone else may know it

A key that is lost in both places ends the updates: no release can be installed over the application that is on a phone. A key that someone else may know must be replaced at once, because whoever holds it can sign a file that a phone takes as an update. Both end in a new key:

1. Make a new key by steps 1 to 3, and replace the two secrets and the variable of step 4 with the new key's.
2. Raise the version by step 5. Write at the top of the version's section of the CHANGELOG that this release does not install over the last one, with a link to what a reader then does: [When a release does not install over the last one](install-the-application.md#when-a-release-does-not-install-over-the-last-one).
3. Start the workflow.

The application's identifier stays as it is.

## When a store's shelves are taken away

A store that asks for its shelves to be taken away has them taken away ([ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md)). The site loses them with the merge. The application packs the shelves when it is built, so each released file keeps the ones of its day:

1. Take the shelves out of `catalogue/stores.toml`, as [Write down a store's shelves](add-a-recipe.md#write-down-a-stores-shelves) says of a store's entry, and merge the pull request.
2. Make a release by steps 5 to 7. Its file has no shelf of that store.
3. On the page of each older release on GitHub, delete the file `recipes-<version>.apk`, or delete the release.

- **A phone that has an older release keeps the shelves** until its reader installs the new one. The application does not update itself. Tell the readers you know of.
- **The builds that pull requests' checks keep hold the shelves of their day too.** GitHub deletes each after 14 days. Delete the artifacts `recipes-debug` of the last two weeks' runs yourself if that is too long.
- **The repository's history keeps the shelves too,** as it keeps everything that was committed ([SECURITY.md](../../SECURITY.md)).
