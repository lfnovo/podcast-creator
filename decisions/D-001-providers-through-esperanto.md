---
id: D-001
title: "AI providers are reached only through Esperanto"
status: active
---

# D-001: AI providers are reached only through Esperanto

## Context

Users pick the language model and the voices freely, and new providers appear all the time. A provider added here, with its own SDK, would work in this library and nowhere else, and would have to be maintained twice.

## Decision

Every call to a language model or a text-to-speech service goes through Esperanto. The library names a provider and a model, and passes the options along. It adds no provider SDK and no branch for one provider. Support for a new provider starts in Esperanto.

## Alternatives considered

- **Add the provider's SDK here.** Faster for one provider ([#31](https://github.com/lfnovo/podcast-creator/pull/31)), and it splits the support for it between two projects.

## Consequences

- A provider that Esperanto adds can generate an episode here without a code change. The web interface keeps its own lists of providers and voices, so it shows a new one only after someone adds it there.
- A defect in a provider call is fixed in Esperanto. Here, at most, the minimum version changes.
