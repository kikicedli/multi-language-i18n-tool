# Multi-Language i18n Tool

Extract translatable strings, manage translations, auto-translate via AI.

## Features

- **String extraction** — from Python, JS, TS, HTML files
- **AI translation** — auto-translate using any OpenAI-compatible API
- **Coverage tracking** — see translation progress per language
- **Multiple formats** — JSON and CSV export

## Usage

```bash
# Extract strings from source
python3 i18n_tool.py extract ./src -o strings.json

# Auto-translate to Spanish
python3 i18n_tool.py translate strings.json --lang es

# Check coverage
python3 i18n_tool.py status strings.json --locale-dir locales
```

## Setup

```bash
export AI_API_URL="https://api.xiaomimimo.com/v1"
export AI_API_KEY="your-key"
```

## Project Structure

```
multi-language-i18n-tool/
├── i18n_tool.py   ← Main CLI
├── README.md
└── index.html
```
