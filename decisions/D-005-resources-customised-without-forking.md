---
id: D-005
title: "Prompts and profiles are customised without touching the package"
status: active
refines: [D-002]
---

# D-005: Prompts and profiles are customised without touching the package

## Context

The prompts and the voices are what users change most. They need a way to do it that survives an upgrade.

## Decision

Prompts, speaker profiles and episode profiles are looked up in the same order: what the program configured, the files in the working directory, the ones in the package. The three kinds of resource follow the same order. The first source that exists is the one used; if it is broken, or lacks the requested profile, that is an error and not a reason to try the next.

## Alternatives considered

- **Merge the sources.** Convenient for one extra profile, but the user can no longer tell where a value came from.

## Consequences

- The command that starts a project copies the package's files to the working directory, where they take precedence.
- A file with one of those names in the working directory changes the result of every run started there, unless the program configured its own.
