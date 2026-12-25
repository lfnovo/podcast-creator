# Reviewing a pull request

What blocks a merge, for people and bots alike. Judge by the active [decisions](decisions/INDEX.md), then [ARCHITECTURE.md](ARCHITECTURE.md), then [AGENTS.md](AGENTS.md), and name the rule in the finding. A preference with no rule behind it does not block.

## Severity
<!-- shared: kept current by the oss-maintainer `setup` skill; delete both markers to make this text yours -->

| Level | Use it for |
|---|---|
| **P1, blocks** | A bug you can demonstrate with an input and its wrong result; a broken public contract; an active decision contradicted; a leaked secret; an acceptance criterion missing without a reason |
| **P2, fix or answer** | A missing test for changed behaviour; a sibling path left out; docs that contradict the code |
| **P3, optional** | Wording, style, naming. One comment for all of them |

## Every finding

- **One comment per root cause**, listing every place it appears. If a second fix lands on the same spot, question the design instead of asking for a third patch.
- **Proof.** Give the input, the result and the expected result. A claim about an external API links to its official docs; without a link, ask a question.
- **After a fix, read the whole diff again.** "Addressed" is a claim: check it in the code.
- An old bug the PR reveals: ask for it here if it is small and of the same kind, otherwise open an issue.
- When a finding repeats across PRs, say which document or check would have prevented it.
<!-- /shared -->

## What gets missed here

- **The value that disappears.** `x or default` drops `0` and `{}`; an option validated only where it is used fails after the paid calls.
- **The other path:** outline and transcript, `create_podcast()` and `podcast_graph`, prompts, speakers and episodes, the public function and the step that calls it.
- **What a failure leaves behind:** a partial file, an old episode overwritten, a process still running after a cancellation, a state changed before the step succeeded.
- **Tests that prove nothing.** A check of the total length does not prove the order of the clips; an error raised does not prove that no call was made; two tests with the same name run as one.
- **Defaults that depend on each other.** The output limit has to fit the default model, and the README names both.
- **Claims about a provider or a model** without a link to its documentation.

## Decisions that matter most

- [D-001](decisions/D-001-providers-through-esperanto.md): no provider SDK and no branch for one provider.
- [D-002](decisions/D-002-failure-raises.md): a failure raises, and never looks like a result.
- [D-003](decisions/D-003-validate-before-paying.md): input is checked before the first paid call.
- [D-004](decisions/D-004-explicit-value-wins.md): only `None` means "not given".
- [D-006](decisions/D-006-one-process-joins-the-audio.md): one process joins the audio, from the decoded sound.
- [D-007](decisions/D-007-output-is-a-local-file.md): storage, hosting and distribution stay out.

## Changelog

A missing entry for a change users can notice is a P2. Ask for **Breaking** only when working code has to change; a fix that restores the documented behaviour is not breaking.
