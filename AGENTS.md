# Podcast Creator

Turns text into a finished podcast episode with one call: outline, dialogue, voices, one MP3. An episode costs minutes and paid calls, so **a run either delivers the whole episode or says clearly why not**.

- What your change reaches: @ARCHITECTURE.md
- How to start and how to open a PR: @CONTRIBUTING.md
- Why it is this way: @decisions/INDEX.md. Open the files that touch your change; `features.json` maps features to them. An active decision wins over any other document. If your change contradicts one, stop and ask.
- What blocks a merge: `REVIEW.md`.

## Commands

```bash
uv sync --all-extras && make test   # the gate: offline, no credentials
uv run ruff check .
make package-check                  # after touching dependencies, resources or packaging
```

`make lint` (mypy) reports old errors and does not block; do not add new ones. The code is not formatted with `ruff format`: do not reformat files you did not change.

Never generate a real episode without asking: it calls paid APIs. Tests replace the providers.

## A change is done when
<!-- shared: kept current by the oss-maintainer `setup` skill; delete both markers to make this text yours -->

- Every place with the same pattern is fixed. Search the code; a list in the issue may be incomplete.
- Its tests fail without it, and cover `None`, empty, `0`, `False`, malformed data and the limits.
- No input or data is dropped silently.
- Claims about an external API, yours or a reviewer's, link to its official docs.
- `docs/` and `CHANGELOG.md` match what the user will notice.
- You read the whole diff again after the last fix.

An old bug found on the way: fix it here if it is small and of the same kind, otherwise open an issue.
<!-- /shared -->

## A new option is also done when

- It is an argument of `create_podcast()` and a field of the episode profile, and an explicit `0`, `{}` or `False` survives both ([D-004](decisions/D-004-explicit-value-wins.md)).
- It is validated before the first paid call ([D-003](decisions/D-003-validate-before-paying.md)), and again in the step that uses it.
- A run that uses `podcast_graph` directly still works without it.
- The README explains it, and the PR says whether the web interface offers it.

A change to a prompt or to the format of the dialogue follows [What your change reaches](ARCHITECTURE.md#what-your-change-reaches): users keep copies of the prompts.

Release and triage follow `.maintainer/`.
