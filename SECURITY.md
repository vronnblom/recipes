# Security

Replace this page with your project's security policy when you adopt the template. Keep the sections.

## Reporting a problem

Report a vulnerability privately to `<owner contact>`. Do not open a public issue. You get an answer within `<n>` working days.

## What must never be committed

- Secrets: tokens, passwords, private keys and signing keys.
- Real personal data, and any data the project handles on behalf of others. Fixtures are synthetic.
- Build output and local working files. [.gitignore](.gitignore) is the first line of defence, and the pull-request review is the second.

## What the template itself does

- The docs checker and the hooks read files and run `git`. They make no network calls and send nothing anywhere.
- The Claude Code guard hook refuses force pushes, pushes to `main`, `--no-verify` and `git add -f`. It is a guardrail, not a security boundary: a determined command can get round it.
