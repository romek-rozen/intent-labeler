# AGENTS.md

Instructions for humans and coding agents working on this repository. `CLAUDE.md` is a symlink to this file.

## What this is

A small, dependency-free Python package (API layer optional) that labels search intent from a SERP or a
page set and recommends a content form. Read [README.md](README.md) for usage and
[docs/METHOD.md](docs/METHOD.md) for the method before changing behaviour.

## The one rule

**The model groups, the code counts.** The LLM returns only IDs, labels and free text. Every number -
share, rank, percentile, length, traffic share - and every decision derived from numbers (which intent
dominates) is made in `features/metrics` or `features/form_decision`. Never ask the model for a number, and never let a model-provided number reach
the output. `test_payload_contains_no_numbers_for_the_model_to_copy` guards the input side.

## Layout (feature-based)

```
src/intent_labeler/
  core/            shared plumbing only: types, config, LLM transport. Knows no feature.
  features/
    serp_source/     keyword -> Snapshot (DataForSEO; priority queue by default, `queue` selects it)
    page_source/     URLs/HTML -> Results (fetch, trafilatura/stdlib text, digest, element inventory, thin)
    traffic/         etv per URL (DataForSEO); unknown stays None
    search_volume/   keyword volume, CPC, monthly history, seasonality (DataForSEO Labs)
    intent_labeling/ the only semantic step: prompt, contract validation, LLM call
    metrics/         arithmetic on result IDs
    form_decision/   dominant intent (by code), reference length, genre, warnings
    report/          HTML (inline SVG charts), Markdown
  pipeline.py      orchestration only - one call per feature
  cli.py, api/     thin entry points over pipeline.analyze
```

Rules:

0. **Every feature directory has a `README.md`**: purpose, public API, inputs/outputs, rules with the
   reason (and measurement) behind each, tests. Change it in the same commit as the code. A new feature
   without a README is not done. `test_every_feature_has_a_readme` enforces it.
1. A feature imports from `core` and, when it must, from another feature's public `__init__`. Never
   reach into another feature's private modules. `core` never imports a feature.
2. New input source (e.g. Crawl4AI, a sitemap, GSC) = a new feature or a new module inside
   `page_source`/`serp_source` returning `Snapshot`/`Result`. Do not add branches to `pipeline.py`.
3. New output format = a module in `features/report`.
4. Prompts live only in `features/intent_labeling/prompts/*.md`. No prompt text in Python. Input goes in
   through the `{{INPUT_JSON}}` placeholder (plain `str.replace`, not `str.format`).
5. No model names in code. The model comes from `INTENT_LLM_MODEL`.
6. The core package has zero runtime dependencies. Anything heavier goes behind an optional extra.
7. Unknown is not zero: a page that was not fetched, a thin page, or missing traffic is excluded from the
   denominator, never counted as 0.
8. No closed lists for semantics. Intents, forms and genres are named freely by the model; do not add
   an enum or a keyword classifier to "normalise" them. That approach was tried and removed.
9. A result never disappears. Failed fetches keep `fetch_status`; unplaced results go to the explicit
   `unassigned` intent.

## Website

`site/` is the GitHub Pages site (see `site/README.md`). The playground in `site/app.js` mirrors the
contract and the coverage/share rules in JavaScript - when you change those in Python, change them
there too. Never put an API key in the site. Keep text contrast at WCAG AA (4.5:1) and do not use
one-sided accent bars on boxes.

Public playground results are sent to an n8n webhook (`COLLECT_URL` in `site/app.js`) that validates them and stores them in the data table `intent_labeler_contributions`;
see `site/README.md`. The webhook accepts only the site's origin and has two bot traps (honeypot field,
minimum time). If you change the record shape in `publicRecord()` in `site/app.js`, change the n8n
validation too.

`community/` still accepts results as pull requests; `tests/test_community.py` validates them (shape,
known result IDs, no secrets). Neither route is shown on the site (`SHOW_COMMUNITY = False`) until
there is moderation. Review content before merging; never edit a contributor's numbers.

## n8n template

`n8n-template/` holds two n8n workflow exports: a Google Sheets batch (official Sheets nodes) and a
webhook with two lanes (verified DataForSEO nodes, also on n8n Cloud, vs HTTP Request). Their
Code nodes re-implement the counting rules in JavaScript (like `site/app.js`); keep all three in step
with `features/metrics` and `features/form_decision`. The live copies are on the maintainer's n8n instance; its
address and the workflow IDs are read from `.env` (`N8N_*`, see `.env.example`), never written in the repository. Run
`scripts/export_n8n_template.py` after editing (credentials stripped). DataForSEO returns traffic
targets lowercased: match URLs case-insensitively everywhere.

