# Agent skill

[`intent-labeler/SKILL.md`](intent-labeler/SKILL.md) teaches a coding agent (Claude Code or any agent that
reads the `SKILL.md` format) to set up the CLI, run an analysis and explain the result without
inventing numbers.

**In a clone of this repository** Claude Code and Codex find it on their own:
`.claude/skills/intent-labeler` and `.agents/skills/intent-labeler` are symlinks to this directory.

**In all your projects**, copy it to your personal skills:

```bash
mkdir -p ~/.claude/skills
cp -R skills/intent-labeler ~/.claude/skills/
```

or, without cloning first:

```bash
npx skills add romek-rozen/intent-labeler
```

Then ask "what is the search intent of *standing desk* in the US?" or type `/intent-labeler` in Claude
Code. In Codex type `$intent-labeler` with your question: since version 0.176 Codex lists skills by name
only, so naming the skill is the reliable way. For Codex in all projects, copy the directory to
`~/.agents/skills/`. `intent-labeler/agents/openai.yaml` holds the name and description Codex shows in
its skill picker; other agents ignore it.

The skill installs the CLI from PyPI (`intent-labeler[extract]`) when it is missing and creates `.env`
from [`intent-labeler/env.example`](intent-labeler/env.example) in the directory you work in. You fill in
the keys yourself: the same ones the [main README](../README.md#install) describes.

`tests/test_skill.py` checks that the flags, warning codes and variables named in the skill exist in the
code, and that `env.example` matches the repository's `.env.example`. Change the skill in the same commit as the CLI or the output.
