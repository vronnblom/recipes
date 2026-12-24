package io.github.vronnblom.recipes.rules

// The day a store's shelves were last checked whole, as a screen shows it: dateText() of
// site/static/shopping-list.js written again (ADR 0021). The site's script asks the browser to
// write the day in the page's language. A phone's Android writes a day by its own version's rules,
// and a JVM by others, so the days of the site languages are written out here.
// tests/store-dates.json holds them to what a browser writes, month by month.

// The digits are written out: a phone's \d has the digits of every script, and a JVM's has these alone.
private val DAY = Regex("([0-9]{4})-([0-9]{2})-([0-9]{2})")

private val SWEDISH = listOf("jan.", "feb.", "mars", "apr.", "maj", "juni", "juli", "aug.", "sep.", "okt.", "nov.", "dec.")
private val ENGLISH = listOf("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
private val RUSSIAN = listOf("янв.", "февр.", "мар.", "апр.", "мая", "июн.", "июл.", "авг.", "сент.", "окт.", "нояб.", "дек.")

// A day in each site language, from its year, its month and its day of the month. A new site
// language needs its line here, and its months in the table.
private val WRITTEN: Map<String, (Int, Int, Int) -> String> = mapOf(
    "sv" to { year, month, day -> "$day ${SWEDISH[month - 1]} $year" },
    "fi" to { year, month, day -> "$day.$month.$year" },
    "en" to { year, month, day -> "${ENGLISH[month - 1]} $day, $year" },
    "ru" to { year, month, day -> "$day ${RUSSIAN[month - 1]} $year г." },
)

private fun daysIn(year: Int, month: Int): Int = when (month) {
    2 -> if (year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)) 29 else 28
    4, 6, 9, 11 -> 30
    else -> 31
}

/**
 * The day a store was checked, in a site language, with the month in letters where the language
 * writes it so. In numbers alone, English writes the month first, and 3/4/2026 is then another day
 * to most readers. The data has the day as 2026-12-20. Text that is no such day is written as it
 * is, and so is a day in a language that is no site language.
 */
fun dateText(checked: String, language: String): String {
    val (year, month, day) = DAY.matchEntire(checked)?.destructured?.toList()?.map(String::toInt) ?: return checked
    val written = WRITTEN[language] ?: return checked
    // The site's script reads a year below 100 as one of the twentieth century, which is another day.
    if (year < 100 || month !in 1..12 || day !in 1..daysIn(year, month)) {
        return checked
    }
    return written(year, month, day)
}
