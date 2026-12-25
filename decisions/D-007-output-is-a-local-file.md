---
id: D-007
title: "The output is a local file"
status: active
---

# D-007: The output is a local file

## Context

Requests arrive for storage services, hosting, publishing and distribution of episodes.

## Decision

The library turns content into an episode and writes it to a local folder. Sending it anywhere else belongs to the program that called it. Integrations with storage, hosting and distribution stay out.

## Alternatives considered

- **Optional storage backends.** Each one brings credentials, dependencies and failures that have nothing to do with making a podcast.

## Consequences

- The caller receives the path and decides what to do with the file.
