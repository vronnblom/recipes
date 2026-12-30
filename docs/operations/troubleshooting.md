<!-- last_reviewed: 2026-12-23; review_every: 180 -->
# Troubleshooting

Each problem is a heading, written the way you would notice it. Add a heading when you meet a new one, under the part it belongs to.

## Docs checker

### It reports an anchor that is on the page

The anchor has to be the slug GitHub makes from the heading, not the heading text.

- Lower-case the text and drop punctuation other than `-` and `_`. Then replace spaces with `-`.
- Code spans and emphasis lose their markers.
- A second heading with the same text gets `-1`.

For example, `## Which page owns what` is `#which-page-owns-what`.

### It fails on a file I never committed

The checker reads untracked files that git does not ignore. Move the scratch file out of the repository, or into an ignored folder.

### It ends with "internal error"

Exit code 2 means the checker itself failed, not your docs. A common cause is a regex in `tools/docs_check.toml` that does not compile. Read the message, fix the setting, or report the bug with the message.

## Recipe checker

### It ends with "internal error"

Exit code 2 means the checker itself failed, not your recipe. Report the bug with the message.

### It fails on a file I never committed

It walks the folders under `recipes/` on the disk, so a file that git ignores counts too. A recipe's folder holds its recipe file and the photos that file lists, and nothing else (RF-9). Move the file out of the repository.

### Its message ends with an id such as RF-15

The id names the requirement the file breaks. Look it up in the [recipe format](../reference/recipe-format.md).

### It says a quantity is too small

A page shows a quantity with at most two decimals, so one under 0.005 would be shown as `0` (RF-15). Write the quantity in a smaller unit: 0.004 dl is 0.4 ml. When the message names a language, that language shows the unit as a larger one, and the quantity is too small there.

### It says an ingredient is not in the catalogue

