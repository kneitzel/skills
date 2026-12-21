# How I get documentation with a code change

In my Java workspace I can ask the agent for a change in plain language.

> Keep the column names in CSV exports even when the result is empty.

I expect a ticket, a test for the empty export, an updated explanation for
users and a review that links them. I don’t have to ask for a second pass
to write the documentation. The instruction in **AGENTS.md** makes those
steps part of the task. The plugin supplies the commands and the agent
writes the prose, checks the assertions and explains what remains uncertain.

## What I put in the workspace

My workspace contains independent Git checkouts. I keep tickets and reviews
in the parent workspace and the current product chapters next to each
project’s code. For a single repository, use its root for both.

| File to adapt | Where it goes | What it controls |
| --- | --- | --- |
| [Agent instructions](AGENTS.example.md) | Merge into the root `AGENTS.md` | When to start the journal, update chapters and verify results, including requests without a ticket number |
| [Markdown tracker](docs/agents/issue-tracker.md) | `docs/agents/issue-tracker.md` | How the agent finds an existing ticket, records decisions and hands back the review |
| [My review settings](docs/agents/documentation/workspace.toml) | `docs/agents/documentation/workspace.toml` | Baseline mode, report layout, traceability, test gaps and optional Java analysis |

Keep existing instructions for project-specific builds, domain language,
triage and approval. If you use another tracker, keep the same handoff and
adapt the ticket paths and status fields. Make sure a session started in a
child checkout can read the parent instructions, or start it at the workspace
root as I do.

## Enable Documentation in one workspace

I use both [Matt Pocock Skills](https://github.com/mattpocock/skills) and
[Konrad Neitzel Skills](../../README.md). Install Matt’s collection following
its setup guide. For a fresh Codex plugin installation, add
`mattpocock/skills` with `codex plugin marketplace add mattpocock/skills`,
then run `codex plugin add mattpocock-skills@mattpocock`. Skip this step if
you already use editable copies. Run `setup-matt-pocock-skills` and point
the tracker at the same Markdown files.

For larger changes I use `to-spec` and `to-tickets` to divide the work.
The Documentation skills follow the same ticket through implementation and
review. For a small fix the acceptance criteria can live in the ticket itself.

My Mac uses Python 3.14 in this workspace, Git and Pandoc 3. The plugin needs
Python 3.11 or later. Check `python3 --version` in the agent’s shell as well
as the terminal. I use a local `.python-version` containing `3.14` and a zsh
directory hook that puts Homebrew’s `python@3.14/libexec/bin` first here
and restores the previous search path when I leave.

In a trusted workspace, check `codex plugin marketplace list` first. For a
new installation, add the catalog once and install all six skills together.

```sh
codex plugin marketplace add kneitzel/skills
codex plugin add documentation@kneitzel --json
```

I keep the marketplace registration in my user configuration. To enable the
plugin only here, I move just the newly added section from `~/.codex/config.toml`
to the workspace’s local `.codex/config.toml`. I keep Matt’s skills available
across projects. You can apply the same local choice to the
`mattpocock-skills@mattpocock` plugin. Preserve any existing shared setup.

```toml
[plugins."documentation@kneitzel"]
enabled = true
```

Start a fresh session in the workspace. Check that the engineering skills
and each of the six `documentation:` names in the [agent instructions](AGENTS.example.md)
appear once. If you only see the plugin, check the client’s skill discovery
and the scope of the engineering skills.

## Check the settings

I keep the verified `installedPath` from the installation result in an ignored
`.env.documentation` file for my workspace’s `scripts/documentation` launcher.
That launcher belongs to my workspace. You can run the same check directly
from your workspace root. Replace the path with your installation directory
and replace `.` with a child checkout if applicable.

```sh
export DOCUMENTATION_PLUGIN_ROOT="/absolute/path/from/installedPath"
python3 -I "$DOCUMENTATION_PLUGIN_ROOT/scripts/suite.py" settings --repo .
```

Look for `workspace.baseline.mode` in the JSON. My baseline mode C lets the
agent work through an agreed plan and flag unanswered decisions. Presentation
C controls expandable reports independently. I use hybrid traceability and
ask for proposed tests when evidence is missing. The [Java measurements](../../plugins/documentation/references/java.md)
need additional tools. Project-specific language, source index and editions
belong in `docs/handbooks/documentation.toml` in each checkout. See the
[settings and command guide](../../plugins/documentation/references/commands.md#settings).

## Try a request without naming a skill

Use the CSV request above in a disposable project with an export function.
Check the result at three points.

1. **Before editing** the agent starts a journal against the original revision.
   The ticket gives the rule `EXP-01` and the expected header for an empty export.
2. **During implementation** the agent records a failing check, the fix and
   the passing check. The user guide explains that an empty export still
   contains column names. The verification row links to the assertion.
3. **At handoff** the review links the ticket and chapter. An assertion that
   the output equals `"name\n"` proves the header for this case. It cannot
   establish the byte encoding of a non-ASCII name. Keep that gap visible.

For reproducible output, run the [CSV walkthrough](../documentation/README.md).
It exercises all six commands with synthetic data. Comparing the agent’s
handoff to those reports lets you check whether your instructions worked too.
