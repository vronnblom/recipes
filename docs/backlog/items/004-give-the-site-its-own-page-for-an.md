# 004. Give the site its own page for an address that does not exist

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

A mistyped or outdated address on the site gets GitHub Pages' own page, in English, with no way back to the recipes. The [build script](../../components/build-script.md) writes no page for it. It was found while the build was written.

GitHub Pages serves a `404.html` at the top of the site for every address that leads nowhere, at any depth. So that page can't use the relative links every other page uses ([Links](../../components/build-script.md#links)): its links need the site's path. The settings may hold the site's `address` (RF-22), and no link a reader follows is built from it today. The page also belongs to no language, like the start page.

**What would close it:** the build writes a `404.html` that names the site in every site language and links to each language's index, and its links work whatever address brought the reader there. `tests/test_build_site.py` shows the page is written and that its links resolve from a nested address under the site's path. If the page's links are built from `address`, the [recipe format](../../reference/recipe-format.md#settings) says what the page does without one.

**Done on 2026-12-22:** the build writes `404.html` from the `address` setting, with every link, the stylesheet and the script as full addresses, and the link check holds each to a file of the built tree. Without `address` it writes none (RF-22). Test: `test_the_not_found_page_works_from_a_nested_address`.
