# Coverage table

The risks every release of this repository checks. Each release starts from here and adds the risks of its own changes. Use commands that exist; no secret values.

| Check | Risk | How | What proves it worked | Needs | Who, and cost | When | Mandatory |
|---|---|---|---|---|---|---|---|
| Test suite | A regression in the script, the audio, the profiles or the CLI | `make test` | No failure on the candidate commit | Nothing | Agent, free | Before the GO | yes |
| Python versions | Code that fails on a supported version | The Test workflow on the candidate | 3.10, 3.11 and 3.12 pass on that commit | GitHub | CI, free | Before the GO | yes |
| Package gate | A wheel without its prompts, profiles or web interface | `make package-check` | "package check passed", and the SHA-256 of both files | Network | Agent, free | Before the GO | yes |
| Web interface | A page that no longer opens, or an option it stopped passing | Install the wheel with the `ui` extra and run `podcast-creator ui` in an empty folder | Every page opens without an error | Network | Agent, free | Before the GO | when the interface or the public functions changed |
| Real episode | A provider or a model that changed since the last release | Generate a short episode with the `tech_discussion` profile and with one other provider | The audio has every turn of the transcript, in order, to the end | Provider keys | After an ok, paid | Before the GO | when the models, the prompts or Esperanto changed |
| Published package | What users get is not what was tested | "Verify" in the runbook | The checks of the gate pass with the version from PyPI | Network | Agent, free | After publishing | yes |

**The question this project asks at every release:** does a failure in the middle still say what happened, without leaving something that looks like an episode?
