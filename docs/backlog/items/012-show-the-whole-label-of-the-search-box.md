# 012. Show the whole label of the search box on a narrow screen

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

On a phone the search box cuts its label short. The label is the box's `placeholder`, the site text `search_label`, and it is the only label a reader sees. At 390 pixels wide the Russian index shows "Поиск по названию или ингредие…". A screen reader gets the whole text from `aria-label`. It was seen in a screenshot of the built site.

**What would close it:** at 320 pixels wide, each language's index shows the whole label of its search box: a shorter text in `site/texts.toml`, or a label above the box in `site/templates/search.html`. It is checked by eye, as [Preview the site](../../guides/preview-the-site.md#6-check-the-search) says.

**Done on 2026-12-22:** the search box has a `<label>` above it in `site/templates/search.html`, in place of the `placeholder` and the `aria-label`. A label wraps on a narrow screen, so the four texts are as they were. At 320 pixels wide each language's index shows its label whole. Test: `test_the_search_box_has_a_label_a_reader_sees_whole`, and by eye as [Preview the site](../../guides/preview-the-site.md#6-check-the-search) says.
