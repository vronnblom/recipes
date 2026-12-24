<!-- last_reviewed: 2026-12-24; review_every: 180 -->
# Set up the Android build

Get a machine to where `./gradlew build` works in `android/`: a Claude Code session's machine, or your own with Linux. The site needs none of this. Its build and the four checks run with Python and Node alone ([AGENTS.md](../../AGENTS.md#checks)). The [application](../components/application.md)'s page says what the build then does.

## 1. Check what the machine has

The build needs Java 21:

```bash
java -version
```

One of its tests runs the site's script, and needs Node 22 or later, as the site's own checks do:

```bash
node --version
```

It downloads from three hosts: `dl.google.com` for the Android SDK and Google's libraries, `repo.maven.apache.org` for Maven Central, and `services.gradle.org` for Gradle itself, which sends the wrapper on to a release on `github.com`. A Claude Code session on the web reaches only the hosts that its environment allows, and `dl.google.com` is not among them at first. The session asks for it, and the owner allows it.

The tests of the rules alone need no SDK: `./gradlew :rules:test` runs without steps 2 to 4. Gradle still fetches the Android Gradle plugin for it, from `dl.google.com`. They need Node 22 or later, and the application's data of step 5: one of them [compares](../components/application.md#the-comparison-on-the-repositorys-own-recipes) the Kotlin with the site's script, which Node runs.

## 2. Get Google's command-line tools

The SDK is installed by a tool of Google's, which comes in a zip. Its file name carries a build number. The newest is the archive of `cmdline-tools;latest` in Google's list, `https://dl.google.com/android/repository/repository2-3.xml`.

```bash
curl --fail --location --output /tmp/cmdline-tools.zip https://dl.google.com/android/repository/commandlinetools-linux-17093898_latest.zip
```

The SDK goes in a folder outside the repository. The tool must lie in `cmdline-tools/latest/` there:

```bash
mkdir -p ~/android-sdk/cmdline-tools
```

```bash
unzip -q /tmp/cmdline-tools.zip -d ~/android-sdk/cmdline-tools
```

```bash
mv ~/android-sdk/cmdline-tools/cmdline-tools ~/android-sdk/cmdline-tools/latest
```

## 3. Install the platform and the build tools

```bash
~/android-sdk/cmdline-tools/latest/bin/android --no-metrics --sdk="$HOME/android-sdk" sdk install platforms/android-37.1 build-tools/36.0.0
```

- **Always give `--no-metrics`.** Without it the tool reports the commands it is given to Google. It says so itself the first time it runs.
- **The tool accepts the licence of Google's SDK for you.** It asks nothing, and writes `licenses/android-sdk-license` into the SDK's folder. The terms are at `https://developer.android.com/studio/terms`.
- **The first run fetches the tool's newer self,** and writes its settings into `~/.android/`.
- **The two packages are the ones that the build asks for.** The build tools are the pinned Android Gradle plugin's, and the platform is `compileSdk` of `android/app/build.gradle.kts`, which the Compose libraries decide. After a raise of either they may be others. A build that lacks one names it, as `platforms;android-37.1`: write a `/` for the `;`.

## 4. Tell Gradle where the SDK is

```bash
export ANDROID_HOME="$HOME/android-sdk"
```

A shell that is opened later needs it again. `android/local.properties` with a line `sdk.dir=` and the folder does the same for one checkout. Git ignores that file.

## 5. Build and test

The application's build packs the [application's data](../reference/application-data.md), and stops when it is not there. Write it first, in the repository's root, and again after each change to a recipe, a site text or the build script:

```bash
python3 tools/build_site.py --app
```

Then run this in `android/`:

```bash
./gradlew build
```

The first run fetches Gradle and every library, and takes a few minutes. It ends with `BUILD SUCCESSFUL`. When it does not, see [troubleshooting](../operations/troubleshooting.md#the-android-build).

## 6. When Maven Central answers "too many requests"

Maven Central refuses a machine that many others share an address with, and a session's machine is one. Gradle then says that it could not find a file, or could not get it. Google keeps a copy of Maven Central that answers. Point this machine's Gradle at it, in the machine's own settings:

```bash
mkdir -p ~/.gradle/init.d
```

Then write `~/.gradle/init.d/central-copy.init.gradle.kts` with this:

```kotlin
val copy = "https://maven-central.storage-download.googleapis.com/maven2/"

fun RepositoryHandler.useCopy() = withType<MavenArtifactRepository>().configureEach {
    if (url.host == "repo.maven.apache.org") {
        setUrl(copy)
    }
}

beforeSettings {
    pluginManagement.repositories.useCopy()
    dependencyResolutionManagement.repositories.useCopy()
}
```

Run the build again with `--refresh-dependencies`, so that Gradle forgets what it could not find.

The copy is a day or so behind Maven Central. A version that Maven Central got today may not be there yet.

Never commit this setting, and never write the copy's address into `android/`. The repository names Maven Central itself, which is what CI and everyone else's machine use.

## 7. Read the workflow's run

The application's workflow runs the same build on GitHub's machine, for each pull request. A check of the pull request's commit names its run and its job in its `details_url`: the numbers after `/actions/runs/` and after `/job/`. A session reads the steps of a run and the log of a job with `gh api`:

```bash
gh api repos/vronnblom/recipes/actions/runs/<run>/jobs
```

```bash
gh api repos/vronnblom/recipes/actions/jobs/<job>/logs
```

## What a session can't do

- **It can't run the application.** A session's machine has no hardware virtualisation, and Android's emulator does not stay up without it ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)).
- **It makes no release,** and is never given the signing key ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)).
