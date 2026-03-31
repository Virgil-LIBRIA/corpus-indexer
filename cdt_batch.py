#!/usr/bin/env python3
"""
cdt_batch.py — Analyse CDT batch de tout le VAULT
===================================================
Lance CDT v2 sur chaque fichier du corpus et produit :
  1. Un rapport Markdown comparatif (classements, distributions, top concepts)
  2. Un JSON complet avec tous les resultats (exploitable par le hub)
  3. Un CSV synthese (1 ligne par fichier)

Usage:
    python cdt_batch.py                          # analyse tout le VAULT
    python cdt_batch.py --pilier ETH             # seulement un pilier
    python cdt_batch.py --top 10                 # top 10 fichiers les plus denses
    python cdt_batch.py --output-dir ./results   # dossier de sortie
    python cdt_batch.py --force                  # forcer re-analyse (ignore cache)
"""

import argparse
import csv
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# Forcer UTF-8 sur stdout/stderr (Windows cp1252 crash sur emojis/accents)
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr.encoding != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
os.environ["PYTHONIOENCODING"] = "utf-8"

# Ajouter Scripts_Python au path pour importer CDT
SCRIPTS_DIR = Path(__file__).parent.parent / "Projets" / "Scripts_Python"
if not SCRIPTS_DIR.exists():
    SCRIPTS_DIR = Path(__file__).parent.parent / "Scripts_Python"
sys.path.insert(0, str(SCRIPTS_DIR))

from cdt_tool import CDTAnalyzer, read_file

# Chemins
VAULT_PATH = Path(__file__).parent.parent / "Projets" / "VAULT VISION"
if not VAULT_PATH.exists():
    VAULT_PATH = Path(__file__).parent.parent / "VAULT VISION"

INDEX_PATH = Path(__file__).parent / "corpus_index.json"
CACHE_PATH = Path(__file__).parent / "_cdt_batch_cache.json"
OUTPUT_DIR = Path(__file__).parent / "cdt_batch_output"

# Mapping pilier par dossier
PILIER_MAP = {
    "1_POINT ZERO": "PZ",
    "2_ETHER FLUIDE": "ETH",
    "3_GEOMETRIE QUALITATIVE": "GQ",
    "CONSCIENCE": "CONSCIENCE",
    "-..ORGANISATION SYSTEMIQUE SPONTANNE": "OSS",
    "SYSTEMIE SYMBIOTIQUE": "A#",
    "-...GLOSSAIRE": "GLOSSAIRE",
    "References et Notes": "REF",
}


def detect_pilier(filepath: Path) -> str:
    """Detecte le pilier d'un fichier par son chemin."""
    rel = str(filepath.relative_to(VAULT_PATH)) if VAULT_PATH in filepath.parents else str(filepath)
    for folder, pilier in PILIER_MAP.items():
        if folder in rel:
            return pilier
    return "AUTRE"


def collect_files(vault: Path, pilier_filter: str = None) -> list:
    """Collecte tous les fichiers analysables du VAULT."""
    extensions = {".md", ".txt", ".docx"}
    files = []

    for ext in extensions:
        for f in vault.rglob(f"*{ext}"):
            # Ignorer les fichiers trop petits
            if f.stat().st_size < 200:
                continue
            # Ignorer les archives
            if "ARCHIVE" in str(f).upper() or "05_ARCHIVES" in str(f):
                continue

            pil = detect_pilier(f)
            if pilier_filter and pil != pilier_filter:
                continue

            files.append((f, pil))

    return sorted(files, key=lambda x: x[0].name)


def load_cache() -> dict:
    """Charge le cache des analyses precedentes."""
    if CACHE_PATH.exists():
        try:
            with open(CACHE_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_cache(cache: dict):
    """Sauvegarde le cache."""
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)


def analyze_file(analyzer: CDTAnalyzer, filepath: Path, name: str) -> dict:
    """Analyse un fichier et retourne un resume."""
    text = read_file(filepath)
    if not text or len(text.strip()) < 100:
        return None

    fragments = analyzer.analyze_text(text, name)
    stats = analyzer.generate_statistics(fragments)

    if not fragments:
        return None

    # Resume compact
    return {
        "file": filepath.name,
        "path": str(filepath),
        "chars": len(text),
        "words": sum(f.complexity_indicators.get("word_count", 0) for f in fragments),
        "fragments": len(fragments),
        "distribution": stats.get("distribution_dimensionnelle", {}),
        "score_moyen": stats.get("score_moyen", 0),
        "score_pondere": stats.get("score_pondere", 0),
        "concepts_uniques": stats.get("concepts_uniques", 0),
        "total_concepts": stats.get("total_concepts", 0),
        "top_concepts": stats.get("top_concepts", [])[:10],
        "piliers": stats.get("piliers", {}),
        "pilier_dominant": stats.get("pilier_dominant", ""),
        "tensor_global": stats.get("tensor_global", {}),
        "iles_actives": stats.get("iles_actives", {}),
        "fragment_max_score": max(f.dimension_score for f in fragments),
        "fragment_max_dim": max(fragments, key=lambda f: f.dimension_score).dimension,
    }


