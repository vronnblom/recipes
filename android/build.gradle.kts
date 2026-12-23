// Each part applies what it needs. They are named here so that both get one version of each.
plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.jvm) apply false
}
