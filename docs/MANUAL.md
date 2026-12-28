# Manual

How to use Intent Labeler, step by step. For why the method works the way it does, read
[METHOD.md](METHOD.md); for the HTTP endpoints, [API.md](API.md).

## 1. What you need

| You want to analyse | You need |
|---|---|
| Any list of pages (`--urls`) or a saved snapshot | Python 3.11+ and a language model: an [OpenRouter](https://openrouter.ai/keys) key, an OpenAI key, or a local model (Ollama) |
| A Google query (`--keyword`) | the same, plus a [DataForSEO](https://skq.pl/data4seo) account (affiliate link) |

No Python? Use the [playground](https://romek-rozen.github.io/intent-labeler/) in the browser or the
[n8n templates](../n8n-template/) instead; both follow the same method.

## 2. Install

```bash
pip install 'intent-labeler[extract]'     # [extract] adds trafilatura for better page text
intent-labeler --help
```

`uv tool install 'intent-labeler[extract]'` and `pipx install 'intent-labeler[extract]'` work too. To
run the HTTP API as well, install `intent-labeler[api,extract]`.

## 3. Configure

Settings are read from a file named `.env` **in the directory you run the command from**. Download
[`.env.example`](../.env.example), save it there as `.env` and fill it in. Environment variables
override the file.

| Variable | Needed for | Example |
|---|---|---|
| `INTENT_LLM_BASE_URL` | every run | `https://openrouter.ai/api/v1` |
| `INTENT_LLM_MODEL` | every run | `openai/gpt-6-luna` |
| `INTENT_LLM_API_KEY` | every run, except local models | your key |
| `DATAFORSEO_USERNAME`, `DATAFORSEO_PASSWORD` | `--keyword`, traffic, search volume | API login and API password from the DataForSEO dashboard, not your account password |

Keep the other lines of `.env.example` as they are: they switch reasoning off, which is faster,
cheaper and enough for grouping ten results.

## 4. Run

```bash
# A Google query: top 10, traffic per page, search volume
intent-labeler --keyword "standing desk" --language en --location 2840 --save-snapshot --out out/standing-desk

# Your own list of pages, one URL per line (competitors, a site section, a client's list)
intent-labeler --urls pages.txt --language en --out out/competitors

# A saved snapshot again: no new Google request
intent-labeler --snapshot out/standing-desk/snapshot.json --out out/standing-desk-rerun
```

| Option | What it does | Default |
|---|---|---|
| `--keyword`, `--urls`, `--snapshot` | the input; exactly one is required | - |
| `--language` | language of the query and of the report | `en` |
| `--location` | DataForSEO location code: 2840 US, 2826 UK, 2616 Poland, 2276 Germany, 2250 France, 2380 Italy | `2840` |
| `--serp-queue` | how the Google results are bought, see below | `priority` |
| `--depth` | how many organic results to analyse | `10` |
| `--traffic` | traffic estimate per page: `auto`, `on`, `off` | `auto` = on with `--keyword` |
| `--volume` | search volume and seasonality: `auto`, `on`, `off` | `auto` = on with `--keyword` |
| `--brief` | a sentence about the page you plan; context for the model, it never changes which intents are reported | empty |
| `--no-fetch` | do not download the pages (intents from titles and snippets only, no lengths) | off |
| `--save-snapshot` | also write `snapshot.json`, so the run can be repeated without paying for Google again | off |
| `--out` | output directory; a second run into the same one overwrites the first | `out` |

Set `--location` together with `--language`: the default is the United States in English.

### Choosing the queue

The result is the same in all three; only the wait and the price differ. Measured 2026-12-28 on one
US query:

| `--serp-queue` | Wait | Price of the Google results | Use it when |
|---|---|---|---|
| `priority` | about 2 minutes | $0.0024 | you are waiting for the answer |
| `standard` | 5 minutes on average, sometimes much longer | $0.0012 | you have a list of keywords or no hurry |
| `live` | about 2 minutes | $0.004 | never, unless you have a reason: it is no faster than `priority` |

## 5. What a run costs

A full `--keyword` run costs about $0.03 and takes about 3 minutes. Measured 2026-12-28:

| Step | Cost |
|---|---|
| Google top 10 (`priority`) | $0.0024 |
| Traffic per page | $0.013 |
| Search volume and 8 years of history | $0.012 |
| The model (`openai/gpt-6-luna` on OpenRouter) | about $0.001 |
| Reading the pages | free: the CLI downloads them itself |

`--traffic off --volume off` brings a run down to about $0.0035. The CLI prints what DataForSEO
actually charged. `--urls` and `--snapshot` cost only the model.

## 6. Read the result

Every run writes three files to `--out`:

| File | For |
|---|---|
| `report.html` | reading: charts, tables, light and dark mode, one self-contained file |
| `report.md` | pasting into a brief or a ticket |
| `analysis.json` | the same data for scripts; every number in the reports comes from here |

What to look at, in this order:

1. **Dominant intent and its form.** What most results are for, and how they answer it ("shop
   category listing", "step-by-step recipe"). This is the page to build.
2. **Does an article fit?** If the report says the results do not want an article, do not write one:
   the query is served by a tool, a listing or a product page.
3. **The other intents.** Each has three numbers:
   - *coverage*: how many results address it. A page can address several, so these can add up to more than 100%.
   - *share of results*: how the results divide between intents. Adds up to 100%.
   - *share of traffic*: the same by estimated traffic. Empty means unknown, not zero.
4. **Reference length.** p25, median and p75 of the pages that serve the dominant intent, in words
   and characters. It describes what ranks now; it is not a target that makes a page rank. When the
   report gives no length, it says why (too few readable pages, or lengths too far apart) - there is
   no honest number, so do not make one up.
5. **Elements, themes and questions.** What the ranking pages contain (tables, lists, video, FAQ),
   the topics they cover and the questions searchers ask.
6. **Warnings.**

| Warning | Meaning | What to do |
|---|---|---|
| `mixed_serp` | no intent holds 40% of the results | serve several intents on one page, or pick a more specific query |
| `consider_separate_pages` | three or more intents hold at least 15% each | plan separate pages |
| `traffic_disagrees` | most results serve one intent, most traffic goes to another | decide which one you are after |
| `wide_length_band` | the lengths are far apart | ignore the median, look at the pages one by one |
| `serp_does_not_want_an_article` | the main intent is not served by articles | build the form the results use |
| `unassigned_results` | the model did not place some results | read those results yourself |

Pages that could not be read are listed with the reason. JavaScript-only and bot-protected pages
still count for intents (the title and snippet are enough) but not for lengths.

## 7. Use it from a coding agent

The repository ships an [agent skill](../skills/): instructions that let a coding agent install the
tool, run it and explain the result without inventing numbers. You ask in plain words.

```bash
npx skills add romek-rozen/intent-labeler
```

This installs it into the current project for Claude Code, Codex and other agents that read the
[Agent Skills](https://agentskills.io) format. Then:

| Agent | How to call it |
|---|---|
| Claude Code | ask "what is the search intent of *standing desk* in the US?" or type `/intent-labeler` |
| Codex | type `$intent-labeler` and your question; Codex lists skills by name only, so name it to be sure |

The agent installs the CLI from PyPI if it is missing and creates `.env` from a template. Before the
first analysis it offers a test run and tells you what it costs. If you have no DataForSEO account it
gives you the sign-up link and says that it is an affiliate link. **You fill
in the keys yourself** - the skill tells the agent never to ask for them in the chat or print the
file. It picks the queue for you (`priority` when you are waiting, `standard` for a list) and tells
you the cost before running a list of keywords.

Manual install, without `npx`: copy [`skills/intent-labeler`](../skills/intent-labeler) to
`~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex). In a clone of this repository both
agents find the skill without installing anything.

## 8. Other ways to run it

| Way | Where |
|---|---|
| In the browser, on your own keys | [playground](https://romek-rozen.github.io/intent-labeler/) |
| A Google Sheet of keywords, or a webhook, in n8n | [n8n templates](../n8n-template/) |
| HTTP API (FastAPI, Docker) | [API.md](API.md) |
| From Python | `from intent_labeler import analyze` - see the [README](../README.md#python) |

## 9. When something goes wrong

| You see | Do this |
|---|---|
| `INTENT_LLM_MODEL is not set` | there is no `.env` in the current directory, or it is not filled in |
| `DATAFORSEO_USERNAME and DATAFORSEO_PASSWORD are required` | add them, or use `--urls` |
| `SERP task ... is still in the standard queue` | the queue is slow today; the task is paid for, so wait and try later, or use `--serp-queue priority` |
| `LLM output truncated at max_tokens` | raise `INTENT_LLM_MAX_TOKENS` |
| `LLM failed the JSON contract` | the model cannot follow the format; use another one in `INTENT_LLM_MODEL` |
| Most pages are `thin` or `error` | the sites need JavaScript or block bots; intents are still valid, lengths are not |
| No reference length | too few readable pages for the dominant intent; the report says which |
| Every result has the domain `google.com` | you are on a version before 0.5.0: `pip install -U intent-labeler` |
