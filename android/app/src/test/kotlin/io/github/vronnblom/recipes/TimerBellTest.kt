package io.github.vronnblom.recipes

import android.Manifest
import android.app.AlarmManager
import android.app.Application
import android.app.Notification
import android.app.NotificationManager
import android.app.PendingIntent
import android.media.AudioAttributes
import android.os.Looper
import android.provider.Settings
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.v2.createEmptyComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.lifecycle.Lifecycle
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import io.github.vronnblom.recipes.rules.Timer
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.parseTimers
import io.github.vronnblom.recipes.rules.startTimer
import io.github.vronnblom.recipes.rules.stopTimer
import io.github.vronnblom.recipes.rules.stringifyTimers
import io.github.vronnblom.recipes.screens.TIMERS_ROW_TAG
import io.github.vronnblom.recipes.screens.TIMERS_SILENT_TAG
import io.github.vronnblom.recipes.screens.TIMERS_TAG
import io.github.vronnblom.recipes.screens.TIMER_STOP_TAG
import io.github.vronnblom.recipes.screens.TIMER_TAG
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNotSame
import kotlin.test.assertNull
import kotlin.test.assertSame
import kotlin.test.assertTrue
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.shadows.ShadowAlarmManager

// What the tests of the timers on a phone share. A timer rings by the phone's own alarm and by a
// notification (ADR 0021). Robolectric stands in for the phone: it keeps the alarms that are set
// and the notifications that are shown, and a test fires an alarm when its minute has come.

private val phone: Application get() = ApplicationProvider.getApplicationContext()

private val alarms: AlarmManager get() = phone.getSystemService(AlarmManager::class.java)

private val notes: NotificationManager get() = phone.getSystemService(NotificationManager::class.java)

private const val MINUTE = 60_000L

// A day in 2026, as a phone's clock counts it. A test moves the clock: Robolectric's own stands still for nobody.
private const val NOON = 1_798_113_600_000L
private var clock = NOON

/**
 * Gives the application the test's clock for as long as a test runs, on a phone that lets it
 * ring at the exact minute: an application has that from the install on Android 13 and later.
 */
class TestClock : org.junit.rules.ExternalResource() {
    override fun before() {
        clock = NOON
        phoneClock = { clock }
        ShadowAlarmManager.setCanScheduleExactAlarms(true)
    }

    override fun after() {
        phoneClock = System::currentTimeMillis
    }
}

/** A time that a step of the packed data states: its recipe, its step and its place among the step's times, each counted from 0. */
private data class Place(val slug: String, val title: String, val step: Int, val time: Int, val minutes: Int, val text: String)

/** Every time of the packed data, in the order of the language's file. */
private fun places(language: String): List<Place> = tree("$language.json").recipes().flatMap { recipe ->
    recipe.objects("steps").flatMapIndexed { step, written ->
        written.objects("times").mapIndexed { time, stated ->
            Place(recipe.text("slug"), recipe.text("title"), step, time, stated.getValue("minutes").jsonPrimitive.content.toInt(), stated.text("text"))
        }
    }
}

private fun JsonObject.filled(key: String, place: Place): String = siteText(key).replace("{step}", "${place.step + 1}").replace("{time}", place.text)

private fun kept(): Timers = parseTimers(KeptOnPhone(phone).timers)

private fun keep(timers: Timers) {
    KeptOnPhone(phone).timers = stringifyTimers(timers)
}

/** Starts a timer as the screens do: by the rules, and kept through the one place that sets the phone's alarms. */
private fun start(place: Place): Timer {
    keep(startTimer(kept(), place.slug, place.step, place.time, place.minutes, clock))
    return kept().running.last()
}

private fun shown(id: Int): Notification? = notes.activeNotifications.firstOrNull { it.id == id }?.notification

private fun Notification.title(): String? = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString()

private fun Notification.words(): String? = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString()

private fun set(): List<ShadowAlarmManager.ScheduledAlarm> = shadowOf(alarms).scheduledAlarms.sortedBy { it.triggerAtMs }

/** Lets time pass, and fires each alarm whose minute has come, as a phone does. */
private fun pass(time: Long) {
    clock += time
    for (alarm in set().filter { it.triggerAtMs <= clock }) {
        shadowOf(alarms).fireAlarm(alarm)
    }
    shadowOf(Looper.getMainLooper()).idle()
}