The live workflows are kept as clean templates: inactive, with `PASTE_YOUR_GOOGLE_SHEET_URL_HERE` in
Config. Test in a duplicate, never save a real sheet URL into them. The DataForSEO nodes must be
1.7.1 or newer (restart n8n after updating: the old node stays in memory and silently drops new
parameters). The Sheets template is also published in the n8n template library; a change to the live
workflow does not reach it until the maintainer resubmits the exported JSON.

Sticky notes follow the n8n template guidelines (a submission was rejected over them): one yellow
overview note (`How it works`, `Setup steps` as `- [ ]`, `Customization`), and white notes (colour 7)
with a short `##` title that each fully contain their nodes. No note overlaps another and no node sits
outside a note.

## DataForSEO

The Google SERP request exists in four places: `features/serp_source/dataforseo.py`, `site/app.js`
(`serpTask`), and the SERP nodes of both n8n templates. Change them together.

- Results are bought through the priority queue (task post, then polling), not live mode. Measured
  2026-12-28: priority 117 s and $0.0024, standard 331 s and $0.0012, live 103 s and $0.004.
- Every request sets `resolve_goto_urls`: Google returns results as `google.com/goto?url=...` and
  without it no page can be fetched. Google's `srsltid` parameter is stripped from result URLs.
- The API changes without notice. Before changing a request, read the endpoint's page (index:
  https://docs.dataforseo.com/v3/llms.txt, every page also as `.md`) and measure with a real call;
  write the measurement and its date into the feature README. Live calls cost money: say how much.

## Agent skill

`skills/intent-labeler/` teaches agents to *use* the tool (this file is about *developing* it). It
follows the open Agent Skills format (`SKILL.md` with `name` and `description`), so one directory
serves Claude Code, Codex and others. `.claude/skills/intent-labeler` and `.agents/skills/intent-labeler`
(Codex) are symlinks to it, so both find it in a clone; `npx skills add romek-rozen/intent-labeler`
installs it elsewhere. `agents/openai.yaml` is Codex-only display metadata.

- The skill installs the CLI from PyPI, so a flag it names must exist in the released version.
- `env.example` in the skill is `.env.example` without the maintainer-only `N8N_*` section.
- When you change CLI flags, warning codes, environment variables or the shape of `analysis.json`,
  update the skill too. `tests/test_skill.py` checks all but the shape.

## Releasing

1. Move the `Unreleased` entries in `CHANGELOG.md` under `## X.Y.Z - date`; set the version in
   `pyproject.toml` and `src/intent_labeler/__init__.py`.
2. Push, then publish a GitHub release tagged `vX.Y.Z`. `.github/workflows/publish.yml` runs the
   tests, checks that the tag matches the version and uploads to PyPI (Trusted Publishing, no token).

A version number cannot be reused on PyPI. The README's relative links are made absolute in the
package metadata (`hatch-fancy-pypi-readme` in `pyproject.toml`), so keep them relative in the file.

## Changing behaviour

- Wrong interpretation by the model -> change the prompt, not the code.
- Wrong format, cache or transport -> change the contract or `core/llm.py`.
- Every contract bug gets an offline test (use the `fake_chat` fixture; no network in tests).
- Update the relevant doc in the same change: README (usage), MANUAL.md (user manual), docs/METHOD.md (method),
  docs/ARCHITECTURE.md (layout), docs/API.md (endpoints), CHANGELOG.md.
- Docstrings say **why**, with a measurement when one exists (see `page_source/fetch.py: THIN_WORDS`).
- Keep changes small and focused; one feature per change where possible.

## Commands

```bash
pip install -e '.[dev,api,extract]'
pytest -q
python scripts/build_examples.py     # after touching report/ or the example data
python scripts/run_examples.py       # live examples (needs LLM + DataForSEO, costs cents)
python scripts/export_n8n_template.py   # after editing the live n8n workflows (needs N8N_* in .env)
python -m build                      # wheel and source archive, as the release workflow builds them
```

## Language

Everything in this repository - code, comments, docs, prompts, commit messages - is in English.
Reports are written in the language passed as `--language`.
