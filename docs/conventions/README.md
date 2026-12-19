# Conventions

How we write: one rule per file. A rule file states the standard. Its reason is in the ADR it names, not in the rule. Where the docs and a rule disagree, the docs are wrong, so fix them.

## Rules

- [doc-style.md](doc-style.md): voice, structure, headings, links, code blocks and markers.
- [commit-messages.md](commit-messages.md): commit subjects and bodies.
- [stable-ids.md](stable-ids.md): how records are numbered and cited.

## The shape of a rule file

```markdown
# <the rule's title>

- **Standard:** the current form everything must use.
- **Older forms:** variants still found, and how to recognise them. Leave this out when there are none.
- **Lives in:** where it is enforced (a check, a hook, a template), or "review only".
- **Adopted:** YYYY-MM-DD, ADR NNNN.

Detail of the standard, as short lists and examples.
```

A change to a rule goes in one commit: the rule file, its enforcement, and every file that has to follow the new form. Nothing is left in an older form without an Older forms line that names it.
