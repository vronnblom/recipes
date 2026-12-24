package io.github.vronnblom.recipes.screens

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

// The site's own colours and fonts, as site/static/site.css has them, for a light and a dark
// phone. The application follows the phone's setting, as the site follows the browser's.

/** The colours of the site's stylesheet, by the names they have there. */
data class Colours(
    val paper: Color,
    val surface: Color,
    val ink: Color,
    val muted: Color,
    val line: Color,
    val accent: Color,
    val accentInk: Color,
)

val LightColours = Colours(
    paper = Color(0xFFFAF7F1),
    surface = Color(0xFFFFFFFF),
    ink = Color(0xFF26221C),
    muted = Color(0xFF6B6457),
    line = Color(0xFFE4DDD0),
    accent = Color(0xFF2C6A4C),
    accentInk = Color(0xFFFFFFFF),
)

val DarkColours = Colours(
    paper = Color(0xFF1B1A17),
    surface = Color(0xFF25231F),
    ink = Color(0xFFECE7DD),
    muted = Color(0xFFA59D8E),
    line = Color(0xFF3A372F),
    accent = Color(0xFF8FCAA8),
    accentInk = Color(0xFF14251C),
)

val LocalColours = staticCompositionLocalOf { LightColours }

/** The site's title font: the phone's own serif. Nothing is packed and nothing is loaded. */
val TitleFont = FontFamily.Serif

val Heading1 = TextStyle(fontFamily = TitleFont, fontWeight = FontWeight.SemiBold, fontSize = 32.sp, lineHeight = 38.sp)
val Heading2 = TextStyle(fontFamily = TitleFont, fontWeight = FontWeight.SemiBold, fontSize = 22.sp, lineHeight = 27.sp)
val Heading3 = TextStyle(fontFamily = TitleFont, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, lineHeight = 22.sp)
val Body = TextStyle(fontSize = 17.sp, lineHeight = 27.sp)
val Small = TextStyle(fontSize = 14.sp, lineHeight = 20.sp)

@Composable
fun RecipesTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    val colours = if (dark) DarkColours else LightColours
    // Material's own parts, such as a menu and a button, take their colours from these.
    // The phone's own palette is not used: the application looks as the site does.
    val scheme = (if (dark) darkColorScheme() else lightColorScheme()).copy(
        primary = colours.accent,
        onPrimary = colours.accentInk,
        background = colours.paper,
        onBackground = colours.ink,
        surface = colours.paper,
        onSurface = colours.ink,
        surfaceVariant = colours.surface,
        onSurfaceVariant = colours.muted,
        surfaceContainerLowest = colours.surface,
        surfaceContainerLow = colours.surface,
        surfaceContainer = colours.surface,
        surfaceContainerHigh = colours.surface,
        surfaceContainerHighest = colours.surface,
        outline = colours.muted,
        outlineVariant = colours.line,
    )
    CompositionLocalProvider(LocalColours provides colours) {
        MaterialTheme(colorScheme = scheme, typography = Typography(bodyLarge = Body, bodyMedium = Body, titleLarge = Heading2), content = content)
    }
}
