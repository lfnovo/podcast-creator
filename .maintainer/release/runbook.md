# Release runbook

What a release needs that `profile.toml` cannot say. The commands, the gates and the distribution trigger are in the profile; the steps are in the plugin's `release` skill.

- **Version.** A change of default that alters the episode, such as the model or the pause between turns, is at least minor. So is a new variable in a prompt.
- **Package gate.** `make package-check` proves the library and the command line, without calling a provider. It needs the network to install the dependencies. It does not open the web interface and does not install the `ui` extra.
- **Checked by hand by the maintainer:** a short episode with real providers, listened to until the end, and the web interface opened from the installed wheel. The episode calls paid APIs: agree on the providers and the cost before each run.
- **Publish.** Two paths, and **both publish to PyPI**: the "Create Tag" workflow, with `yes` in the confirmation, and a pushed `v*` tag, which is what `make tag` does. Neither creates the GitHub release. `create-tag.yml` calls `publish.yml` directly, because a tag pushed by a workflow's own token starts nothing.
- **If the publish job fails**, use "Re-run failed jobs". It repeats only the publication. Running the whole "Create Tag" workflow again stops, because the tag already exists.
- **Verify.** The workflow builds the package again, so the files on PyPI are not the ones the gate tested. Install the published version in an empty folder, repeat the checks of the gate, and create the GitHub release on the existing tag.
