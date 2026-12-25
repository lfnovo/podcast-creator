---
id: D-008
title: "No table of what each model supports"
status: active
refines: [D-004]
---

# D-008: No table of what each model supports

## Context

Models differ in how much they can write and in which output formats they accept, and that changes every month ([#46](https://github.com/lfnovo/podcast-creator/pull/46)).

## Decision

The library keeps no table of limits or capabilities per model. It uses one default that fits its default models, lets the caller change it, and reacts to what the provider answers.

## Alternatives considered

- **Adjust the limit per model.** It has to be updated for every release of every provider, and is wrong in silence until then.

## Consequences

- A model with a smaller limit needs the option set by the user, and the documentation says how.
- The automatic change of output format happens because the provider rejected the first one, not because of the name of the model.
