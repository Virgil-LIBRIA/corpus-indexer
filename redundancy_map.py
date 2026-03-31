#!/usr/bin/env python3
"""
redundancy_map.py — Detecteur de redondance contenu du corpus
==============================================================
Trouve les passages dupliques ou quasi-dupliques entre fichiers differents.
Utilise le shingling (n-grammes hashes) pour detecter les chevauchements.

Usage:
    python redundancy_map.py                        # rapport complet
    python redundancy_map.py scan                   # scan + resume console
    python redundancy_map.py pairs                  # paires les plus redondantes
    python redundancy_map.py file NOM               # redondances d'un fichier
    python redundancy_map.py pilier ETH             # redondances dans un pilier
    python redundancy_map.py cross                  # redondances inter-piliers
    python redundancy_map.py passages NOM1 NOM2     # passages communs entre 2 fichiers
    python redundancy_map.py export                 # export JSON
    python redundancy_map.py --threshold 0.3        # seuil Jaccard (defaut 0.15)
"""

import argparse
import hashlib
import json
import os
import re
import sys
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
INDEX_PATH = HERE / "corpus_index.json"
OUTPUT_DIR = HERE / "redundancy_output"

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

# ── Utilitaires ──────────────────────────────────────────────────────

def normalize(text):
    """Normalise le texte pour la comparaison."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def shingle(text, k=5):
    """Genere des k-shingles (n-grammes de mots) hashes."""
    words = normalize(text).split()
    if len(words) < k:
        return set()
    return {hashlib.md5(" ".join(words[i:i+k]).encode()).hexdigest()[:12]
            for i in range(len(words) - k + 1)}


def jaccard(set_a, set_b):
    """Similarite de Jaccard entre deux ensembles."""
    if not set_a or not set_b:
        return 0.0
    inter = len(set_a & set_b)
    union = len(set_a | set_b)
    return inter / union if union > 0 else 0.0


def overlap_coefficient(set_a, set_b):
    """Coefficient de chevauchement (sensible a l'inclusion)."""
    if not set_a or not set_b:
        return 0.0
    inter = len(set_a & set_b)
    return inter / min(len(set_a), len(set_b))


def paragraph_shingles(text, min_words=15, k=5):
    """Decoupe en paragraphes et genere les shingles par paragraphe."""
    paragraphs = re.split(r'\n\s*\n', text)
    result = []
    for para in paragraphs:
        para = para.strip()
        words = para.split()
        if len(words) >= min_words:
            sh = shingle(para, k)
            if sh:
                result.append({
                    "text": para[:500],
                    "words": len(words),
                    "shingles": sh,
                })
    return result


# ── Chargement ───────────────────────────────────────────────────────

def load_cache():
    """Charge le cache de recherche."""
    if not CACHE_PATH.exists():
        print(f"{RED}Cache introuvable. Lancez: python corpus_search.py --rebuild{RESET}")
        return {}
    with open(CACHE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "files" in data:
        return data["files"]
    return data


def load_index():
    """Charge l'index."""
    if not INDEX_PATH.exists():
        return {}
    with open(INDEX_PATH, encoding="utf-8") as f:
        return json.load(f)


def get_pilier(filename, index_data):
    """Recupere le pilier d'un fichier depuis l'index."""
    for f in index_data.get("fichiers", []):
        if f.get("nom", "") == filename:
            return f.get("pilier", "?")
    return "?"


# ── Analyse ──────────────────────────────────────────────────────────

def build_shingle_index(cache):
    """Construit l'index de shingles pour tous les fichiers."""
    files = {}
    total = len(cache)

    for i, (fname, entry) in enumerate(cache.items()):
        text = entry.get("text", "") if isinstance(entry, dict) else entry
        if not text or len(text) < 100:
            continue

        sh = shingle(text)
        if not sh:
            continue

        pilier = entry.get("pilier", "?") if isinstance(entry, dict) else "?"
        chars = len(text)
        words = len(text.split())

        files[fname] = {
            "shingles": sh,
            "pilier": pilier,
            "chars": chars,
            "words": words,
            "text": text,
        }

        if (i + 1) % 20 == 0:
            print(f"  {i+1}/{total} fichiers indexes...", end="\r")

    print(f"  {len(files)} fichiers indexes.                    ")
    return files


def find_redundant_pairs(files, threshold=0.15):
    """Trouve les paires de fichiers avec chevauchement superieur au seuil."""
    fnames = sorted(files.keys())
    pairs = []

    total_comparisons = len(fnames) * (len(fnames) - 1) // 2
    done = 0

    for i in range(len(fnames)):
        for j in range(i + 1, len(fnames)):
            a, b = fnames[i], fnames[j]
            sa, sb = files[a]["shingles"], files[b]["shingles"]

            jac = jaccard(sa, sb)
            if jac >= threshold:
                ovl = overlap_coefficient(sa, sb)
                shared = len(sa & sb)

                # Determiner la direction (qui est inclus dans qui)
                if len(sa) < len(sb):
                    smaller, larger = a, b
                    inclusion = shared / len(sa) if sa else 0
                else:
                    smaller, larger = b, a
                    inclusion = shared / len(sb) if sb else 0

                pairs.append({
                    "file_a": a,
                    "file_b": b,
                    "jaccard": round(jac, 4),
                    "overlap": round(ovl, 4),
                    "inclusion": round(inclusion, 4),
                    "shared_shingles": shared,
                    "pilier_a": files[a]["pilier"],
                    "pilier_b": files[b]["pilier"],
                    "words_a": files[a]["words"],
                    "words_b": files[b]["words"],
                    "smaller": smaller,
                    "larger": larger,
                })

            done += 1
            if done % 500 == 0:
                print(f"  {done}/{total_comparisons} comparaisons...", end="\r")

    print(f"  {total_comparisons} comparaisons terminees.              ")
    return sorted(pairs, key=lambda p: -p["jaccard"])


def find_shared_passages(text_a, text_b, min_words=20, k=5):
    """Trouve les passages partages entre deux textes."""
    paras_a = paragraph_shingles(text_a, min_words, k)
    paras_b = paragraph_shingles(text_b, min_words, k)

    matches = []
    for pa in paras_a:
        for pb in paras_b:
            sim = jaccard(pa["shingles"], pb["shingles"])
            if sim > 0.3:
                matches.append({
                    "text_a": pa["text"],
                    "text_b": pb["text"],
                    "similarity": round(sim, 3),
                    "words_a": pa["words"],
                    "words_b": pb["words"],
                })

    return sorted(matches, key=lambda m: -m["similarity"])


# ── Statistiques ─────────────────────────────────────────────────────

def compute_stats(pairs, files, index_data):
    """Calcule les statistiques de redondance."""
    # Score de redondance par fichier
    file_scores = defaultdict(lambda: {"total_jaccard": 0, "pairs": 0, "max_jaccard": 0, "partners": []})

    for p in pairs:
        for f in [p["file_a"], p["file_b"]]:
            file_scores[f]["total_jaccard"] += p["jaccard"]
            file_scores[f]["pairs"] += 1
            file_scores[f]["max_jaccard"] = max(file_scores[f]["max_jaccard"], p["jaccard"])
        file_scores[p["file_a"]]["partners"].append(p["file_b"])
        file_scores[p["file_b"]]["partners"].append(p["file_a"])

    # Top redondants
    top_redundant = sorted(
        [(fname, data) for fname, data in file_scores.items()],
        key=lambda x: -x[1]["total_jaccard"]
    )

    # Par pilier
    pilier_redundancy = defaultdict(lambda: {"internal": 0, "cross": 0, "pairs": 0})
    for p in pairs:
        pa, pb = p["pilier_a"], p["pilier_b"]
        if pa == pb and pa != "?":
            pilier_redundancy[pa]["internal"] += 1
        else:
            if pa != "?":
                pilier_redundancy[pa]["cross"] += 1
            if pb != "?":
                pilier_redundancy[pb]["cross"] += 1
        pilier_redundancy[pa]["pairs"] += 1
        pilier_redundancy[pb]["pairs"] += 1

    # Fichiers potentiellement fusionnables (inclusion > 70%)
    mergeable = [p for p in pairs if p["inclusion"] > 0.7]

    return {
        "total_pairs": len(pairs),
        "top_redundant": top_redundant[:20],
        "pilier_redundancy": dict(pilier_redundancy),
        "mergeable": sorted(mergeable, key=lambda p: -p["inclusion"]),
        "file_scores": file_scores,
    }


# ── Affichage ────────────────────────────────────────────────────────

def print_scan(pairs, files, stats):
    """Resume console du scan."""
    print(f"\n{BOLD}{'=' * 65}")
    print(f"  CARTE DE REDONDANCE DU CORPUS")
    print(f"{'=' * 65}{RESET}\n")

    print(f"  Fichiers analyses : {len(files)}")
    print(f"  Paires redondantes : {BOLD}{len(pairs)}{RESET}")
    if pairs:
        print(f"  Jaccard max : {BOLD}{pairs[0]['jaccard']:.2%}{RESET}")
        avg = sum(p["jaccard"] for p in pairs) / len(pairs)
        print(f"  Jaccard moyen : {avg:.2%}")

    # Distribution
    brackets = [(0.7, 1.0, "Quasi-identiques"), (0.4, 0.7, "Forte redondance"),
                (0.2, 0.4, "Redondance moderee"), (0.1, 0.2, "Faible redondance")]
    print(f"\n{BOLD}Distribution{RESET}")
    for lo, hi, label in brackets:
        count = sum(1 for p in pairs if lo <= p["jaccard"] < hi)
        if count > 0:
            bar = "#" * min(count, 40)
            print(f"  {label:25s} {count:4d} {bar}")

    # Fichiers potentiellement fusionnables
    mergeable = stats.get("mergeable", [])
    if mergeable:
        print(f"\n{BOLD}{RED}Fichiers potentiellement fusionnables{RESET} (inclusion > 70%)")
        for p in mergeable[:15]:
            print(f"  {p['smaller'][:35]:35s} inclus a {p['inclusion']:.0%} dans")
            print(f"    {p['larger'][:50]}")


def print_pairs(pairs, top_n=25):
    """Affiche les paires les plus redondantes."""
    print(f"\n{BOLD}Top {top_n} paires redondantes{RESET}\n")
    print(f"{'Fichier A':35s} {'Fichier B':35s} {'Jaccard':>8s} {'Overlap':>8s} {'Type':>8s}")
    print("-" * 98)

    for p in pairs[:top_n]:
        ca = PILIER_COLORS.get(p["pilier_a"], "")
        cb = PILIER_COLORS.get(p["pilier_b"], "")
        cross = "CROSS" if p["pilier_a"] != p["pilier_b"] else "intra"
        print(f"  {ca}{p['file_a'][:33]:33s}{RESET} {cb}{p['file_b'][:33]:33s}{RESET} "
              f"{p['jaccard']:7.1%} {p['overlap']:7.1%} {cross:>6s}")


def print_file_redundancy(fname, pairs, files, stats):
    """Affiche les redondances d'un fichier specifique."""
    # Chercher le fichier (match partiel)
    matched = None
    for f in files:
        if fname.lower() in f.lower():
            matched = f
            break
    if not matched:
        print(f"{RED}Fichier '{fname}' non trouve.{RESET}")
        return

    print(f"\n{BOLD}Redondances de : {matched}{RESET}")
    print(f"  Pilier: {files[matched]['pilier']} | {files[matched]['words']} mots")

    file_pairs = [p for p in pairs if matched in (p["file_a"], p["file_b"])]
    if not file_pairs:
        print(f"\n  {GREEN}Aucune redondance detectee.{RESET}")
        return

    print(f"  {len(file_pairs)} fichiers chevauchants\n")

    for p in file_pairs[:20]:
        other = p["file_b"] if p["file_a"] == matched else p["file_a"]
        other_pil = p["pilier_b"] if p["file_a"] == matched else p["pilier_a"]
        color = PILIER_COLORS.get(other_pil, "")
        direction = ""
        if p["inclusion"] > 0.5:
            if p["smaller"] == matched:
                direction = f" {RED}<- contenu dans{RESET}"
            else:
                direction = f" {YELLOW}-> contient{RESET}"
        print(f"  {color}{other[:45]:45s}{RESET} [{other_pil:4s}] Jaccard={p['jaccard']:.1%} "
              f"Overlap={p['overlap']:.1%}{direction}")


def print_pilier_redundancy(pilier, pairs, files):
    """Affiche les redondances d'un pilier."""
    pilier = pilier.upper()
    pil_pairs = [p for p in pairs if p["pilier_a"] == pilier or p["pilier_b"] == pilier]

    if not pil_pairs:
        print(f"{YELLOW}Aucune redondance pour {pilier}.{RESET}")
        return

    internal = [p for p in pil_pairs if p["pilier_a"] == p["pilier_b"]]
    cross = [p for p in pil_pairs if p["pilier_a"] != p["pilier_b"]]

    color = PILIER_COLORS.get(pilier, "")
    print(f"\n{BOLD}Redondances du pilier {color}{pilier}{RESET}")
    print(f"  Internes: {len(internal)} paires")
    print(f"  Inter-piliers: {len(cross)} paires\n")

    if internal:
        print(f"  {BOLD}Top redondances internes{RESET}")
        for p in internal[:10]:
            print(f"    {p['file_a'][:30]:30s} <-> {p['file_b'][:30]:30s} {p['jaccard']:.1%}")

    if cross:
        print(f"\n  {BOLD}Top redondances inter-piliers{RESET}")
        for p in cross[:10]:
            other_pil = p["pilier_b"] if p["pilier_a"] == pilier else p["pilier_a"]
            other = p["file_b"] if p["pilier_a"] == pilier else p["file_a"]
            oc = PILIER_COLORS.get(other_pil, "")
            print(f"    {color}{(p['file_a'] if p['pilier_a']==pilier else p['file_b'])[:28]:28s}{RESET} "
                  f"<-> {oc}{other[:28]:28s}{RESET} [{other_pil}] {p['jaccard']:.1%}")


def print_cross_pilier(pairs):
    """Affiche les redondances inter-piliers."""
    cross = [p for p in pairs if p["pilier_a"] != p["pilier_b"] and p["pilier_a"] != "?" and p["pilier_b"] != "?"]
    if not cross:
        print(f"{GREEN}Aucune redondance inter-piliers.{RESET}")
        return

    # Grouper par paire de piliers
    by_pils = defaultdict(list)
    for p in cross:
        key = tuple(sorted([p["pilier_a"], p["pilier_b"]]))
        by_pils[key].append(p)

    print(f"\n{BOLD}Redondances inter-piliers{RESET}\n")
    for pils, ps in sorted(by_pils.items(), key=lambda x: -len(x[1])):
        avg_jac = sum(p["jaccard"] for p in ps) / len(ps)
        ca = PILIER_COLORS.get(pils[0], "")
        cb = PILIER_COLORS.get(pils[1], "")
        print(f"  {ca}{pils[0]}{RESET} <-> {cb}{pils[1]}{RESET} : {len(ps)} paires, Jaccard moy {avg_jac:.1%}")
        for p in sorted(ps, key=lambda x: -x["jaccard"])[:5]:
            print(f"    {p['file_a'][:28]:28s} <-> {p['file_b'][:28]:28s} {p['jaccard']:.1%}")
        print()


def print_passages(fname_a, fname_b, files):
    """Affiche les passages partages entre deux fichiers."""
    matched_a = matched_b = None
    for f in files:
        if fname_a.lower() in f.lower() and not matched_a:
            matched_a = f
        if fname_b.lower() in f.lower() and not matched_b:
            matched_b = f

    if not matched_a or not matched_b:
        print(f"{RED}Fichier(s) non trouve(s): {fname_a}, {fname_b}{RESET}")
        return

    print(f"\n{BOLD}Passages partages{RESET}")
    print(f"  A: {matched_a}")
    print(f"  B: {matched_b}\n")

    passages = find_shared_passages(files[matched_a]["text"], files[matched_b]["text"])

    if not passages:
        print(f"  {GREEN}Aucun passage significatif partage.{RESET}")
        return

    print(f"  {len(passages)} passages similaires trouves\n")

    for i, m in enumerate(passages[:10], 1):
        print(f"  {BOLD}--- Passage #{i} (similarite: {m['similarity']:.0%}) ---{RESET}")
        print(f"  {CYAN}[A]{RESET} {m['text_a'][:200]}")
        print(f"  {PURPLE}[B]{RESET} {m['text_b'][:200]}")
        print()


# ── Rapport Markdown ─────────────────────────────────────────────────

def generate_report(pairs, files, stats, output_path):
    """Genere le rapport Markdown."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = []
    lines.append(f"# Rapport de Redondance — {now}")
    lines.append("")
    lines.append(f"## Vue d'ensemble")
    lines.append(f"- Fichiers analyses : {len(files)}")
    lines.append(f"- Paires redondantes detectees : {len(pairs)}")
    if pairs:
        lines.append(f"- Jaccard max : {pairs[0]['jaccard']:.2%}")
        avg = sum(p['jaccard'] for p in pairs) / len(pairs)
        lines.append(f"- Jaccard moyen : {avg:.2%}")
    lines.append("")

    # Distribution
    lines.append("## Distribution")
    lines.append("")
    brackets = [(0.7, 1.0, "Quasi-identiques"), (0.4, 0.7, "Forte redondance"),
                (0.2, 0.4, "Moderee"), (0.15, 0.2, "Faible")]
    lines.append("| Categorie | Paires |")
    lines.append("|-----------|--------|")
    for lo, hi, label in brackets:
        count = sum(1 for p in pairs if lo <= p["jaccard"] < hi)
        lines.append(f"| {label} ({lo:.0%}-{hi:.0%}) | {count} |")
    lines.append("")

    # Top 30 paires
    lines.append("## Top 30 paires redondantes")
    lines.append("")
    lines.append("| Fichier A | Fichier B | Jaccard | Overlap | Type |")
    lines.append("|-----------|-----------|---------|---------|------|")
    for p in pairs[:30]:
        cross = "CROSS" if p["pilier_a"] != p["pilier_b"] else "intra"
        lines.append(f"| {p['file_a'][:30]} | {p['file_b'][:30]} | "
                     f"{p['jaccard']:.1%} | {p['overlap']:.1%} | {cross} |")
    lines.append("")

    # Fusionnables
    mergeable = stats.get("mergeable", [])
    if mergeable:
        lines.append("## Fichiers potentiellement fusionnables (inclusion > 70%)")
        lines.append("")
        lines.append("| Fichier inclus | Inclus dans | Inclusion | Jaccard |")
        lines.append("|----------------|-------------|-----------|---------|")
        for p in mergeable[:20]:
            lines.append(f"| {p['smaller'][:30]} | {p['larger'][:30]} | "
                         f"{p['inclusion']:.0%} | {p['jaccard']:.1%} |")
        lines.append("")

    # Top fichiers redondants
    lines.append("## Top 20 fichiers les plus redondants")
    lines.append("")
    lines.append("| Fichier | Paires | Jaccard total | Max |")
    lines.append("|---------|--------|---------------|-----|")
    for fname, data in stats["top_redundant"][:20]:
        lines.append(f"| {fname[:35]} | {data['pairs']} | "
                     f"{data['total_jaccard']:.2f} | {data['max_jaccard']:.1%} |")
    lines.append("")

    # Inter-piliers
    cross = [p for p in pairs if p["pilier_a"] != p["pilier_b"] and p["pilier_a"] != "?" and p["pilier_b"] != "?"]
    if cross:
        lines.append("## Redondances inter-piliers")
        lines.append("")
        by_pils = defaultdict(list)
        for p in cross:
            key = tuple(sorted([p["pilier_a"], p["pilier_b"]]))
            by_pils[key].append(p)
        for pils, ps in sorted(by_pils.items(), key=lambda x: -len(x[1])):
            lines.append(f"### {pils[0]} <-> {pils[1]} ({len(ps)} paires)")
            lines.append("")
            for p in sorted(ps, key=lambda x: -x["jaccard"])[:5]:
                lines.append(f"- {p['file_a'][:30]} <-> {p['file_b'][:30]} — {p['jaccard']:.1%}")
            lines.append("")

    report = "\n".join(lines)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"[REDUNDANCY] Rapport: {output_path}")


# ── CLI ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Redundancy Mapper — Detecteur de redondance contenu")
    parser.add_argument("command", nargs="?", default="scan",
                        choices=["scan", "pairs", "file", "pilier", "cross", "passages", "export", "report"],
                        help="Commande (defaut: scan)")
    parser.add_argument("args", nargs="*", help="Arguments (nom fichier, pilier, etc.)")
    parser.add_argument("--threshold", type=float, default=0.15,
                        help="Seuil Jaccard minimum (defaut: 0.15)")
    parser.add_argument("--top", type=int, default=25, help="Nombre de resultats")
    parser.add_argument("--output-dir", default=None, help="Dossier de sortie")

    args = parser.parse_args()
    output_dir = Path(args.output_dir) if args.output_dir else OUTPUT_DIR

    # Charger
    print(f"{DIM}Chargement du cache...{RESET}")
    cache = load_cache()
    index_data = load_index()
    if not cache:
        return 1

    # Construire l'index de shingles
    print(f"{DIM}Construction des shingles...{RESET}")
    files = build_shingle_index(cache)
    print(f"{GREEN}{len(files)} fichiers indexes{RESET}")

    # Trouver les paires
    print(f"{DIM}Recherche de redondances (seuil Jaccard >= {args.threshold:.0%})...{RESET}")
    pairs = find_redundant_pairs(files, args.threshold)
    stats = compute_stats(pairs, files, index_data)
    print(f"{GREEN}{len(pairs)} paires redondantes trouvees{RESET}")

    # Executer la commande
    if args.command == "scan":
        print_scan(pairs, files, stats)

    elif args.command == "pairs":
        print_pairs(pairs, args.top)

    elif args.command == "file":
        if not args.args:
            print(f"{YELLOW}Usage: redundancy_map.py file NOM_FICHIER{RESET}")
            return 1
        print_file_redundancy(args.args[0], pairs, files, stats)

    elif args.command == "pilier":
        if not args.args:
            print(f"{YELLOW}Usage: redundancy_map.py pilier ETH{RESET}")
            return 1
        print_pilier_redundancy(args.args[0], pairs, files)

    elif args.command == "cross":
        print_cross_pilier(pairs)

    elif args.command == "passages":
        if len(args.args) < 2:
            print(f"{YELLOW}Usage: redundancy_map.py passages FICHIER_A FICHIER_B{RESET}")
            return 1
        print_passages(args.args[0], args.args[1], files)

    elif args.command == "export":
        output_dir.mkdir(parents=True, exist_ok=True)
        export_path = output_dir / f"redundancy_{datetime.now().strftime('%Y-%m-%d')}.json"
        export = {
            "date": datetime.now().isoformat(),
            "files": len(files),
            "threshold": args.threshold,
            "pairs_count": len(pairs),
            "pairs": [{k: v for k, v in p.items() if k != "shingles"} for p in pairs[:200]],
            "mergeable": stats.get("mergeable", [])[:50],
            "top_redundant": [(f, {"pairs": d["pairs"], "max_jaccard": d["max_jaccard"],
                                    "total_jaccard": round(d["total_jaccard"], 3)})
                               for f, d in stats["top_redundant"][:30]],
        }
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(export, f, indent=2, ensure_ascii=False)
        print(f"[REDUNDANCY] Export: {export_path}")

    elif args.command == "report":
        # Console
        print_scan(pairs, files, stats)
        print_pairs(pairs, 15)

        # Markdown
        md_path = output_dir / f"redundancy_{datetime.now().strftime('%Y-%m-%d')}.md"
        generate_report(pairs, files, stats, md_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
