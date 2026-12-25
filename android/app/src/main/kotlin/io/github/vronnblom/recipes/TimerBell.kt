package io.github.vronnblom.recipes

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.os.Build
import android.provider.Settings
import io.github.vronnblom.recipes.rules.Timer
import io.github.vronnblom.recipes.rules.Timers
import io.github.vronnblom.recipes.rules.isUp
import io.github.vronnblom.recipes.rules.leftText
import io.github.vronnblom.recipes.rules.parseTimers
import io.github.vronnblom.recipes.rules.stopTimer
import io.github.vronnblom.recipes.rules.stringifyTimers

// How a timer rings (ADR 0021): with the screen off, with another application open, and with
// this one closed. The application is not running while a timer counts. So a kept timer is two
// things that the phone itself holds: an alarm at the minute the timer ends, and a notification
// that counts down to it. At that minute the phone wakes the receiver below, which shows the
// notification that rings: it plays the alarm sound, where the phone's own mode lets a
// notification sound, until the reader stops the timer or opens the phone's notifications.
//
// When a timer is up is the rules' (rules/Timers.kt). This file asks them, and tells the phone.
// It holds no word of its own: each is a site text. It needs the two permissions that ADR 0021
// names, to show a notification and to ring at the right minute, and no service, so none to run
// in the foreground or to keep the phone awake.
//
// A phone that restarts forgets every alarm. The kept timers are set again when the window next
// comes to the front (MainActivity.kt), and one that ended meanwhile rings then: the application
// asks for no permission to be started with the phone.

/** The two kinds of notification, as the phone's settings list them: of a timer that runs, which is quiet, and of one that rings. */
const val RUNNING_TIMERS = "timers"
const val RINGING_TIMERS = "timers-ring"

// The phone's alarm, at a timer's minute. It names no timer: every timer that is up then rings.
private const val ACTION_RING = "io.github.vronnblom.recipes.action.RING_TIMER"

// The button of a timer's notification, and a ringing notification that is swiped away. It carries the timer's id.
private const val ACTION_STOP = "io.github.vronnblom.recipes.action.STOP_TIMER"
private const val STOPPED = "id"

private const val MINUTE = 60_000L

/**
 * The phone's clock, in milliseconds: what a timer ends by, on the screens and here. It is a
 * value so that a test can set the clock. Nothing else ever gives it another.
 */
internal var phoneClock: () -> Long = System::currentTimeMillis

/**
 * What a timer is called in a language: its recipe's title, which step and time it is for, and
 * the same once its time is up. A timer is named after its recipe (ADR 0021).
 */
class TimerName(val title: String, val step: String, val up: String)

/**
 * The name of a timer, from the data. The time is written as the build wrote it for the step
 * (AD-13). A release may change a recipe while a timer of it is kept: a time that the data no
 * longer has is written as a clock writes its minutes, and a recipe that is gone gives the
 * site's title. The timer rings all the same.
 */
fun timerName(shown: Shown, timer: Timer): TimerName {
    val recipe = shown.recipe(timer.slug)
    val time = recipe?.steps?.getOrNull(timer.step)?.times?.getOrNull(timer.time)?.takeIf { it.minutes == timer.minutes }?.text ?: leftText(timer.minutes * MINUTE)
    val filled = { text: String -> text.replace("{step}", "${timer.step + 1}").replace("{time}", time) }
    return TimerName(recipe?.title ?: shown.text("site_title"), filled(shown.text("app_timer_step")), filled(shown.text("app_timer_up")))
}

/**
 * The timers' receiver: the phone's alarm comes to it at a timer's minute, and so does the
 * button of a timer's notification. Both are the application's own messages, which name the
 * receiver, and the manifest closes it to every other application.
 */
class TimerBell : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val phone = context.applicationContext
        if (intent.action == ACTION_STOP) {
            val kept = KeptOnPhone(phone)
            // Writing the timers takes the stopped one's alarm and notification off the phone.
            kept.timers = stringifyTimers(stopTimer(parseTimers(kept.timers), intent.getIntExtra(STOPPED, 0)))
        } else {
            sync(phone)
        }
    }

    companion object {
        /**
         * Sets the phone to the kept timers: an alarm and a quiet notification for each that
         * runs, and the notification that rings for each whose time is up. What the phone has of
         * a timer that is kept no longer is taken away: [before] are the timers as they were.
         * It may be called at any time and any number of times, and rings nothing twice.
         */
        fun sync(context: Context, before: Timers = Timers()) {
            val phone = context.applicationContext
            val alarms = phone.getSystemService(AlarmManager::class.java)
            val notes = phone.getSystemService(NotificationManager::class.java)
            val kept = KeptOnPhone(phone)
            val timers = parseTimers(kept.timers).running
            val shown = notes.activeNotifications
            for (id in (before.running.map { it.id } + shown.map { it.id }).distinct() - timers.map { it.id }.toSet()) {
                alarms.cancel(ringAt(phone, id))
                notes.cancel(id)
            }
            if (timers.isEmpty()) {
                return
            }
            val texts = shownOn(phone, kept)
            channels(notes, texts)
            val now = phoneClock()
            for (timer in timers) {
                if (!isUp(timer, now)) {
                    setAlarm(phone, alarms, timer)
                    // Drawn anew each time: it makes no sound, and the application's language may be another.
                    notes.notify(timer.id, running(phone, texts, timer))
                } else if (shown.none { it.id == timer.id && it.notification.channelId == RINGING_TIMERS }) {
                    // The quiet one goes first: a notification keeps the kind it was first shown as.
                    notes.cancel(timer.id)
                    notes.notify(timer.id, ringing(phone, texts, timer))
                }
            }
        }
    }
}

