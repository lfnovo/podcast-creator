---
id: D-002
title: "A failure raises; it never looks like a result"
status: active
---

# D-002: A failure raises; it never looks like a result

## Context

An episode takes minutes and paid calls. Combining audio once returned a text that started with `ERROR:`, and the caller received it as the path of the finished episode ([#44](https://github.com/lfnovo/podcast-creator/issues/44)).

## Decision

When a step cannot produce what it promises, it raises an error that says what failed. It does not return an error as a value, an empty result, a default in place of what the caller configured, or a partial file under the final name. An episode that already existed stays as it was.

## Alternatives considered

- **Return a status with the result.** Every caller has to remember to check it, and the ones that forget treat a failure as an episode.

## Consequences

- Work left behind by a failed run is never mistaken for a finished one.
- Continuing with less than was asked needs a decision of its own, and a warning in the log.
