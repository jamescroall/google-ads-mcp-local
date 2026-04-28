# Google Ads Local MCP Bundle

This is a cleaned-up local package for running your Google Ads reporting outside OpenClaw and exposing it to Claude Desktop through MCP.

## What’s included

- `google_ads_mcp_server.py` — local MCP server for Claude Desktop
- `reports.py` — reusable report functions
- `google_ads_common.py` — shared Google Ads client helpers
- `run_reports.py` — CLI runner for quick testing
- `google-ads.yaml.example` — credential template
- `requirements.txt` — Python dependencies

## What’s not included

Your live secrets are **not** bundled here.

Do **not** copy the original secret file into source control.

## Setup

1. Create a virtualenv:

```bash
cd google-ads-mcp-local
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create a real credential file from the template:

```bash
cp google-ads.yaml.example google-ads.yaml
```

Then fill in:
- developer token
- OAuth client ID
- OAuth client secret
- refresh token
- login customer ID

3. Optional environment variables:

```bash
export GOOGLE_ADS_YAML_PATH="/absolute/path/to/google-ads.yaml"
export GOOGLE_ADS_CUSTOMER_ID="7690046078"
```

## Test locally

```bash
python run_reports.py test
python run_reports.py weekly
python run_reports.py quality --campaign-name "Neurofeedback Search" --limit 20
python run_reports.py terms --limit 15
```

## Run as an MCP server

```bash
python google_ads_mcp_server.py
```

## Claude Desktop MCP config example

Add something like this to Claude Desktop’s MCP config:

```json
{
  "mcpServers": {
    "google-ads-local": {
      "command": "/absolute/path/to/google-ads-mcp-local/.venv/bin/python",
      "args": ["/absolute/path/to/google-ads-mcp-local/google_ads_mcp_server.py"],
      "env": {
        "GOOGLE_ADS_YAML_PATH": "/absolute/path/to/google-ads-mcp-local/google-ads.yaml",
        "GOOGLE_ADS_CUSTOMER_ID": "7690046078"
      }
    }
  }
}
```

## Notes

- This bundle covers the scripts we were using in practice: connection test, weekly campaign report, keyword quality pull, and recent search terms.
- I normalized them into reusable functions because the originals were a bit ad hoc—as these things tend to become when they work before they become pretty.
- If you want full parity with the old one-off diagnostic script, add more MCP tools on top of `reports.py`.
