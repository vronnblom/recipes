package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import io.github.vronnblom.recipes.Shown
import io.github.vronnblom.recipes.makerOf
import io.github.vronnblom.recipes.packed

// The libraries that the application packs: each under its maker and its licence, and then the
// licence's text. The list is the build's own, of what it packed into this very file.

/** What a test finds the list by. */
const val PACKED_TAG = "packed"

/**
 * @param packed the build's list, a line for each library as `group:name:version`
 * @param licence the text of the licence that every one of them is under
 */
@Composable
fun LicencesScreen(shown: Shown, packed: String, licence: String) {
    val colours = LocalColours.current
    // A library whose maker is not known is still named, under no maker. A test fails on one before a reader sees it.
    val makers = remember(packed) { packed(packed).groupBy { makerOf(it.group) }.toList() }
    // The licence's text has its own line breaks, and a list draws only the paragraphs in view.
    val paragraphs = remember(licence) { licence.trim().split(Regex("\n\\s*\n")) }
    LazyColumn(
        modifier = Modifier.fillMaxSize().testTag(PACKED_TAG),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 32.dp),
    ) {
        item { Text(shown.text("app_licences"), style = Heading1, modifier = Modifier.semantics { heading() }) }
        item { Text(shown.text("app_licences_text"), modifier = Modifier.padding(top = 8.dp)) }
        for ((maker, libraries) in makers) {
            item {
                Text(
                    if (maker == null) "?" else "${maker.name}\n${maker.licence}",
                    style = Heading3,
                    modifier = Modifier.padding(top = 28.dp, bottom = 6.dp).semantics { heading() },
                )
            }
            items(libraries) { Text("${it.group}:${it.name} ${it.version}", color = colours.muted, style = Small) }
        }
        item { Text(makers.firstNotNullOfOrNull { it.first?.licence }.orEmpty(), style = Heading2, modifier = Modifier.padding(top = 36.dp).semantics { heading() }) }
        items(paragraphs) { Text(it, fontFamily = FontFamily.Monospace, fontSize = 11.sp, lineHeight = 15.sp, modifier = Modifier.padding(top = 12.dp)) }
    }
}
