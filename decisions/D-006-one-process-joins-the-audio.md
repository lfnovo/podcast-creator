---
id: D-006
title: "One ffmpeg process joins the audio, from the decoded sound"
status: active
---

# D-006: One ffmpeg process joins the audio, from the decoded sound

## Context

Joining used to open one process per clip, which failed on long episodes in hosts with process limits ([#42](https://github.com/lfnovo/podcast-creator/issues/42)). Voice services also write wrong durations in the MP3 header, and joining the files without decoding them cut speech ([#41](https://github.com/lfnovo/podcast-creator/issues/41)).

## Decision

The number of processes does not grow with the number of clips, and each clip is decoded to its real end. Durations declared in a file are never trusted.

## Alternatives considered

- **Copy the streams without decoding** ([#36](https://github.com/lfnovo/podcast-creator/pull/36)). Faster, and it still fails with the timestamps that some voice services produce.
- **A library that opens each clip.** This is what ran out of processes.

## Consequences

- Clips with different sample rates or channels can be joined.
- The combined file is encoded again, which costs time and is accepted.