private fun send(message: PendingIntent) {
    message.send()
    shadowOf(Looper.getMainLooper()).idle()
}

/**
 * The timers on a phone (ADR 0021): a kept timer sets the phone's alarm at its minute and shows
 * a notification named after its recipe, and at its minute it rings until it is stopped, with
 * the screen off and with the application closed. None of it needs a window.
 */
@RunWith(RobolectricTestRunner::class)
@Config(qualifiers = "en-rGB-$PHONE")
class TimerBellTest {
    private val file = tree("en.json")
    private val all = places("en")
    private val first = all.first()

    // A time of another step, and of another recipe where the data has one.
    private val second = all.drop(1).let { others -> others.firstOrNull { it.slug != first.slug } ?: others.first() }

    @get:Rule
    val time = TestClock()

    @Test
    fun `a kept timer sets the phone's alarm at the minute it ends, as an alarm that the phone shows`() {
        val timer = start(first)
        assertEquals(NOON + first.minutes * MINUTE, timer.end)
        val alarm = set().single()
        assertEquals(timer.end, alarm.triggerAtMs)
        // An alarm clock's alarm: the phone holds it to its minute while it sleeps, and shows that one is set.
        assertEquals(timer.end, assertNotNull(alarm.alarmClockInfo).triggerTime)
        assertEquals(AlarmManager.RTC_WAKEUP, alarm.type)
        assertEquals(timer.end, alarms.nextAlarmClock?.triggerTime)
        // It is the application's own message to its own receiver, which no other application gets.
        val message = shadowOf(alarm.operation)
        assertTrue(message.isBroadcastIntent)
        assertEquals(TimerBell::class.java.name, message.savedIntent.component?.className)
        assertEquals(phone.packageName, message.savedIntent.component?.packageName)
        assertTrue(message.flags and PendingIntent.FLAG_IMMUTABLE != 0)
        // Tapping the phone's own sign of the alarm opens the application's window.
        assertEquals(MainActivity::class.java.name, shadowOf(alarm.alarmClockInfo!!.showIntent).savedIntent.component?.className)
    }

    @Test
    fun `a running timer shows a notification named after its recipe, which counts down and has the button that stops it`() {
        val timer = start(first)
        val note = assertNotNull(shown(timer.id))
        assertEquals(RUNNING_TIMERS, note.channelId)
        assertEquals(first.title, note.title())
        assertEquals(file.filled("app_timer_step", first), note.words())
        // The phone itself counts down to the timer's end: nothing wakes the application to say what is left.
        assertEquals(timer.end, note.`when`)
        assertTrue(note.extras.getBoolean(Notification.EXTRA_SHOW_CHRONOMETER))
        assertTrue(note.extras.getBoolean(Notification.EXTRA_CHRONOMETER_COUNT_DOWN))
        assertTrue(note.flags and Notification.FLAG_ONGOING_EVENT != 0)
        assertEquals(0, note.flags and Notification.FLAG_INSISTENT)
        assertEquals(listOf(file.siteText("app_timer_stop")), note.actions.map { it.title.toString() })
        assertEquals(MainActivity::class.java.name, shadowOf(note.contentIntent).savedIntent.component?.className)
        // It makes no sound: its kind of notification is a quiet one, named in the application's language.
        val channel = assertNotNull(notes.getNotificationChannel(RUNNING_TIMERS))
        assertEquals(NotificationManager.IMPORTANCE_LOW, channel.importance)
        assertEquals(file.siteText("app_timers"), channel.name.toString())
        assertNull(channel.sound)
    }

