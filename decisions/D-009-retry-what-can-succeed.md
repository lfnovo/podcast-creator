---
id: D-009
title: "A call is repeated only when repeating can work"
status: active
refines: [D-002]
---

# D-009: A call is repeated only when repeating can work

## Context

Providers fail for a moment, and models sometimes write an invalid answer. A wrong key or a model that does not exist fails every time, and repeating it only makes the user wait ([#28](https://github.com/lfnovo/podcast-creator/pull/28)).

## Decision

A provider call is repeated, a limited number of times and with growing waits, for transient failures: network, timeout, rate limit, server error, and an answer from the model that does not have the expected shape. An error in the request itself, or in the program, is raised at once. The caller can change the number of attempts.

## Alternatives considered

- **Repeat every error.** A wrong key would take minutes to be reported.

## Consequences

- Whether an error is permanent has to be known, so the status of the provider's answer must reach the check, for text and for voice.
- Reading the model's answer is part of the attempt ([#29](https://github.com/lfnovo/podcast-creator/pull/29)).
