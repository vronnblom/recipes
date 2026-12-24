# Reference

Contract pages: what other code, tools or people rely on. Each one starts with a Status line. On these pages, MUST, SHOULD and MAY have their RFC 2119 meaning ([doc-style](../conventions/doc-style.md#contract-pages)). Copy [_template.md](_template.md) for a new one.

| Page | Contract | Status |
|---|---|---|
| [principles.md](principles.md) | The principles every change upholds, `P-1`… | Stable |
| [docs-check-output.md](docs-check-output.md) | The output format and exit codes of `tools/docs_check.py` | Stable |
| [recipe-format.md](recipe-format.md) | The site settings, the catalogue and the recipe file, `RF-1`… | Stable |
| [application-data.md](application-data.md) | The application's data, which the build script writes for the Android application to pack, `AD-1`… | Stable |

A breaking change to a Stable contract is a decision, so it needs an ADR. The page's Versioning section says what breaks it. Mark what is going away as Deprecated before you remove it.
