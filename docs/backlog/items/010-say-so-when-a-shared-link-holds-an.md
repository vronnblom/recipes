# 010. Say so when a shared link holds an empty list

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-21

A link whose list is empty still asks a reader which list to keep. `readLink()` in `site/static/shopping-list-page.js` shows the question whenever the reader has a list and the link holds another. A link of `#list=1` alone holds an empty list, and so does a link whose only recipe the site no longer has, once the page has tidied it. Choosing the link's list then empties the reader's own, and the question does not say that the link holds nothing. It was found by opening such a link in a browser that had a list.

**What would close it:** a link that holds no recipe the site has never replaces a reader's list and asks nothing: the page says that the link holds no list, as it does for one it can't read. A Node test holds whatever `shopping-list.js` decides it by, and the step is added to [Preview the site](../../guides/preview-the-site.md#5-check-the-shopping-list).
