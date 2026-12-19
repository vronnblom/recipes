<!-- last_reviewed: 2026-11-06; review_every: 180 -->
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

## Claude Code hooks

### The Stop hook keeps sending me back

It blocks while `docs_check.py --strict` or the tests fail, so a warning blocks it, as it fails CI. Run `/check` to see the whole output. It lets you stop after three blocked stops in a row, with a warning, even if you changed files in between. The count starts again when the checks pass or the user sends a new message.

### The session start prints no tasks

It lists only tasks in [status.md](../roadmap/status.md) whose status is Planned, In progress, In review or Blocked. A task that is Not started or Done is not printed.
