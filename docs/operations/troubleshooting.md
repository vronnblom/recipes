<!-- last_reviewed: 2026-12-21; review_every: 180 -->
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

### It fails on a file I never committed

It walks the folders under `recipes/` on the disk, so a file that git ignores counts too. A recipe's folder holds its recipe file and the photos that file lists, and nothing else (RF-9). Move the file out of the repository.

### Its message ends with an id such as RF-15

The id names the requirement the file breaks. Look it up in the [recipe format](../reference/recipe-format.md).

## Build script

### It ends with "nothing built"

Each line above that one names a problem, and the output folder is as it was before.

- A line that ends with an id such as `(RF-14)` is the recipe checker's. Fix the recipe file or the catalogue.
- A line that starts with `site/texts.toml` names a site text that lacks a language, or a key the [build script](../components/build-script.md#the-sites-own-texts) does not know.
- A line that starts with `site/templates/` names a template that is missing, or one with a `$name` the build script does not fill. Write `$$` for a dollar sign.
- A line that starts with a page, such as `sv/index.html`, names a link in a template that would break on the published site. [Links](../components/build-script.md#links) says what a link may be.

### It ends with "internal error"

Exit code 2 means the build script itself failed, not your recipe. Report the bug with the message.

### It says the folder holds files this script did not write

The build empties its output folder first, so it refuses a folder it did not write itself. Name another folder with `--out`, or empty the folder yourself.

### A link opens a list of files instead of a page

You opened the site as a file. A link to a recipe is the address of its folder, and only a web server answers that with the page inside: [Preview the site](../guides/preview-the-site.md#2-serve-it).

### The published site is not updated after a merge

The Pages workflow builds and deploys on a push to `main`. Look at its latest run under Actions on GitHub. It deploys only when Pages is set to deploy from GitHub Actions, under Settings, Pages.

## Claude Code hooks

### The Stop hook keeps sending me back

It blocks while `docs_check.py --strict`, `recipe_check.py` or the tests fail. A docs warning blocks it too, as it fails CI. Run `/check` to see the whole output. It lets you stop after three blocked stops in a row, with a warning, even if you changed files in between. The count starts again when the checks pass or the user sends a new message.

### The session start prints no tasks

It lists only tasks in [status.md](../roadmap/status.md) whose status is Planned, In progress, In review or Blocked. A task that is Not started or Done is not printed.
