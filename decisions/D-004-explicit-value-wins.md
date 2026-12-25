---
id: D-004
title: "An explicit value wins, even when it is empty or zero"
status: active
refines: [D-002]
---

# D-004: An explicit value wins, even when it is empty or zero

## Context

A setting can come from the call, from the episode or speaker profile, from the environment, or from the library. Treating `{}` or `0` as "not given" replaced what the user had chosen ([#26](https://github.com/lfnovo/podcast-creator/pull/26)).

## Decision

The most specific source wins: the argument of the call, then the profile, then the environment where the setting has a variable, then the default of the library. Only `None` means "not given". Any other value, `0`, `{}` and `False` included, is used or rejected with an error, never replaced.

## Alternatives considered

- **Treat every empty value as missing.** Shorter code, and no way to switch something off.

## Consequences

- `0` silence between turns and an empty options table are real choices.
- An option the user sets is not adjusted by an automatic fallback.
