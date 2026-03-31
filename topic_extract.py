#!/usr/bin/env python3
"""
topic_extract.py — Extracteur thematique du corpus
====================================================
Extrait et consolide tous les passages pertinents d'un concept ou theme
a travers le VAULT entier. Produit un document Markdown navigable
groupe par pilier, avec scores de pertinence et metadata.

Usage:
    python topic_extract.py "intrajection"                    # extraction basique
    python topic_extract.py "torsion vectorielle" --deep       # mode approfondi (relations)
    python topic_extract.py "conscience" --pilier CONSCIENCE   # filtrer par pilier
    python topic_extract.py "ether" --context 10               # 10 lignes de contexte
    python topic_extract.py "emergence" --max-passages 50      # limiter les passages
    python topic_extract.py "point zero" --format html         # sortie HTML
    python topic_extract.py --concept intrajection             # depuis le glossaire
    python topic_extract.py --list                             # lister les concepts extractibles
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

# UTF-8 Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).parent
CACHE_PATH = HERE / "_search_cache.json"
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
TENSOR_PATH = HERE / "_excel_data.json"
OUTPUT_DIR = HERE / "extractions"

# Couleurs
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
PURPLE = "\033[35m"
CYAN = "\033[36m"
RESET = "\033[0m"

PILIER_COLORS = {
    "PZ": RED, "ETH": BLUE, "GQ": GREEN, "CONSCIENCE": PURPLE,
    "OSS": YELLOW, "A#": YELLOW, "INT": CYAN, "PG": DIM, "MT": DIM, "MC": DIM,
}


# ── Chargement ───────────────────────────────────────────────────────

def load_cache():
    if not CACHE_PATH.exists():
        print(f"{RED}Cache introuvable. Lancez: python corpus_search.py --rebuild{RESET}")
        return {}
    with open(CACHE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("files", data) if isinstance(data, dict) else data


def load_glossaire():
    if not GLOSSAIRE_PATH.exists():
        return {}
    with open(GLOSSAIRE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return {t["id"]: t for t in data.get("termes", [])}


def load_tensor():
    if not TENSOR_PATH.exists():
        return {}
    with open(TENSOR_PATH, encoding="utf-8") as f:
        data = json.load(f)
    tensor = {}
    for entry in data.get("tensor", []):
        tensor[entry["concept"]] = entry
    return tensor


def normalize(text):
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower()


# ── Extraction ───────────────────────────────────────────────────────

def build_search_patterns(query, glossaire, deep=False):
    """Construit les patterns de recherche a partir de la requete."""
    patterns = []
    terms_info = {}

    # Pattern principal
    escaped = re.escape(query)
    # Tolerance accents
    for vowel, replacements in [("e", "[eéèê]"), ("a", "[aàâ]"), ("i", "[iîï]"),
                                  ("o", "[oôö]"), ("u", "[uùûü]")]:
        escaped = escaped.replace(vowel, replacements)
        escaped = escaped.replace(vowel.upper(), replacements.upper())
    patterns.append(("primary", re.compile(escaped, re.IGNORECASE), 3.0))

    # Chercher dans le glossaire
    matched_concept = None
    query_norm = normalize(query)
    for cid, t in glossaire.items():
        terme_norm = normalize(t.get("terme", ""))
        if query_norm in terme_norm or terme_norm in query_norm or query_norm == cid:
            matched_concept = t
            terms_info["concept"] = t
            break
        for alias in t.get("aliases", []):
            if query_norm in normalize(alias):
                matched_concept = t
                terms_info["concept"] = t
                break

    # Si concept trouve, ajouter aliases
    if matched_concept:
        for alias in matched_concept.get("aliases", []):
            esc = re.escape(alias)
            patterns.append(("alias", re.compile(esc, re.IGNORECASE), 2.5))

        # Mode deep : ajouter les concepts relies
        if deep and matched_concept.get("relations"):
            for rel_id in matched_concept["relations"]:
                rel = glossaire.get(rel_id, {})
                if rel:
                    rel_name = rel.get("terme", rel_id)
                    esc = re.escape(rel_name)
                    patterns.append(("related", re.compile(esc, re.IGNORECASE), 1.0))
                    terms_info.setdefault("related", []).append(rel_name)

    return patterns, terms_info


def extract_passages(text, patterns, context_lines=5):
    """Extrait les passages contenant les termes recherches."""
    lines = text.split("\n")
    passages = []
    used_lines = set()

    for label, pattern, weight in patterns:
        for i, line in enumerate(lines):
            if i in used_lines:
                continue
            if pattern.search(line):
                # Extraire le contexte
                start = max(0, i - context_lines)
                end = min(len(lines), i + context_lines + 1)

                passage_lines = lines[start:end]
                passage_text = "\n".join(passage_lines).strip()

                if len(passage_text) < 30:
                    continue

                # Compter les hits dans ce passage
                hits = sum(len(pattern.findall(l)) for l in passage_lines)
                for _, pat2, w2 in patterns:
                    hits += sum(len(pat2.findall(l)) for l in passage_lines) * (w2 / 3.0)

                # Marquer les lignes comme utilisees
                for li in range(start, end):
                    used_lines.add(li)

                passages.append({
                    "text": passage_text,
                    "line": i + 1,
                    "match_type": label,
                    "hits": round(hits, 1),
                    "weight": weight,
                    "score": round(hits * weight, 2),
                    "words": len(passage_text.split()),
                })

    return sorted(passages, key=lambda p: -p["score"])


def extract_all(query, cache, glossaire, deep=False, context_lines=5,
                pilier_filter=None, max_passages=100):
    """Extrait les passages de tout le corpus."""
    patterns, terms_info = build_search_patterns(query, glossaire, deep)

    results = []
    total_hits = 0

    for fname, entry in cache.items():
        text = entry.get("text", "") if isinstance(entry, dict) else entry
        if not text or len(text) < 50:
            continue

        pilier = entry.get("pilier", "?") if isinstance(entry, dict) else "?"
        if pilier_filter and pilier != pilier_filter:
            continue

        passages = extract_passages(text, patterns, context_lines)
        if passages:
            total_hits += sum(p["hits"] for p in passages)
            results.append({
                "file": fname,
                "pilier": pilier,
                "passages": passages,
                "total_score": round(sum(p["score"] for p in passages), 2),
                "passage_count": len(passages),
            })

    # Trier par score total
    results.sort(key=lambda r: -r["total_score"])

    # Limiter les passages
    all_passages = []
    for r in results:
        for p in r["passages"]:
            all_passages.append({**p, "file": r["file"], "pilier": r["pilier"]})

    all_passages.sort(key=lambda p: -p["score"])
    if max_passages and len(all_passages) > max_passages:
        all_passages = all_passages[:max_passages]

    return results, all_passages, terms_info, total_hits


# ── Sortie Markdown ──────────────────────────────────────────────────

def generate_markdown(query, results, all_passages, terms_info, total_hits,
                      deep=False, output_path=None):
    """Genere le document Markdown consolide."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = []

    lines.append(f"# Extraction thematique : {query}")
    lines.append(f"")
    lines.append(f"*Genere le {now}*")
    lines.append(f"")

    # Info concept si trouve
    concept = terms_info.get("concept")
    if concept:
        lines.append(f"## Concept : {concept.get('terme', query)}")
        lines.append(f"")
        lines.append(f"- **Pilier** : {concept.get('pilier', '?')}")
        lines.append(f"- **Categorie** : {concept.get('categorie', '?')}")
        lines.append(f"- **Definition** : {concept.get('definition', concept.get('definition_courte', ''))}")
        if concept.get("relations"):
            rels = ", ".join(concept["relations"][:10])
            lines.append(f"- **Relations** : {rels}")
        lines.append(f"")

    # Stats
    lines.append(f"## Statistiques")
    lines.append(f"")
    lines.append(f"- Fichiers contenant le theme : **{len(results)}**")
    lines.append(f"- Passages extraits : **{len(all_passages)}**")
    lines.append(f"- Score total : **{total_hits:.0f}** hits")
    if deep:
        related = terms_info.get("related", [])
        if related:
            lines.append(f"- Concepts relies inclus : {', '.join(related)}")
    lines.append(f"")

    # Sommaire par pilier
    by_pilier = defaultdict(list)
    for r in results:
        by_pilier[r["pilier"]].append(r)

    lines.append(f"## Sommaire par pilier")
    lines.append(f"")
    lines.append(f"| Pilier | Fichiers | Passages | Score |")
    lines.append(f"|--------|----------|----------|-------|")
    for pil in sorted(by_pilier.keys()):
        rs = by_pilier[pil]
        n_pass = sum(r["passage_count"] for r in rs)
        total = sum(r["total_score"] for r in rs)
        lines.append(f"| {pil} | {len(rs)} | {n_pass} | {total:.1f} |")
    lines.append(f"")

    # Top fichiers
    lines.append(f"## Top fichiers")
    lines.append(f"")
    for r in results[:15]:
        lines.append(f"- **{r['file']}** [{r['pilier']}] — {r['passage_count']} passages, "
                     f"score {r['total_score']}")
    lines.append(f"")

    # Passages par pilier
    lines.append(f"---")
    lines.append(f"")
    lines.append(f"## Passages extraits")
    lines.append(f"")

    for pil in sorted(by_pilier.keys()):
        rs = by_pilier[pil]
        lines.append(f"### Pilier {pil}")
        lines.append(f"")

        for r in sorted(rs, key=lambda x: -x["total_score"]):
            lines.append(f"#### {r['file']}")
            lines.append(f"*{r['passage_count']} passages, score {r['total_score']}*")
            lines.append(f"")

            for i, p in enumerate(r["passages"][:10], 1):
                match_label = {"primary": "direct", "alias": "alias", "related": "relie"}.get(
                    p["match_type"], p["match_type"])
                lines.append(f"**Passage {i}** (ligne {p['line']}, score {p['score']}, "
                             f"type: {match_label})")
                lines.append(f"")
                # Indenter le passage comme citation
                for pline in p["text"].split("\n"):
                    lines.append(f"> {pline}")
                lines.append(f"")
            lines.append(f"---")
            lines.append(f"")

    doc = "\n".join(lines)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(doc, encoding="utf-8")
        print(f"[EXTRACT] Document: {output_path}")

    return doc


