#!/usr/bin/env python3
"""
Multi-Language i18n Tool — Extract strings, manage translations, auto-translate via AI.
"""
import os, sys, re, json, argparse, requests
from pathlib import Path
from collections import defaultdict

EXTRACTORS = {
    ".py": [r'_\("([^"]+)"\)', r"_\('([^']+)'\)", r'gettext\("([^"]+)"\)'],
    ".js": [r'(?:t|i18n)\("([^"]+)"\)', r"(?:t|i18n)\('([^']+)'\)"],
    ".ts": [r'(?:t|i18n)\("([^"]+)"\)', r"(?:t|i18n)\('([^']+)'\)"],
    ".html": [r'\{\{\s*"([^"]+)"\s*\|\s*translate\s*\}\}', r'i18n-key="([^"]+)"'],
}

def extract_strings(directory, extensions=None):
    """Extract translatable strings from source files."""
    strings = defaultdict(list)
    path = Path(directory)
    
    for filepath in path.rglob("*"):
        ext = filepath.suffix
        if extensions and ext not in extensions:
            continue
        if ext not in EXTRACTORS:
            continue
        
        try:
            content = filepath.read_text(encoding="utf-8", errors="replace")
            for pattern in EXTRACTORS[ext]:
                matches = re.findall(pattern, content)
                for match in matches:
                    rel_path = str(filepath.relative_to(path))
                    strings[match].append(rel_path)
        except:
            pass
    
    return dict(strings)

def load_translations(locale_dir):
    """Load existing translation files."""
    translations = {}
    path = Path(locale_dir)
    if not path.exists():
        return translations
    
    for f in path.glob("*.json"):
        lang = f.stem
        translations[lang] = json.loads(f.read_text(encoding="utf-8"))
    
    return translations

def find_missing(strings, translations, target_lang):
    """Find strings not yet translated."""
    existing = translations.get(target_lang, {})
    return [s for s in strings if s not in existing or not existing[s]]

def auto_translate(strings, target_lang, api_url=None, api_key=None, model=None):
    """Translate strings using AI API."""
    api_url = api_url or os.environ.get("AI_API_URL")
    api_key = api_key or os.environ.get("AI_API_KEY")
    model = model or os.environ.get("AI_MODEL", "gpt-4o-mini")
    
    if not api_url or not api_key:
        sys.exit("Set AI_API_URL and AI_API_KEY for auto-translation")
    
    batch_size = 20
    translated = {}
    
    for i in range(0, len(strings), batch_size):
        batch = strings[i:i+batch_size]
        prompt = f"Translate these UI strings to {target_lang}. Return JSON object mapping original to translation. Keep it natural and concise.\n\n"
        prompt += json.dumps(batch, ensure_ascii=False)
        
        resp = requests.post(f"{api_url}/chat/completions", headers={
            "Authorization": f"Bearer {api_key}", "Content-Type": "application/json"
        }, json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        }, timeout=30)
        
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"]
            try:
                result = json.loads(content.strip().strip("```json").strip("```"))
                translated.update(result)
            except:
                pass
    
    return translated

def export_translations(translations, output_dir, format="json"):
    """Export translations to files."""
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    
    for lang, strings in translations.items():
        if format == "json":
            (path / f"{lang}.json").write_text(json.dumps(strings, indent=2, ensure_ascii=False))
        elif format == "csv":
            lines = ["key,translation"]
            for k, v in strings.items():
                lines.append(f'"{k}","{v}"')
            (path / f"{lang}.csv").write_text("\n".join(lines))
    
    print(f"✅ Exported {len(translations)} languages to {output_dir}/")

def main():
    parser = argparse.ArgumentParser(description="Multi-Language i18n Tool")
    sub = parser.add_subparsers(dest="command")
    
    ext = sub.add_parser("extract", help="Extract strings from source")
    ext.add_argument("directory", help="Source directory")
    ext.add_argument("-o", "--output", default="strings.json", help="Output file")
    
    tr = sub.add_parser("translate", help="Auto-translate missing strings")
    tr.add_argument("strings", help="Strings JSON file")
    tr.add_argument("-l", "--lang", required=True, help="Target language")
    tr.add_argument("--locale-dir", default="locales", help="Locale directory")
    
    status = sub.add_parser("status", help="Translation coverage status")
    status.add_argument("strings", help="Strings JSON file")
    status.add_argument("--locale-dir", default="locales", help="Locale directory")
    
    args = parser.parse_args()
    
    if args.command == "extract":
        strings = extract_strings(args.directory)
        Path(args.output).write_text(json.dumps(strings, indent=2, ensure_ascii=False))
        print(f"✅ Extracted {len(strings)} strings → {args.output}")
    
    elif args.command == "translate":
        strings = list(json.loads(Path(args.strings).read_text()).keys())
        translations = load_translations(args.locale_dir)
        missing = find_missing(strings, translations, args.lang)
        
        if not missing:
            print(f"✅ {args.lang}: fully translated!")
            return
        
        print(f"Translating {len(missing)} strings to {args.lang}...")
        result = auto_translate(missing, args.lang)
        
        existing = translations.get(args.lang, {})
        existing.update(result)
        translations[args.lang] = existing
        export_translations({args.lang: existing}, args.locale_dir)
    
    elif args.command == "status":
        strings = list(json.loads(Path(args.strings).read_text()).keys())
        translations = load_translations(args.locale_dir)
        total = len(strings)
        
        print(f"\n📊 Translation Status ({total} strings)\n")
        for lang, trans in sorted(translations.items()):
            done = sum(1 for s in strings if s in trans and trans[s])
            pct = (done / total * 100) if total else 0
            bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
            print(f"  {lang:<6} {bar} {pct:.0f}% ({done}/{total})")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
