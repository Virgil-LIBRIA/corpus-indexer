#!/usr/bin/env python3
"""
sync_checker.py — Comparateur Drive vs VAULT local
====================================================
Detecte les differences entre le Google Drive (source de verite)
et la copie locale VAULT VISION synchronisee via Google Drive for Desktop.

Usage:
    python sync_checker.py                 # rapport complet
    python sync_checker.py --stdout        # affiche sans ecrire
    python sync_checker.py scan            # scan rapide : stats + alertes
    python sync_checker.py orphans         # fichiers locaux absents de l'index
    python sync_checker.py stale           # fichiers non modifies depuis longtemps
    python sync_checker.py stale --days 90 # seuil personnalise (defaut: 60)
    python sync_checker.py gdoc            # liste les .gdoc (non editables localement)
    python sync_checker.py extensions      # repartition par extension
    python sync_checker.py sizes           # top fichiers par taille
    python sync_checker.py empty           # fichiers vides ou quasi-vides
    python sync_checker.py report          # rapport markdown complet -> Suivi/
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
VAULT_PATH = HERE.parent / "VAULT VISION"
CORPUS_INDEX = HERE / "corpus_index.json"
SUIVI_DIR = HERE.parent.parent / "Suivi"


def load_index():
    if not CORPUS_INDEX.exists():
        print("ERREUR: corpus_index.json introuvable. Lancez: python build_index.py", file=sys.stderr)
        sys.exit(1)
    with open(CORPUS_INDEX, encoding="utf-8") as f:
        return json.load(f)


def scan_vault():
    """Scan complet du VAULT local, retourne la liste de tous les fichiers."""
    files = []
    if not VAULT_PATH.exists():
        print(f"ERREUR: VAULT introuvable: {VAULT_PATH}", file=sys.stderr)
        sys.exit(1)

    for root, dirs, fnames in os.walk(VAULT_PATH):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fname in fnames:
            if fname.startswith("."):
                continue
            fpath = Path(root) / fname
            try:
                stat = fpath.stat()
                rel = fpath.relative_to(VAULT_PATH)
                files.append({
                    "path": str(rel),
                    "name": fname,
                    "ext": fpath.suffix.lower(),
                    "size": stat.st_size,
                    "size_kb": round(stat.st_size / 1024, 1),
                    "modified": datetime.fromtimestamp(stat.st_mtime),
                    "abs_path": str(fpath),
                })
            except (OSError, ValueError):
                continue

    return files


def get_index_paths(index):
    """Extrait les chemins relatifs de l'index."""
    paths = set()
    for f in index.get("fichiers", []):
        p = f.get("chemin_relatif", "")
        if p:
            paths.add(p.replace("\\", "/"))
    return paths


def cmd_scan(args):
    """Scan rapide : stats et alertes."""
    index = load_index()
    local_files = scan_vault()
    index_paths = get_index_paths(index)
    local_paths = set(f["path"].replace("\\", "/") for f in local_files)

    print("=== Sync Checker — Scan rapide ===\n")

    # Stats
    print(f"Fichiers locaux (VAULT)  : {len(local_files)}")
    print(f"Fichiers dans l'index    : {index['stats']['total_fichiers']}")
    print(f"Date du dernier index    : {index.get('date_scan', 'inconnu')}")
    print()

    # Diff
    only_local = local_paths - index_paths
    only_index = index_paths - local_paths

    if only_local:
        print(f"⚠️  {len(only_local)} fichiers locaux NON indexes :")
        for p in sorted(only_local)[:15]:
            print(f"   + {p}")
        if len(only_local) > 15:
            print(f"   ... et {len(only_local) - 15} autres")
        print()

    if only_index:
        print(f"⚠️  {len(only_index)} fichiers dans l'index ABSENTS localement :")
        for p in sorted(only_index)[:15]:
            print(f"   - {p}")
        if len(only_index) > 15:
            print(f"   ... et {len(only_index) - 15} autres")
        print()

    if not only_local and not only_index:
        print("✅ Index et VAULT parfaitement synchronises")
        print()

    # Extensions
    ext_count = defaultdict(int)
    for f in local_files:
        ext_count[f["ext"]] += 1
    print("Extensions :")
    for ext, count in sorted(ext_count.items(), key=lambda x: x[1], reverse=True):
        print(f"  {ext or '(sans)':8s} : {count}")
    print()

    # Alertes
    gdocs = [f for f in local_files if f["ext"] == ".gdoc"]
    empties = [f for f in local_files if f["size"] < 100]
    huge = [f for f in local_files if f["size"] > 10 * 1024 * 1024]

    if gdocs:
        print(f"⚠️  {len(gdocs)} fichiers .gdoc (raccourcis Drive, non editables localement)")
    if empties:
        print(f"⚠️  {len(empties)} fichiers vides ou quasi-vides (<100 octets)")
    if huge:
        print(f"ℹ️  {len(huge)} fichiers > 10 Mo")

    # Total size
    total_size = sum(f["size"] for f in local_files)
    print(f"\nTaille totale : {total_size / (1024*1024):.0f} Mo")