    @Test
    fun `at its minute the timer rings, by a notification of an alarm that sounds until it is stopped`() {
        val timer = start(first)
        pass(first.minutes * MINUTE - 1)
        assertEquals(RUNNING_TIMERS, shown(timer.id)?.channelId)
        pass(1)
        val note = assertNotNull(shown(timer.id))
        assertEquals(RINGING_TIMERS, note.channelId)
        assertEquals(first.title, note.title())
        assertEquals(file.filled("app_timer_up", first), note.words())
        assertEquals(Notification.CATEGORY_ALARM, note.category)
        // The sound goes on until the reader stops the timer or opens the phone's notifications.
        assertTrue(note.flags and Notification.FLAG_INSISTENT != 0)
        assertEquals(0, note.flags and Notification.FLAG_ONGOING_EVENT)
        assertFalse(note.extras.getBoolean(Notification.EXTRA_SHOW_CHRONOMETER))
        assertEquals(listOf(file.siteText("app_timer_stop")), note.actions.map { it.title.toString() })
        assertNotNull(note.deleteIntent)
        // Its kind of notification sounds as an alarm does: by the phone's own alarm sound, at the
        // alarms' volume. A test can't tell whether a phone that is set to vibrate plays it.
        val channel = assertNotNull(notes.getNotificationChannel(RINGING_TIMERS))
        assertEquals(NotificationManager.IMPORTANCE_HIGH, channel.importance)
        assertEquals(file.siteText("app_timers_ring"), channel.name.toString())
        assertEquals(Settings.System.DEFAULT_ALARM_ALERT_URI, channel.sound)
        assertEquals(AudioAttributes.USAGE_ALARM, channel.audioAttributes.usage)
        assertTrue(channel.shouldVibrate())
        // The timer is kept until the reader stops it, and no alarm waits any more.
        assertEquals(listOf(timer), kept().running)
        assertEquals(emptyList(), set())
        assertEquals(1, notes.activeNotifications.size)
    }

    @Test
    fun `an alarm that comes before its timer's minute rings nothing, and is set again`() {
        // A phone whose clock was set back hands the alarm over early.
        val timer = start(first)
        shadowOf(alarms).fireAlarm(set().single())
        shadowOf(Looper.getMainLooper()).idle()
        assertEquals(RUNNING_TIMERS, shown(timer.id)?.channelId)
        assertEquals(listOf(timer.end), set().map { it.triggerAtMs })
    }

    @Test
    fun `the notification's button stops a timer that runs and one that rings, and so does swiping the ringing one away`() {
        val running = start(first)
        send(assertNotNull(shown(running.id)).actions.single().actionIntent)
        assertEquals(emptyList(), kept().running)
        assertEquals(emptyList(), set())
        assertEquals(0, notes.activeNotifications.size)

        val ringing = start(first)
        pass(first.minutes * MINUTE)
        val note = assertNotNull(shown(ringing.id))
        // The message names the receiver, and can't be changed by who sends it.
        val stop = shadowOf(note.actions.single().actionIntent)
        assertTrue(stop.isBroadcastIntent)
        assertEquals(TimerBell::class.java.name, stop.savedIntent.component?.className)
        assertTrue(stop.flags and PendingIntent.FLAG_IMMUTABLE != 0)
        send(note.actions.single().actionIntent)
        assertEquals(emptyList(), kept().running)
        assertEquals(0, notes.activeNotifications.size)

        val swiped = start(first)
        pass(first.minutes * MINUTE)
        send(assertNotNull(shown(swiped.id)).deleteIntent)
        assertEquals(emptyList(), kept().running)
        assertEquals(0, notes.activeNotifications.size)
        // The ids were three, and the next timer gets a fourth.
        assertEquals(listOf(1, 2, 3), listOf(running.id, ringing.id, swiped.id))
        assertEquals(4, kept().next)
    }

    @Test
    fun `two timers have an alarm and a notification each, and one is stopped without the other`() {
        val one = start(first)
        clock += 30_000
        val two = start(second)
        assertEquals(listOf(one.end, two.end).sorted(), set().map { it.triggerAtMs })
        assertEquals(first.title, shown(one.id)?.title())
        assertEquals(second.title, shown(two.id)?.title())
        assertEquals(file.filled("app_timer_step", second), shown(two.id)?.words())
        // Each button stops its own timer.
        send(assertNotNull(shown(one.id)).actions.single().actionIntent)
        assertEquals(listOf(two), kept().running)
        assertNull(shown(one.id))
        assertEquals(RUNNING_TIMERS, shown(two.id)?.channelId)
        assertEquals(listOf(two.end), set().map { it.triggerAtMs })
        // A message of the stopped timer that comes late stops nothing.
        val late = start(first)
        send(PendingIntent.getBroadcast(phone, 99, android.content.Intent(phone, TimerBell::class.java).setAction("io.github.vronnblom.recipes.action.STOP_TIMER").putExtra("id", one.id), PendingIntent.FLAG_IMMUTABLE))
        assertEquals(listOf(two, late), kept().running)
        // Each rings at its own minute, and the other runs on.
        pass(minOf(two.end, late.end) - clock)
        val (sooner, later) = listOf(two, late).sortedBy { it.end }
        if (sooner.end < later.end) {
            assertEquals(RINGING_TIMERS, shown(sooner.id)?.channelId)
            assertEquals(RUNNING_TIMERS, shown(later.id)?.channelId)
            assertEquals(listOf(later.end), set().map { it.triggerAtMs })
        }
        pass(later.end - clock)
        assertEquals(listOf(RINGING_TIMERS, RINGING_TIMERS), listOf(shown(two.id)?.channelId, shown(late.id)?.channelId))
        assertEquals(2, kept().running.size)
    }

