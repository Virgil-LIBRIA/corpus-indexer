#!/usr/bin/env python3
"""
corpus_search.py — Moteur de recherche full-text du VAULT VISION.
==================================================================
Cherche dans le contenu des fichiers .docx, .md, .txt du corpus.
Extrait le contexte autour des occurrences trouvees.

Usage:
    python corpus_search.py "ether vertical"                    # recherche basique
    python corpus_search.py "torsion vectorielle" --pilier ETH  # filtrer par pilier
    python corpus_search.py "intelligence" --context 5          # 5 lignes de contexte
    python corpus_search.py "QUALITA.*QUANTA" --regex           # regex
    python corpus_search.py "intrajection" --top 5              # top 5 resultats
    python corpus_search.py "conscience" --count                # compter sans afficher
    python corpus_search.py "pilier de marbre" --export results.md   # export markdown
    python corpus_search.py "emergence" --json                  # sortie JSON

Premiere execution : construit un cache texte (~30s). Les suivantes sont instantanees.
Relancer avec --rebuild pour reconstruire le cache.
"""

import argparse
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path

try:
    from docx import Document as DocxDocument
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

HERE = Path(__file__).parent
VAULT_PATH = HERE.parent / "VAULT VISION"
INDEX_PATH = HERE / "corpus_index.json"
CACHE_PATH = HERE / "_search_cache.json"
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"


def normalize_text(text):
    """Normalise le texte (retire accents, lowercase)."""
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower()


def extract_text_docx(filepath):
    """Extrait le texte d'un fichier .docx."""
    if not HAS_DOCX:
        return None
    try:
        doc = DocxDocument(str(filepath))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)
    except Exception:
        return None


def extract_text(filepath):
    """Extrait le texte d'un fichier selon son extension."""
    ext = filepath.suffix.lower()
    if ext == ".docx":
        return extract_text_docx(filepath)
    elif ext in (".md", ".txt", ".csv"):
        try:
            return filepath.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            try:
                return filepath.read_text(encoding="latin-1")
            except Exception:
                return None
    return None


def detect_pilier(relpath):
    """Detecte le pilier d'un fichier."""
    p = relpath.upper()
    for pattern, pil in [
        ("1_POINT ZERO", "PZ"), ("PZ_", "PZ"),
        ("2_ETHER", "ETH"), ("ETH_", "ETH"),
        ("3_GEOMETRIE", "GQ"), ("GQ_", "GQ"),
        ("CONSCIENCE", "CONSCIENCE"),
        ("SYSTEMIE", "A#"), ("SYMBIOTIQUE", "A#"),
        ("GLOSSAIRE", "GLOSS"), ("GLOSS", "GLOSS"),
        ("0_STRUCTURES", "STR"), ("ORGANISATION", "OSS"),
        ("REFERENCE", "REF"),
    ]:
        if pattern in p:
            return pil
    return "AUTRE"


def build_cache(force=False):
    """Construit ou charge le cache de texte extrait."""
    if CACHE_PATH.exists() and not force:
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                cache = json.load(f)
            if cache.get("vault_path") == str(VAULT_PATH) and cache.get("files"):
                return cache["files"]
        except (json.JSONDecodeError, KeyError):
            pass

    print("Construction du cache texte...", file=sys.stderr)
    files = {}
    count = 0
    skipped = 0

    if not VAULT_PATH.exists():
        print(f"VAULT introuvable: {VAULT_PATH}", file=sys.stderr)
        return {}

    for filepath in VAULT_PATH.rglob("*"):
        if not filepath.is_file() or filepath.name.startswith("."):
            continue
        ext = filepath.suffix.lower()
        if ext not in (".docx", ".md", ".txt", ".csv"):
            continue

        rel = str(filepath.relative_to(VAULT_PATH))
        text = extract_text(filepath)
        if text and len(text.strip()) > 0:
            files[rel] = {
                "text": text,
                "lines": text.split("\n"),
                "name": filepath.name,
                "pilier": detect_pilier(rel),
                "size": filepath.stat().st_size,
                "chars": len(text),
                "words": len(text.split()),
            }
            count += 1
        else:
            skipped += 1

    # Sauver le cache (sans les lignes pour economiser)
    cache_data = {"vault_path": str(VAULT_PATH), "date": datetime.now().isoformat(), "files": {}}
    for rel, data in files.items():
        cache_data["files"][rel] = {
            "text": data["text"],
            "name": data["name"],
            "pilier": data["pilier"],
            "size": data["size"],
            "chars": data["chars"],
            "words": data["words"],
        }

    try:
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache_data, f, ensure_ascii=False)
        print(f"Cache: {count} fichiers indexes, {skipped} ignores ({CACHE_PATH.name})", file=sys.stderr)
    except Exception as e:
        print(f"Avertissement: cache non sauvegarde ({e})", file=sys.stderr)

    return files