/**
 * The two kinds of notification. A reader may silence either in the phone's settings, where each
 * has its name in the application's language. What a kind sounds like is decided when it is
 * first made, and the phone lets no application change it after: another sound is another kind.
 */
private fun channels(notes: NotificationManager, shown: Shown) {
    notes.createNotificationChannel(
        NotificationChannel(RUNNING_TIMERS, shown.text("app_timers"), NotificationManager.IMPORTANCE_LOW).apply { setSound(null, null) },
    )
    notes.createNotificationChannel(
        NotificationChannel(RINGING_TIMERS, shown.text("app_timers_ring"), NotificationManager.IMPORTANCE_HIGH).apply {
            // The phone's own alarm sound, at the alarms' volume. A phone decides by itself whether
            // it plays a notification's sound while it is set to vibrate: a Samsung phone only
            // vibrates then (backlog item 027).
            setSound(
                Settings.System.DEFAULT_ALARM_ALERT_URI,
                AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build(),
            )
            enableVibration(true)
        },
    )
}

/**
 * The phone's alarm for a timer. It is an alarm clock's alarm where the phone lets the
 * application set one: the phone holds it to its minute while it sleeps, and shows that an alarm
 * is set. Android 12 lets its owner take that away. The alarm is then one that the phone may
 * hand over some minutes late.
 */
private fun setAlarm(phone: Context, alarms: AlarmManager, timer: Timer) {
    if (Build.VERSION.SDK_INT < Build.VERSION_CODES.S || alarms.canScheduleExactAlarms()) {
        alarms.setAlarmClock(AlarmManager.AlarmClockInfo(timer.end, toWindow(phone)), ringAt(phone, timer.id))
    } else {
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, timer.end, ringAt(phone, timer.id))
    }
}

/** The alarm's message for one timer: to the receiver above, by its name. The same message cancels the alarm. */
private fun ringAt(phone: Context, id: Int): PendingIntent = PendingIntent.getBroadcast(
    phone,
    id,
    Intent(phone, TimerBell::class.java).setAction(ACTION_RING),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
)

/** The message that stops one timer. Nobody who sends it can change the id it carries. */
private fun stopOf(phone: Context, id: Int): PendingIntent = PendingIntent.getBroadcast(
    phone,
    id,
    Intent(phone, TimerBell::class.java).setAction(ACTION_STOP).putExtra(STOPPED, id),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
)

/** A tap on a timer's notification shows the application's window as it is, or starts it. */
private fun toWindow(phone: Context): PendingIntent = PendingIntent.getActivity(
    phone,
    0,
    Intent(phone, MainActivity::class.java).setAction(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED),
    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
)

private fun note(phone: Context, shown: Shown, timer: Timer, kind: String, text: String): Notification.Builder = Notification.Builder(phone, kind)
    .setSmallIcon(R.drawable.ic_timer)
    .setContentTitle(timerName(shown, timer).title)
    .setContentText(text)
    .setWhen(timer.end)
    .setShowWhen(true)
    .setContentIntent(toWindow(phone))
    // A recipe's title is nothing to hide on a locked phone, where a cook looks at it.
    .setVisibility(Notification.VISIBILITY_PUBLIC)
    .addAction(Notification.Action.Builder(null, shown.text("app_timer_stop"), stopOf(phone, timer.id)).build())

/** A running timer: the phone itself counts down to its end, and nothing wakes the application meanwhile. */
private fun running(phone: Context, shown: Shown, timer: Timer): Notification = note(phone, shown, timer, RUNNING_TIMERS, timerName(shown, timer).step)
    .setUsesChronometer(true)
    .setChronometerCountDown(true)
    .setOngoing(true)
    .setOnlyAlertOnce(true)
    .build()

/**
 * A timer whose time is up. It sounds again and again until the reader stops the timer, swipes
 * the notification away, which stops the timer too, or opens the phone's notifications.
 */
private fun ringing(phone: Context, shown: Shown, timer: Timer): Notification = note(phone, shown, timer, RINGING_TIMERS, timerName(shown, timer).up)
    .setCategory(Notification.CATEGORY_ALARM)
    .setDeleteIntent(stopOf(phone, timer.id))
    .build()
    .apply { flags = flags or Notification.FLAG_INSISTENT }