    @Test
    fun `a timer whose notification is gone is stopped with its alarm all the same`() {
        // Android 14 lets a reader swipe a running timer's notification away, and a phone may show none at all.
        val one = start(first)
        val two = start(second)
        notes.cancelAll()
        keep(stopTimer(kept(), one.id))
        assertEquals(listOf(two.end), set().map { it.triggerAtMs })
        // The other one's notification is drawn again, and the stopped one's is not.
        assertEquals(listOf(two.id), notes.activeNotifications.map { it.id })
        notes.cancelAll()
        keep(stopTimer(kept(), two.id))
        assertEquals(emptyList(), set())
        assertEquals(0, notes.activeNotifications.size)
    }

    @Test
    fun `timers that the phone forgot are set again from what is kept, and one that ended meanwhile rings once`() {
        val now = clock
        val ended = Timer(1, first.slug, first.step, first.time, first.minutes, now + MINUTE)
        val runs = Timer(2, second.slug, second.step, second.time, second.minutes, now + 10 * MINUTE)
        keep(Timers(listOf(ended, runs), next = 3))
        // A phone that restarts forgets every alarm and every notification. The kept timers stay.
        alarms.cancelAll()
        notes.cancelAll()
        clock += 2 * MINUTE
        assertEquals(emptyList(), set())
        TimerBell.sync(phone)
        assertEquals(listOf(runs.end), set().map { it.triggerAtMs })
        assertEquals(RUNNING_TIMERS, shown(runs.id)?.channelId)
        val rang = assertNotNull(shown(ended.id))
        assertEquals(RINGING_TIMERS, rang.channelId)
        assertEquals(file.filled("app_timer_up", first), rang.words())
        // Setting them again rings nothing a second time: the notification that rings is left as it is.
        TimerBell.sync(phone)
        TimerBell.sync(phone)
        assertSame(rang, shown(ended.id))
        assertEquals(listOf(runs.end), set().map { it.triggerAtMs })
        assertEquals(2, notes.activeNotifications.size)
        assertEquals(Timers(listOf(ended, runs), next = 3), kept())
    }

    @Test
    fun `what the phone shows of a timer that is no longer kept is taken away`() {
        val timer = start(first)
        assertEquals(1, set().size)
        // The timers were changed with the phone not told: a stopped timer's alarm and notification remain.
        phone.getSharedPreferences("reader", 0).edit().putString("timers", stringifyTimers(Timers(next = 2))).commit()
        assertNotNull(shown(timer.id))
        TimerBell.sync(phone, before = Timers(listOf(timer), next = 2))
        assertNull(shown(timer.id))
        assertEquals(emptyList(), set())
        // Told of no timer that went, the phone's own notifications say which did: its alarm goes with it.
        val other = start(second)
        phone.getSharedPreferences("reader", 0).edit().putString("timers", stringifyTimers(Timers(next = 3))).commit()
        TimerBell.sync(phone)
        assertNull(shown(other.id))
        assertEquals(emptyList(), set())
        // With nothing kept, nothing is set and nothing is shown.
        TimerBell.sync(phone)
        assertEquals(emptyList(), set())
        assertEquals(0, notes.activeNotifications.size)
    }

