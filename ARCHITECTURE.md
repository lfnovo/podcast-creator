# Architecture

How the pieces fit today, and what a change in one reaches. The reasons are in [`decisions/`](decisions/), one rule per file; an active decision wins over this page. Where the code does not follow a rule yet, an open issue labelled `bug` says so.

## The path of an episode

```
create_podcast()          resolves options, validates, loads the speakers
  -> outline              one model call
  -> transcript           one model call per segment, each one sees the dialogue so far
  -> audio clips          one voice call per turn, in batches, one file each in clips/
  -> combined audio       one ffmpeg process joins every clip, after one that reads the format
  -> outline.json, transcript.json, audio/<episode>.mp3
```

The steps are a LangGraph graph and share one state. What the episode is about travels in the state: content, briefing, segments, language, results, and the speaker profile, which carries the voice provider, its model and its options. The text models, their options, the retries and the pause between turns travel in LangGraph's `configurable`.

**There are two ways in.** `create_podcast()` is the usual one. `podcast_graph` is public too, and who calls it skips `create_podcast()` itself: its defaults, its profiles and its validation. So a step reads a new key with a fallback, and never assumes that someone checked it. A setting that has to be rejected before the first paid call is checked by `validate_run_settings()`, which `create_podcast()` and the first step both call: a setting that a later step reads goes there as well as in that step.

**The clips folder is the input of the last step**, which joins every MP3 in it by name. A clip left there by another run ends up in the episode.

## Options

| Subject | Rule |
|---|---|
| Order | Argument, profile, environment, default. Only `None` means "not given" ([D-004](decisions/D-004-explicit-value-wins.md)) |
| Options of a model or voice | Go to Esperanto as they are ([D-001](decisions/D-001-providers-through-esperanto.md)). For a voice, the table of the speaker replaces the one of the profile, it is not merged |
| Environment | Only retries and batch size. Keys and proxies belong to Esperanto |

## Prompts and profiles

They are found in this order: `configure()`, working directory, package ([D-005](decisions/D-005-resources-customised-without-forking.md)). Prompts, speakers and episodes each have their own loader, so a change in the order is made three times.

`podcast-creator init` copies the package's files to the working directory. A run started in a folder with those names uses them and not the package's. If an edit in `src/podcast_creator/resources/` seems to have no effect, look there first.

`configure()` changes the whole process: two episodes generated at the same time share it.

## The model's answer

A model may return a plain text, a list of parts, a block of thinking (even unclosed) or an endpoint's refusal of the format. The answer always passes through the same three steps: join the text, remove the thinking, read it with the schema. The outline and the transcript share the first two, in `_ask_for_text()`, which also raises when no text is left or when the model stopped at a token limit. That is checked before the reading, because LangChain's parser completes unfinished JSON and would accept a cut answer. The client of some providers raises an empty or cut answer as an error of its own, so that function looks for the answer there too.

The model is asked for JSON with a schema. If the endpoint says it does not support the schema, and the caller did not set `structured`, the same call is made once in generic JSON mode, and that model stays in it for the rest of the run. The answer is validated in both.

## Errors and retries

Whether an error is repeated is decided in one place, for text and voice ([D-009](decisions/D-009-retry-what-can-succeed.md)). It looks at the type of the error and at its HTTP status. Two things are easy to miss: an exception that inherits from `ValueError` counts as a programming error unless it is checked before that list, as LangChain's `OutputParserException` is, and Esperanto's voice providers raise `RuntimeError` without the status.

## What your change reaches

- **The arguments and the exported names**, which other programs use. [Open Notebook](https://github.com/lfnovo/open-notebook) builds on them.
- **Prompts already copied by users.** A variable that a prompt receives is public: removing or renaming it breaks files we cannot see. The new prompt and the new schema also have to accept what the old prompt produces.
- **Profiles saved by users.** A new field needs a default.
- **`outline.json` and `transcript.json`**, which the web interface reads back.
- **The web interface** calls the public functions and shows only some options. It lives inside the package and is copied to a temporary folder to run, so it uses absolute imports of the package. It has no tests: open it when you change what it uses.

## Tests

Tests replace the providers and run ffmpeg for real, with the binary that comes with a dependency. `configure()` keeps its values between tests, so a test that uses it cleans up. A test about an error also proves what did not happen: no provider call, no file left behind.
