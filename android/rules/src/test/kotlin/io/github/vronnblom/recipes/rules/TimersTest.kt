package io.github.vronnblom.recipes.rules

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

/**
 * The timers that a reader starts from a step's times (ADR 0021): when one starts and ends, what
 * is left of it, several at once, and how they are kept. The site has no timer, so no table of
 * the site's holds these: the cases are here. The clock is the test's own.
 */
class TimersTest {
    private val minute = 60_000L

    // A day in 2026, as a phone's clock counts it.
    private val noon = 1_798_113_600_000L

    @Test
    fun `a timer ends its minutes after it was started`() {
        val timers = startTimer(Timers(), "focaccia", step = 4, time = 0, minutes = 30, now = noon)
        assertEquals(listOf(Timer(id = 1, slug = "focaccia", step = 4, time = 0, minutes = 30, end = noon + 30 * minute)), timers.running)
        val timer = timers.running.single()
        assertEquals(30 * minute, leftOf(timer, noon))
        assertEquals(1L, leftOf(timer, noon + 30 * minute - 1))
        assertFalse(isUp(timer, noon + 30 * minute - 1))
        // At its minute it is up, and nothing is left of it from then on.
        assertTrue(isUp(timer, noon + 30 * minute))
        assertEquals(0L, leftOf(timer, noon + 30 * minute))
        assertEquals(0L, leftOf(timer, noon + 31 * minute))
        assertTrue(isUp(timer, noon + 31 * minute))
    }

    @Test
    fun `the longest time of a recipe is counted without a slip`() {
        // Twelve hours, as peas soak.
        val timer = startTimer(Timers(), "artsoppa", 0, 0, 720, noon).running.single()
        assertEquals(noon + 43_200_000L, timer.end)
        // The recipe format sets a time no limit. Ten weeks of milliseconds are past what an Int holds.
        val weeks = startTimer(Timers(), "long", 0, 0, 100_800, noon).running.single()
        assertEquals(noon + 6_048_000_000L, weeks.end)
        assertEquals("1680:00:00", leftText(leftOf(weeks, noon)))
    }

    @Test
    fun `two timers run at once, each with an id of its own, in the order they were started`() {
        var timers = startTimer(Timers(), "focaccia", 4, 0, 30, noon)
        timers = startTimer(timers, "lohikeitto", 2, 0, 15, noon + minute)
        timers = startTimer(timers, "focaccia", 6, 0, 30, noon + 2 * minute)
        assertEquals(listOf(1, 2, 3), timers.running.map { it.id })
        assertEquals(listOf("focaccia", "lohikeitto", "focaccia"), timers.running.map { it.slug })
        assertEquals(listOf(noon + 30 * minute, noon + 16 * minute, noon + 32 * minute), timers.running.map { it.end })
        // Each is found by its place: its recipe, its step and which of the step's times it is.
        assertEquals(2, timerAt(timers, "lohikeitto", 2, 0)?.id)
        assertEquals(3, timerAt(timers, "focaccia", 6, 0)?.id)
        assertNull(timerAt(timers, "focaccia", 6, 1))
        assertNull(timerAt(timers, "focaccia", 5, 0))
        assertNull(timerAt(timers, "pannkakor", 4, 0))
    }

    @Test
    fun `a stopped timer is gone, the others stay, and its id is not given again`() {
        var timers = startTimer(Timers(), "focaccia", 4, 0, 30, noon)
        timers = startTimer(timers, "lohikeitto", 2, 0, 15, noon)
        val before = timers
        timers = stopTimer(timers, 1)
        assertEquals(listOf(2), timers.running.map { it.id })
        // The list that was given is left alone, as a change to a shopping list leaves its list alone.
        assertEquals(listOf(1, 2), before.running.map { it.id })
        // A message of a stopped timer that comes late must never stop another one.
        timers = startTimer(timers, "focaccia", 4, 0, 30, noon)
        assertEquals(listOf(2, 3), timers.running.map { it.id })
        timers = stopTimer(stopTimer(timers, 2), 3)
        assertEquals(emptyList(), timers.running)
        assertEquals(4, startTimer(timers, "focaccia", 4, 0, 30, noon).running.single().id)
        // Stopping what is not there changes nothing.
        assertEquals(before, stopTimer(before, 7))
    }

    @Test
    fun `a time that is started again while it runs starts from the beginning, and is one timer`() {
        var timers = startTimer(Timers(), "focaccia", 4, 0, 30, noon)
        timers = startTimer(timers, "lohikeitto", 2, 0, 15, noon)
        timers = startTimer(timers, "focaccia", 4, 0, 30, noon + 10 * minute)
        assertEquals(listOf("lohikeitto", "focaccia"), timers.running.map { it.slug })
        assertEquals(noon + 40 * minute, timerAt(timers, "focaccia", 4, 0)?.end)
        // It has a new id: the alarm of the first one is another's.
        assertEquals(listOf(2, 3), timers.running.map { it.id })
    }

