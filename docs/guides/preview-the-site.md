# Preview the site

Build the site on your own machine and look at it in a browser, before a change to a recipe, a template or the stylesheet is merged. You need Python 3.11 or later and nothing else. The [build script](../components/build-script.md) is what the Pages workflow runs, so what you see is what will be published.

## 1. Build

Run this from the repository root:

```bash
python3 tools/build_site.py
```

It ends with `build_site: OK` and the number of pages, and the site is in `_site/`. Git ignores that folder, so it is never committed. When it ends with `nothing built` instead, each line above names one problem: see [troubleshooting](../operations/troubleshooting.md#build-script).

## 2. Serve it

Open a second terminal, and serve the folder with Python's own web server:

```bash
python3 -m http.server 8000 --directory _site
```

Then open `http://localhost:8000/` in a browser. Stop the server with Ctrl+C when you are done.

Opening `_site/index.html` as a file does not work. A link to a recipe is the address of its folder, and only a web server answers that with the page inside.

After a change, build again and reload the page. The server can stay running. The browser keeps a copy of the preview, as it does of the published site, so the page shows the old build for a moment and then reloads by itself ([offline use](../components/offline.md)). After a build that changed only a photo it does not: wait a moment, and reload once more to see the photo.

## 3. Check the start page

No test runs the start page's script, so check it by hand when you change `site/static/language.js` or `site/templates/start.html`:

1. Open `http://localhost:8000/`. You land on the index in your browser's language, or in the first site language when the browser asks for none of them.
2. Open a recipe, and choose another language in the language switcher. You stay on the same recipe.
3. Open `http://localhost:8000/` again. You land on the index in the language you chose.
4. Switch scripts off in the browser and open the address once more. The start page lists the languages as links.

The browser keeps the choice for `localhost:8000`, apart from what it keeps for the published site.

## 4. Check it under the site's path

The published site is served under `/recipes/`, not at the root ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)). The build already fails on a link that would break there. To see it for yourself, build into a folder called `recipes` and serve its parent:

```bash
python3 tools/build_site.py --out /tmp/preview/recipes
```

```bash
python3 -m http.server 8000 --directory /tmp/preview
```

Then open `http://localhost:8000/recipes/`.

### The page for an address that does not exist

Open `http://localhost:8000/404.html`, or `http://localhost:8000/recipes/404.html` when you serve the folder above. Look at it when you change `site/templates/not-found.html` or a site text it shows. After a build, reload it once more by hand: this page does not reload by itself. Python's web server does not answer a wrong address with this page, as GitHub Pages does, so open the file by its name.

Its links, its stylesheet and its script have the published site's address ([Links](../components/build-script.md#links)). So the page needs a connection, its links lead to the published site, and it has the published stylesheet. A change to the stylesheet shows here only once it is published. After a merge, open a mistyped address on the published site, such as `https://vronnblom.github.io/recipes/sv/no-such-recipe/`.

## 5. Check the shopping list

No test runs the script that shows the [shopping list](../components/shopping-list.md), so check it by hand when you change `site/static/shopping-list-page.js`, a template or the stylesheet. [Use the shopping list](use-the-shopping-list.md) says what each button does.

1. On an index, pick a recipe. The link to the shopping list at the top shows 1.
2. Open another recipe that shares an ingredient with the first. Raise its servings, and pick it.
3. Open the shopping list. The shared ingredient appears once, with the amounts added. The items are grouped by store section. Salt and water are under what is left off.
4. Add a staple, tick an item off, remove an item, and change the servings of a recipe.
5. Pick a recipe with a choice and one with an optional ingredient, such as `focaccia` and `chili-con-carne`. Every alternative's ingredients and the optional ones are under what is left off, each with its amount. The olive oil of `focaccia` is on the list with what the dough and the tin need, and under it with what a topping needs.
6. Add the olive oil. It is one line with the whole amount, and no longer under the list. Choose **×** beside it: it is back in both places. Choose **×** once more: all of it is under the list.
7. Reload the page. The list is as you left it.
8. Copy the link, and open it in a private window or in another browser. The same list appears, with what you added, and the address loses its `#list=` part.
9. In that window, open the link of a different list, such as the address of the list's page with `#list=3&r=chili-con-carne.2` after it. The page asks which list you want. A link of an earlier version does the same: `#list=2&r=chili-con-carne.2&a=salt`, and `#list=1&r=chili-con-carne.2&s=salt`.
10. Choose another language in the language switcher. The list is the same, in that language.
11. Open the list's page with `#list=4` after its address. The page says that the link can't be read. It says the same of `#list=2&r=chili-con-carne.2&w=no-such-store`: only version 3 has `w`, the store. `#list=3&r=chili-con-carne.2&w=no-such-store` opens the list with no store chosen, and the page says nothing of the store.
12. Open the list's page with `#list=3` after its address, then with `#list=3&r=no-such-recipe.2`. Each time the page says that the link carries no list. It asks nothing, and your list is as it was. Do the same in a private window, where you have no list.
13. Switch scripts off and open the list's page. It says that the list needs scripts, and an index shows no button.

