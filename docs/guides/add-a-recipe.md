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
7. adds the ingredients the catalogue lacks;
8. runs the checks, and opens a pull request.

Where your original says "a tin" and gives no size, the skill asks you what the tin holds. Read it off the package, or say what you buy. The skill never guesses a size and never takes a usual one.

The pull request lists what the skill converted, estimated, marked or had to ask about.

## 4. Review the pull request

No check can tell whether a recipe is right, so this step is yours.

1. **Compare the ingredients and amounts with your original.** The original is not in the repository, so nobody can do this later.
2. **Read the recipe in every language,** as far as you read it. A translation should read the way a cook writes in that language. A dish with parts, such as a dough and a filling, has a heading for each part, and the skill may have written it.
3. **Look at each new ingredient in `catalogue/ingredients.toml`:**
   - its name in each language. Food from a tin, a tub, a carton or a packet is named for the food, such as "crushed tomatoes", and never for the tin. Only a sachet that stays a piece is named for the piece, such as "taco seasoning, packet";
   - its store section;
   - whether it is a staple. A staple is left off every shopping list until the reader adds it.
4. **Read the pull request's list** of what was converted or estimated, such as the servings. A tin, a tub, a carton or a packet is on it with the size it was written by: compare that with the package.
5. **Check what the cook may do without.** The pull request lists each ingredient the skill marked as optional, and each set of groups it made a choice, such as three toppings (RF-25 and RF-26 in the [recipe format](../reference/recipe-format.md#the-recipe-file)). The recipe page says so, and the shopping list leaves these off until a reader adds them ([Use the shopping list](use-the-shopping-list.md#4-add-what-you-lack-and-remove-what-you-have)). An ingredient that is marked by mistake is missing from every reader's list.
6. **Look at the page,** if you want to see it before it is published: [Preview the site](preview-the-site.md).

Ask for changes in the same session. Merging the pull request publishes the recipe: the Pages workflow builds the site again on every push to `main`.

## 5. Keep the original

The photo, the note or the page stays with you. It is never committed, and never attached to the pull request (ADR 0010).

## Change a recipe, or add one by hand

A recipe written or changed by hand goes the same way: the same checks, and a pull request.

1. Edit `recipes/<slug>/recipe.toml`, or copy the [example](../reference/recipe-format.md#examples) into a new folder. Every text needs every site language.
2. Add an ingredient the catalogue lacks to `catalogue/ingredients.toml`.
3. Run the checks in [AGENTS.md](../../AGENTS.md#checks). [Troubleshooting](../operations/troubleshooting.md#recipe-checker) explains what the recipe checker refuses.
4. Open a pull request. A recipe needs no entry in the [CHANGELOG](../../CHANGELOG.md).

The skill's procedure, `.claude/skills/add-recipe/SKILL.md`, holds what the format leaves open: how an amount is converted, how an ingredient's id is chosen, and what makes a staple. Follow it by hand too.

A tin, a tub, a carton or a packet goes by hand as the skill writes it (ADR 0015). Write the weight or volume printed on the package, never a count of tins and never a usual size, and put "1 tin" in the ingredient's note. Use the catalogue entry named for the food, or add one. A small sachet that goes in whole and that nobody weighs stays a piece, in an entry named for the piece.

Never rename a recipe's folder once the recipe is published, and never rename an ingredient's id. The folder's name is the recipe's address, and saved shopping lists name the id (RF-2, RF-8).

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