def cmd_orphans(args):
    """Fichiers locaux absents de l'index."""
    index = load_index()
    local_files = scan_vault()
    index_paths = get_index_paths(index)

    orphans = [f for f in local_files if f["path"].replace("\\", "/") not in index_paths]

    if not orphans:
        print("✅ Aucun orphelin — tous les fichiers locaux sont dans l'index")
        return

    print(f"=== {len(orphans)} fichiers locaux non indexes ===\n")
    orphans.sort(key=lambda x: x["path"])
    for f in orphans:
        size = f"{f['size_kb']:.0f} Ko" if f["size_kb"] < 1024 else f"{f['size_kb']/1024:.1f} Mo"
        print(f"  {f['path']}  ({size})")


def cmd_stale(args):
    """Fichiers non modifies depuis longtemps."""
    local_files = scan_vault()
    cutoff = datetime.now() - timedelta(days=args.days)
    stale = [f for f in local_files if f["modified"] < cutoff and f["ext"] not in [".gdoc", ".png"]]
    stale.sort(key=lambda x: x["modified"])

    print(f"=== {len(stale)} fichiers non modifies depuis {args.days} jours ===\n")

    if not stale:
        print("✅ Tous les fichiers ont ete modifies recemment")
        return

    # Group by age range
    now = datetime.now()
    ranges = [
        (365, "Plus d'un an"),
        (180, "6-12 mois"),
        (90, "3-6 mois"),
        (args.days, f"{args.days}-90 jours"),
    ]

    for threshold, label in ranges:
        group = [f for f in stale if (now - f["modified"]).days >= threshold]
        if group:
            print(f"--- {label} ({len(group)} fichiers) ---")
            for f in group[:10]:
                age = (now - f["modified"]).days
                print(f"  {f['name']}  ({age}j)")
            if len(group) > 10:
                print(f"  ... et {len(group) - 10} autres")
            print()
            # Remove from stale to avoid duplicates
            stale = [f for f in stale if f not in group]


def cmd_gdoc(args):
    """Liste les fichiers .gdoc."""
    local_files = scan_vault()
    gdocs = [f for f in local_files if f["ext"] == ".gdoc"]

    if not gdocs:
        print("✅ Aucun fichier .gdoc dans le VAULT")
        return

    print(f"=== {len(gdocs)} fichiers .gdoc (raccourcis Drive) ===\n")
    print("Ces fichiers sont des raccourcis vers des Google Docs sur le Drive.")
    print("Ils ne sont PAS editables localement et ne contiennent pas de texte.\n")
    for f in sorted(gdocs, key=lambda x: x["path"]):
        print(f"  {f['path']}")


def cmd_extensions(args):
    """Repartition par extension."""
    local_files = scan_vault()
    by_ext = defaultdict(lambda: {"count": 0, "size": 0})

    for f in local_files:
        by_ext[f["ext"]]["count"] += 1
        by_ext[f["ext"]]["size"] += f["size"]

    print("=== Repartition par extension ===\n")
    print(f"{'Extension':10s} {'Fichiers':>10s} {'Taille':>12s} {'% Taille':>10s}")
    print("-" * 44)

    total_size = sum(v["size"] for v in by_ext.values())
    for ext, data in sorted(by_ext.items(), key=lambda x: x[1]["size"], reverse=True):
        size_str = f"{data['size']/1024:.0f} Ko" if data["size"] < 1024*1024 else f"{data['size']/(1024*1024):.1f} Mo"
        pct = round(data["size"] / total_size * 100) if total_size > 0 else 0
        print(f"{ext or '(sans)':10s} {data['count']:>10d} {size_str:>12s} {pct:>9d}%")


