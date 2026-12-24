# Application data

**Status: Stable.**

The application's data: what the [build script](../components/build-script.md#the-applications-data) writes for the Android application to pack, from the same recipe files as the site ([ADR 0021](../adr/0021-a-native-android-application-packs-the-recipes-and.md)). The application reads from here everything it shows of the recipes, the catalogue and the site texts, and the build script and its tests rely on this page. What it shows of the libraries it packs is its own build's. This page describes version `1` of the form.

The build's tests hold each rule below, and name it by its id. A sentence that starts with "The application MUST" binds the application. The [application's own tests](../components/application.md#the-tests-of-the-screens) hold those of AD-5 and AD-9 to AD-17, which its screens show, and the refusal of another version. They hold the index's tag buttons to the tags of AD-8 too, and what the application fills into the texts of AD-7: the day in `list_store_checked`, and a timer's step, its time and what is left of it. The tests of the application's [rules](../components/application.md#the-rules-in-kotlin) hold the adding-up of AD-17, by the tables of cases and by a comparison on the repository's own recipes. The application's own tests hold AD-13 by the [timers](../components/application.md#the-timers): a step's button for each of its times, which the servings do not change.

## Terms

The other words are in the [glossary](../glossary.md).

- **The data:** the application's data, which is everything in the folder below.
- **Text:** something a reader sees, in one site language. It is plain text, with no markup.
- **Mark:** a key that is `true`, or is left out. It is never `false`.
- **Written:** a number as a reader sees it, as a string with the language's decimal mark, such as `2,5`.

## The folder

```text
_app/
  data.json                what the data is: its version, the site's address and the languages
  <language>.json          everything the application shows in one site language
  photos/<slug>/<photo>    each photo that a recipe lists
  .build_site              the build's own mark on a folder it wrote
```

- **AD-1.** The build MUST write the data only when it is asked to, and MUST write the same site with it as without it. The data's folder MUST NOT be the site's output folder, and neither MUST be inside the other. No file of the site and no list of the service worker MUST name a file of the data: the data is no part of the published site (ADR 0021).
- **AD-2.** The folder MUST hold `data.json`, one `<language>.json` for each site language, named by the language's code, and each photo that a recipe lists. It MUST hold nothing else but the build's `.build_site` file. Each of the JSON files MUST be one JSON object, in UTF-8.
- **AD-3.** `data.json` MUST hold the three keys below. The build MUST NOT write the data for a site whose settings have no `address` (RF-22 in the [recipe format](recipe-format.md#settings)): it then stops, and writes no site either.

  | Key | Holds |
  |---|---|
  | `version` | The version of the form: a whole number, which [Versioning](#versioning) says when to raise |
  | `address` | The address the site is published at, as `site.toml` has it |
  | `languages` | A list of the site languages, in the site's order. Each has its `code`, its `name` in the language itself, and `title`: the site's title in it, which is the application's name there (ADR 0021). |

- **AD-4.** A key that has nothing to hold MUST be left out, and a key whose value is a list MUST always be there: the list MAY be empty. A mark MUST be `true` or left out. `list` is not bound by this rule: its form is the site's data file's (AD-17), which writes an ingredient's `staple` as `true` or `false`.
- **AD-5.** A text MUST be plain text, as the recipe file, the catalogue or `site/texts.toml` writes it. It MUST NOT be escaped for a page, and MUST NOT hold markup of the build's. The application MUST show it as text, and MUST NOT read it as markup.

## A language's file

`<language>.json` holds everything the application shows in that language. A reader who chooses another language gets another file, and nothing is put together from two.

| Key | Holds |
|---|---|
| `language` | The language's code |
| `decimal_mark` | The language's decimal mark: `,` or `.` (RF-21) |
| `texts` | The site texts, each under its key, but for those that AD-7 names |
| `tags` | A list of the tags that a recipe carries (AD-8) |
| `recipes` | A list of the recipes (AD-9) |
| `nutrition` | The ingredients' figures, with the food tables' credits (AD-16) |
| `list` | What the shopping list adds up from (AD-17) |
| `list_address` | The address of the shopping list's page in this language on the published site (AD-17) |

- **AD-6.** A language's file MUST hold these eight keys, and every text in it MUST be in its language.
- **AD-7.** `texts` MUST hold every [site text](../components/build-script.md#the-sites-own-texts) in the language, under the text's key, but for these:
  - **The texts that the build writes where they are shown.** `language_name` and `decimal_mark` have keys of their own. `servings_notice`, and the four texts of a source, `source_own`, `source_person`, `source_person_unnamed` and `source_book`, are filled in for each recipe. `nutrition_source`, `nutrition_weight_…` and `nutrition_from_…` are filled in for each ingredient. `figure_…` and `unit_…` stand beside each figure. `estimate_notice`, `estimate_not_counted`, `estimate_do_without`, `estimate_no_advice` and `estimate_how` stand in each estimate, and nowhere else (AD-15).
  - **The texts of a page in a browser,** which the application has no place for: `skip_to_content`, `not_found`, `not_kept`, `list_unavailable`, `list_load_failed` and `application_link`, the site's link to where the application is.

  The texts that only the application shows are among the site texts, under keys that start with `app_`, and so among `texts`.

  `list_store_checked` MUST keep its `{date}`: the application writes the day there, as `tests/store-dates.json` has it. The texts of the application's [timers](../components/application.md#the-timers) MUST keep theirs, which the application fills too: `{time}` in `app_timer_start`, `{left}` in `app_timer_left`, and `{step}` and `{time}` in `app_timer_step` and `app_timer_up`. No other text of the data MUST hold a placeholder.
- **AD-8.** `tags` MUST list each tag that at least one recipe carries, with its `id` and its `name`, in the order of `catalogue/tags.toml`. These are the tags that a reader filters the recipes by ([search](../components/search.md#what-a-search-finds)).

## A recipe

| Key | Needed | Holds |
|---|---|---|
| `slug` | yes | The recipe's slug, which a stored shopping list and a link name |
| `title` | yes | A text |
| `description` | no | A text |
| `servings` | yes | The recipe's own servings |
| `servings_notice` | yes | A text: what a reader is told while the servings differ from the recipe's own, with those servings filled in |
| `active_time`, `total_time` | no | Each a time as a page writes it, such as `1 h 30 min`. The labels are the site texts of the same names. |
| `tags` | yes | A list of the recipe's tags, by id, in the order of the recipe file |
| `photos` | yes | A list of the recipe's photos, by file name (AD-18) |
| `search` | yes | A list of what a search finds the recipe by (AD-10) |
| `ingredients` | yes | A list of the parts that the ingredient lines stand in (AD-11) |
| `steps` | yes | A list of the steps, in order (AD-13) |
| `notes` | yes | A list of texts |
| `source` | yes | Where the recipe came from (AD-14) |
| `estimate` | no | The estimate of the recipe's energy and nutrients, with its notice (AD-15) |

- **AD-9.** `recipes` MUST hold every recipe once, in the order of the language's index: by title, as the [build script](../components/build-script.md#pitfalls) sorts them. A recipe MUST have every key that is marked as needed above. Its facts and its texts MUST be those of its page on the site. The application MUST show `servings_notice` above the steps while the servings a reader set differ from `servings`, and MUST NOT scale a number in a step, a note or an ingredient's note.
- **AD-10.** `search` MUST hold the recipe's title, and then the name of each of its ingredients once, in the order the recipe uses them: what a card of the site's index holds ([ADR 0012](../adr/0012-the-search-runs-in-the-browser-and-sends.md)). An optional ingredient and each alternative of a choice count. The application MUST find a recipe by these and by its `tags`, as `tests/search.json` has it, and by nothing else.
- **AD-11.** `ingredients` MUST hold the ingredient lines in the parts a recipe page lays them out in (RF-23 to RF-27):
  - A part has `groups`: a list of at least one group. A part whose groups are the alternatives of one choice MUST have the mark `one_of`, and MUST hold all of them and no other group. Every other run of groups is one part with no mark.
  - A group has `lines`: a list of at least one line. The lines that have no group MUST be a group with no `heading`, and every other group MUST have its `heading`, a text.
  - The parts, the groups and the lines MUST come in the order of the recipe file.

  The application MUST show each `heading` above its lines. Above a part with `one_of` it MUST say that the cook chooses one of the groups, with the site text `one_of`, and it MUST show where the part ends (RF-27).
- **AD-12.** A line MUST have `id` and `name`. A line of an ingredient that has a quantity MUST have `quantity`, `amount` and `label`, and any other line MUST have none of the three.

  | Key | Holds |
  |---|---|
  | `id` | The ingredient's catalogue id |
  | `name` | The ingredient's name |
  | `optional` | A mark: the cook may leave the ingredient out (RF-25) |
  | `quantity` | The quantity in the unit the language shows it in (RF-20), not rounded, as a number: what a page of the site holds as `data-quantity` |
  | `amount` | The quantity as written for the recipe's own servings (RF-21) |
  | `label` | The label of the unit the language shows |
  | `note` | The line's note, a text |

  The application MUST show a line in the order of RF-18: the name, that it is optional (with the site text `optional`), the amount with its label, and the note. At the recipe's own servings it MUST show `amount`. At other servings it MUST write `quantity` × the servings / the recipe's own servings, as `tests/scaled-amounts.json` has it. It MUST NOT change a `label`, and MUST NOT convert an amount.
- **AD-13.** A step MUST have `text`, and `times`: a list of the step's times in the order of the recipe file (RF-39), which is empty for a step that states none. A time has `minutes`, a whole number, and `text`, the time as a page writes one. The application MUST NOT change a time with the servings, and MUST NOT read a time out of a step's words.
- **AD-14.** `source` MUST have `text`: where the recipe came from, in the words its page on the site shows ([ADR 0010](../adr/0010-source-material-is-never-committed-web-recipes-are.md)). The source of a web recipe MUST also have `url`, the recipe's address there. The application MUST show `text` with every recipe, after the site text `source`. It MUST open `url` in the phone's browser, and MUST load nothing from it (ADR 0021).
- **AD-15.** A recipe MUST have `estimate` when at least one of its lines is counted, and MUST NOT have it otherwise ([ADR 0023](../adr/0023-the-estimate-counts-what-every-cook-needs-on.md)). The build works the figures out, and the application MUST NOT work out a sum of its own.

  | Key | Holds |
  |---|---|
  | `label` | A list of rows: the figures of a food label, in a label's order |
  | `others` | A list of rows: the vitamins and the minerals, which a screen shows closed at first |
  | `notice` | A list of texts: the paragraphs of the notice, in order |
  | `how` | A text: the words of the way from the notice to the ingredients' figures |

  A row has `name`, the figure's name, and `numbers`: a list of two numbers for the energy, in kilojoules and in kilocalories, and of one for any other figure. A row whose figure is part of the one above it, as saturated fat is of fat, has the mark `part`. A number has:

  | Key | Holds |
  |---|---|
  | `serving` | The figure for one serving, written |
  | `recipe` | The figure for the whole recipe at its own servings, written |
  | `figure` | What the whole recipe's figure is scaled from, as a number: what a page of the site holds as `data-figure` |
  | `whole_number` | A mark: the figure is written as a whole number whatever its size |
  | `unit` | The figure's unit in the language. Where it is two words, a no-break space joins them. |

  - `notice` MUST hold the site text `estimate_notice` first and `estimate_no_advice` last. Between them it MUST hold one paragraph where the recipe has a line that is not counted, or one a cook may do without: `estimate_not_counted` with the names filled in, then `estimate_do_without`, each only where it applies.
  - The application MUST NOT show a number of an estimate without every paragraph of its `notice` on the same screen. From the notice it MUST lead to the ingredients' figures, by the words of `how`.
  - The application MUST show `serving` at any servings. It MUST show `recipe` at the recipe's own servings. At other servings it MUST write `figure` × the servings / the recipe's own servings, as `tests/scaled-figures.json` has it.
  - The application MUST keep a number and its `unit` together, and MUST NOT mark a figure with a colour or a claim (ADR 0023).

## The ingredients' figures

`nutrition` holds what the site's page of the [ingredients' figures](../components/nutrients.md) shows. The paragraphs on how a recipe's figures are estimated, and the headings, are among the `texts`.

- **AD-16.** `nutrition` MUST have `tables` and `ingredients`:
  - `tables` MUST list each food table that a figure of the catalogue comes from, and no other, in the order of `catalogue/food-tables.toml`. A food table has its `id`, and its `name`, `address`, `credit`, `edition`, `licence` and `licence_address` as the catalogue has them (RF-28).
  - `ingredients` MUST list every ingredient of the catalogue, in the order of their names in the language. An ingredient has its `id`, its `name`, and `weights`: a list of what a decilitre and a piece of it weigh, in that order, each with the words before it as `label`, the weight written as `amount`, its `unit`, and where it came from as `origin` (RF-32, RF-33).
  - An ingredient that has figures MUST also have `figures` and `source`, and any other ingredient MUST have neither. `figures` has `label` and `others`, with rows as in an estimate (AD-15). A number of such a row has `per_100g`, the figure for 100 g, written, and its `unit`. `source` has `text`, which names the food table and the food's id there, and `table`, the food table's `id`.

  The application MUST NOT show a figure on a screen from which the credit of its food table is more than one step away ([ADR 0017](../adr/0017-nutrient-figures-come-from-open-food-tables-a.md)). It MUST open a food table's `address` and `licence_address` in the phone's browser, and MUST load nothing from either. The application packs the figures whether or not a screen shows one, so it MUST name every food table of `tables` on its screen of licences, with its `credit`, its `edition` and its `licence`.

## The shopping list

- **AD-17.** `list` MUST hold what the site's data file of the language holds, `<language>/shopping-list.json`, key for key: the [build script](../components/build-script.md#the-data-file)'s page is the home of its form. The application MUST add a list up from it as the site's script does, by the [tables of cases](../components/shopping-list.md#the-tables-of-cases). `list_address` MUST be the address of the shopping list's page in the language under the site's `address`. A link that the application writes MUST be `list_address`, then `#`, then the list as [the link](../components/shopping-list.md#the-link) writes it. The application MUST open a store's `address` in the phone's browser, and MUST load nothing from it (ADR 0021).

## Photos

- **AD-18.** `photos` MUST name each photo of the recipe as the recipe file lists them, the main photo first. Each MUST be a file of the folder, at `photos/<slug>/<photo>`, with the bytes of the file in the recipe's folder. The folder MUST hold no other photo.

## Where a figure may stand

- **AD-19.** A figure of energy or of a nutrient MUST stand in a recipe's `estimate` or in `nutrition`, and nowhere else in the data. `data.json`, `search`, `list` and the rest of a recipe MUST hold none: the search and the shopping list use no figure, and a notice could not stand with one there (ADR 0023).

## Versioning

`version` in `data.json` is the version of everything in the folder. The application packs the data when it is built, so one commit writes the data and reads it, and a phone never meets a version that its application does not read. The version is there so that the application's build fails when the build script and the code that reads the data were not changed together. The application's build MUST refuse data of another version than the one its code reads. The code that reads the data names its version, and shows nothing from data of another. A test of the application's build reads the packed data with that code, so the build fails. `tests/test_android.py` holds the two versions to each other on a machine that does not build the application.

- **A breaking change** raises `version` by one, and changes the build script, this page and the application in the same pull request:
  - removing or renaming a key, or moving a file;
  - changing what a key holds, its type, or the order of a list;
  - leaving out a key that was always there;
  - taking a text out of `texts`;
  - a change to the form of the site's data file, which `list` holds.
- **Not a breaking change:**
  - a new key, or a new file;
  - a new site text in `texts`;
  - a new recipe, tag, unit, store, food table or site language;
  - a new figure: it is one more row.

A breaking change needs an ADR, as for every Stable [contract page](README.md). A change to what the application's data is for, or to where it is written, needs one that supersedes ADR 0021.

## Examples

Each example is what the build writes for a small collection of the tests, which has two site languages. A test holds them to the build. `\u00a0` is a no-break space: it keeps a number and its unit on one line, and the examples write it out so that it shows.

`data.json`:

```json
{
  "version": 1,
  "address": "https://example.test/recipes/",
  "languages": [
    {"code": "sv", "name": "Svenska", "title": "Recept"},
    {"code": "en", "name": "English", "title": "Recipes"}
  ]
}
```

One recipe in English. Its language shows decilitres as millilitres (RF-20). The milk and the eggs are counted in its estimate, and the flour and the salt are named as not counted:

```json
{
  "slug": "pannkakor",
  "title": "Pancakes",
  "description": "Thin pancakes.",
  "servings": 4,
  "servings_notice": "The amounts in the ingredient list are recalculated. An amount written in the method, in the notes or in a remark on an ingredient is still for the recipe's original number of servings: 4.",
  "active_time": "30\u00a0min",
  "total_time": "45\u00a0min",
  "tags": ["dessert"],
  "photos": ["pannkakor.jpg"],
  "search": ["Pancakes", "wheat flour", "milk", "salt", "eggs"],
  "ingredients": [
    {
      "groups": [
        {
          "lines": [
            {
              "id": "wheat-flour",
              "name": "wheat flour",
              "quantity": 250.0,
              "amount": "250",
              "label": "ml"
            },
            {
              "id": "milk",
              "name": "milk",
              "quantity": 600.0,
              "amount": "600",
              "label": "ml"
            },
            {"id": "salt", "name": "salt", "note": "a pinch"},
            {
              "id": "egg",
              "name": "eggs",
              "quantity": 3,
              "amount": "3",
              "label": "pcs"
            }
          ]
        }
      ]
    }
  ],
  "steps": [
    {"text": "Whisk together.", "times": [{"minutes": 5, "text": "5\u00a0min"}]},
    {"text": "Fry.", "times": [{"minutes": 2, "text": "2\u00a0min"}, {"minutes": 10, "text": "10\u00a0min"}]}
  ],
  "notes": ["Serve with jam."],
  "source": {"text": "Our own recipe"},
  "estimate": {
    "label": [
      {
        "name": "Energy",
        "numbers": [
          {
            "serving": "666",
            "recipe": "2663",
            "figure": 2662.704,
            "whole_number": true,
            "unit": "kJ"
          },
          {
            "serving": "159",
            "recipe": "637",
            "figure": 637.1568,
            "whole_number": true,
            "unit": "kcal"
          }
        ]
      },
      {
        "name": "Fat",
        "numbers": [{"serving": "9.9", "recipe": "39", "figure": 39.42624, "unit": "g"}]
      },
      {
        "name": "of which saturates",
        "part": true,
        "numbers": [{"serving": "4.8", "recipe": "19", "figure": 19.2036, "unit": "g"}]
      },
      {
        "name": "Carbohydrate",
        "numbers": [{"serving": "7.1", "recipe": "28", "figure": 28.30896, "unit": "g"}]
      },
      {
        "name": "of which sugars",
        "part": true,
        "numbers": [{"serving": "7.1", "recipe": "28", "figure": 28.30896, "unit": "g"}]
      },
      {"name": "Fibre", "numbers": [{"serving": "0", "recipe": "0", "figure": 0.0, "unit": "g"}]},
      {
        "name": "Protein",
        "numbers": [{"serving": "11", "recipe": "43", "figure": 42.6336, "unit": "g"}]
      },
      {
        "name": "Salt",
        "numbers": [{"serving": "0.3", "recipe": "1.3", "figure": 1.28328, "unit": "g"}]
      }
    ],
    "others": [
      {
        "name": "Vitamin A",
        "numbers": [{"serving": "121", "recipe": "483", "figure": 482.64, "unit": "µg\u00a0RAE"}]
      },
      {
        "name": "Vitamin D",
        "numbers": [{"serving": "1", "recipe": "4.2", "figure": 4.158, "unit": "µg"}]
      },
      {
        "name": "Vitamin B12",
        "numbers": [{"serving": "1.2", "recipe": "4.6", "figure": 4.63416, "unit": "µg"}]
      },
      {
        "name": "Vitamin C",
        "numbers": [{"serving": "0", "recipe": "0", "figure": 0.0, "unit": "mg"}]
      },
      {
        "name": "Folate",
        "numbers": [{"serving": "36", "recipe": "144", "figure": 143.9976, "unit": "µg"}]
      },
      {
        "name": "Calcium",
        "numbers": [{"serving": "201", "recipe": "802", "figure": 802.176, "unit": "mg"}]
      },
      {
        "name": "Iron",
        "numbers": [{"serving": "0.8", "recipe": "3.3", "figure": 3.3264, "unit": "mg"}]
      },
      {
        "name": "Potassium",
        "numbers": [{"serving": "301", "recipe": "1203", "figure": 1203.108, "unit": "mg"}]
      }
    ],
    "notice": [
      "An estimate, worked out from the raw ingredients. Cooking changes some of the figures.",
      "Not counted: wheat flour, salt.",
      "This is not dietary advice."
    ],
    "how": "How the figures are worked out"
  }
}
```

The `ingredients` of a recipe with a choice: a batter that every cook makes, and one of two finishes. The salt is optional besides:

```json
[
  {
    "groups": [
      {
        "heading": "Batter",
        "lines": [
          {
            "id": "wheat-flour",
            "name": "wheat flour",
            "quantity": 250.0,
            "amount": "250",
            "label": "ml"
          }
        ]
      }
    ]
  },
  {
    "one_of": true,
    "groups": [
      {
        "heading": "Sweet",
        "lines": [{"id": "milk", "name": "milk", "quantity": 600.0, "amount": "600", "label": "ml"}]
      },
      {"heading": "Salty", "lines": [{"id": "salt", "name": "salt", "optional": true, "note": "a pinch"}]}
    ]
  }
]
```

One ingredient of `nutrition`. Its piece was weighed whole, so its weight is of what is eaten of it (RF-33):

```json
{
  "id": "egg",
  "name": "eggs",
  "figures": {
    "label": [
      {
        "name": "Energy",
        "numbers": [{"per_100g": "620", "unit": "kJ"}, {"per_100g": "149", "unit": "kcal"}]
      },
      {"name": "Fat", "numbers": [{"per_100g": "11", "unit": "g"}]},
      {"name": "of which saturates", "part": true, "numbers": [{"per_100g": "3", "unit": "g"}]},
      {"name": "Carbohydrate", "numbers": [{"per_100g": "0.3", "unit": "g"}]},
      {"name": "of which sugars", "part": true, "numbers": [{"per_100g": "0.3", "unit": "g"}]},
      {"name": "Fibre", "numbers": [{"per_100g": "0", "unit": "g"}]},
      {"name": "Protein", "numbers": [{"per_100g": "13", "unit": "g"}]},
      {"name": "Salt", "numbers": [{"per_100g": "0.4", "unit": "g"}]}
    ],
    "others": [
      {"name": "Vitamin A", "numbers": [{"per_100g": "175", "unit": "µg\u00a0RAE"}]},
      {"name": "Vitamin D", "numbers": [{"per_100g": "2.5", "unit": "µg"}]},
      {"name": "Vitamin B12", "numbers": [{"per_100g": "1.3", "unit": "µg"}]},
      {"name": "Vitamin C", "numbers": [{"per_100g": "0", "unit": "mg"}]},
      {"name": "Folate", "numbers": [{"per_100g": "68", "unit": "µg"}]},
      {"name": "Calcium", "numbers": [{"per_100g": "55", "unit": "mg"}]},
      {"name": "Iron", "numbers": [{"per_100g": "2", "unit": "mg"}]},
      {"name": "Potassium", "numbers": [{"per_100g": "140", "unit": "mg"}]}
    ]
  },
  "source": {"text": "Source: Nordic table, food 02.001", "table": "nordic"},
  "weights": [{"label": "1\u00a0piece weighs", "amount": "55.44", "unit": "g", "origin": "weighed in our kitchen"}]
}
```
