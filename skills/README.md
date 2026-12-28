# Agent skill

[`intent-labeler/SKILL.md`](intent-labeler/SKILL.md) teaches a coding agent (Claude Code or any agent that
reads the `SKILL.md` format) to set up the CLI, run an analysis and explain the result without
inventing numbers.

**In a clone of this repository** Claude Code finds it on its own: `.claude/skills/intent-labeler` is a
symlink to this directory.

**In all your projects**, copy it to your personal skills:

```bash
mkdir -p ~/.claude/skills
cp -R skills/intent-labeler ~/.claude/skills/
```

or, without cloning first:

```bash
npx skills add romek-rozen/intent-labeler
```

Then ask "what is the search intent of *standing desk* in the US?" or type `/intent-labeler`.

The skill installs the CLI from PyPI (`intent-labeler[extract]`) when it is missing and creates `.env`
from [`intent-labeler/env.example`](intent-labeler/env.example) in the directory you work in. You fill in
the keys yourself: the same ones the [main README](../README.md#install) describes.

`tests/test_skill.py` checks that the flags, warning codes and variables named in the skill exist in the
code, and that `env.example` matches the repository's `.env.example`. Change the skill in the same commit as the CLI or the output.
