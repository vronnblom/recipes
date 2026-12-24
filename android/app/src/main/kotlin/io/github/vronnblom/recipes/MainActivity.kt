package io.github.vronnblom.recipes

import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalConfiguration
import io.github.vronnblom.recipes.screens.App
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Where the application's build packs the data, among the application's own files. */
const val PACKED_DATA = "data"

/** The list of the libraries that the build packs, and the text of their licence. */
const val PACKED_LIBRARIES = "licences/packed.txt"
const val PACKED_LICENCE = "licences/apache-2.0.txt"

/** The one window of the application. It gives the screens the packed data and what they need of the phone. */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        val library = Library { path -> assets.open("$PACKED_DATA/$path") }
        val kept = KeptOnPhone(this)
        val packed = assets.open(PACKED_LIBRARIES).use { it.readBytes().toString(Charsets.UTF_8) }
        val licence = assets.open(PACKED_LICENCE).use { it.readBytes().toString(Charsets.UTF_8) }
        setContent {
            val locales = LocalConfiguration.current.locales
            App(
                library = library,
                kept = kept,
                phone = List(locales.size()) { locales[it].toLanguageTag() },
                photos = { slug, name ->
                    withContext(Dispatchers.IO) {
                        library.photo(slug, name).use { BitmapFactory.decodeStream(it) }?.asImageBitmap()
                    }
                },
                packed = packed,
                licence = licence,
                browse = ::browse,
            )
        }
    }

    /**
     * Hands an address to the phone's browser. The application has no permission to use the
     * network, and loads nothing from the address itself (ADR 0021).
     */
    private fun browse(address: String) {
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(address)))
        } catch (missing: ActivityNotFoundException) {
            // A phone with no browser has nothing to open the address with. The source's name still shows.
        }
    }
}