The [choice of a store](../components/shopping-list.md#the-store-on-the-lists-page) needs a store from a walk and one from its own site. Where the catalogue lacks either, copy the repository to a folder outside it, add a made-up store to the copy's `catalogue/stores.toml`, as the [recipe format's examples](../reference/recipe-format.md#examples) have them, and build the copy. Never commit a made-up store.

1. Open the list with two recipes picked. Above the items is the choice, with "no store" chosen and each store in the order of the catalogue. On a build with no store there is no choice.
2. Choose a store. The items that have a shelf there come first, in the order of its `walk`, each with its shelf in a box, and the shelves stand in one column. The rest follow under their heading, by store section. When every item has a shelf, add the water from under the list: it has none in any store. Under the choice the page gives the day of `checked`, with the month in letters, or in Finnish in numbers alone, and says where the shelves come from.
3. Choose the store whose shelves are from its site. The sentence is a link to its `address`, and its `credit` follows.
4. Reload, then choose another language. The store is still chosen, and the day is written in that language.
5. Tick an item among those with a shelf and one under a store section. Remove one, and add one from under the list. Each stays or lands where its shelf puts it.
6. Choose "no store". The list is as it was before a store was chosen.
7. Choose a store with the keyboard. The focus stays on the choice.
8. Copy the text. It has the store's name, the lines with their shelves, then the rest by store section, without what is ticked.
9. Copy the link, and open it in a private window. The store is chosen there. Open the same link with the other store's id after `w=`: the page asks which list you want.
10. Clear the list, and pick a recipe again. The store is still chosen.
11. Narrow the window to the width of a phone. Nothing is wider than the screen, and the shelves are still one column.
12. Open the print preview. The store's name stands where the choice was, with the day under it, and each line has its shelf and a box to tick. With "no store" chosen the paper has no word of a store.

When you change the format of the stored list, check that a list of the version before it survives. Store one in the browser's developer tools, under local storage and `recipes.list`, as [the stored list](../components/shopping-list.md#the-stored-list) describes that version, and reload. The recipes and the ticks are still there.

The same script scales the amounts on a recipe page, and the whole recipe's figures in its estimate ([section 9](#9-check-a-recipes-estimate)):

1. Open a recipe that is not on the list, and change its servings. The amounts change, and the servings among the facts and beside the buttons are the same number. A notice above the method names the recipe's own servings. Go back to the recipe's own servings: every amount is as it was, and the notice is gone. Change them once more and reload: the page keeps what you set, with the notice.
2. Do the same in Russian, which shows `dl` as `ml`.
3. Pick the recipe, change its servings on the list's page, and go back. The recipe page has the list's servings, and still has them after a reload.
4. Open the print preview. It shows the servings and the amounts you set, and the notice. At the recipe's own servings it shows no notice.
5. Switch scripts off and open the recipe. The page shows the recipe's own servings and amounts, and no buttons and no notice.

## 6. Check the search

No test runs the script that shows the [search](../components/search.md), so check it by hand when you change `site/static/search-page.js`, a template or the stylesheet. [Use the site](use-the-site.md#2-find-a-recipe) says what a reader sees.

1. Open an index. The search box, with its label above it, and a button for each tag are above the recipes.
2. Make the window 320 pixels wide, or choose a small phone in the browser's developer tools. The label shows whole, in every site language.
3. Type a word of a title, then a word of an ingredient, in capitals and without the marks on its letters. The recipes that match stay, and a line says how many are shown.
4. Type a word that nothing matches. The page says that no recipe matches.
5. Choose **Show all**, then a tag, then a second tag. Only the recipes that carry both stay.
6. Open a recipe and go back. The index is as you left it, and its address ends in `#tags=` and the tags.
7. Choose another language in the language switcher. The same tags are chosen there.
8. On a recipe page, choose one of its tags. The index opens with that tag chosen.
9. Do the same in a language that is not written in Latin letters, such as Russian.
10. Switch scripts off and open an index. It shows every recipe, and no search.

## 7. Check offline use and print

No test runs the service worker or the script that registers it, so check them by hand when you change `site/templates/sw.js`, `site/static/offline.js`, `site/templates/not-kept.html` or `Site.worker` in the build script. [Offline use](../components/offline.md) says what the worker keeps. Start without a copy: use a private window, or clear the browser's data for `localhost:8000`. Some browsers refuse a service worker in a private window, and then only clearing the data works.

1. Open `http://localhost:8000/`, pick a recipe for the shopping list, and open a recipe, one with a photo if the site has one.
2. Stop the server with Ctrl+C. The site now has no connection.
3. Open the start page, a recipe you have not opened, and the shopping list. Each opens in the language you read, the search works, and the list shows its items.
4. Open the recipe with the photo again, if there is one. The photo shows. A photo that no page has shown yet is missing.
5. On a recipe, choose another language in the language switcher. The notice says in every site language that the page is not kept. Its link to the language you read leads to that index.
6. Start the server again, go back to the notice and reload it. The recipe shows, in the other language. Wait a moment, stop the server, and open another recipe in that language. It opens.
7. Start the server again. Change a recipe's title, build, and reload a page. It shows the old title for a moment, then reloads by itself with the new one. It does not reload a second time.
8. Look at what the server printed since the build. It was asked for the pages of the two languages you opened, and for no page of another.
9. Start again without a copy. In the browser's developer tools, choose the slowest connection, and open a recipe with a photo by its address. A photo of some hundred kilobytes then arrives after the worker has taken over. Wait for the photo, set the connection back, and wait a moment. Stop the server and reload. The photo shows.
10. Start the server again, and open a page in a second language. Replace a recipe's photo with another picture and change nothing else. Build, reload a page, and wait a moment. The page does not reload by itself. Since the build the server was asked for `sw.js`, and for no page and no static file.
11. Open the recipe with that photo. It shows the new photo. The server was asked for `sw.js` and the photo, and for no page and no static file.

Check the print stylesheet when you change the stylesheet or a recipe's template:

1. Open a recipe and choose Print in the browser. The preview shows the recipe without the header, the languages, the buttons and the estimate of its energy and nutrients, with the ingredients beside the method. A recipe with a choice, such as `focaccia`, has a rule down the side of its alternatives.
2. Each step has its number, in a ring. A printer leaves out a background, so nothing may be told by one.
3. Do the same on the shopping list. It shows the recipes, and each item with a box to tick. The steps for a chosen store are in [section 5](#5-check-the-shopping-list).

## 8. Check the ingredients' figures

No test can tell how the page of the [ingredients' figures](../components/nutrients.md) looks, so check it by hand when you change `site/templates/nutrition.html`, `site/templates/food.html`, a site text it shows or the stylesheet.

1. Open an index and choose the first link under the recipes. The page opens in the same language, and the language switcher stays on it.
2. Choose a name in the list of ingredients. The page jumps to that ingredient's entry, which has a border in the accent colour.
3. Read an entry against `catalogue/ingredients.toml`: the energy on one line in both units, the figures in the order of a food label, the food and its food table, and the weights.
4. Choose the food table's name in an entry. The page jumps to that food table's credit, which leads to the food table and to its licence.
5. Find an ingredient with no figures, such as `whole-allspice`. Its entry says that it has none.
6. Make the window 320 pixels wide, or choose a small phone in the browser's developer tools. No entry is wider than the window, in every site language. In Russian the energy's numbers stand on a line of their own, under its name.
7. Open the print preview. The first sheet has the texts and the food tables, with each address written out. The entries start on the next sheet, three across, and none is cut in two.
8. Stop the server and reload the page. It opens from the browser's copy, like every other page of the language.

## 9. Check a recipe's estimate

No test can tell how the [estimate](../components/nutrients.md#the-estimate-on-a-recipe-page) on a recipe page looks, and none runs the script that writes the whole recipe's figures again. So check it by hand when you change `site/templates/estimate.html`, a site text it shows, the stylesheet or `site/static/shopping-list-page.js`.

1. Open a recipe. Under it, above the source, a table shows the energy and the figures of a food label in two columns, for one serving and for the whole recipe, with the notice under it.
2. Read the notice against the recipe. It names each ingredient that has no amount, no figures or no weight for its measure. A recipe with an optional ingredient or a choice, such as `focaccia`, has the sentence that those are not counted.
3. Choose **Vitamins and minerals**. Eight more figures open under the table.
4. Choose **+** beside the servings. The amounts change, and so do the figures of the whole recipe, in both tables. The figures for one serving stay.
5. Reload the page. The servings, the amounts and both columns are as they were before the reload.
6. Choose **−** until the servings are the recipe's own again. Every figure is what it was when the page opened.
7. Choose **−** down to one serving. The two columns say the same. A figure that ends exactly on a tie may differ by its last digit.
8. Choose the link at the end of the notice. It leads to the page of the ingredients' figures, in the same language.
9. Make the window 320 pixels wide, or choose a small phone in the browser's developer tools. Each figure's name stands on a line of its own, with its two numbers under it, each under the heading of its column. Nothing is wider than the window, in every site language, at 99 servings too.
10. Make the window wider than 480 pixels. The table has three columns again, and is no wider than its box in any site language.
11. Open the print preview. The estimate and its notice are left out, and the recipe has as many sheets as it had.
12. Switch scripts off and reload. The figures and the notice are there all the same, for the recipe's own servings.

## 10. Check the link to the application

Each index links to where the Android application is, under its recipes, where the settings have `application` ([recipe format](../reference/recipe-format.md#settings)). No test can tell how it looks, so check it by hand when you change `site/templates/index.html`, the site text `application_link` or the stylesheet.

1. Open an index. Under the recipes stand two links: the one to the ingredients' figures, and under it the one to the application, in the page's language.
2. Choose the second link. It leads to the newest release of the repository on GitHub, with its file under **Assets**.
3. Make the window 320 pixels wide. The link is no wider than the window, in every site language.
4. Open the print preview. Neither link is printed.