    @Test
    fun `a timer's notification is in the application's language, and follows a new choice`() {
        val fi = tree("fi.json")
        val place = places("fi").first()
        assertEquals(first.slug, place.slug)
        KeptOnPhone(phone).language = "fi"
        val timer = start(first)
        val note = assertNotNull(shown(timer.id))
        assertEquals(place.title, note.title())
        assertEquals(fi.filled("app_timer_step", place), note.words())
        assertEquals(listOf(fi.siteText("app_timer_stop")), note.actions.map { it.title.toString() })
        assertEquals(fi.siteText("app_timers"), notes.getNotificationChannel(RUNNING_TIMERS).name.toString())
        assertEquals(fi.siteText("app_timers_ring"), notes.getNotificationChannel(RINGING_TIMERS).name.toString())
        // Another language draws the running timer's notification anew. The alarm is the same one.
        KeptOnPhone(phone).language = "en"
        val anew = assertNotNull(shown(timer.id))
        assertNotSame(note, anew)
        assertEquals(first.title, anew.title())
        assertEquals(file.filled("app_timer_step", first), anew.words())
        assertEquals(file.siteText("app_timers"), notes.getNotificationChannel(RUNNING_TIMERS).name.toString())
        assertEquals(listOf(timer.end), set().map { it.triggerAtMs })
    }

    @Test
    fun `a timer whose recipe the data lacks is named after the site, and rings all the same`() {
        val now = clock
        keep(Timers(listOf(Timer(1, "a-recipe-that-is-gone", 2, 0, 45, now + 45 * MINUTE)), next = 2))
        val note = assertNotNull(shown(1))
        assertEquals(file.siteText("site_title"), note.title())
        assertEquals(file.siteText("app_timer_step").replace("{step}", "3").replace("{time}", "45:00"), note.words())
        pass(45 * MINUTE)
        assertEquals(RINGING_TIMERS, shown(1)?.channelId)
        assertEquals(file.siteText("app_timer_up").replace("{step}", "3").replace("{time}", "45:00"), shown(1)?.words())
    }

    @Test
    fun `where the phone does not let the application ring at the exact minute, the alarm is set all the same`() {
        // Android 12 lets its owner take that away from an application, in the phone's settings.
        ShadowAlarmManager.setCanScheduleExactAlarms(false)
        val timer = start(first)
        val alarm = set().single()
        assertEquals(timer.end, alarm.triggerAtMs)
        assertNull(alarm.alarmClockInfo)
        assertEquals(AlarmManager.RTC_WAKEUP, alarm.type)
        // It still wakes a phone that sleeps, a little late.
        assertTrue(alarm.isAllowWhileIdle)
        pass(first.minutes * MINUTE)
        assertEquals(RINGING_TIMERS, shown(timer.id)?.channelId)
    }

    @Test
    fun `a reader of the kept timers is told of another's change, and never of its own`() {
        val mine = KeptOnPhone(phone)
        val bells = KeptOnPhone(phone)
        var told = 0
        mine.watch { told++ }
        assertNull(mine.timers)
        val one = stringifyTimers(startTimer(Timers(), first.slug, first.step, first.time, first.minutes, 0))
        mine.timers = one
        assertEquals(0, told)
        // The notification's button stops a timer through another reader of the file.
        bells.timers = stringifyTimers(stopTimer(parseTimers(one), 1))
        assertEquals(1, told)
        assertEquals(emptyList(), parseTimers(mine.timers).running)
        bells.timers = stringifyTimers(stopTimer(parseTimers(one), 1))
        assertEquals(1, told)
        // What it knows is what it last read, and no longer what it once wrote: the timers that it
        // wrote first, written by another after it read later ones, are a change.
        bells.timers = one
        assertEquals(2, told)
        mine.unwatch()
        bells.timers = null
        assertEquals(2, told)
    }

    @Test
    fun `an application that never had a timer tells the phone of no kind of notification`() {
        // The phone's settings list a kind from the moment it is made. Until a reader starts a timer there is none to list.
        TimerBell.sync(phone)
        KeptOnPhone(phone).language = "fi"
        keep(Timers())
        assertNull(notes.getNotificationChannel(RUNNING_TIMERS))
        assertNull(notes.getNotificationChannel(RINGING_TIMERS))
        assertEquals(emptyList(), notes.notificationChannels)
        start(first)
        assertEquals(setOf(RUNNING_TIMERS, RINGING_TIMERS), notes.notificationChannels.map { it.id }.toSet())
    }
}