def load_cache():
    """Charge le cache et ajoute les lignes splittees."""
    if not CACHE_PATH.exists():
        return build_cache()

    with open(CACHE_PATH, encoding="utf-8") as f:
        cache = json.load(f)

    files = cache.get("files", {})
    for rel, data in files.items():
        if "lines" not in data:
            data["lines"] = data["text"].split("\n")
    return files


def search(files, query, is_regex=False, pilier=None, case_sensitive=False):
    """Recherche dans les fichiers et retourne les resultats."""
    results = []

    if is_regex:
        flags = 0 if case_sensitive else re.IGNORECASE
        try:
            pattern = re.compile(query, flags)
        except re.error as e:
            print(f"Erreur regex: {e}", file=sys.stderr)
            return []
    else:
        if case_sensitive:
            query_match = query
        else:
            query_match = normalize_text(query)

    for rel, data in files.items():
        if pilier and data["pilier"] != pilier.upper():
            continue

        text = data["text"]
        lines = data.get("lines") or text.split("\n")
        matches = []

        if is_regex:
            for i, line in enumerate(lines):
                if pattern.search(line):
                    matches.append({"line_num": i + 1, "line": line.strip()})
        else:
            for i, line in enumerate(lines):
                check = line if case_sensitive else normalize_text(line)
                if query_match in check:
                    matches.append({"line_num": i + 1, "line": line.strip()})

        if matches:
            results.append({
                "path": rel,
                "name": data["name"],
                "pilier": data["pilier"],
                "chars": data["chars"],
                "words": data["words"],
                "matches": matches,
                "match_count": len(matches),
            })

    results.sort(key=lambda x: -x["match_count"])
    return results


def format_context(lines, line_num, context_size=2):
    """Extrait le contexte autour d'une ligne."""
    idx = line_num - 1
    start = max(0, idx - context_size)
    end = min(len(lines), idx + context_size + 1)
    ctx = []
    for i in range(start, end):
        prefix = ">>>" if i == idx else "   "
        ctx.append(f"  {prefix} {i+1:4d} | {lines[i].rstrip()}")
    return ctx


def display_results(results, files, query, context_size=2, top=None, count_only=False):
    """Affiche les resultats de recherche."""
    total_matches = sum(r["match_count"] for r in results)
    total_files = len(results)

    if count_only:
        print(f"{total_matches} occurrence(s) dans {total_files} fichier(s)")
        return

    if not results:
        print(f"Aucun resultat pour '{query}'")
        return

    if top:
        results = results[:top]

    print(f"\n{'='*60}")
    print(f"  Recherche: \"{query}\"")
    print(f"  {total_matches} occurrence(s) dans {total_files} fichier(s)")
    print(f"{'='*60}\n")

    for r in results:
        path = r["path"]
        data = files.get(path, {})
        file_lines = data.get("lines") or data.get("text", "").split("\n")

        print(f"{'─'*60}")
        print(f"  [{r['pilier']}] {r['name']}")
        print(f"  {r['path']}")
        print(f"  {r['match_count']} occurrence(s) | {r['words']} mots | {r['chars']} chars")
        print(f"{'─'*60}")

        shown = 0
        for m in r["matches"]:
            if shown >= 3:
                remaining = r["match_count"] - shown
                if remaining > 0:
                    print(f"\n  ... et {remaining} autres occurrences")
                break

            ctx = format_context(file_lines, m["line_num"], context_size)
            print()
            for line in ctx:
                print(line)
            shown += 1

        print()


