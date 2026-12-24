package io.github.vronnblom.recipes

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationManager
import android.media.AudioAttributes
import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import io.github.vronnblom.recipes.rules.Timer
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.parseTimers
import io.github.vronnblom.recipes.rules.stringifyTimers
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * A timer on an Android that runs: the emulator of the application's workflow, with the oldest
 * Android the application runs on (ADR 0021). The tests on a plain JVM show what the phone is
 * told, with Robolectric in the phone's place. This shows what they can't: the phone's own alarm
 * comes at the timer's minute with no window open, the notification that rings is shown, and
 * its button comes back to the application through the phone.
 *
 * Android 10 asks nobody before an application shows a notification or sets an alarm. What a
 * later Android asks is the owner's to look at, on a phone.
 */
@RunWith(AndroidJUnit4::class)
class TimerOnAPhoneTest {
    private val phone = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext
    private val notes = phone.getSystemService(NotificationManager::class.java)

    private fun <T : Any> waitFor(what: String, seconds: Int = 60, ask: () -> T?): T {
        val end = SystemClock.uptimeMillis() + seconds * 1000
        while (true) {
            ask()?.let { return it }
            if (SystemClock.uptimeMillis() > end) {
                throw AssertionError("Waited $seconds s for $what")
            }
            Thread.sleep(250)
        }
    }

    private fun shown(id: Int, kind: String): Notification? = notes.activeNotifications.firstOrNull { it.id == id && it.notification.channelId == kind }?.notification

    @Test
    fun a_kept_timer_rings_at_its_minute_by_the_phones_own_alarm_and_its_notification_stops_it() {
        val kept = KeptOnPhone(phone)
        val texts = shownOn(phone, kept)
        // The first time that a step of the packed recipes states.
        val recipe = texts.recipes.first { recipe -> recipe.steps.any { it.times.isNotEmpty() } }
        val step = recipe.steps.indexOfFirst { it.times.isNotEmpty() }
        val minutes = recipe.steps[step].times.first().minutes
        try {
            // A timer of that time which has all but ten seconds behind it: no test waits for minutes.
            val timer = Timer(1, recipe.slug, step, 0, minutes, System.currentTimeMillis() + 10_000)
            kept.timers = stringifyTimers(Timers(listOf(timer), next = 2))

            // While it runs: the quiet notification, named after its recipe, and the phone's alarm at its end.
            val running = waitFor("the notification of a running timer") { shown(timer.id, RUNNING_TIMERS) }
            assertEquals(recipe.title, running.extras.getCharSequence(Notification.EXTRA_TITLE).toString())
            assertEquals(timer.end, running.`when`)
            assertEquals(timer.end, phone.getSystemService(AlarmManager::class.java).nextAlarmClock?.triggerTime)

            // At its end the phone wakes the application's receiver, which shows the notification that rings.
            val ringing = waitFor("the notification that rings") { shown(timer.id, RINGING_TIMERS) }
            assertTrue("It rang ${timer.end - System.currentTimeMillis()} ms before its end", System.currentTimeMillis() >= timer.end)
            assertEquals(recipe.title, ringing.extras.getCharSequence(Notification.EXTRA_TITLE).toString())
            assertEquals(timerName(texts, timer).up, ringing.extras.getCharSequence(Notification.EXTRA_TEXT).toString())
            assertTrue(ringing.flags and Notification.FLAG_INSISTENT != 0)
            // The phone made the kind of notification that sounds as an alarm does.
            val kind = notes.getNotificationChannel(RINGING_TIMERS)
            assertNotNull(kind)
            assertEquals(NotificationManager.IMPORTANCE_HIGH, kind.importance)
            assertEquals(AudioAttributes.USAGE_ALARM, kind.audioAttributes.usage)
            assertNotNull(kind.sound)
            // It rings until it is stopped: the timer is still kept.
            assertEquals(listOf(timer), parseTimers(KeptOnPhone(phone).timers).running)

            // The notification's button, sent as the phone sends it: the timer is stopped, and its notification is gone.
            ringing.actions.single().actionIntent.send()
            waitFor("the timer to be stopped") { parseTimers(KeptOnPhone(phone).timers).running.isEmpty().takeIf { it } }
            waitFor("the notification to be gone") { (notes.activeNotifications.none { it.id == timer.id }).takeIf { it } }
        } finally {
            // The other tests start from an application that keeps no timer.
            kept.timers = null
        }
    }
}
