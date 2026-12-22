# 010. Say so when a shared link holds an empty list

- **Status:** Done
- **Closed:** 2026-12-22
- **Opened:** 2026-12-21

A link whose list is empty still asks a reader which list to keep. `readLink()` in `site/static/shopping-list-page.js` shows the question whenever the reader has a list and the link holds another. A link of `#list=1` alone holds an empty list, and so does a link whose only recipe the site no longer has, once the page has tidied it. Choosing the link's list then empties the reader's own, and the question does not say that the link holds nothing. It was found by opening such a link in a browser that had a list.

**What would close it:** a link that holds no recipe the site has never replaces a reader's list and asks nothing: the page says that the link holds no list, as it does for one it can't read. A Node test holds whatever `shopping-list.js` decides it by, and the step is added to [Preview the site](../../guides/preview-the-site.md#5-check-the-shopping-list).

**Done on 2026-12-22:** `linkAnswer()` in `shopping-list.js` decides what a link's list does, and the page asks it once the data file has loaded. A link that names no recipe the site has changes nothing and asks nothing, and the page shows the new site text `list_link_empty`. Test: `a link that holds no list never replaces a reader's list, and asks nothing`, `a link whose only recipe the site no longer has holds no list` and `a link with one recipe the site still has is a list` in `tests/js/shopping-list.test.js`, and step 10 of [Check the shopping list](../../guides/preview-the-site.md#5-check-the-shopping-list), run in Chromium with a list and without.