# ── Sortie HTML ──────────────────────────────────────────────────────

def generate_html(query, results, all_passages, terms_info, total_hits, output_path):
    """Genere un document HTML navigable."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    concept = terms_info.get("concept", {})

    pilier_colors_css = {
        "PZ": "#e74c3c", "ETH": "#3498db", "GQ": "#2ecc71", "CONSCIENCE": "#9b59b6",
        "OSS": "#f39c12", "A#": "#e67e22", "INT": "#1abc9c", "PG": "#95a5a6",
        "MT": "#7f8c8d", "MC": "#bdc3c7", "?": "#555",
    }

    by_pilier = defaultdict(list)
    for r in results:
        by_pilier[r["pilier"]].append(r)

    # Construire les sections
    sections_html = ""
    for pil in sorted(by_pilier.keys()):
        rs = by_pilier[pil]
        color = pilier_colors_css.get(pil, "#555")
        n_pass = sum(r["passage_count"] for r in rs)

        files_html = ""
        for r in sorted(rs, key=lambda x: -x["total_score"]):
            passages_html = ""
            for i, p in enumerate(r["passages"][:10], 1):
                match_cls = p["match_type"]
                text_escaped = p["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                passages_html += f"""
                <div class="passage {match_cls}">
                  <div class="passage-header">Passage {i} — ligne {p['line']} — score {p['score']} — {p['match_type']}</div>
                  <pre>{text_escaped}</pre>
                </div>"""

            files_html += f"""
            <div class="file-block">
              <div class="file-name" onclick="this.parentElement.classList.toggle('open')">
                {r['file']} <span class="badge">{r['passage_count']} passages</span>
                <span class="score">score {r['total_score']}</span>
              </div>
              <div class="file-passages">{passages_html}</div>
            </div>"""

        sections_html += f"""
        <div class="pilier-section">
          <h2 style="border-left: 4px solid {color}; padding-left: 12px">
            {pil} <span class="badge">{len(rs)} fichiers, {n_pass} passages</span>
          </h2>
          {files_html}
        </div>"""

    concept_html = ""
    if concept:
        rels = ", ".join(concept.get("relations", [])[:10])
        concept_html = f"""
        <div class="concept-card">
          <h3>{concept.get('terme', query)}</h3>
          <div class="meta">Pilier: {concept.get('pilier','?')} | Categorie: {concept.get('categorie','?')}</div>
          <p>{concept.get('definition', concept.get('definition_courte', ''))}</p>
          <div class="relations">Relations: {rels}</div>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Extraction : {query} — Point Zero</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: #0a0a0f; color: #e0e0e0; font-family: 'Segoe UI', sans-serif; padding: 20px; max-width: 1100px; margin: 0 auto; }}
