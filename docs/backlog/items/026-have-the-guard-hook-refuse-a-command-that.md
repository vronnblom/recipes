# 026. Have the guard hook refuse a command that makes a release

- **Status:** Open
- **Closed:** none
- **Opened:** 2026-12-24

No session makes a release of the Android application or starts the workflow that makes one ([ADR 0022](../../adr/0022-releases-of-this-repository-carry-the-application-signed.md)). Only words hold a session to that: a line of `AGENTS.md`, a line of `.claude/rules/android.md` and the [guide](../../guides/make-a-release.md). The guard hook, `.claude/hooks/guard.py`, refuses a force push, a push to `main`, `--no-verify` and `git add -f`, and knows nothing of a release ([.claude/README.md](../../../.claude/README.md)). The docs reviewer saw it on 2026-12-24, when the release workflow was written.

A session could do it in three ways, where its GitHub access lets it: `gh workflow run` for the workflow `release`, `gh release create`, and a call to GitHub's API that does the same as either. A session on the web is refused all three today by where it runs, and a session on the owner's own computer may not be.

The hook is a guardrail, and no security boundary ([SECURITY.md](../../../SECURITY.md#what-the-tools-do)). What keeps the key from a session is the environment's own setting, and that the key is never given to one. The hook would stop a session that reads "make a release" too literally.

**What would close it:** the guard hook refuses `gh workflow run` of the release workflow, `gh release create`, and a `gh api` call that starts the workflow or makes a release, and says that the owner starts the workflow. A test in `tests/test_hooks.py` holds each, with a command that it must still allow, such as reading a release. `.claude/README.md`, `CLAUDE.md` and SECURITY.md name the new refusals.
