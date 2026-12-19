# Backlog

Open work that is not yet a planned task: one file per item in `items/`, listed in [backlog.md](backlog.md). Once an item is big enough to plan, it becomes a task in [status.md](../roadmap/status.md), and the item says so when it closes.

## Rules

- **Numbers never change.** An item is `items/NNN-kebab-title.md`, numbered from 001 without gaps. It is never renamed, moved or deleted. A dropped item becomes Withdrawn and keeps its number.
- **The shape** is [template.md](template.md):
  - an H1 `# NNN. Title`;
  - `Status` (Open, Decided, Done or Withdrawn);
  - `Closed` (`none` while Open or Decided, else the date);
  - the text, ending with **What would close it**.
- **The index row matches the file.** The title links the file, and the status is the file's status. `tools/docs_check.py` checks both.
- **Closing an item.**
  1. Set Status and Closed.
  2. Add a line `**Done on YYYY-MM-DD:** what changed. Test: <the test that proves it>.`
  3. Anything left over becomes a new item. It is never added as a note to the closed one.
- **A decision in an item.** A decision that binds more than this item becomes an ADR, and the item names it.

Create an item with `python3 tools/scaffold.py backlog "Title"`. Work one with the `/backlog-item <n>` skill.
