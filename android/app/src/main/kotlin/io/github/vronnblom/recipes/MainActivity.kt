package io.github.vronnblom.recipes

import android.Manifest
import android.app.NotificationManager
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.setValue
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

/**
 * The one window of the application. It gives the screens the packed data and what they need of
 * the phone: its languages, its browser, what the reader copied, a text that another
 * application shared through Android's share menu, a press on the heading of the widget, its
 * clock, and whether it lets the application show the notification that a timer rings by.
 */
class MainActivity : ComponentActivity() {
    // How many times the screens are to read the kept list and the kept timers anew: each time the
    // window comes to the front, and each time the widget, a timer's notification or another
    // window of the application changes either. A text that is shared opens a window of its own,
    // and a phone can show the widget and its notifications beside this one.
    private var visits by mutableIntStateOf(0)

    // The phone's question whether the application may show notifications, which Android 13 and
    // later ask. The answer needs no hearing here: the window comes back to the front once the
    // reader has given it, and looks then, as it does after a visit to the phone's settings.
    private val asking = registerForActivityResult(ActivityResultContracts.RequestPermission()) {}

    // How many times the widget's heading asked this window for the shopping list while it was open.
    private var asked by mutableIntStateOf(0)

    private lateinit var kept: KeptOnPhone

    override fun onResume() {
        super.onResume()
        // A phone that restarts forgets its alarms, and the application asks for no permission to be
        // started with it (ADR 0021). The kept timers are set again here, and one that ended
        // meanwhile rings now. So does one that the reader has just let the phone show.
        TimerBell.sync(this)
        visits++
    }

    // The phone hands a press on the widget's heading to the window that is open, and starts no second one.
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        if (intent.action == ACTION_LIST) {
            asked++
        }
    }

    override fun onDestroy() {
        kept.unwatch()
        super.onDestroy()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        val library = packedData(this)
        kept = KeptOnPhone(this)
        kept.watch { visits++ }
        val packed = assets.open(PACKED_LIBRARIES).use { it.readBytes().toString(Charsets.UTF_8) }
        val licence = assets.open(PACKED_LICENCE).use { it.readBytes().toString(Charsets.UTF_8) }
        // A text from the share menu. The screens read it for a link that carries a shopping list,
        // and for nothing else (ADR 0021). It may come with its styles, as what is selected on a page
        // does: getStringExtra() gives nothing for such a text, and the share then did nothing.
        val shared = intent?.takeIf { it.action == Intent.ACTION_SEND && it.type == "text/plain" }?.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString()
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
                shared = shared,
                copied = ::copied,
                copy = ::copy,
                visits = visits,
                atList = intent?.action == ACTION_LIST,
                asked = asked,
                clock = { phoneClock() },
                canRing = ::canRing,
                askToRing = ::askToRing,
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

    /**
     * Whether the phone shows the application's notifications. A timer rings by one, so without
     * it none rings. It is the reader's to say: on Android 13 and later by the phone's question,
     * and on every Android in the phone's settings.
     */
    private fun canRing(): Boolean = getSystemService(NotificationManager::class.java).areNotificationsEnabled()

    /** Asks the reader, where a phone asks. An earlier Android shows notifications until its owner turns them off. */
    private fun askToRing() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            asking.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }

    private val clipboard: ClipboardManager get() = getSystemService(ClipboardManager::class.java)

    /** What the reader last copied, as text. A phone tells its owner that the application read it. */
    private fun copied(): String? = try {
        clipboard.primaryClip?.takeIf { it.itemCount > 0 }?.getItemAt(0)?.coerceToText(this)?.toString()
    } catch (refused: RuntimeException) {
        // A phone may refuse an application what was copied. It then holds no link, as far as the screens know.
        null
    }

    /** Copies a text for the reader to paste elsewhere. Says whether the phone took it. */
    private fun copy(text: String): Boolean = try {
        clipboard.setPrimaryClip(ClipData.newPlainText(null, text))
        true
    } catch (refused: RuntimeException) {
        // A phone may refuse, as one whose owner's employer forbids copying does. The screen then shows the text.
        false
    }
}
