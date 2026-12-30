# Add a recipe

Turn a photo, typed text or a link into a recipe on the site, in every site language. You need a Claude Code session on this repository: in the app on a phone, on the web or in a terminal. The `add-recipe` skill writes the recipe, and you review it in a pull request ([ADR 0009](../adr/0009-recipes-are-added-by-the-add-recipe-skill.md)). What a recipe file holds is in the [recipe format](../reference/recipe-format.md).

## 1. Send the recipe

Start a session and write `/add-recipe`, with one recipe:

| You have | Send |
|---|---|
| A page of a cookbook, a cutting or a handwritten note | A photo of it |
| A recipe you know, or one somebody wrote to you | The text, typed or pasted |
| A recipe on a website | Its address |

The recipe may be in any language, also one that is not a site language.

Say whose recipe it is, unless the photo or the link shows it:

- **Your own.**
- **A person's.** Give their name only if they agreed to have it on the site.
- **A book's.** Give the title and the author.
- **A website's.** The address is enough.

The skill asks when it can't tell. It never guesses that a recipe is your own.

## 2. Add a photo of the dish, if you have one

Send only a photo you took yourself, or one you have permission to publish, and say so. A photo from the book or from the website is never used ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)).

The skill looks at the photo, makes it smaller and removes what the camera wrote into it, such as the place it was taken: [Resize a photo](#resize-a-photo). It asks before it uses a photo that shows a person.

The photo has to reach the session as a file. Where the session gets only the picture and no file, the recipe goes in without a photo, and the skill says so.

## 3. Wait for the pull request

The skill:

1. reads what you sent, without copying it into the repository;
2. writes the recipe file, with every text in every site language;
3. keeps the ingredients and their amounts, and for a book or a website writes the method in its own words;
4. turns each amount into a [unit](../reference/recipe-format.md#units) the catalogue has, such as a cup into decilitres. Where the source gives a metric figure of its own, it takes that one. Only US butter goes from a volume to grams ([ADR 0015](../adr/0015-a-tin-or-a-packet-is-written-by.md));
5. writes food from a tin, a tub, a carton or a packet by the weight or volume the package holds, such as 390 g of crushed tomatoes, with "1 tin" in the ingredient's note. Only a small sachet that goes in whole and that nobody weighs, such as taco seasoning, stays a piece (ADR 0015);
6. marks an ingredient the original says you may leave out, and makes parts you choose one of, such as three toppings, one choice;
7. writes the times that a step's words name beside them, as minutes, and a range as its shorter end (RF-39);
8. adds the ingredients the catalogue lacks;
9. looks up the energy and the nutrients of each new ingredient in a food table, and what a decilitre or a piece of it weighs: [Look up an ingredient's figures](#look-up-an-ingredients-figures);
10. asks you for each new ingredient's shelf in each store the catalogue has: [A new ingredient's shelf](#a-new-ingredients-shelf);
11. runs the checks, and opens a pull request.

Where your original says "a tin" and gives no size, the skill asks you what the tin holds. Read it off the package, or say what you buy. The skill never guesses a size and never takes a usual one.

Where an ingredient's food table does not weigh a measure the recipe uses, such as a stock cube or a bay leaf, the skill asks you to weigh it. It never guesses a weight. You may answer later: the ingredient goes in without that weight.

Where the catalogue has a store, the skill asks which shelf a new ingredient is taken from there. It never guesses a shelf. You may answer later, or never: the ingredient goes in without one.

The pull request lists what the skill converted, estimated, marked or had to ask about, the times of each step beside its words, and the food it chose for each new ingredient.

## 4. Review the pull request

No check can tell whether a recipe is right, so this step is yours.

1. **Compare the ingredients and amounts with your original.** The original is not in the repository, so nobody can do this later.
2. **Read the recipe in every language,** as far as you read it. A translation should read the way a cook writes in that language. A dish with parts, such as a dough and a filling, has a heading for each part, and the skill may have written it.
3. **Look at each new ingredient in `catalogue/ingredients.toml`:**
   - its name in each language. Food from a tin, a tub, a carton or a packet is named for the food, such as "crushed tomatoes", and never for the tin. Only a sachet that stays a piece is named for the piece, such as "taco seasoning, packet";
   - its store section;
   - whether it is a staple. A staple is left off every shopping list until the reader adds it;
   - the food that stands for it. The pull request names the food table, the food's id and the food's name there, and other foods that would fit. Which one is the ingredient, such as which mince is "minced meat", is your call;
   - its weights. One the skill took from the food table says so. One it could not find is yours to weigh;
   - its shelf in each store of `catalogue/stores.toml`, which is the one you gave or had looked up, or none.
4. **Read the pull request's list** of what was converted or estimated, such as the servings. A tin, a tub, a carton or a packet is on it with the size it was written by: compare that with the package.
5. **Check what the cook may do without.** The pull request lists each ingredient the skill marked as optional, and each set of groups it made a choice, such as three toppings (RF-25 and RF-26 in the [recipe format](../reference/recipe-format.md#the-recipe-file)). The recipe page says so, and the shopping list leaves these off until a reader adds them ([Use the shopping list](use-the-shopping-list.md#4-add-what-you-lack-and-remove-what-you-have)). An ingredient that is marked by mistake is missing from every reader's list.
6. **Compare each step's times with its words.** The pull request lists them side by side. The page does not show them, so a wrong one is seen only here. They are for the timers of the Android application, where a step has a button for each: a wrong one rings at the wrong minute ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)).
7. **Look at the page,** if you want to see it before it is published: [Preview the site](preview-the-site.md).

Ask for changes in the same session. Merging the pull request publishes the recipe on the site: the Pages workflow builds the site again on every push to `main`. The Android application gets the recipe, or a correction of one, only with its next [release](make-a-release.md#5-raise-the-version).

## 5. Keep the original

The photo, the note or the page stays with you. It is never committed, and never attached to the pull request (ADR 0010).

## Change a recipe, or add one by hand

A recipe written or changed by hand goes the same way: the same checks, and a pull request.

1. Edit `recipes/<slug>/recipe.toml`, or copy the [example](../reference/recipe-format.md#examples) into a new folder. Every text needs every site language. When you change a time in a step's words, change its `minutes` too (RF-39).
2. Add an ingredient the catalogue lacks to `catalogue/ingredients.toml`, with its figures: [Look up an ingredient's figures](#look-up-an-ingredients-figures). Give it its shelf in each store, where you know it: [A new ingredient's shelf](#a-new-ingredients-shelf).
3. Run the checks in [AGENTS.md](../../AGENTS.md#checks). [Troubleshooting](../operations/troubleshooting.md#recipe-checker) explains what the recipe checker refuses.
4. Open a pull request. A recipe needs no entry in the [CHANGELOG](../../CHANGELOG.md).

The skill's procedure, `.claude/skills/add-recipe/SKILL.md`, holds what the format leaves open: how an amount is converted, how an ingredient's id is chosen, and what makes a staple. Follow it by hand too.

A tin, a tub, a carton or a packet goes by hand as the skill writes it (ADR 0015). Write the weight or volume printed on the package, never a count of tins and never a usual size, and put "1 tin" in the ingredient's note. Use the catalogue entry named for the food, or add one. A small sachet that goes in whole and that nobody weighs stays a piece, in an entry named for the piece.

Never rename a recipe's folder once the recipe is published, and never rename an ingredient's id. The folder's name is the recipe's address, and saved shopping lists name the id (RF-2, RF-8).

## Look up an ingredient's figures

An ingredient of the catalogue may hold the energy and the nutrients of 100 g of its food, and what a decilitre and a piece of it weigh. The [recipe format](../reference/recipe-format.md#figures) names the fields, and [ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md) says where a figure may come from. The skill does this for each ingredient it adds. Follow it by hand too.

### Find the food

1. **Take the food tables in the order of `catalogue/food-tables.toml`.** The first one that has the food gives every figure of the ingredient. Never take one figure from one table and another from the next.
2. **Fetch the table's data into a temporary folder outside the repository,** and delete it at the end. Of a table, only what [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) allows is committed.
   - **Matvaretabellen** has every food in one file. Its [page for programs](https://www.matvaretabellen.no/en/api/) names it.
   - **Livsmedelsdatabasen** has a list of its foods and the figures of one food at a time. Its [page on open data](https://www.livsmedelsverket.se/om-oss/psidata/livsmedelsdatabasen) names both.
   - **FoodData Central** has a file for each of its collections on its [download page](https://fdc.nal.usda.gov/download-datasets). Take SR Legacy, or Foundation Foods.
3. **Choose the raw, plain food** a reader would buy for the ingredient, as a recipe measures it: the raw onion, not the fried one. A recipe's sum is worked out from the raw ingredients ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)).
4. **Where several foods fit,** such as several kinds of mince, take the one the table calls unspecified, or the plainest. List the others in the pull request. The choice is the owner's.
5. **The food must have every figure** the format names, or the figures it lacks must follow from its others, as below. Otherwise take another food, or the next table.
6. **Where no table has the food,** the ingredient gets no figures. Say so in the pull request. Never take figures from a package's label, from another website or from memory.

### Write the figures

Write `food` with the table's id in `catalogue/food-tables.toml` and the table's own id of the food, in quotes. Then write every figure of the [list](../reference/recipe-format.md#figures) into `per_100g`, in its unit, as the table rounds it.

Most figures stand in a table under their own name. These do not:

| Figure | Matvaretabellen | Livsmedelsdatabasen | FoodData Central |
|---|---|---|---|
| `energy_kj` | Its own | Its own | Its own. Where a food has only kilocalories, 4.184 times those. |
| `carbohydrate` | Its own | The available carbohydrate | The carbohydrate less the fibre, and 0 where that is below 0: this table's carbohydrate counts the fibre |
| `sugars` | The total, not the added or the free | The total | The total |
| `salt` | Its own | Its own | The sodium in milligrams, times 2.5, divided by 1000 |
| `vitamin_a` | The one in RAE, not the one in RE | Its retinol equivalents, which count a twelfth of the beta-carotene | The one in RAE, not the one in IU |
| `vitamin_d` | Its own | Its own | The one in micrograms, not the one in IU |
| `folate` | Its own | The total | The total, not the one in DFE |

Energy is written as a whole number. Any other figure you work out is rounded to one decimal. List each one in the pull request.

Then run the recipe check. It refuses figures that can't be true together (RF-31), which is nearly always a decimal mark in the wrong place: compare each figure with the table once more. A few foods fail with their true figures, such as one with alcohol in it. [Troubleshooting](../operations/troubleshooting.md#it-says-that-figures-disagree-or-that-the-energy-is-far-from-what-they-give) says which. Such an ingredient gets no figures. Never change a figure to make it pass.

### Write the weights

An ingredient needs a weight only for a measure that a recipe of the repository gives it in: `dl` where a recipe measures it by volume, in any unit of volume, and `pcs` where a recipe counts it. An ingredient that recipes only weigh needs none.

1. **Take the weight from the ingredient's food table, where it gives one,** and write `from = "table"`.
   - **Matvaretabellen** gives the weight of a decilitre and of a piece for most foods.
     - Take the decilitre, never the spoon beside it: every spoon follows from the decilitre.
     - Where it gives a teaspoon and no decilitre, as for a dried herb, the decilitre is 20 of its teaspoons, which hold 5 ml. Never work a decilitre out from its tablespoon, which does not hold the same for every food.
     - Its piece is of what is eaten, so the weight has no `eaten`. Take the measure that is the catalogue's piece: for a garlic clove its clove, not its whole bulb.
     - Where it weighs a piece in several sizes, take the size the recipes ask for. Where they name none and it has no middle size, the owner weighs the piece.
   - **Livsmedelsdatabasen** gives none.
   - **FoodData Central** gives US measures. Work the decilitre out from the largest measure of volume it gives: a US cup is the 2.37 dl that the skill converts a recipe's cup by, a US tablespoon is 14.8 ml and a US teaspoon 4.93 ml. Round to a whole gram, or to one decimal under 10 g. For a piece, read the words beside the weight. Where they say that the weight is without the shell or the skin, or the food has neither, the weight has no `eaten`. Where they do not say, the weight is not this table's to give: the owner weighs the piece. Its file does not say how much of a food is eaten.
2. **Otherwise the owner weighs it.** Ask for the weight of the measure, and wait, or list it in the pull request as still to weigh. The owner's weight is written with `from = "scale"`. For a decilitre the owner may weigh a smaller measure as many times as make one: 20 level teaspoons. A piece the owner weighed whole, such as an onion in its skin, gets `eaten`: the percent of the food that is eaten, where the ingredient's food table gives it. Where the table gives none, the owner weighs the piece as it is eaten.
3. **Never write a weight from memory,** from a general table of densities or from a website that is not the ingredient's food table. An ingredient with no weight for a measure is left out of the sum of a recipe that measures it so (ADR 0023), which is better than a guess.
4. **A weight never converts an amount.** A recipe is still written down as [ADR 0015](../adr/0015-a-tin-or-a-packet-is-written-by.md) says: a source's cup of flour stays a volume, whatever a decilitre of flour weighs.

### List it in the pull request

For each new ingredient, the pull request names:

- the food table, the food's id and the food's name in the table;
- other foods that would fit, where the choice was not plain;
- each figure that was worked out, and from what;
- each weight, and whether the table gave it, it was worked out from the table's, or the owner weighed it;
- each measure that still has no weight, and each ingredient that has no figures, with the reason.

## Write down a store's shelves

The catalogue may hold stores: each with its shelves in the order of the walk through it, and the shelf of each ingredient there. The [recipe format](../reference/recipe-format.md#stores) names the fields, and [ADR 0020](../adr/0020-the-list-follows-a-chosen-store-s-shelves.md) says where a shelf may come from. No skill adds a store. Ask for it in a session, or write the entry by hand. For a store that is there already, `/find-shelves` [looks its shelves up](#look-a-shelf-up-on-the-stores-site).

A store goes in under its real name. The site then says where you shop, and the history keeps the store after it is removed (ADR 0020).

### Walk the store

1. **Ask the session for the catalogue's ingredients,** by store section, in the language you read in. That is the list to walk the store with.
2. **Walk the whole store, in the order you shop it.** Write down each shelf you pass that holds something of the list, as its sign names it, such as `12` or `B4`. A long sign is written shorter: RF-37 has the form of a shelf.
3. **Write down one shelf for each ingredient:** the one you take it from, also where the store keeps it in two places. An ingredient you did not find gets none, and that is no fault.
4. **Hand it over as typed text:** the store's name, the day of the walk, the shelves in the order you passed them, and one line for each ingredient with its name and its shelf.

The session writes the entry into `catalogue/stores.toml`, with `from = "walk"` and the day of the walk as `checked`. Its pull request lists every shelf back to you: read it against your notes.

The order of the shelves is yours. It is never worked out from the labels: `B4` and `12` have no order of their own, and a walk need not follow the numbers.

### Use the store's own website

A store's own website may serve in place of a walk, once its terms were read and you found nothing in them against it (ADR 0020). A chain's shelves are its own, and the choice is yours. This is a house rule, and no legal advice.

1. **Send the address of the store's site.** The session reads the site's terms on that site, on that day. It never goes by a memory of them, or by what another site says of them.
2. **Read the terms yourself too.** The session tells you what they say of copying. Terms that forbid copying the shelves, or that can't be read, leave the walk. Where they say nothing of it, you decide.
3. **The session looks up a few products for each ingredient** on the pages every visitor sees, and takes the place the site gives for them in that store. It reads nothing that needs an account. Where the products of one food stand in more than one place, it asks you which one you take it from.
4. **Tell the order of your walk.** A site gives a place and no order. Say in which order you pass the shelves, in words or as a line drawn on a map of the store. Only the order is taken from such a picture.
5. **The pull request records** the address of the terms, the day they were read and what they say of copying, and lists every shelf back to you.
6. **The entry says** `from = "site"`, with the site's address, the day the terms were read as `terms_read`, and the day the shelves were taken as `checked`. Where the terms ask for the store to be named in some way, `credit` holds those words.
7. **The [LICENSE](../../LICENSE) says whose the shelves are,** and the README's words on the licence point at it. They are the store's, not yours.

A store that asks for its shelves to be taken away has them taken away. Taking them out of the catalogue takes them off the site. The application packs them when it is built, so a release without them follows, and the files of the older releases are deleted ([Make a release](make-a-release.md#when-a-stores-shelves-are-taken-away)). A chain's application is never a source, whatever its terms say.

### What stays out of the repository

Your notes from the walk stay with you. So do a map of the store, also one you drew your route on, a photo of its signs and a screenshot of its site or of an application: none is committed, or attached to a pull request. [SECURITY.md](../../SECURITY.md#what-must-never-be-committed) has the list.

### A new ingredient's shelf

A new ingredient gets its shelf in each store when you say which it is, or when you say to look it up. The skill asks, and writes what you answer under the ingredient's id in that store's `shelves`. With no answer it writes none. An ingredient with no shelf is no fault, and you can give it one later.

Where the shelf is not in the store's `walk` yet, say which shelves you pass before and after it. The session puts it there.

### Look a shelf up on the store's site

Write `/find-shelves`, with the ingredients, or with nothing for every ingredient that has no shelf. You can also say "look it up" when `add-recipe` asks for a shelf. The skill serves a store whose entry says `from = "site"` with an address on `www.s-kaupat.fi`, which is S Group's.

1. **The skill finds products that stand for the ingredient,** at most five, and reads the shelf of each on its page.
2. **You settle what the site can't:**
   - which shelf you take the food from, where its products stand on several;
   - where you pass a shelf that is not in the store's `walk` yet. Name the shelves before and after it, or send a map of the store with your route drawn on it. Only the order is taken from the map, and the map is never committed.
3. **The pull request lists every shelf,** with how many products agreed. Read it as you read a walk.

The script behind it, `tools/find_shelves.py`, reads the site's sitemap and its pages of categories and products. It does not ask the site's search at `api.s-kaupat.fi`: that refuses a request that does not call itself the site's own page, and the script does not pretend to be it. The session's network has to allow `www.s-kaupat.fi`.

### A shelf that changed, and a store that was rearranged

- **One shelf that is wrong, or new:** change that line. The store's `checked` stays as it is: it is the day the whole store was last checked, and one shelf does not make an old walk new.
- **A rearranged store:** walk it again whole, or take its shelves whole from its site again, with `/find-shelves <store> all`. One pull request then replaces its `walk`, its `shelves` and its `checked`.
- **A store you no longer use:** remove its entry, and add its id to the list in the file's header. The id is never used again for another store, because saved shopping lists may name it (RF-2).

Then run the recipe check. [Troubleshooting](../operations/troubleshooting.md#it-says-a-shelf-is-not-in-the-stores-walk-or-is-listed-twice) explains what it refuses of a store.

## Resize a photo

A photo is committed at the size the site serves it, because the build copies it as it is. Before you commit one:

- make its longer side at most 1600 pixels;
- save it upright, with no metadata. A phone writes the place and the time into a photo;
- save it as a JPEG, which keeps a photo small. The format allows PNG and WebP too (RF-16);
- make it no larger than `photos.max_kb` in `site.toml`;
- name it after the slug, such as `artsoppa.jpg`, and a second photo `artsoppa-2.jpg`. List it under `photos` in the recipe file.

With ImageMagick, one command does the first four. The number after `extent=` is the limit in `site.toml`:

```bash
magick original.jpg -auto-orient -resize '1600x1600>' -strip -define jpeg:extent=400kb recipes/artsoppa/artsoppa.jpg
```

On ImageMagick 6 the command is `convert` instead of `magick`. Keep the original outside the repository: a second file in the recipe's folder fails the recipe check (RF-9).

Then check the result. No check can see what a photo holds, and a pull request does not show its metadata:

```bash
magick identify -format '%w x %h [%[EXIF:*]]' recipes/artsoppa/artsoppa.jpg
```

It prints the size and, between the brackets, the metadata that is left: `1200 x 1600 []` when there is none. On ImageMagick 6 the command is `identify`. Look at the photo too. If it has turned coarse to fit the limit, resize it again with a smaller number than 1600.