def generate_markdown_report(results: list, output_path: Path, elapsed: float):
    """Genere le rapport Markdown comparatif."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_chars = sum(r["chars"] for r in results)
    total_words = sum(r["words"] for r in results)
    total_frags = sum(r["fragments"] for r in results)

    # Distribution globale
    global_dist = defaultdict(int)
    global_concepts = defaultdict(int)
    global_piliers = defaultdict(int)
    for r in results:
        for dim, count in r["distribution"].items():
            global_dist[dim] += count
        for terme, count in r["top_concepts"]:
            global_concepts[terme] += count
        for pil, count in r["piliers"].items():
            global_piliers[pil] += count

    lines = []
    lines.append(f"# Rapport CDT Batch — {now}")
    lines.append(f"")
    lines.append(f"Analyse dimensionnelle du VAULT VISION")
    lines.append(f"Temps d'analyse : {elapsed:.1f}s")
    lines.append(f"")
    lines.append(f"## Vue d'ensemble")
    lines.append(f"")
    lines.append(f"| Metrique | Valeur |")
    lines.append(f"|----------|--------|")
    lines.append(f"| Fichiers analyses | {len(results)} |")
    lines.append(f"| Caracteres totaux | {total_chars:,} |")
    lines.append(f"| Mots totaux | {total_words:,} |")
    lines.append(f"| Fragments totaux | {total_frags:,} |")
    avg_score = sum(r["score_moyen"] for r in results) / len(results) if results else 0
    lines.append(f"| Score dimensionnel moyen | {avg_score:.2f} |")
    lines.append(f"")

    # Distribution globale
    lines.append(f"## Distribution dimensionnelle globale")
    lines.append(f"")
    lines.append(f"| Dimension | Fragments | % |")
    lines.append(f"|-----------|-----------|---|")
    for dim in ["0D", "1D", "2D", "3D", "nD"]:
        count = global_dist.get(dim, 0)
        pct = (count / total_frags * 100) if total_frags else 0
        bar = "#" * int(pct / 2.5)
        lines.append(f"| {dim} | {count} | {pct:.1f}% {bar} |")
    lines.append(f"")

    # Top 20 concepts globaux
    lines.append(f"## Top 20 concepts (tout le corpus)")
    lines.append(f"")
    lines.append(f"| Concept | Occurrences |")
    lines.append(f"|---------|------------|")
    for terme, count in sorted(global_concepts.items(), key=lambda x: -x[1])[:20]:
        lines.append(f"| {terme} | {count} |")
    lines.append(f"")

    # Piliers globaux
    lines.append(f"## Piliers actifs (detection par concepts)")
    lines.append(f"")
    lines.append(f"| Pilier | Occurrences |")
    lines.append(f"|--------|------------|")
    for pil, count in sorted(global_piliers.items(), key=lambda x: -x[1]):
        lines.append(f"| {pil} | {count} |")
    lines.append(f"")

    # Classement par score dimensionnel
    lines.append(f"## Classement par score dimensionnel")
    lines.append(f"")
    lines.append(f"### Top 15 — fichiers les plus denses")
    lines.append(f"")
    lines.append(f"| # | Fichier | Score | Pondere | Dim max | Concepts | Frags |")
    lines.append(f"|---|---------|-------|---------|---------|----------|-------|")
    top = sorted(results, key=lambda r: -r["score_moyen"])
    for i, r in enumerate(top[:15], 1):
        lines.append(f"| {i} | {r['file'][:40]} | {r['score_moyen']:.2f} | {r['score_pondere']:.2f} | {r['fragment_max_dim']} | {r['concepts_uniques']} | {r['fragments']} |")
    lines.append(f"")

    lines.append(f"### Bottom 10 — fichiers les plus simples")
    lines.append(f"")
    lines.append(f"| # | Fichier | Score | Concepts | Frags |")
    lines.append(f"|---|---------|-------|----------|-------|")
    bottom = sorted(results, key=lambda r: r["score_moyen"])
    for i, r in enumerate(bottom[:10], 1):
        lines.append(f"| {i} | {r['file'][:40]} | {r['score_moyen']:.2f} | {r['concepts_uniques']} | {r['fragments']} |")
    lines.append(f"")

    # Fichiers avec nD
    nd_files = [r for r in results if r["distribution"].get("nD", 0) > 0]
    if nd_files:
        lines.append(f"## Fichiers contenant des fragments nD (hypervolume)")
        lines.append(f"")
        lines.append(f"| Fichier | Frags nD | Score max | Total frags |")
        lines.append(f"|---------|----------|-----------|-------------|")
        for r in sorted(nd_files, key=lambda x: -x["distribution"].get("nD", 0)):
            lines.append(f"| {r['file'][:40]} | {r['distribution']['nD']} | {r['fragment_max_score']:.2f} | {r['fragments']} |")
        lines.append(f"")

    # Analyse par pilier (dossier)
    lines.append(f"## Analyse par section du VAULT")
    lines.append(f"")
    pilier_groups = defaultdict(list)
    for r in results:
        pil = detect_pilier(Path(r["path"]))
        pilier_groups[pil].append(r)

    for pil in sorted(pilier_groups.keys()):
        group = pilier_groups[pil]
        avg = sum(r["score_moyen"] for r in group) / len(group)
        total_c = sum(r["chars"] for r in group)
        lines.append(f"### {pil} ({len(group)} fichiers, {total_c:,} chars, score moy {avg:.2f})")
        lines.append(f"")
        for r in sorted(group, key=lambda x: -x["score_moyen"]):
            dist = " ".join(f"{d}:{n}" for d, n in sorted(r["distribution"].items()) if n > 0)
            lines.append(f"- **{r['file'][:45]}** — score {r['score_moyen']:.2f} | {dist} | {r['concepts_uniques']} concepts")
        lines.append(f"")

    # Tensor global
    tensor_files = [r for r in results if r.get("tensor_global")]
    if tensor_files:
        lines.append(f"## Profil tensoriel moyen du corpus")
        lines.append(f"")
        keys = ["security", "coherence", "resonance", "saturation", "dimension_f"]
        avgs = {}
        for k in keys:
            vals = [r["tensor_global"][k] for r in tensor_files if k in r["tensor_global"]]
            avgs[k] = sum(vals) / len(vals) if vals else 0
        lines.append(f"| Axe | Valeur |")
        lines.append(f"|-----|--------|")
        for k in keys:
            bar = "#" * int(avgs[k] * 20) + "." * (20 - int(avgs[k] * 20))
            lines.append(f"| {k} | {avgs[k]:.3f} {bar} |")
        lines.append(f"")

    report = "\n".join(lines)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"[CDT-BATCH] Rapport Markdown: {output_path}")
    return report


def generate_csv(results: list, output_path: Path):
    """Genere le CSV synthese."""
    if not results:
        return

    fieldnames = [
        "file", "pilier_dossier", "chars", "words", "fragments",
        "0D", "1D", "2D", "3D", "nD",
        "score_moyen", "score_pondere", "concepts_uniques", "total_concepts",
        "pilier_dominant", "fragment_max_score", "fragment_max_dim",
    ]

    rows = []
    for r in results:
        row = {
            "file": r["file"],
            "pilier_dossier": detect_pilier(Path(r["path"])),
            "chars": r["chars"],
            "words": r["words"],
            "fragments": r["fragments"],
            "0D": r["distribution"].get("0D", 0),
            "1D": r["distribution"].get("1D", 0),
            "2D": r["distribution"].get("2D", 0),
            "3D": r["distribution"].get("3D", 0),
            "nD": r["distribution"].get("nD", 0),
            "score_moyen": round(r["score_moyen"], 3),
            "score_pondere": round(r["score_pondere"], 3),
            "concepts_uniques": r["concepts_uniques"],
            "total_concepts": r["total_concepts"],
            "pilier_dominant": r.get("pilier_dominant", ""),
            "fragment_max_score": round(r["fragment_max_score"], 3),
            "fragment_max_dim": r["fragment_max_dim"],
        }
        rows.append(row)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"[CDT-BATCH] CSV: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="CDT Batch — Analyse du VAULT complet")
    parser.add_argument("--vault", default=None, help="Chemin vers le VAULT")
    parser.add_argument("--pilier", default=None, help="Filtrer par pilier (PZ, ETH, GQ, etc.)")
    parser.add_argument("--top", type=int, default=0, help="Afficher seulement le top N")
    parser.add_argument("--output-dir", default=None, help="Dossier de sortie")
    parser.add_argument("--force", action="store_true", help="Forcer re-analyse")
    parser.add_argument("--quiet", action="store_true", help="Sortie minimale")

    args = parser.parse_args()

    vault = Path(args.vault) if args.vault else VAULT_PATH
    output_dir = Path(args.output_dir) if args.output_dir else OUTPUT_DIR

    if not vault.exists():
        print(f"[ERREUR] VAULT introuvable: {vault}")
        return 1

    # Collecter les fichiers
    files = collect_files(vault, args.pilier)
    print(f"[CDT-BATCH] {len(files)} fichiers a analyser dans {vault.name}")

    if not files:
        print("[CDT-BATCH] Aucun fichier trouve.")
        return 1

    # Cache
    cache = load_cache() if not args.force else {}

    # Initialiser l'analyseur CDT
    analyzer = CDTAnalyzer()

    # Analyser chaque fichier
    results = []
    errors = []
    t0 = time.time()

    for i, (filepath, pil) in enumerate(files):
        # Verifier le cache (par chemin + taille + mtime)
        cache_key = f"{filepath}|{filepath.stat().st_size}|{filepath.stat().st_mtime:.0f}"
        if cache_key in cache:
            results.append(cache[cache_key])
            if not args.quiet:
                print(f"  [{i+1}/{len(files)}] {filepath.name[:40]:40s} (cache)")
            continue

        try:
            result = analyze_file(analyzer, filepath, filepath.stem)
            if result:
                result["pilier_dossier"] = pil
                results.append(result)
                cache[cache_key] = result
                if not args.quiet:
                    dim_info = " ".join(f"{d}:{n}" for d, n in sorted(result["distribution"].items()) if n > 0)
                    print(f"  [{i+1}/{len(files)}] {filepath.name[:40]:40s} score={result['score_moyen']:.2f} | {dim_info}")
            else:
                if not args.quiet:
                    print(f"  [{i+1}/{len(files)}] {filepath.name[:40]:40s} (vide/trop court)")
        except Exception as e:
            errors.append((filepath.name, str(e)))
            if not args.quiet:
                print(f"  [{i+1}/{len(files)}] {filepath.name[:40]:40s} ERREUR: {e}")

    elapsed = time.time() - t0

    # Sauvegarder le cache
    save_cache(cache)

    if not results:
        print("[CDT-BATCH] Aucun resultat.")
        return 1

    print(f"\n[CDT-BATCH] {len(results)} fichiers analyses en {elapsed:.1f}s ({len(errors)} erreurs)")

    # Generer les sorties
    date_str = datetime.now().strftime("%Y-%m-%d")
    suffix = f"_{args.pilier}" if args.pilier else ""

    # 1. Rapport Markdown
    md_path = output_dir / f"cdt_batch{suffix}_{date_str}.md"
    generate_markdown_report(results, md_path, elapsed)

    # 2. JSON complet
    json_path = output_dir / f"cdt_batch{suffix}_{date_str}.json"
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "date": date_str,
            "vault": str(vault),
            "files_analyzed": len(results),
            "errors": len(errors),
            "elapsed_seconds": round(elapsed, 1),
            "results": results,
        }, f, indent=2, ensure_ascii=False)
    print(f"[CDT-BATCH] JSON: {json_path}")

    # 3. CSV synthese
    csv_path = output_dir / f"cdt_batch{suffix}_{date_str}.csv"
    generate_csv(results, csv_path)

    # Resume console
    if args.top:
        print(f"\n{'='*60}")
        print(f"  TOP {args.top} — FICHIERS LES PLUS DENSES")
        print(f"{'='*60}")
        top = sorted(results, key=lambda r: -r["score_moyen"])
        for i, r in enumerate(top[:args.top], 1):
            dist = " ".join(f"{d}:{n}" for d, n in sorted(r["distribution"].items()) if n > 0)
            print(f"  {i:2d}. {r['file'][:42]:42s} score={r['score_moyen']:.2f} | {dist}")
    else:
        # Resume rapide
        avg = sum(r["score_moyen"] for r in results) / len(results)
        nd_count = sum(1 for r in results if r["distribution"].get("nD", 0) > 0)
        print(f"\n  Score moyen global : {avg:.2f}")
        print(f"  Fichiers avec fragments nD : {nd_count}")
        print(f"  Rapport : {md_path}")

    if errors:
        print(f"\n  Erreurs ({len(errors)}):")
        for name, err in errors[:5]:
            print(f"    - {name}: {err}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