h1 {{ color: #bb86fc; margin-bottom: 5px; }}
h2 {{ color: #e0e0e0; margin: 20px 0 10px; }}
.subtitle {{ color: #888; font-size: 0.9em; margin-bottom: 20px; }}
.stats {{ display: flex; gap: 20px; margin: 15px 0; flex-wrap: wrap; }}
.stat {{ background: #1a1a2e; padding: 12px 20px; border-radius: 8px; }}
.stat-val {{ color: #03dac6; font-size: 1.4em; font-weight: bold; }}
.stat-label {{ color: #888; font-size: 0.85em; }}
.concept-card {{ background: #1a1a2e; border: 1px solid #bb86fc; border-radius: 12px; padding: 16px; margin: 15px 0; }}
.concept-card h3 {{ color: #bb86fc; }}
.concept-card .meta {{ color: #888; font-size: 0.85em; margin: 5px 0; }}
.concept-card .relations {{ color: #666; font-size: 0.8em; margin-top: 8px; }}
.pilier-section {{ margin: 20px 0; }}
.file-block {{ background: #111; border-radius: 8px; margin: 8px 0; overflow: hidden; }}
.file-name {{ padding: 10px 16px; cursor: pointer; display: flex; align-items: center; gap: 10px; }}
.file-name:hover {{ background: #1a1a2e; }}
.badge {{ background: #333; color: #aaa; padding: 2px 8px; border-radius: 4px; font-size: 0.75em; }}
.score {{ color: #03dac6; font-size: 0.8em; margin-left: auto; }}
.file-passages {{ display: none; padding: 0 16px 16px; }}
.file-block.open .file-passages {{ display: block; }}
.passage {{ margin: 10px 0; border-left: 3px solid #333; padding-left: 12px; }}
.passage.primary {{ border-color: #bb86fc; }}
.passage.alias {{ border-color: #03dac6; }}
.passage.related {{ border-color: #666; }}
.passage-header {{ color: #888; font-size: 0.75em; margin-bottom: 4px; }}
pre {{ white-space: pre-wrap; word-wrap: break-word; font-family: inherit; font-size: 0.9em; line-height: 1.5; color: #ccc; }}
.search {{ margin: 15px 0; }}
.search input {{ background: #1a1a2e; border: 1px solid #333; color: #e0e0e0; padding: 8px 16px; border-radius: 8px; width: 100%; font-size: 1em; }}
</style>
</head>
<body>
<h1>Extraction : {query}</h1>
<div class="subtitle">{now} | Corpus Point Zero</div>

<div class="stats">
  <div class="stat"><div class="stat-val">{len(results)}</div><div class="stat-label">fichiers</div></div>
  <div class="stat"><div class="stat-val">{len(all_passages)}</div><div class="stat-label">passages</div></div>
  <div class="stat"><div class="stat-val">{total_hits:.0f}</div><div class="stat-label">hits</div></div>
  <div class="stat"><div class="stat-val">{len(by_pilier)}</div><div class="stat-label">piliers</div></div>
</div>

{concept_html}

<div class="search">
  <input type="text" id="filter" placeholder="Filtrer les passages..." oninput="filterPassages(this.value)">
</div>

{sections_html}

<script>
function filterPassages(q) {{
  q = q.toLowerCase();
  document.querySelectorAll('.passage').forEach(p => {{
    p.style.display = p.textContent.toLowerCase().includes(q) || !q ? '' : 'none';
  }});
}}
// Ouvrir le premier fichier de chaque pilier
document.querySelectorAll('.pilier-section').forEach(s => {{
  const first = s.querySelector('.file-block');
  if (first) first.classList.add('open');
}});
</script>
</body>
</html>"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"[EXTRACT] HTML: {output_path}")


# ── Console ──────────────────────────────────────────────────────────

def print_console_summary(query, results, all_passages, terms_info, total_hits):
    """Affiche un resume en console."""
    print(f"\n{BOLD}{'=' * 60}")
    print(f"  EXTRACTION : {query.upper()}")
    print(f"{'=' * 60}{RESET}\n")

    concept = terms_info.get("concept")
    if concept:
        pil = concept.get("pilier", "?")
        color = PILIER_COLORS.get(pil, "")
        print(f"  Concept : {BOLD}{concept.get('terme')}{RESET} [{color}{pil}{RESET}]")
        print(f"  {DIM}{concept.get('definition_courte', '')}{RESET}")
        related = terms_info.get("related", [])
        if related:
            print(f"  Concepts relies : {', '.join(related[:8])}")
        print()

    print(f"  Fichiers : {BOLD}{len(results)}{RESET}")
    print(f"  Passages : {BOLD}{len(all_passages)}{RESET}")
    print(f"  Hits : {total_hits:.0f}")

    # Par pilier
    by_pilier = defaultdict(list)
    for r in results:
        by_pilier[r["pilier"]].append(r)

    print(f"\n{BOLD}Par pilier{RESET}")
    for pil in sorted(by_pilier.keys()):
        rs = by_pilier[pil]
        color = PILIER_COLORS.get(pil, "")
        n_pass = sum(r["passage_count"] for r in rs)
        score = sum(r["total_score"] for r in rs)
        print(f"  {color}{pil:12s}{RESET} {len(rs):3d} fichiers  {n_pass:4d} passages  score {score:.0f}")

    # Top 10 fichiers
    print(f"\n{BOLD}Top 10 fichiers{RESET}")
    for r in results[:10]:
        color = PILIER_COLORS.get(r["pilier"], "")
        print(f"  {color}{r['file'][:45]:45s}{RESET} [{r['pilier']:4s}] "
              f"{r['passage_count']:3d}p score={r['total_score']}")

    # Meilleur passage
    if all_passages:
        best = all_passages[0]
        print(f"\n{BOLD}Meilleur passage{RESET} (score {best['score']}, {best['file']})")
        for line in best["text"].split("\n")[:5]:
            print(f"  {DIM}{line[:100]}{RESET}")

    print(f"\n{'=' * 60}\n")


# ── CLI ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Topic Extractor — Consolidation thematique")
    parser.add_argument("query", nargs="*", help="Terme ou concept a extraire")
    parser.add_argument("--concept", default=None, help="ID concept du glossaire")
    parser.add_argument("--deep", action="store_true", help="Inclure les concepts relies")
    parser.add_argument("--pilier", default=None, help="Filtrer par pilier")
    parser.add_argument("--context", type=int, default=5, help="Lignes de contexte (defaut: 5)")
    parser.add_argument("--max-passages", type=int, default=100, help="Max passages (defaut: 100)")
    parser.add_argument("--format", choices=["md", "html", "both"], default="both",
                        help="Format de sortie (defaut: both)")
    parser.add_argument("--output-dir", default=None, help="Dossier de sortie")
    parser.add_argument("--list", action="store_true", help="Lister les concepts extractibles")
    parser.add_argument("--stdout", action="store_true", help="Afficher le MD sur stdout")

    args = parser.parse_args()
    output_dir = Path(args.output_dir) if args.output_dir else OUTPUT_DIR

    # Charger
    glossaire = load_glossaire()

    if args.list:
        print(f"\n{BOLD}Concepts extractibles ({len(glossaire)} termes){RESET}\n")
        by_pil = defaultdict(list)
        for cid, t in glossaire.items():
            by_pil[t.get("pilier", "?")].append(t)
        for pil in sorted(by_pil.keys()):
            color = PILIER_COLORS.get(pil, "")
            print(f"  {color}{BOLD}{pil}{RESET}")
            for t in sorted(by_pil[pil], key=lambda x: x["terme"]):
                rels = len(t.get("relations", []))
                print(f"    {t['terme']:35s} ({t['id']}) [{rels} relations]")
        return 0

    # Determiner la requete
    if args.concept:
        query = args.concept
        if query in glossaire:
            query = glossaire[query].get("terme", query)
    elif args.query:
        query = " ".join(args.query)
    else:
        print(f"{YELLOW}Usage: topic_extract.py \"terme\" [--deep] [--pilier PZ]{RESET}")
        print(f"       topic_extract.py --list")
        return 1

    print(f"{DIM}Chargement du cache...{RESET}")
    cache = load_cache()
    if not cache:
        return 1

    # Extraction
    print(f"{DIM}Extraction de '{query}'...{RESET}")
    results, all_passages, terms_info, total_hits = extract_all(
        query, cache, glossaire,
        deep=args.deep,
        context_lines=args.context,
        pilier_filter=args.pilier,
        max_passages=args.max_passages,
    )

    if not results:
        print(f"{YELLOW}Aucun resultat pour '{query}'.{RESET}")
        return 0

    # Console
    print_console_summary(query, results, all_passages, terms_info, total_hits)

    # Slug pour nom de fichier
    slug = re.sub(r'[^\w]', '_', query.lower())[:30]
    date = datetime.now().strftime("%Y-%m-%d")

    # Markdown
    if args.format in ("md", "both") or args.stdout:
        md_path = output_dir / f"extract_{slug}_{date}.md"
        doc = generate_markdown(query, results, all_passages, terms_info, total_hits,
                               deep=args.deep, output_path=md_path if not args.stdout else None)
        if args.stdout:
            print(doc)

    # HTML
    if args.format in ("html", "both"):
        html_path = output_dir / f"extract_{slug}_{date}.html"
        generate_html(query, results, all_passages, terms_info, total_hits, html_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