def export_results(results, query, output_path):
    """Exporte les resultats en Markdown."""
    total = sum(r["match_count"] for r in results)
    lines = [
        f"# Recherche: \"{query}\"",
        f"",
        f"**{total} occurrence(s)** dans **{len(results)} fichier(s)**",
        f"",
        f"Date: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"",
    ]

    for r in results:
        lines.append(f"## [{r['pilier']}] {r['name']}")
        lines.append(f"")
        lines.append(f"- Chemin: `{r['path']}`")
        lines.append(f"- Occurrences: {r['match_count']}")
        lines.append(f"- Taille: {r['words']} mots")
        lines.append(f"")
        for m in r["matches"][:5]:
            lines.append(f"> **L{m['line_num']}**: {m['line'][:200]}")
            lines.append(f"")
        if r["match_count"] > 5:
            lines.append(f"*...et {r['match_count']-5} autres*")
            lines.append(f"")

    Path(output_path).write_text("\n".join(lines), encoding="utf-8")
    print(f"Export: {output_path} ({len(results)} fichiers)")


def export_json(results):
    """Exporte les resultats en JSON."""
    output = []
    for r in results:
        output.append({
            "path": r["path"],
            "name": r["name"],
            "pilier": r["pilier"],
            "match_count": r["match_count"],
            "matches": [{"line": m["line_num"], "text": m["line"][:500]} for m in r["matches"]],
        })
    print(json.dumps(output, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Recherche full-text dans le VAULT VISION",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  python corpus_search.py "ether vertical"
  python corpus_search.py "torsion" --pilier ETH
  python corpus_search.py "QUALITA.*QUANTA" --regex
  python corpus_search.py "intrajection" --context 5 --top 5
  python corpus_search.py "emergence" --count
  python corpus_search.py "pilier de marbre" --export results.md
  python corpus_search.py --rebuild   (reconstruire le cache)
        """
    )
    parser.add_argument("query", nargs="?", help="Terme ou expression a chercher")
    parser.add_argument("--pilier", "-p", help="Filtrer par pilier (PZ, ETH, GQ...)")
    parser.add_argument("--context", "-c", type=int, default=2, help="Lignes de contexte (defaut: 2)")
    parser.add_argument("--top", "-t", type=int, help="Limiter le nombre de resultats")
    parser.add_argument("--regex", "-r", action="store_true", help="Utiliser une regex")
    parser.add_argument("--case", action="store_true", help="Sensible a la casse")
    parser.add_argument("--count", action="store_true", help="Compter sans afficher le detail")
    parser.add_argument("--export", "-e", help="Exporter en Markdown (chemin du fichier)")
    parser.add_argument("--json", "-j", action="store_true", help="Sortie JSON")
    parser.add_argument("--rebuild", action="store_true", help="Reconstruire le cache texte")
    parser.add_argument("--stats", action="store_true", help="Statistiques du cache")

    args = parser.parse_args()

    # Rebuild
    if args.rebuild:
        build_cache(force=True)
        if not args.query:
            return

    # Stats
    if args.stats:
        if CACHE_PATH.exists():
            with open(CACHE_PATH, encoding="utf-8") as f:
                cache = json.load(f)
            files = cache.get("files", {})
            total_chars = sum(d["chars"] for d in files.values())
            total_words = sum(d["words"] for d in files.values())
            by_pilier = defaultdict(int)
            for d in files.values():
                by_pilier[d["pilier"]] += 1
            print(f"Cache: {CACHE_PATH.name}")
            print(f"  Date: {cache.get('date', '?')}")
            print(f"  Fichiers: {len(files)}")
            print(f"  Caracteres: {total_chars:,}")
            print(f"  Mots: {total_words:,}")
            print(f"  Taille cache: {CACHE_PATH.stat().st_size / (1024*1024):.1f} Mo")
            print(f"\n  Par pilier:")
            for p, n in sorted(by_pilier.items(), key=lambda x: -x[1]):
                print(f"    {p:<12s} {n}")
        else:
            print("Pas de cache. Lancer: python corpus_search.py --rebuild")
        return

    if not args.query:
        parser.print_help()
        return

    # Charger les fichiers
    files = load_cache()
    if not files:
        print("Cache vide. Construction...", file=sys.stderr)
        files = build_cache(force=True)
    if not files:
        print("Aucun fichier trouvable dans le VAULT.", file=sys.stderr)
        return

    # Recherche
    results = search(files, args.query, is_regex=args.regex,
                     pilier=args.pilier, case_sensitive=args.case)

    # Sortie
    if args.json:
        export_json(results)
    elif args.export:
        export_results(results, args.query, args.export)
    elif args.count:
        display_results(results, files, args.query, count_only=True)
    else:
        display_results(results, files, args.query,
                       context_size=args.context, top=args.top)


if __name__ == "__main__":
    main()
