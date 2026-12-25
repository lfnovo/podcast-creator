# .maintainer

How this repository is maintained, for the maintainer and for the [oss-maintainer](https://github.com/lfnovo/oss-maintainer) plugin. What anyone needs in order to contribute is in the files at the root and in [`decisions/`](../decisions/README.md).

| File | Purpose |
|---|---|
| `profile.toml` | the choices the plugin reads |
| `PROFILE.md` | scope, tone, what is never cited in public |
| `triage.md` | triage rules of this repository |
| `release/runbook.md` | what a release needs beyond the profile |
| `release/test-matrix.md` | risks checked at every release |

Everything here is committed. Commands live in the `Makefile` or `AGENTS.md` and are referenced, not copied.
