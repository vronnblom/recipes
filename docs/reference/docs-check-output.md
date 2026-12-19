# Docs check output

**Status: Stable.**

The output and exit codes of `tools/docs_check.py`. The hooks, CI and any other tool that reads the checker rely on this contract. What the checker checks is described in [docs-checker](../components/docs-checker.md), which is not a contract.

## Requirements

- **O-1.** Each problem MUST be printed on its own line to standard output, as `<path>:<line>: <message>`. `<path>` is relative to the repository root and uses `/`. `<line>` is 1-based, and a problem about a whole file uses `1`.
- **O-2.** A warning MUST be printed as `<path>:<line>: warning: <message>`.
- **O-3.** Problems MUST be sorted by path, then line, then message, so two runs on the same tree print the same output.
- **O-4.** The last line MUST be `docs_check: OK (<n> warning(s))` when the run passes. It MUST be `docs_check: <n> error(s), <m> warning(s)` when the run fails.
- **O-5.** The exit code MUST be:

  | Code | Meaning |
  |---|---|
  | 0 | No errors. With `--strict`, no warnings either. |
  | 1 | At least one error. With `--strict`, a warning counts as an error. |
  | 2 | The checker itself failed, for example on an invalid setting. The message goes to standard error, and nothing is said about the docs. |

- **O-6.** The checker MUST NOT modify any file.
- **O-7.** With `--files`, the checker MUST run only the checks that need nothing but the given pages and the pages they link to. It ignores paths outside the repository.

## Versioning

A change to O-1 to O-7 breaks the hooks and CI. It needs an ADR, and the hooks and the workflow change in the same commit.

## Examples

```text
docs/guides/setup.md:14: link target does not exist: ../reference/missing.md
docs/architecture.md:1: warning: last reviewed 2025-01-02, 674 days ago (review every 180): re-read it against the code and update the date
docs_check: 1 error(s), 1 warning(s)
```
