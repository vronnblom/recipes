// The Android application's build (ADR 0021). docs/components/application.md
// says what the two parts are and how to build and test them.

pluginManagement {
    repositories {
        google {
            // Google's host is asked for Google's own files alone. Asked for any other, it
            // would be one more host that can stop the build, or answer in another's name.
            content {
                includeGroupByRegex("com\\.android(\\..*)?")
                includeGroupByRegex("com\\.google\\.android(\\..*)?")
                includeGroupByRegex("com\\.google\\.testing\\.platform")
                includeGroupByRegex("androidx\\..*")
            }
        }
        mavenCentral()
    }
}

dependencyResolutionManagement {
    // A part names no repository of its own: what the build may download from is this list.
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android(\\..*)?")
                includeGroupByRegex("com\\.google\\.android(\\..*)?")
                includeGroupByRegex("com\\.google\\.testing\\.platform")
                includeGroupByRegex("androidx\\..*")
            }
        }
        mavenCentral()
    }
}

rootProject.name = "recipes"

include(":app")
include(":rules")
