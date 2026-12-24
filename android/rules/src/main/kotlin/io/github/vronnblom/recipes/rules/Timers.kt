package io.github.vronnblom.recipes.rules

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

// The timers that a reader starts from the times of a recipe's steps (ADR 0021): when one ends,
// what is left of it, and how the reader's timers are kept. The site has no timer, so these
// rules exist once, and TimersTest holds them. They are here, with nothing of Android in them,
// so that a test sets the clock: the application's own part asks them, and rings.
//
// A time is the recipe file's (RF-39), as the application's data has it (AD-13). Nothing here
// reads a time out of a step's words, and the servings change none.

/**
 * A timer: the step's time it was started from, and the moment it ends.
 *
 * @param id what the phone's alarm and notification of this timer are told apart by
 * @param slug the recipe, which the timer is named after
 * @param step which step of the recipe, counted from 0
 * @param time which of the step's times, counted from 0
 * @param minutes the time itself, as the recipe file states it
 * @param end the moment it rings, in milliseconds as a phone's clock counts them
 */
data class Timer(val id: Int, val slug: String, val step: Int, val time: Int, val minutes: Int, val end: Long)

/**
 * A reader's timers, in the order they were started, and the id that the next one gets. An id is
 * never given twice: a message of a stopped timer that comes late must not stop another.
 */
data class Timers(val running: List<Timer> = emptyList(), val next: Int = 1)

/** The version of the kept timers' form. Only the application reads them, so it reads this one alone. */
const val TIMERS_VERSION = 1

private const val MINUTE = 60_000L

/**
 * Starts a timer for one time of a step. A time that has a timer already starts from the
 * beginning, as one timer: a step's time is not counted twice at once.
 */
fun startTimer(timers: Timers, slug: String, step: Int, time: Int, minutes: Int, now: Long): Timers {
    val others = timers.running.filterNot { it.slug == slug && it.step == step && it.time == time }
    return Timers(others + Timer(timers.next, slug, step, time, minutes, now + minutes * MINUTE), timers.next + 1)
}

/** Stops a timer, one that runs or one that is up. The others stay. */
fun stopTimer(timers: Timers, id: Int): Timers = timers.copy(running = timers.running.filterNot { it.id == id })

/** The timer of one time of a step, or null while it has none. */
fun timerAt(timers: Timers, slug: String, step: Int, time: Int): Timer? =
    timers.running.firstOrNull { it.slug == slug && it.step == step && it.time == time }

/** What is left of a timer, in milliseconds. Nothing is left of one that is up. */
fun leftOf(timer: Timer, now: Long): Long = (timer.end - now).coerceAtLeast(0)

/** Whether a timer's time is up: it rings from then on, until the reader stops it. */
fun isUp(timer: Timer, now: Long): Boolean = now >= timer.end

/**
 * What is left as a clock counts down: `9:05`, and `1:30:00` from an hour on. A second that has
 * begun is shown whole, so a timer starts at its full time and shows `0:00` only when it is up.
 */
fun leftText(left: Long): String {
    val seconds = (left.coerceAtLeast(0) + 999) / 1000
    val hours = seconds / 3600
    // Written digit by digit: a phone's own way to write a number may have another script's digits.
    val pair = { value: Long -> value.toString().padStart(2, '0') }
    return if (hours > 0) "$hours:${pair(seconds % 3600 / 60)}:${pair(seconds % 60)}" else "${seconds / 60}:${pair(seconds % 60)}"
}

/** The timers as they are kept on the phone. */
fun stringifyTimers(timers: Timers): String = buildJsonObject {
    put("v", TIMERS_VERSION)
    put("next", timers.next)
    put("timers", buildJsonArray {
        for (timer in timers.running) {
            add(buildJsonObject {
                put("id", timer.id)
                put("slug", timer.slug)
                put("step", timer.step)
                put("time", timer.time)
                put("minutes", timer.minutes)
                put("end", timer.end)
            })
        }
    })
}.toString()

// A whole number that is not negative, written as JSON writes one.
private val WHOLE = Regex("0|[1-9][0-9]*")

private fun JsonElement?.whole(): Long? = (this as? JsonPrimitive)?.takeIf { !it.isString && WHOLE.matches(it.content) }?.content?.toLongOrNull()

private fun JsonElement?.count(): Int? = whole()?.takeIf { it <= Int.MAX_VALUE }?.toInt()

/**
 * Reads what stringifyTimers() wrote. Anything else is no timer: nothing kept, text that is not
 * timers, and timers of another version. One entry of another form does not lose the rest, and
 * neither does a second entry with an id or a place that an earlier one has.
 */
fun parseTimers(text: String?): Timers {
    val kept = try {
        Json.parseToJsonElement(text ?: return Timers())
    } catch (_: IllegalArgumentException) {
        return Timers()
    }
    if (kept !is JsonObject || kept["v"].count() != TIMERS_VERSION) {
        return Timers()
    }
    val entries = kept["timers"] as? JsonArray ?: return Timers()
    val running = mutableListOf<Timer>()
    for (entry in entries) {
        if (entry !is JsonObject) {
            continue
        }
        val timer = Timer(
            id = entry["id"].count()?.takeIf { it >= 1 } ?: continue,
            slug = (entry["slug"] as? JsonPrimitive)?.takeIf { it.isString }?.content?.takeIf(::isId) ?: continue,
            step = entry["step"].count() ?: continue,
            time = entry["time"].count() ?: continue,
            minutes = entry["minutes"].count()?.takeIf { it >= 1 } ?: continue,
            end = entry["end"].whole() ?: continue,
        )
        if (running.none { it.id == timer.id } && timerAt(Timers(running), timer.slug, timer.step, timer.time) == null) {
            running += timer
        }
    }
    // The next id is above every id that is kept, whatever the text says of it.
    val above = (running.maxOfOrNull { it.id } ?: 0) + 1
    return Timers(running, maxOf(kept["next"].count() ?: 1, above))
}