A recipe names an ingredient by its id, and the id has to be in `catalogue/ingredients.toml` (RF-14). Look for the ingredient there under another id first: yellow onion is `onion`. If it is not there, add it, with its name in every site language, its store section and, where a food table has the food, its [figures](../guides/add-a-recipe.md#look-up-an-ingredients-figures).

### It says a text has no entry for a language

Every text has one entry for each site language in `site.toml`, and none for any other (RF-3). The message names the text and the language: a title, a step, a note, a group's heading, or a name in the catalogue.

### It says a unit is not in the catalogue

A recipe measures only in the [units](../reference/recipe-format.md#units) the catalogue has (RF-15). Turn the amount into one of them, such as a cup into decilitres. An amount with no number, such as a pinch, has neither a quantity nor a unit, and may have a note.

### It says a group's ingredients must stand together, or that those with no group must come first

A page writes a group's heading once, above that group's lines (RF-23). So the lines of one group follow each other in the recipe file, and every line with no group stands above the first line that has one. Move the lines, or give the line that stands alone a group of its own.

### It says 'group' or 'optional' is not a site language

The `group` or the `optional` stands below the ingredient's `[ingredients.note]`, so it is read as a text of the note. Move it up, to the ingredient's `id`.

### It says minutes must be a list of whole numbers

A step's times are a list, also where there is one: `minutes = [20]` (RF-39). Each is in whole minutes, so an hour and a half is `[90]`. A range is written as its shorter end: 25–30 minutes is `[25]`. A step whose words name no time has no `minutes` at all, not an empty list.

### It says 'minutes' is not a site language

Only a step has `minutes` (RF-39). The message names the text it stands in, such as a note: move it to the `[[steps]]` whose words name the time, or remove it. On a step, the same message with a word such as `'minute'` is most often a misspelled `minutes`.

### It says a one_of is on no other group, or that the groups of a choice must stand together

The groups that share a `one_of` name are the alternatives of one choice, and a page shows them together under one sentence (RF-26). So at least two groups have the name, spelled the same, and their ingredients follow each other in the recipe file with no other group between them. Give a second group the name, move the groups, or take the `one_of` away from a group that is no alternative.

### It says that food and per_100g go together, or that a figure is missing

An ingredient has all of its figures or none (RF-29, RF-30): the food table and the food's id under `food`, and every figure of the [list](../reference/recipe-format.md#figures) under `per_100g`. A figure the food holds none of is written as `0`, not left out. Where the food table lacks a figure, [Write the figures](../guides/add-a-recipe.md#write-the-figures) says which ones may be worked out. Otherwise take another food, or remove both keys.

### It says that figures disagree, or that the energy is far from what they give

The figures can't all be true of one food (RF-31). Nearly always one of them is mistyped: a decimal mark in the wrong place, kilojoules where the kilocalories belong, or the figure of the line above. Compare each one with the food table.

A few foods fail with their true figures, because their energy comes from something the format has no figure for, or is worked out in another way:

- a food with alcohol in it, such as wine (backlog item 020);
- a sweetener that gives no energy;
- in FoodData Central, a few foods that are mostly fibre, such as cocoa powder, oat bran and seed gums.

Such an ingredient stays without figures: remove `food` and `per_100g`. Never change a figure to make it pass.

### It says that a weight has no from, or that eaten must be left out

A weight says where it came from: `from = "table"` for the ingredient's food table, `from = "scale"` for the owner's scale (RF-32). Only `dl` and `pcs` have a weight. A spoon follows from the decilitre.

`eaten` is for a piece whose weight includes what is not eaten, such as an egg weighed in its shell (RF-33). A food table whose `pieces` is `eaten` already weighs the piece without it, so an entry with that table's weight has no `eaten`: the shell would come off twice. A food table whose `pieces` is `whole` weighs the piece with it, and an entry with that weight needs `eaten`.

`eaten` goes with `pcs` only, never with `dl`. It is the food table's figure for the food, and `from = "table"` names that table too, so both need the ingredient's `food`.

### It says a shelf is not in the store's walk, or is listed twice

A store's `walk` lists its shelves once each, in the order a shopper passes them, and every shelf an ingredient has there is one of them (RF-37, RF-38). The labels are compared as they are written: `b4` is not `B4`. Add the shelf to the `walk` where it is passed, or correct the ingredient's line. An ingredient has one shelf in a store, so a list of two is refused too: write the one it is taken from.

### It says a shelf must be a text in quotes, or 1 to 12 characters

A shelf is a label, not a number: write `"12"`, in quotes (RF-37). A label is short and on one line, with no space at either end. Write a long sign shorter, as you would say it in the store.

A label that looks right and is refused holds a character that a page does not show, such as a tab, a no-break space or a zero-width space. Text copied from a website often has one. Type the label again by hand. The same holds for a store's `name` (RF-34).

### It says a store's ingredient is not in the catalogue

Each key under a store's `shelves` is the id of an ingredient in `catalogue/ingredients.toml` (RF-38). Look the id up there: the name on your notes is not the id. An ingredient that was removed from the catalogue loses its line in each store too.

### It says 'walk' or another key of a store is not in the catalogue, and that the store has no walk

The key stands below the store's `[<store>.shelves]`, so it is read as an ingredient's shelf there (RF-38). Move it up, above that line, to the store's `name`.

### It says checked or terms_read must be a date

A date is written without quotes: `checked = 2026-12-22` (RF-35, RF-36). In quotes it is a text. A shelf is the other way round, and always has quotes.

### It says a store needs an address or a terms_read, or that one goes with shelves from the store's site only

`from` says where a store's shelves come from (RF-36). With `from = "site"` the entry names the store's own site and the day its terms were read on it. With `from = "walk"` it has neither, and no `credit`. [Use the store's own website](../guides/add-a-recipe.md#use-the-stores-own-website) says when a site may be a source at all.

### It says a photo is over the limit

`photos.max_kb` in `site.toml` is the limit (RF-16). Make the photo smaller: [Resize a photo](../guides/add-a-recipe.md#resize-a-photo).

## Adding a recipe

### The skill could not read the link

The website refused to be read by a program, asked for a login, or is a host the session's network does not allow. Open the page yourself, and paste the recipe's text into the session with the address. The recipe is still a website's, and names it as its source.

### The pull request has no photo of the dish

The skill adds a photo only when you say it is yours to publish, and when the session got it as a file. A picture that only shows in the conversation can't be committed. Add it by hand: [Resize a photo](../guides/add-a-recipe.md#resize-a-photo).

### A recipe's pull request conflicts with `main`

Two pull requests added ingredients at the same place in `catalogue/ingredients.toml`, and the other one merged first. Both entries are right. In the recipe's session, ask for `main` to be merged into the branch, keeping both entries.

### The skill asks what a tin or a packet holds

Food from a tin, a tub, a carton or a packet is written by the weight or volume the package holds, and the skill never guesses a size ([ADR 0015](../adr/0015-a-tin-or-a-packet-is-written-by.md)). Read it off the package, or say what you buy: [Add a recipe](../guides/add-a-recipe.md#3-wait-for-the-pull-request).

### The skill asks whose recipe it is

Every recipe names its source, and the skill never guesses that a recipe is your own (RF-12). Answer with one of the four kinds in [Add a recipe](../guides/add-a-recipe.md#1-send-the-recipe).

### find_shelves stops at a page of the store's site

The script reads a store's shelves off `www.s-kaupat.fi` ([guide](../guides/add-a-recipe.md#look-a-shelf-up-on-the-stores-site)), and its message says why it stopped:

- **"no answer":** the session's network does not allow the host, or the site is down. Allow `www.s-kaupat.fi` in the environment's network settings.
- **"the site refused the page":** the site does not want to be read so. Don't try another way round. Walk the store, or leave the ingredient with no shelf.
- **"the page is not built as this script knows it":** the site has changed. `products` in `tools/find_shelves.py` has to follow it.
- **"the site has no such page":** the product is gone, or the category's path is wrong. Take both from what `find` and `category` print.

## Build script

### It ends with "nothing built"

Each line above that one names a problem, and the output folder is as it was before. So is the folder of the application's data, where you asked for it.

- A line that ends with an id such as `(RF-14)` and starts with a file of the repository is the recipe checker's. Fix the recipe file, the catalogue or `site.toml`.
- A line that ends with `(AD-1)` or `(AD-3)` is about the application's data, which you asked for with `--app`. Each has its entry below.
- A line that starts with `site/texts.toml` names a site text that lacks a language, or a key the [build script](../components/build-script.md#the-sites-own-texts) does not know.
- A line that starts with `site/templates/` names a template that is missing, or one with a `$name` the build script does not fill. Write `$$` for a dollar sign.
- A line that starts with a page, such as `sv/index.html`, names a link in a template that would break on the published site. [Links](../components/build-script.md#links) says what a link may be.

### It ends with "internal error"

Exit code 2 means the build script itself failed, not your recipe. Report the bug with the message.

### It says the folder holds files this script did not write

The build empties its output folder first, so it refuses a folder it did not write itself. Name another folder with `--out`, or empty the folder yourself. The same holds for the folder of the application's data, which `--app` names.

### It says the application's data needs 'address'

You ran the build with `--app`, and `site.toml` has no `address`. The application writes a shopping list's link to the published site, so its data is not written without the site's address (AD-3 in the [application data](../reference/application-data.md#the-folder)). Set `address` (RF-22), or build without `--app`: the site needs none.

### It says the application's data and the site need two folders

The folder you gave `--app` is the output folder, or one of the two is inside the other. The application's data is no part of the site, and inside the output folder it would be published with it (AD-1). Name a folder beside the output folder, or leave the folder out: `--app` alone writes to `_app/`.

### A link opens a list of files instead of a page

You opened the site as a file. A link to a recipe is the address of its folder, and only a web server answers that with the page inside: [Preview the site](../guides/preview-the-site.md#2-serve-it).

### The published site is not updated after a merge

The Pages workflow builds and deploys on a push to `main`. Look at its latest run under Actions on GitHub. It deploys only when Pages is set to deploy from GitHub Actions, under Settings, Pages.

## Reading the site

### A page shows the site as it was, then reloads by itself

The browser keeps a copy of the site, and shows a page from it before it asks for news ([offline use](../components/offline.md#how-it-works)). When a page or a static file has changed, the browser fetches the site again, in the languages it keeps, and the page reloads once. After a merge, wait for the Pages workflow to finish first.

A replaced photo alone reloads no page. The first page you open after the change shows the photo as it was. The browser fetches the new one the next time a page shows it.

### The site still shows the old version

The browser has not fetched the new site yet. It asks when a page of the site opens with a connection, so open or reload a page and wait a moment. After a change to a photo alone no page reloads by itself, so open the page once more. If nothing changes then, the Pages workflow may not have deployed: [The published site is not updated after a merge](#the-published-site-is-not-updated-after-a-merge).

A preview on `localhost` behaves the same after a build. A private window starts without a copy.

### A page does not open without a connection

A page that says it is not kept on this device is in a language you have not opened there with a connection. The browser keeps a language from the first time you open a page of it ([offline use](../components/offline.md#how-it-works)). Open one with a connection, and wait a moment. The links on the notice lead to each language, and the one you usually read opens. The site's own address can lead to the notice too, after you chose a language that is not kept: choose the one you usually read, and it is remembered instead. An address that is not a page of the site gets the same notice.

The browser's own error means that there is no copy at all. The browser keeps its copy at the first visit with a connection, so a device that has never opened the site has none. A private window keeps none between visits, and clearing the browser's data for the site removes it.

The copy needs scripts, and a browser that has service workers. Without them every page needs a connection.

### A recipe has no photo without a connection

A photo is kept when a page first shows it to you, not at the first visit ([offline use](../components/offline.md#how-it-works)). Open the recipe once with a connection.

### The search does not find a word I can see on the page

The search looks in a recipe's title and in the names of its ingredients ([search](../components/search.md#what-a-search-finds)). It does not look in a description, a step, a note or a group's heading. An ingredient is found by its name in the catalogue, which can differ from the word a note uses.

### An index has no search box

The search needs scripts. Without them the index lists every recipe. An index with no recipe has no search either.

### A link to an index shows fewer recipes than I expect

The link carries a search: its address ends in `#tags=` or `#q=`. Choose **Show all**.

### A step names another amount than the list of ingredients

The servings were changed. The ingredients' amounts change with them, and so does what the whole recipe holds under the recipe. A step and a note keep the amounts of the servings the recipe is written for, and a notice above the method says so: [Use the site](../guides/use-the-site.md#6-cook-for-more-or-fewer).

### An ingredient has no energy or nutrients

Its entry on the page of the ingredients' figures says that it has no figures. The catalogue has none for it, most often because no food table has the food with every figure: [Use the site](../guides/use-the-site.md#8-look-up-what-an-ingredient-holds). [Add a recipe](../guides/add-a-recipe.md#look-up-an-ingredients-figures) says how an ingredient gets its figures.

### A recipe's figures leave an ingredient out

The text under the figures names it after "Not counted". The recipe gives no amount for it, the catalogue has no figures for it, or nothing says what its spoon or its piece weighs: [Use the site](../guides/use-the-site.md#9-see-what-a-serving-holds). An ingredient that you may leave out, or that is one of several to choose from, is not named: one sentence there says that such ingredients are not counted. An ingredient gets its figures and its weights as [Add a recipe](../guides/add-a-recipe.md#look-up-an-ingredients-figures) says, and the recipe's figures then count it.

### A recipe shows no energy or nutrients

None of its ingredients can be counted, so there is nothing to add up. On paper no recipe shows them.

### A figure differs from the one on a packet

The figures are a food table's, for a food of that kind, and a page rounds them. They are not the figures of one product. The page names the food table and the food under each ingredient.

## Shopping list

### My list is gone

The list is kept in the browser's local storage, on that device ([shopping list](../components/shopping-list.md#the-stored-list)). It is not on another device, in another browser or in a private window, and clearing the browser's data for the site removes it. Send yourself the link to move a list: [Use the shopping list](../guides/use-the-shopping-list.md#7-share-the-list).

A preview on `localhost` and the published site keep separate lists.

The Android application keeps a list of its own, on the phone. It is no list of a browser's, and uninstalling the application removes it. A link moves a list between the two: [Use the application](../guides/use-the-application.md#4-move-a-list-between-a-browser-and-the-application).

### The page says the list works only with scripts and storage

The list is made in the browser, so it needs scripts. It is kept in the browser, so it needs storage for the site. A browser that blocks either shows this text, and no button that picks a recipe or changes its servings.

### A link says its list can't be read

The link was changed or cut short on the way, or it was made by a newer version of the site than the one your browser has. Ask for the link again, and reload the page first. The list you already had is untouched. [The link](../components/shopping-list.md#the-link) says what a link holds.

The Android application says the same of a link that it can't read. There the link may also be made by a newer version of the site than the application knows: install the newest release. And a link that was shared inside a sentence may have taken the sentence's full stop with it: copy the link alone, and read it again.

### A link says it carries no shopping list

The link names no recipe that is on the site: every recipe on its list has been taken off the site, or the list was empty when the link was made. The list you already had is untouched. Ask for a new link.

### A shared list lacks a recipe or a tick

The link was cut between two of its entries, or inside a name or a number, and what was left still read as a list. A link has no way to show that. Ask for the link again, and copy the whole of it.

In the Android application a recipe is also missing when the site gained it after the application was built: the application packs its recipes, and drops one that it lacks. A newer release has it ([Use the application](../guides/use-the-application.md#4-move-a-list-between-a-browser-and-the-application)). The other way round, the application keeps a recipe that the site has taken off until a newer release is installed, and the site drops it from the application's link.

### The application says that what I copied or shared holds no link to a shopping list

The application looked for a link whose address ends with `#list=…`, and the text has none. Open the list's page in the browser, choose **Copy link** there, and read it again in the application. A link to the list's page alone, with nothing after `shopping-list.html`, carries no list.

### The application says that a link carries no shopping list that it can show

Every recipe of the link is one that the application lacks: the site gained it after the application was built, or it was taken off the site. A link from a list with no recipe says the same. The list you already had is untouched. Install the newest release, or pick the recipes in the application.

### The widget shows the list as it was, or lacks an item

The Android application has the widget drawn anew each time the list or the language changes, and the phone's home screen draws what it was last handed. A home screen that has not drawn it yet shows the list of a moment ago. Tap the widget's title: the list in the application is always the one that is kept. A tap on an item that the list no longer has ticks nothing, and has the widget drawn anew. So does a restart of the phone. An item that you ticked off is on the list's screen and not on the widget, which shows what is still to buy ([Use the application](../guides/use-the-application.md#5-put-the-list-on-the-home-screen)).

### A timer of the application did not ring

A timer rings by a notification, with the phone's alarm sound ([Use the application](../guides/use-the-application.md#6-let-a-steps-time-ring)). Look at these, in this order:

- **The application says that no timer can ring.** The phone shows none of its notifications. Open the phone's settings, the applications, this application and its notifications, and allow them. The application looks again when you come back to it.
- **The phone was restarted after the timer was started.** A phone forgets its alarms when it restarts, and the application asks for no permission to be started with it ([application](../components/application.md#the-timers)). Open the application: it sets the timers again, and one that ended meanwhile rings at once.
- **The phone is set to vibrate or to mute.** A timer rings by a notification, and a phone may play no sound for one in that mode, though its own clock rings. A Samsung phone with Android 16 that was set to vibrate only vibrated. Set the phone to sound while a timer runs (backlog item 027).
- **The alarms' volume is at nothing,** the phone's alarm sound is set to none, or the phone lets nothing through, alarms included. A timer sounds at the alarms' volume, and a phone whose mode of not disturbing shuts alarms out plays none.
- **One of the two kinds of notification is turned off.** The phone's settings list them under this application's notifications, by the names of the timers and of the timers that ring. The second one is the sound.
- **It rang some minutes late, on Android 12.** That Android lets its owner take the alarms at an exact minute away from an application, under the special access of alarms and reminders in the phone's settings. Give it back there.
- **The phone's maker stops applications that are not open.** Some phones do, to save the battery, and no application can prevent it. Take the application off the phone's list of applications that it puts to sleep.

A timer still counts down on the screen through all of these, while the application is open.

### A timer is still in the list after it rang

A timer whose time is up stays, and says that the time is up, until you tap **Stop** or swipe its notification away. Opening the phone's notifications ends the sound and not the timer.

### The page says the shopping list could not be loaded

The list's page fetches its data file each time it opens. Without a connection the browser answers from the copy of the site it keeps, and this browser has none in this language yet ([Use the site](../guides/use-the-site.md#5-cook-without-a-connection)). Your list is still in the browser. Reload the page when the connection is back.

### The page says copying did not work

The browser refused to copy. It does that on a page that is not served over https or from `localhost`, and when it is set to refuse. The text is in the box under the buttons: select it and copy it yourself.

The Android application says the same when the phone does not take a copy, as a phone that is set to forbid copying does. The text is under the buttons there too: press it long to select it.

### An ingredient of a recipe is not on my list

Look under **Left off the list**. A staple is there until you add it. So is an ingredient that the recipe says you may leave out, and each ingredient of the alternatives it lets you choose between, such as its toppings ([Use the shopping list](../guides/use-the-shopping-list.md#4-add-what-you-lack-and-remove-what-you-have)). Choose **Add** beside what you want.

A list you made before the site left these off still has its recipes. What is optional has moved under the list.

### The list shows less of an ingredient than the recipe

The recipe uses the ingredient twice: once for every cook, and once in a part you may leave out or choose. The list has the first amount, and the rest is under **Left off the list**. Add it there, and the list shows the whole amount.

### There is no choice of a store

The choice stands above the items to buy, and shows only when the site has a store ([Use the shopping list](../guides/use-the-shopping-list.md#5-follow-a-stores-shelves)). A list with nothing to buy shows no choice either: pick a recipe first.

### A shelf on my list is wrong

A store's shelves are written down on one day, from a walk through the store or from the store's own site. The page gives that day under the choice of the store. A store that has moved things since then shows old shelves, and nothing on the site learns of a move by itself (ADR 0020).

To correct one shelf, change its line in `catalogue/stores.toml`. The store's date stays as it is: it is the day the whole store was last checked. After a rearrangement the store is checked again whole: [A shelf that changed, and a store that was rearranged](../guides/add-a-recipe.md#a-shelf-that-changed-and-a-store-that-was-rearranged).

### An item is under "No shelf noted"

The catalogue has no shelf for that ingredient in the store you chose. The item is still on the list, after the items that have a shelf, under its store section. The owner did not find it there, the store's site shows no one place for it, or it is new and nobody was asked yet. It gets a shelf when someone writes one down or looks it up: [A new ingredient's shelf](../guides/add-a-recipe.md#a-new-ingredients-shelf).

### The store I chose is no longer chosen

The site no longer has that store. The list then opens with no store chosen, and keeps everything else: the recipes, the servings and the ticks ([a chosen store](../components/shopping-list.md#a-chosen-store)). A link that names such a store opens the same way. The page says nothing of it.

### An item I ticked off has come back unticked

A tick lasts while a picked recipe uses the ingredient. Removing the last recipe that uses it drops the tick, and picking the recipe again starts it unticked.

## Tests

### The Node tests end with "Cannot find module", or run no test

Node takes the test files, not their folder: `node --test tests/js/*.test.js`. Run it from the repository root, with Node 22 or later. Named a folder, Node fails with "Cannot find module". From another folder it finds no file and reports 0 tests.

### A Node test fails on a key, a part or a table, and not on what the script gives

The Node tests read each [table of cases](../components/shopping-list.md#the-tables-of-cases) and refuse what they do not read. A row with a key that its test does not know, a part of a table that no test reads and a table with no row each fail. In a table whose cases have names that stops the test file before any case runs, and in a table of rows it fails the one test that reads the rows. A list that is not written whole, with the current version, fails its own case. Write the row in the form of the rows beside it, or teach the test the new form.

### The tests say that no test reads a table

`tests/test_tables.py` found a JSON file in `tests/` that one of the two implementations does not read. A table that no test reads holds nothing.

- **No Node test reads it:** no file matching `tests/js/*.test.js` has `require("../<name>.json")`. Read it in a Node test.
- **No Kotlin test reads it:** no test in `android/rules/` or `android/app/` has `table("<name>.json")`, with the name written out. Read it in a Kotlin test of the rule, in `android/rules/`: a test of a screen alone does not count ([pitfalls](../components/application.md#pitfalls)). A table of a rule that the site has gained and the [application](../components/application.md#the-rules-in-kotlin) does not have yet is named in `NOT_YET` in the test file instead.

Name a new table on the [shopping list](../components/shopping-list.md#the-tables-of-cases)'s page or the [search](../components/search.md#the-table-of-cases)'s. A JSON file that is no table of cases belongs in another folder.

### The tests say that NOT_YET names a table

`NOT_YET` in `tests/test_tables.py` lists the tables that the Kotlin tests do not read yet, and is empty when the application has every rule. It named a table that a Kotlin test reads, or one that is gone. Take the name out of the list.

### A Node test fails on a store's day or on the order of names, and the script did not change

`tests/store-dates.json` and the names in `tests/list-added-up.json` hold what Node writes for each site language, from the language rules that Node was built with. Another version of Node may write a month, or order two names, another way. Check which text a browser shows today. If the new text is the right one, change the table first, and then whatever else reads it ([pitfalls](../components/shopping-list.md#pitfalls)). The Kotlin tests then fail on the same rows: the application has the months in `StoreDay.kt` and the order in `Names.kt`, and both change with the table.

## The Android build

These are for a machine that builds `android/`. [Set up the Android build](../guides/set-up-the-android-build.md) has the steps.

### Gradle says "SDK location not found"

Gradle does not know where the Android SDK is. Set `ANDROID_HOME` to its folder, in the shell that runs Gradle ([step 4](../guides/set-up-the-android-build.md#4-tell-gradle-where-the-sdk-is)). The tests of the rules alone need no SDK: `./gradlew :rules:test`. They need Node and the application's data.

### Gradle says that licences have not been accepted

The build needs a package of the SDK that the machine lacks, and may not fetch it. The message names each package, such as `platforms;android-37.1`. Install them with Google's tool ([step 3](../guides/set-up-the-android-build.md#3-install-the-platform-and-the-build-tools)). It happens after a raise of the Android Gradle plugin, which decides the build tools, or of `compileSdk`, which is the platform.

### Gradle could not find a file, or could not get it

Read the address in the message.

- **`repo.maven.apache.org`:** Maven Central refused the machine. Use Google's copy, in the machine's own settings ([step 6](../guides/set-up-the-android-build.md#6-when-maven-central-answers-too-many-requests)).
- **`dl.google.com`, with "403" or "Forbidden":** a session's environment does not allow the host. The owner allows it in the environment's settings.
- **A library of Google's that is looked for on Maven Central alone:** its group is not among those that `android/settings.gradle.kts` sends to Google's host. Add it there, in both lists ([pitfalls](../components/application.md#pitfalls)).

### Gradle says that the application's data is not built

The application's build packs what `tools/build_site.py` wrote into `_app/`, and the folder is not there. Run `python3 tools/build_site.py --app` in the repository's root, then Gradle again ([step 5](../guides/set-up-the-android-build.md#5-build-and-test)).

### A test of the screens runs for minutes and says nothing

A screen asks for a site text that the data in `_app/` does not hold, most often a text that was added since the data was written. The screen stops while it is drawn, and the test waits for it without end. Stop Gradle, run `python3 tools/build_site.py --app` in the repository's root, and run the tests again ([pitfalls](../components/application.md#pitfalls)).

### A test of the screens fails after a change that the screens should show

Gradle packs the data that is in `_app/`, and does not write it. After a change to a recipe, a site text or the build script, run `python3 tools/build_site.py --app` again. The tests then read the new data.

### A test fails because a screen no longer looks like its picture

`PicturesTest` names the picture, and `android/app/build/outputs/roborazzi/` holds the old one, the new one and their difference. In the workflow they are the artifact `pictures-that-differ`.

- **You changed the screen, or something that the pictures show:** take the pictures anew, look at each, and commit them. [The pictures of the screens](../components/application.md#the-pictures-of-the-screens) lists what they show of the repository: the recipes that `PicturesTest` names, their ingredients' figures and weights, the site texts, the tags' names and the food tables.
- **You changed none of them:** the screen changed by accident. Read the difference before you take a picture anew.
- **The pull request touches nothing of `android/`,** such as a corrected recipe: the application's workflow still fails, because the application packs that recipe. A session takes the pictures anew after it has [set the build up](../guides/set-up-the-android-build.md).

### Gradle says that a library needs a newer compileSdk

A raise of a Compose library asks for a newer Android platform than `compileSdk` in `android/app/build.gradle.kts` names. The message names the platform. Raise `compileSdk` to it, install that platform ([step 3](../guides/set-up-the-android-build.md#3-install-the-platform-and-the-build-tools)), and change the guide's command and the [application](../components/application.md#settings)'s Settings with it.

### A test of the widget reads no line, or a press on a line does nothing

The widget's list is drawn only inside Android's own part for a widget, an `AppWidgetHostView`, and comes out empty anywhere else, with no error. A line has no listener of its own: the list is told which line was pressed. Draw the widget and press a line as `ListWidgetTest.kt` does, by `press()` ([application](../components/application.md#pitfalls)).

### A test of the timers sets no alarm clock's alarm, or its timer never ends

Robolectric stands in for the phone. It lets no application ring at the exact minute until a test says so, and its clock is the test machine's, which no test can move. Use the rule `TestClock` of `TimerBellTest.kt`, and let time pass by `pass()` ([application](../components/application.md#the-tests-of-the-screens)).

### `LicencesTest` fails on a packed library

The build packs a library whose maker no decision names. A raise of a library brought it, or a new library did. The application packs libraries of Google's AndroidX and of Kotlin's makers, and the two of [ADR 0024](../adr/0024-the-application-also-packs-the-two-small-libraries.md). Do not add its group to `makerOf` to pass the test: packing a library of anyone else is a decision, and needs an ADR first ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)).

### `BuiltFileTest` fails on a permission

The built file asks for a permission that its written list lacks. A library added it to the manifest, or a change to the manifest did. The application asks for no permission but the three names of what ADR 0021 allows the timers, which the [application](../components/application.md#what-a-phone-lets-it-do)'s page lists, and the one of [ADR 0025](../adr/0025-the-built-file-keeps-the-permission-that-androidx.md), and never for the network. Find the library in `android/app/build/outputs/logs/manifest-merger-release-report.txt`, and do not add the permission to the list without the decision.

### A Kotlin test fails on a key or a value of a row, and not on what the rule gives

The Kotlin tests read a [table of cases](../components/shopping-list.md#the-tables-of-cases) as strictly as the Node tests do. A row with a key that its test does not read fails, and so does a value of another type than the test asks for, such as a number in quotes. Write the row in the form of the rows beside it, or teach both tests the new form.

### The Kotlin tests fail and the Node tests pass, or the other way round

The two implementations differ, on a case that the table holds. The site is the first of the two (ADR 0021): where the table says what the site's script gives, the Kotlin is wrong. A new case that the script fails is a change to the rule, and changes both.

### `OwnRecipesTest` fails

It is the [comparison](../components/application.md#the-comparison-on-the-repositorys-own-recipes): the site's script and the Kotlin made two things of one list of the repository's own recipes. The message names the language and the list, and shows both answers.

- **The message says that the application's data is not built, or that Node is not found:** the test needs both. Run `python3 tools/build_site.py --app` in the repository's root, and install Node 22 or later.
- **Two names are in another order:** a name has a letter that `nameOrder()` in `Names.kt` does not have. The site's order is the right one. Add a case with such names to `tests/list-added-up.json`, with what the script gives, and then the letter to `Names.kt`.
- **An amount differs:** the arithmetic of `addUp()` in `AddedUp.kt` is no longer the script's, or the script changed alone. Add the case to `tests/list-added-up.json` first.
- **The pull request touches nothing of `android/`,** such as a new recipe: the failure is still true. The application would show that recipe's list in another way than the site does.

### The rules' tests fail with "Malformed input or input contains unmappable characters"

Gradle could not write the file of a test whose name has a letter outside ASCII, on a machine whose locale is not UTF-8. Every case may have passed. A test that is named after a case of a table gets its name from `cases()` in the tests' `Tables.kt`, which writes such a letter as its code. Use it for a new test of a table's cases, or set `LC_ALL=C.UTF-8` in the shell.

### The application's workflow fails on the wrapper's checksum

`android/gradle/wrapper/gradle-wrapper.jar` is not the file that Gradle published for the version in `gradle-wrapper.properties`. After a raise of Gradle the wrapper task was run once only: run it again, so that the new Gradle writes its own file ([pitfalls](../components/application.md#pitfalls)). On any other pull request, do not merge it: the file is code that every build runs.

## Releases

These are for the owner, who starts the release workflow, and for a session that prepares a release. [Make a release](../guides/make-a-release.md) has the steps, and [releases](../components/releases.md) says what the workflow does. A refusal stands at the top of the run's page on GitHub.

### The release workflow says that a check has not run, has not finished or did not pass

A release is made from a commit of `main` that the checks passed on: the workflows `docs` and `android`, each for the push of that commit.

- **Has not finished:** the checks take a few minutes after a merge. Wait for both to show a green tick on the commit, and start the workflow again.
- **Did not pass:** open the check on the commit. A check that failed for no fault of the commit can be run again on GitHub, and its last run counts. Any other failure is fixed in a pull request, and the release is made from the commit of that merge.
- **Has not run:** GitHub has not started the check yet, seconds after the merge, or it never will: the commit's message asked GitHub to skip its workflows, or the workflow is turned off in the repository's settings. Wait a minute and start again. A check that never ran is run by the next merge, and the release is made from that commit.
- **"GitHub's answer holds" some of the commit's runs, or no list:** GitHub answered with something else than the commit's runs. Start the workflow again.

### The release workflow says that a release is made from main

The run was started from another branch or from a tag. A release is built from `main` alone (ADR 0022). Start the workflow again, and choose `main` where GitHub asks which branch to run it from.

### The release workflow says that Unreleased has an entry

A pull request with a CHANGELOG entry was merged after the version was raised. Its change is in the commit, and the release's notes would not say it. Raise the version again, with every entry under Unreleased moved to the new version's section ([step 5](../guides/make-a-release.md#5-raise-the-version)). The version in between gets no release.

### The release workflow says that the version has a release already, or is below one

Each release has a version of its own, and a version only rises. Raise `versionCode` and `versionName`, with the version's section of the CHANGELOG, in a pull request ([step 5](../guides/make-a-release.md#5-raise-the-version)). Then start the workflow again.

### The tests or the release workflow say that versionName or versionCode and the CHANGELOG do not agree

`tools/release_check.py` holds the application's version to the [CHANGELOG](../../CHANGELOG.md), in the tests of every pull request and in the workflow. The message names what differs:

- **`versionName` is not the newest version of the CHANGELOG:** the version was raised without its section, or a section was written without the raise. Both change in one pull request.
- **`versionCode` is not the number of versions:** the code rises by one with each version that the CHANGELOG gains.
- **A heading is no version, or has no day:** a version's heading is written as `## [1.1.0] - 2027-01-10`.
- **A version has no entry:** a release says what it changed. Move the entries under Unreleased to it.
- **`versionCode` must be a whole number above zero, or `versionName` three numbers in quotes:** one of the two lines holds something else.
- **`versionCode` or `versionName` is written 0 or 2 times:** the script reads each from the one line `versionCode = 7` or `versionName = "1.0.0"` of `android/app/build.gradle.kts`.
- **A version "stands under" another and is not below it:** the newest version is the first section under Unreleased, and the versions fall down the page.
- **`[Unreleased]` is not the first section, stands twice or has a day:** it is the one heading `## [Unreleased]`, above every version.

### The release workflow says that the environment release has no SIGNING_KEYSTORE, SIGNING_PASSWORD or SIGNING_CERTIFICATE

The job that signs got an empty value. The environment `release` does not exist yet, or lacks that secret or variable ([step 4](../guides/make-a-release.md#4-make-the-environment-on-github)). GitHub makes an empty environment by itself when a workflow names one that is not there. Nothing was signed, and nothing was published.

- **`SIGNING_KEYSTORE` or `SIGNING_PASSWORD`:** each is a secret of the environment.
- **`SIGNING_CERTIFICATE`:** it is a variable of the environment, and no secret. A fingerprint that was saved among the secrets is not read: add it under the environment's variables.

### The release workflow says that the file could not be signed

The key's file and its password do not go together, or the secret does not hold the file.

- **"SIGNING_KEYSTORE is not a key file written as base64":** the secret holds something else than the text of [step 4](../guides/make-a-release.md#4-make-the-environment-on-github), or part of it. Write the file as text again from your own copy, and save all of it as the secret.
- **"keystore password was incorrect" in the step's log:** `SIGNING_PASSWORD` is not the file's password. A space or a line break after it is part of the secret. Save it again.
- **Any other words in the step's log:** the secret may hold text that is no key file and still reads as base64. Save the file's text again.

Never paste either into a session to have it looked at. Nothing was published.

### The release workflow says that the file is signed with another key than SIGNING_CERTIFICATE names

The key in the secret is not the key whose fingerprint the environment's variable holds. A phone would refuse the file as an update, so it is not released. The message ends with the fingerprint of the key that signed.

- **The secret was replaced with another key by mistake:** save the right key's file again, from your own copy. `keytool -list -v -keystore` on the copy prints its fingerprint ([step 3](../guides/make-a-release.md#3-read-the-keys-fingerprint)).
- **The variable was mistyped:** it is what follows `SHA256:` on its line, 64 letters and digits, with or without the colons.
- **The key was replaced on purpose:** the variable is replaced with it, and the release's notes tell readers to install anew ([guide](../guides/make-a-release.md#when-the-key-is-lost-or-someone-else-may-know-it)).

### The release workflow says that the job that builds gave no version or did not say whether this is a pre-release, that the machine has no signing tool, or that the signed file names no certificate, or more than one

None of these is a fault of the key or of the commit. The workflow's own file is wrong, or GitHub's machine changed: it no longer has the Android SDK's build tools, or its signing tool words a certificate in a way that the job does not know ([pitfalls](../components/releases.md#pitfalls)). The job reads the words of the build tools 36 to 38. Nothing was published. Have a session read the run and fix the workflow in a pull request.

### A phone does not install a release over the application

Android installs a file over an application only when both are signed with one key, and when the file's version is not below the installed one.

- **The installed application has ` (debug)` after its name:** it is a build from a pull request's checks, which is another application. The release installs beside it.
- **The release was signed with a new key:** copy the link of your shopping list, uninstall the application, and install the release ([guide](../guides/install-the-application.md#when-a-release-does-not-install-over-the-last-one)).
- **The file is of an older release than the installed one:** a phone never goes back a version. Download the newest release's file.

## Installing the application

For a reader who installs the Android application by the [guide](../guides/install-the-application.md). No session can try an install on a phone: these are the causes that Android's own rules give, and the one that the owner met.

### The address of the newest release shows "Not Found"

The repository is private. A release can be downloaded only while the repository is public ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). Ask the owner.

### The release has no file to install

A release's file is `recipes-<version>.apk`, under **Assets** on the release's page, which may be closed until you tap it. The files named Source code install nothing. A release whose file the owner deleted has none: take the newest release ([Make a release](../guides/make-a-release.md#when-a-stores-shelves-are-taken-away)).

### A Samsung phone says that Auto Blocker stopped the install

Samsung's phones have a setting named Auto Blocker, which refuses an application that comes from no collection of applications. Turn it off in the phone's settings, among those for security, and open the file again. Turn it on again once the application is installed. On the owner's Samsung phone with Android 16, which had never had the application, release 1.0.0 installed only so.

### The phone opens the file with nothing, or says that it may not install applications from this source

Android lets an application install another only once its owner allowed it, for each application apart. The phone shows the setting when you open the file. Allow it for the browser, or for the file manager, whichever you opened the file with, and open the file again.

### The phone says that the application was not installed

The phone seldom says why. The causes, most likely first:

- **The download was cut short.** Delete the file, and download it again.
- **The phone has an Android below 10.** The application does not run there ([guide](../guides/install-the-application.md#1-check-the-phone)).
- **The phone has too little room.** Free some, and open the file again.
- **The release is signed with another key than the installed application,** or is older than it: [A phone does not install a release over the application](#a-phone-does-not-install-a-release-over-the-application).

### The phone warns of the file, or asks to scan it

A browser warns of every file of this kind, and Play Protect may ask to scan an application that comes from no collection of applications. Neither says anything of this application in particular. The scan is the phone's own, and sends details of the file to Google ([ADR 0022](../adr/0022-releases-of-this-repository-carry-the-application-signed.md)).

### A recipe that is on the site is not in the application

The application packs the recipes when it is built ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). A recipe that is newer than the installed release is in the next one. The application never updates itself: [install the newer release](../guides/install-the-application.md#6-install-a-newer-release).

## Claude Code hooks

### The Stop hook keeps sending me back

It blocks while `docs_check.py --strict`, `recipe_check.py`, the tests or the Node tests of the site's scripts fail. A docs warning blocks it too, as it fails CI. Run `/check` to see the whole output. It lets you stop after three blocked stops in a row, with a warning, even if you changed files in between. The count starts again when the checks pass or the user sends a new message.

### The Stop hook says node is not installed

The tests of the shopping list's and the search's scripts need Node, and the hook can't run them without it. It tells you so and lets you stop. CI still runs them. Install Node 22 or later to run them yourself.

### The session start prints no tasks

It lists only tasks in [status.md](../roadmap/status.md) whose status is Planned, In progress, In review or Blocked. A task that is Not started or Done is not printed.
