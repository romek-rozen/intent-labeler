"""Export the n8n template workflow and strip everything instance-specific.

Usage: python scripts/export_n8n_template.py
The instance and the workflows come from the environment or .env (see .env.example): N8N_BASE_URL,
N8N_API_KEY, N8N_SHEETS_WORKFLOW_ID, N8N_WEBHOOK_WORKFLOW_ID. They are instance-specific, so they
are not written in this file.
Writes every workflow in TEMPLATES to n8n-template/ with credential references reduced to generic
names (no IDs, no account names), no node IDs and no pinned data. Fails if a known personal
identifier is still in the file.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from intent_labeler.core.config import load_dotenv  # noqa: E402

TEMPLATES = {"N8N_SHEETS_WORKFLOW_ID": "intent-labeler-google-sheets.json",
             "N8N_WEBHOOK_WORKFLOW_ID": "intent-labeler-webhook.json"}
CREDENTIAL_NAMES = {"httpBasicAuth": "DataForSEO", "dataForSeoApi": "DataForSEO API", "openRouterApi": "OpenRouter",
                    "googleSheetsOAuth2Api": "Google Sheets"}
# The public, view-only template sheet is the one ID allowed in the file (users copy it).
ALLOWED_SHEET = "1jgeI2wWxi5eD2d89ztmebuPbdXxdeBEOK-HXDM6FJJE"


def export(workflow_id: str, out: Path) -> None:
    base_url = os.environ["N8N_BASE_URL"].rstrip("/")
    request = urllib.request.Request(f"{base_url}/api/v1/workflows/{workflow_id}",
                                     headers={"X-N8N-API-KEY": os.environ["N8N_API_KEY"]})
    with urllib.request.urlopen(request, timeout=60) as response:
        workflow = json.loads(response.read())
    for node in workflow["nodes"]:
        node.pop("id", None)
        node.pop("webhookId", None)
        if "credentials" in node:
            node["credentials"] = {key: {"id": "", "name": CREDENTIAL_NAMES.get(key, key)}
                                   for key in node["credentials"]}
    template = {"name": workflow["name"], "nodes": workflow["nodes"],
                "connections": workflow["connections"], "settings": {"executionOrder": "v1"},
                "pinData": {}, "meta": {"templateCredsSetupCompleted": False}}
    text = json.dumps(template, ensure_ascii=False, indent=2)
    sheets = set(re.findall(r"/d/([a-zA-Z0-9_-]{30,})", text)) - {ALLOWED_SHEET}
    if sheets or "@" in re.sub(r"https?://\S+", "", text).replace("@n8n", ""):
        raise SystemExit(f"personal identifiers left in the export: {sheets or 'an email address'}")
    out.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {len(template['nodes'])} nodes")


def main() -> None:
    load_dotenv(ROOT / ".env")
    missing = [key for key in ("N8N_BASE_URL", "N8N_API_KEY", *TEMPLATES) if not os.environ.get(key)]
    if missing:
        raise SystemExit(f"set in the environment or .env: {', '.join(missing)}")
    for variable, name in TEMPLATES.items():
        export(os.environ[variable], ROOT / "n8n-template" / name)


if __name__ == "__main__":
    main()
