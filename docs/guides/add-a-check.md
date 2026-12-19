# Add a check

Make the checker fail when something exists in the repository but its page doesn't name it. A setting, a route, a command and a script are typical cases. The checker and its settings are described in [docs-checker](../components/docs-checker.md#settings).

## 1. Decide where the fact lives

Find the page that owns the fact in [Which page owns what](../../CONTRIBUTING.md#which-page-owns-what), or create one. The rule will hold that page to the source.

## 2. Write the rule

Add a `[[coverage]]` entry to `tools/docs_check.toml`. A rule on files names each file's path:

```toml
[[coverage]]
name = "script"
glob = "scripts/*.sh"
page = "docs/components/scripts.md"
```

A rule on content names whatever its regex captures in group 1:

```toml
[[coverage]]
name = "environment variable"
glob = "src/config.py"
pattern = 'os\.environ\["([A-Z_]+)"\]'
page = "docs/components/settings.md"
```

## 3. Make it fail, then pass

1. Run `python3 tools/docs_check.py`. It lists every item the page does not name yet.
2. Name each item on the page, with what it means.
3. Run the check again until it passes.

## 4. Test the rule

Add a test case to `tests/test_docs_check.py` that plants one missing item and expects the rule's message. The cases there show the shape.

A check that coverage can't express belongs in `docs_check.py` itself. Add a method to `Checker`, call it from `run()`, describe it in the Checks table of [docs-checker](../components/docs-checker.md#checks) and add a test.