/**
 * The timers and the window together (ADR 0021): a press on a step sets the phone's alarm, a
 * timer that is stopped from its notification leaves the screen at once, and a phone that shows
 * no notification is asked for it.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "en-rGB-$TALL")
class TimersAndWindowTest {
    @get:Rule(order = 0)
    val time = TestClock()

    @get:Rule(order = 1)
    val screen = createEmptyComposeRule()

    private val file = tree("en.json")
    private val place = places("en").first()
    private val tag = "${place.step}.${place.time}"

    private fun press(tag: String) {
        screen.onNodeWithTag(tag).performScrollTo().performClick()
        screen.waitForIdle()
    }

    @Test
    fun `a press on a step's time sets the phone's alarm, and a timer that its notification stops leaves the screen at once`() {
        ActivityScenario.launch(MainActivity::class.java).use {
            screen.openRecipe(place.title)
            clock += 5 * MINUTE
            press(TIMER_TAG + tag)
            val timer = kept().running.single()
            assertEquals(Timer(1, place.slug, place.step, place.time, place.minutes, NOON + 5 * MINUTE + place.minutes * MINUTE), timer)
            assertEquals(listOf(timer.end), set().map { it.triggerAtMs })
            assertEquals(place.title, shown(timer.id)?.title())
            screen.onNodeWithTag(TIMERS_ROW_TAG + "1").assertExists()
            screen.onNodeWithTag(TIMER_STOP_TAG + tag).assertExists()
            // The window is in front, and does not come to the front again: it is told of the change.
            send(assertNotNull(shown(timer.id)).actions.single().actionIntent)
            screen.waitForIdle()
            assertEquals(emptyList(), kept().running)
            screen.onNodeWithTag(TIMERS_TAG).assertDoesNotExist()
            screen.onNode(hasTestTag(TIMER_TAG + tag) and hasText(file.siteText("app_timer_start").replace("{time}", place.text))).assertExists()
            // The window writes the timers that it now shows: the stopped one does not come back.
            press(TIMER_TAG + tag)
            assertEquals(listOf(2), kept().running.map { it.id })
            press(TIMER_STOP_TAG + tag)
            assertEquals(emptyList(), set())
            assertEquals(0, notes.activeNotifications.size)
        }
    }

    @Test
    fun `a window that comes to the front sets the kept timers again, and shows them`() {
        val now = clock
        val timer = Timer(5, place.slug, place.step, place.time, place.minutes, now + 3 * MINUTE)
        // Kept from before the phone restarted: the phone has no alarm and no notification of it.
        phone.getSharedPreferences("reader", 0).edit().putString("timers", stringifyTimers(Timers(listOf(timer), next = 6))).commit()
        assertEquals(emptyList(), set())
        ActivityScenario.launch(MainActivity::class.java).use {
            assertEquals(listOf(timer.end), set().map { it.triggerAtMs })
            assertEquals(RUNNING_TIMERS, shown(5)?.channelId)
            screen.onNodeWithTag(TIMERS_ROW_TAG + "5").assertExists()
        }
    }

    @Test
    fun `where the phone shows no notification the window asks for it, says that no timer can ring, and stops saying so once it may`() {
        shadowOf(notes).setNotificationsEnabled(false)
        ActivityScenario.launch(MainActivity::class.java).use { window ->
            screen.openRecipe(place.title)
            window.onActivity { assertNull(shadowOf(it).lastRequestedPermission) }
            press(TIMER_TAG + tag)
            // The phone's own question, for the one permission.
            window.onActivity { assertEquals(listOf(Manifest.permission.POST_NOTIFICATIONS), shadowOf(it).lastRequestedPermission?.requestedPermissions?.toList()) }
            assertEquals(listOf(file.siteText("app_timer_silent")), screen.onNodeWithTag(TIMERS_SILENT_TAG).fetchSemanticsNode().words())
            // The timer is kept and its alarm is set: it rings as soon as the phone lets it.
            assertEquals(1, kept().running.size)
            assertEquals(1, set().size)
            // The reader allowed it, and the window came back to the front.
            shadowOf(notes).setNotificationsEnabled(true)
            window.moveToState(Lifecycle.State.STARTED)
            window.moveToState(Lifecycle.State.RESUMED)
            screen.waitForIdle()
            screen.onNodeWithTag(TIMERS_SILENT_TAG).assertDoesNotExist()
            screen.onNodeWithTag(TIMERS_ROW_TAG + "1").assertExists()
            assertEquals(place.title, shown(1)?.title())
        }
    }
}
