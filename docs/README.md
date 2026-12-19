# Documentation

This is the map of `docs/`. Every file under `docs/` is linked from this page or from an index in its own folder, and `tools/docs_check.py` fails on a file that is not. A new folder gets a row here in the same change.

## Folders

| Folder | Purpose | What may go in | File names | Index |
|---|---|---|---|---|
| `docs/` | Pages about the whole project | [architecture.md](architecture.md), [glossary.md](glossary.md) | `kebab.md` | this page |
| [components/](components/README.md) | One page per component: what it is for, its settings, files and pitfalls | component pages, `_template.md` | `<component>.md` | its README |
| [guides/](guides/README.md) | How-tos for a goal, in numbered steps | guides | `<verb>-<object>.md` | its README |
| `operations/` | Running the project: troubleshooting, by symptom | [troubleshooting.md](operations/troubleshooting.md) | `kebab.md` | this page |
| [reference/](reference/README.md) | Contract pages, each with a Status line and RFC 2119 keywords | contracts, `principles.md`, `_template.md` | `kebab.md` | its README |
| [conventions/](conventions/README.md) | How we write docs and commits, one rule per file | rule files | `<rule>.md` | its README |
| [adr/](adr/README.md) | Decision records. They are never rewritten, only superseded. | ADRs, `template.md` | `NNNN-kebab-title.md` | its README |
| [backlog/](backlog/README.md) | Open work, one file per item, with stable numbers | items, `template.md` | `items/NNN-kebab-title.md` | [backlog.md](backlog/backlog.md) |
| `roadmap/` | The status of planned tasks | [status.md](roadmap/status.md) | — | this page |
| [audits/](audits/README.md) | Dated reviews. They are frozen once they land. | audit records | `YYYY-MM-DD-kebab.md` | its README |

Plans, logs and reviews of tasks live outside `docs/`, in [plans/](../plans/README.md), because they record how the work went rather than what is true now.

## Read by goal

| You want to | Read |
|---|---|
| Understand the project | [architecture.md](architecture.md), then the [components](components/README.md) |
| Know what a word means | [glossary.md](glossary.md) |
| Do something | the [guides](guides/README.md), and [troubleshooting](operations/troubleshooting.md) when it fails |
| Build against an interface or format | the [contract pages](reference/README.md) |
| Know why something is the way it is | the [ADRs](adr/README.md) |
| Change the code or the docs | [CONTRIBUTING.md](../CONTRIBUTING.md), then [doc-style](conventions/doc-style.md) |
| Know what is planned or in progress | [status.md](roadmap/status.md) and the [backlog](backlog/backlog.md) |

## Conventions in short

- Each fact has one home, and [CONTRIBUTING.md](../CONTRIBUTING.md#which-page-owns-what) says where. Elsewhere, link to it.
- Docs change with the code, in the same commit.
- The words to use are in the [glossary](glossary.md). How to write is in [doc-style](conventions/doc-style.md).