def cmd_sizes(args):
    """Top fichiers par taille."""
    local_files = scan_vault()
    local_files.sort(key=lambda x: x["size"], reverse=True)

    top_n = args.top or 20
    print(f"=== Top {top_n} fichiers par taille ===\n")

    for i, f in enumerate(local_files[:top_n], 1):
        if f["size"] >= 1024 * 1024:
            size_str = f"{f['size']/(1024*1024):.1f} Mo"
        else:
            size_str = f"{f['size']/1024:.0f} Ko"
        print(f"  {i:2d}. {size_str:>10s}  {f['path']}")


def cmd_empty(args):
    """Fichiers vides ou quasi-vides."""
    local_files = scan_vault()
    threshold = args.threshold or 100
    empties = [f for f in local_files if f["size"] < threshold]

    if not empties:
        print(f"✅ Aucun fichier < {threshold} octets")
        return

    print(f"=== {len(empties)} fichiers < {threshold} octets ===\n")
    empties.sort(key=lambda x: x["size"])
    for f in empties:
        print(f"  {f['size']:>6d} o  {f['path']}")


def cmd_report(args):
    """Rapport markdown complet."""
    index = load_index()
    local_files = scan_vault()
    index_paths = get_index_paths(index)
    local_paths = set(f["path"].replace("\\", "/") for f in local_files)
    now = datetime.now()

    only_local = sorted(local_paths - index_paths)
    only_index = sorted(index_paths - local_paths)

    # Extensions
    by_ext = defaultdict(lambda: {"count": 0, "size": 0})
    for f in local_files:
        by_ext[f["ext"]]["count"] += 1
        by_ext[f["ext"]]["size"] += f["size"]

    # Stale
    cutoff_90 = now - timedelta(days=90)
    stale_90 = [f for f in local_files if f["modified"] < cutoff_90 and f["ext"] not in [".gdoc", ".png"]]

    # Gdoc
    gdocs = [f for f in local_files if f["ext"] == ".gdoc"]

    # Empty
    empties = [f for f in local_files if f["size"] < 100]

    # Big files
    big = sorted(local_files, key=lambda x: x["size"], reverse=True)[:10]

    total_size = sum(f["size"] for f in local_files)

    lines = []
    lines.append(f"# Rapport de synchronisation — {now.strftime('%Y-%m-%d')}")
    lines.append("")
    lines.append("## Resume")
    lines.append("")
    lines.append(f"| Metrique | Valeur |")
    lines.append(f"|----------|--------|")
    lines.append(f"| Fichiers locaux | {len(local_files)} |")
    lines.append(f"| Fichiers dans l'index | {index['stats']['total_fichiers']} |")
    lines.append(f"| Taille totale | {total_size/(1024*1024):.0f} Mo |")
    lines.append(f"| Non indexes (locaux) | {len(only_local)} |")
    lines.append(f"| Absents localement (index) | {len(only_index)} |")
    lines.append(f"| Fichiers .gdoc | {len(gdocs)} |")
    lines.append(f"| Fichiers vides (<100o) | {len(empties)} |")
    lines.append(f"| Non modifies >90j | {len(stale_90)} |")
    lines.append(f"| Date index | {index.get('date_scan', 'inconnu')} |")
    lines.append("")

    # Sync status
    if only_local or only_index:
        lines.append("## Differences index vs local")
        lines.append("")
        if only_local:
            lines.append(f"### Fichiers locaux NON indexes ({len(only_local)})")
            lines.append("")
            for p in only_local:
                lines.append(f"- `{p}`")
            lines.append("")
        if only_index:
            lines.append(f"### Fichiers dans l'index ABSENTS localement ({len(only_index)})")
            lines.append("")
            for p in only_index:
                lines.append(f"- `{p}`")
            lines.append("")
    else:
        lines.append("## Synchronisation")
        lines.append("")
        lines.append("✅ Index et VAULT parfaitement synchronises.")
        lines.append("")

    # Extensions
    lines.append("## Repartition par extension")
    lines.append("")
    lines.append(f"| Extension | Fichiers | Taille |")
    lines.append(f"|-----------|----------|--------|")
    for ext, data in sorted(by_ext.items(), key=lambda x: x[1]["size"], reverse=True):
        size_str = f"{data['size']/1024:.0f} Ko" if data["size"] < 1024*1024 else f"{data['size']/(1024*1024):.1f} Mo"
        lines.append(f"| {ext or '(sans)'} | {data['count']} | {size_str} |")
    lines.append("")

    # Top files
    lines.append("## Top 10 fichiers par taille")
    lines.append("")
    for i, f in enumerate(big, 1):
        size_str = f"{f['size']/(1024*1024):.1f} Mo" if f["size"] >= 1024*1024 else f"{f['size']/1024:.0f} Ko"
        lines.append(f"{i}. **{size_str}** — `{f['path']}`")
    lines.append("")

    # Gdoc
    if gdocs:
        lines.append(f"## Fichiers .gdoc ({len(gdocs)})")
        lines.append("")
        lines.append("Raccourcis Google Docs — non editables localement.")
        lines.append("")
        for f in sorted(gdocs, key=lambda x: x["path"]):
            lines.append(f"- `{f['path']}`")
        lines.append("")

    # Empty
    if empties:
        lines.append(f"## Fichiers vides ({len(empties)})")
        lines.append("")
        for f in sorted(empties, key=lambda x: x["size"]):
            lines.append(f"- `{f['path']}` ({f['size']} octets)")
        lines.append("")

    lines.append("---")
    lines.append(f"*Rapport genere par `sync_checker.py` — {now.strftime('%Y-%m-%d %H:%M')}*")

    md = "\n".join(lines)

    if args.stdout:
        print(md)
    else:
        SUIVI_DIR.mkdir(parents=True, exist_ok=True)
        output = SUIVI_DIR / f"sync-report-{now.strftime('%Y-%m-%d')}.md"
        output.write_text(md, encoding="utf-8")
        print(f"Rapport genere : {output}")
        print(f"  Local: {len(local_files)} | Index: {index['stats']['total_fichiers']} | Diff: +{len(only_local)}/-{len(only_index)}")