    @Test
    fun `what is left is written as a clock counts down`() {
        val second = 1000L
        for ((left, text) in listOf(
            0L to "0:00",
            1L to "0:01",
            999L to "0:01",
            second to "0:01",
            second + 1 to "0:02",
            59 * second to "0:59",
            minute to "1:00",
            minute + 1 to "1:01",
            9 * minute + 5 * second to "9:05",
            10 * minute to "10:00",
            59 * minute + 59 * second to "59:59",
            59 * minute + 59 * second + 1 to "1:00:00",
            60 * minute to "1:00:00",
            90 * minute to "1:30:00",
            720 * minute to "12:00:00",
            720 * minute - second to "11:59:59",
            6000 * minute to "100:00:00",
            -5L to "0:00",
            -5 * minute to "0:00",
        )) {
            assertEquals(text, leftText(left), "$left ms")
        }
    }

    @Test
    fun `timers that are written and read back are the same timers`() {
        var timers = startTimer(Timers(), "focaccia", 4, 0, 30, noon)
        timers = startTimer(timers, "chili-con-carne", 2, 1, 10, noon + minute)
        timers = stopTimer(startTimer(timers, "artsoppa", 0, 0, 720, noon), 1)
        val text = stringifyTimers(timers)
        assertEquals(timers, parseTimers(text))
        assertEquals(
            """{"v":1,"next":4,"timers":[{"id":2,"slug":"chili-con-carne","step":2,"time":1,"minutes":10,"end":${noon + 11 * minute}},""" +
                """{"id":3,"slug":"artsoppa","step":0,"time":0,"minutes":720,"end":${noon + 720 * minute}}]}""",
            text,
        )
        assertEquals(Timers(), parseTimers(stringifyTimers(Timers())))
        // With no timer left the next id is kept all the same.
        assertEquals(Timers(next = 4), parseTimers(stringifyTimers(stopTimer(stopTimer(timers, 2), 3))))
    }

    @Test
    fun `what is no kept timers is read as none, and one entry of another form does not lose the rest`() {
        for (text in listOf(null, "", "null", "[]", "{", "timers", "{}", """{"v":2,"next":3,"timers":[]}""", """{"v":"1","next":3,"timers":[]}""", """{"v":1,"next":3}""", """{"v":1,"next":3,"timers":{}}""")) {
            assertEquals(Timers(), parseTimers(text), "$text")
        }
        val good = """{"id":2,"slug":"focaccia","step":4,"time":0,"minutes":30,"end":$noon}"""
        fun read(entries: String, next: String = "5") = parseTimers("""{"v":1,"next":$next,"timers":[$entries]}""")
        val kept = Timer(2, "focaccia", 4, 0, 30, noon)
        assertEquals(Timers(listOf(kept), 5), read(good))
        for (bad in listOf(
            "7", "null", """"focaccia"""", "{}",
            """{"id":0,"slug":"a","step":0,"time":0,"minutes":5,"end":$noon}""",
            """{"id":1.5,"slug":"a","step":0,"time":0,"minutes":5,"end":$noon}""",
            """{"id":"3","slug":"a","step":0,"time":0,"minutes":5,"end":$noon}""",
            """{"id":3,"slug":"Not A Slug","step":0,"time":0,"minutes":5,"end":$noon}""",
            """{"id":3,"slug":7,"step":0,"time":0,"minutes":5,"end":$noon}""",
            """{"id":3,"slug":"a","step":-1,"time":0,"minutes":5,"end":$noon}""",
            """{"id":3,"slug":"a","step":0,"time":-1,"minutes":5,"end":$noon}""",
            """{"id":3,"slug":"a","step":0,"time":0,"minutes":0,"end":$noon}""",
            """{"id":3,"slug":"a","step":0,"time":0,"minutes":2.5,"end":$noon}""",
            """{"id":3,"slug":"a","step":0,"time":0,"minutes":5,"end":-1}""",
            """{"id":3,"slug":"a","step":0,"time":0,"minutes":5,"end":1e40}""",
            """{"id":3,"slug":"a","step":0,"time":0,"minutes":5}""",
        )) {
            assertEquals(Timers(listOf(kept), 5), read("$good,$bad"), bad)
            assertEquals(Timers(listOf(kept), 5), read("$bad,$good"), bad)
        }
        // An id that is there already, and a place that has a timer already: the first one stays.
        for (twice in listOf("""{"id":2,"slug":"a","step":0,"time":0,"minutes":5,"end":$noon}""", """{"id":3,"slug":"focaccia","step":4,"time":0,"minutes":30,"end":${noon + 1}}""")) {
            assertEquals(Timers(listOf(kept), 5), read("$good,$twice"), twice)
        }
        // The next id is never one that a kept timer has, whatever the text says of it.
        for (next in listOf("1", "2", "0", "-4", "\"9\"", "2.5", "null")) {
            assertEquals(Timers(listOf(kept), 3), read(good, next), next)
        }
        assertEquals(Timers(listOf(kept), 9), read(good, "9"))
    }
}
