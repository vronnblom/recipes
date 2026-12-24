package io.github.vronnblom.recipes

// The libraries that the application packs, and whose work each is. The build writes the list
// from what it packs, and the application shows it with the licence's text. It packs only
// libraries of Google's AndroidX and of Kotlin's makers, and the two that AndroidX itself needs
// (ADR 0021, ADR 0024).

/** A packed library, as the build names it. */
data class Packed(val group: String, val name: String, val version: String)

/** Whose work a library is, and the licence it is under. */
data class Maker(val name: String, val licence: String)

const val APACHE_2 = "Apache License, Version 2.0"

/** The libraries of the build's list: a line for each, as `group:name:version`. */
fun packed(list: String): List<Packed> = list.lines().filter { it.isNotBlank() }.map { line ->
    val parts = line.trim().split(":")
    require(parts.size == 3) { "$line is no library" }
    Packed(parts[0], parts[1], parts[2])
}

/**
 * The maker of a library, by its group. A group that is not here is a library of another maker:
 * packing it is a decision, and a test fails on it before a reader gets it.
 */
fun makerOf(group: String): Maker? = when {
    group.startsWith("androidx.") -> Maker("The Android Open Source Project", APACHE_2)
    group == "org.jetbrains" || group == "org.jetbrains.kotlin" || group == "org.jetbrains.kotlinx" -> Maker("JetBrains s.r.o. and contributors", APACHE_2)
    // The two that AndroidX itself needs (ADR 0024): one interface of Guava, and JSpecify's annotations.
    group == "com.google.guava" -> Maker("The Guava Authors", APACHE_2)
    group == "org.jspecify" -> Maker("The JSpecify Authors", APACHE_2)
    else -> null
}