def main():
    parser = argparse.ArgumentParser(description="Comparateur Drive vs VAULT local")
    parser.add_argument("--stdout", action="store_true", help="Afficher sans ecrire")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("scan", help="Scan rapide")
    sub.add_parser("orphans", help="Fichiers locaux non indexes")

    stale_p = sub.add_parser("stale", help="Fichiers non modifies depuis longtemps")
    stale_p.add_argument("--days", type=int, default=60, help="Seuil en jours (defaut: 60)")

    sub.add_parser("gdoc", help="Liste les .gdoc")
    sub.add_parser("extensions", help="Repartition par extension")

    sizes_p = sub.add_parser("sizes", help="Top fichiers par taille")
    sizes_p.add_argument("--top", type=int, default=20, help="Nombre de fichiers (defaut: 20)")

    empty_p = sub.add_parser("empty", help="Fichiers vides")
    empty_p.add_argument("--threshold", type=int, default=100, help="Seuil en octets (defaut: 100)")

    report_p = sub.add_parser("report", help="Rapport markdown complet")
    report_p.add_argument("--stdout", action="store_true", dest="report_stdout")

    args = parser.parse_args()

    cmds = {
        "scan": cmd_scan,
        "orphans": cmd_orphans,
        "stale": cmd_stale,
        "gdoc": cmd_gdoc,
        "extensions": cmd_extensions,
        "sizes": cmd_sizes,
        "empty": cmd_empty,
        "report": cmd_report,
    }

    if args.command:
        # Pass stdout flag to report if needed
        if args.command == "report" and hasattr(args, "report_stdout"):
            args.stdout = args.report_stdout
        cmds[args.command](args)
    else:
        cmd_scan(args)


if __name__ == "__main__":
    main()
