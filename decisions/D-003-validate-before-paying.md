---
id: D-003
title: "Input is checked before the first paid call"
status: active
refines: [D-002]
---

# D-003: Input is checked before the first paid call

## Context

The outline, the transcript and the voices are paid, and the audio is joined at the end. A wrong value noticed only at the end costs the whole episode ([#48](https://github.com/lfnovo/podcast-creator/pull/48)).

## Decision

Everything the caller passes or configures is validated before the first call to a provider, even when only the last step uses it. The error names the parameter and the values it accepts.

## Alternatives considered

- **Validate where the value is used.** Simpler to write, and the user pays to find a typo.

## Consequences

- A new option is validated at the entrance as well as in the step that uses it, because a caller may run the steps without the entrance.
- The test for an invalid value also proves that no call was made.
