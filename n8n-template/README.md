# Intent Labeler - n8n templates

Two templates, same method and the same Code nodes:

- [`intent-labeler-google-sheets.json`](intent-labeler-google-sheets.json) - published in the n8n library as [Label search intent from Google SERPs with DataForSEO, OpenRouter and Sheets](https://n8n.io/workflows/20213-label-search-intent-from-google-serps-with-dataforseo-openrouter-and-sheets/). Batch: keywords in a Google Sheet, built only from native nodes: verified DataForSEO nodes, a Basic LLM Chain with the OpenRouter Chat Model, and Google Sheets nodes. The chain does not report the model cost, so `cost_openrouter_usd` stays empty (about $0.001 per keyword). Described below.
- [`intent-labeler-webhook.json`](intent-labeler-webhook.json) - one keyword per request: POST to a webhook, get JSON back. Two lanes on one canvas: lane A (native: DataForSEO nodes + Basic LLM Chain, model cost unknown) with the [verified DataForSEO nodes](https://n8n.io/integrations/dataforseo/) (n8n Cloud and self-hosted, one-time install), lane B with HTTP Request nodes (nothing to install). Keep one. See [Webhook template](#webhook-template).

Requirements: an [n8n](https://skq.pl/n8n) instance (affiliate link), a [DataForSEO](https://skq.pl/data4seo) account (affiliate link) and an [OpenRouter](https://openrouter.ai/keys) key.

All templates by the author: [n8n creator page](https://n8n.io/creators/romek/).

Creator Hub descriptions: [`creator-hub-description.md`](creator-hub-description.md) (Sheets) and [`creator-hub-description-webhook.md`](creator-hub-description-webhook.md).

## Google Sheets template

The Intent Labeler method as a ready n8n workflow. Put keywords in a Google Sheet, run the workflow,
and get back for every keyword: the search intents behind Google's top 10, the form each intent
expects, share of results and traffic per intent, reference length, content form on the winning pages,
search volume with seasonality, warnings, and the cost of the run.

**The model groups, the code counts.** A low-cost model (through OpenRouter) only groups result IDs and
names intents; every number is computed in the workflow's Code nodes, with the same rules as the Python
library (`src/intent_labeler/features/metrics` and `form_decision`).

- Workflow: [`intent-labeler-google-sheets.json`](intent-labeler-google-sheets.json) - import it in n8n
  (Workflows -> Import from file).
- Template sheet: https://docs.google.com/spreadsheets/d/1jgeI2wWxi5eD2d89ztmebuPbdXxdeBEOK-HXDM6FJJE/copy
  (make a copy; it already contains three analysed example keywords).

## Flow

```mermaid
flowchart TD
    K[(Keywords tab<br/>rows with empty status)] --> L[Loop, one keyword at a time]
    L --> S[DataForSEO: Google top 10]
    S --> P{read_pages?}
    P -->|yes| R[DataForSEO: read each page<br/>words, digest, tables, lists, video]
    P -->|no| V
    R --> V{search_volume?}
    V -->|yes| SV[DataForSEO Labs: volume<br/>+ monthly history -> seasonality]
    V -->|no| T
    SV --> T{traffic?}
    T -->|yes| TR[DataForSEO Labs: traffic per URL]
    T -->|no| H
    TR --> H{has results?}
    H -->|yes| M[OpenRouter: group into intents<br/>sees no numbers]
    M --> C[Code: validate and count]
    H -->|no| W
    C --> W[Write Summary, Intents, Results<br/>mark keyword done + cost]
    W --> L
```

## Setup

1. Make a copy of the template sheet and paste its URL into **Config -> spreadsheet_url**.
2. Credentials:
   - **DataForSEO** - install the verified DataForSEO node once, then a DataForSEO API credential with your API login and API password (DataForSEO dashboard -> API access). No account yet? https://skq.pl/data4seo (affiliate link)
   - **OpenRouter** - OpenRouter credential on the "OpenRouter Chat Model" node.
   - **Google Sheets OAuth2** - on the Google Sheets nodes: "Read Keywords tab", the three "Write" nodes and "Mark keyword as done" (matched by `row_number`).
3. Add keywords to the **Keywords** tab: `keyword`, `country_code` (DataForSEO location code: 2840
   United States, 2826 United Kingdom, 2616 Poland, 2276 Germany, 2250 France, 2380 Italy) and
   `language_code` (`en`, `pl`, `de`...). Leave `status` empty.
4. Execute the workflow. Each processed row gets `status` (`done` or `error`), `processed_at` and
   `cost_usd`. Clear the status to run a keyword again. `max_keywords` in Config limits one run.

## Config

| Field | Default | Meaning |
|---|---|---|
| `spreadsheet_url` | template | your copy of the sheet |
| `model` | `openai/gpt-6-luna` | any OpenRouter model; reasoning is switched off |
| `read_pages` | true | read every page through DataForSEO content parsing |
| `search_volume` | true | volume, CPC, difficulty, seasonality |
| `traffic` | true | estimated traffic per URL |
| `max_keywords` | 10 | keywords per run |
| `system_prompt` | the library prompt | the grouping instructions; change with care |

## Cost per keyword (measured September 2026, Google results December 2026)

| Step | Price |
|---|---|
| Google top 10, priority queue (2-3 minutes) | $0.0024 |
| Read ten pages | about $0.0015 |
| Search volume and 8 years of history | about $0.012 |
| Traffic per URL | about $0.013 |
| Grouping with `openai/gpt-6-luna` | about $0.001 |
| **Full run** | **about $0.03** |

SERP and grouping only (all switches off): about $0.0035.

Google results come through DataForSEO's priority queue with `resolve_goto_urls` on: Google returns
results as `google.com/goto?url=...` redirects, and without resolving them the pages cannot be read.
It needs version 1.7.1 or newer of the DataForSEO nodes (restart n8n after updating them). In the
webhook template, lane B (HTTP Request) uses live mode with the same parameter: $0.004, about 2 minutes. The actual cost of every keyword is written to
the sheet from the services' own answers.

## Sheet columns

- **Summary** (one row per keyword): date, keyword, country_code, language_code, model, results,
  pages_read, dominant_intent, dominant_form, dominant_share, expected_genre, article_fits,
  reference_length_words, length_basis, search_volume, cpc, seasonality_index, peak_month, warnings,
  summary, cost_dataforseo_usd, cost_openrouter_usd, tokens_in, tokens_out
- **Intents** (one row per intent): date, keyword, intent, intent_type, searcher_goal, form, coverage,
  share, traffic_share, ranks, median_words, evidence
- **Results** (one row per result): date, keyword, rank, url, title, domain, intents, words,
  fetch_status, traffic_etv, tables, lists, images, videos

## Differences from the Python library

- One model attempt per keyword. Result IDs the model invents are dropped (the library sends the answer
  back for correction instead); results it leaves out go to "Unassigned results", as in the library.
- Pages are read through DataForSEO content parsing (the library fetches them itself, with trafilatura).
- Everything else - coverage, split shares, unknown traffic left out, length guards, warnings,
  seasonality - follows the same rules.

## Files

- `intent-labeler-google-sheets.json` - the workflow export (credentials are references; set your own).
- `creator-hub-description.md` - the description submitted to the n8n Creator Hub (the yellow
  sticky note in the workflow is its short form: how it works, setup steps, customization).
- `README.md` - this file.

## Updating the export

Edit the live workflow in n8n, then run `python scripts/export_n8n_template.py` (instance address, API key and workflow IDs come from `.env`, see `.env.example`). It
strips credential IDs, account names and node IDs, and refuses to write the file if a sheet ID other than
the public template or an email address is left in it.

## Webhook template

```bash
curl -X POST https://YOUR-N8N/webhook/intent-labeler-http \
  -H 'Content-Type: application/json' \
  -d '{"keyword": "standing desk", "location_name": "United States", "language_name": "English"}'
```

Lane A listens on `/webhook/intent-labeler-nodes`, lane B on `/webhook/intent-labeler-http`. Optional body fields: `model`, `read_pages`, `search_volume`, `traffic` (booleans default to true). Location and language use DataForSEO names ("Poland", "Polish").

The answer is one JSON object: `decision` (dominant intent, form, share, reference length and its basis, genre, warnings), `summary`, `demand` (volume, CPC, difficulty, seasonality), `intents`, `results` (words, fetch status, traffic, content elements, intents per URL), `serp_features`, `cost_usd` (DataForSEO, OpenRouter, total and per step, as reported by the APIs) and `tokens`.

Credentials: DataForSEO API (lane A) or HTTP Basic Auth with the DataForSEO API login and password (lane B), and OpenRouter for both. Lane A runs the model in a Basic LLM Chain (native, but no cost report and no way to switch reasoning off); lane B calls OpenRouter over HTTP with reasoning off and the usage cost in the answer.

