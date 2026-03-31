#!/usr/bin/env python3
"""
Corpus Indexer CLI — Consulte et analyse l'index du VAULT VISION.

Commandes :
    stats                        Vue d'ensemble du corpus
    list                         Lister les fichiers
    list --pilier PZ             Filtrer par pilier
    list --type ebauche          Filtrer par type
    list --sort size             Trier par taille (defaut: path)
    show CHEMIN                  Détail complet d'un fichier
    search TERME                 Recherche dans les noms de fichiers
    concepts                     Fichiers par concept détecté
    concepts --concept point-zero  Fichiers contenant un concept spécifique
    doublons                     Lister tous les doublons détectés
    doublons --hash              Doublons exacts uniquement
    doublons --nom               Doublons par nom similaire uniquement
    piliers                      Répartition par pilier
    types                        Répartition par type documentaire
    top                          Top 20 fichiers les plus volumineux
    coverage                     Couverture des concepts du glossaire
    orphelins                    Fichiers sans pilier détecté
    export --format csv          Export CSV de l'index
    export --format md           Export Markdown
"""

import json
import csv
import sys
import re
import unicodedata
from pathlib import Path
from collections import defaultdict

SCRIPT_DIR = Path(__file__).parent
INDEX_PATH = SCRIPT_DIR / "corpus_index.json"


def load_index():
    """Charge l'index JSON."""
    if not INDEX_PATH.exists():
        print("❌ Index introuvable. Lancez d'abord : python build_index.py")
        sys.exit(1)
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize(text):
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower()


# --- Commandes ---

def cmd_stats(index, args):
    """Affiche les statistiques globales."""
    s = index["stats"]
    print("=" * 55)
    print("  CORPUS INDEXER — Statistiques")
    print("=" * 55)
    print(f"\n  📅 Dernière indexation : {index['date_scan'][:19]}")
    print(f"  📂 Source : {index['vault_path']}")
    print(f"\n  📊 Total fichiers     : {s['total_fichiers']}")
    print(f"  📄 Avec contenu       : {s['fichiers_avec_contenu']}")
    print(f"  💾 Taille totale      : {s['total_taille_lisible']}")
    print(f"  📝 Caractères         : {s['total_caracteres']:,}")
    print(f"  📖 Mots               : {s['total_mots']:,}")
    print(f"  📃 Paragraphes        : {s['total_paragraphes']:,}")
    print(f"  📚 Pages estimées     : {s['total_pages_estimees']}")
    print(f"\n  🔗 Concepts détectés  : {len(s['concepts_couverture'])}/65")
    print(f"  🔄 Doublons (hash)    : {s['doublons_hash']}")
    print(f"  🔄 Doublons (nom)     : {s['doublons_nom_similaire']}")

    print("\n  Extensions :")
    for ext, count in sorted(s["par_extension"].items(), key=lambda x: -x[1]):
        print(f"    {ext:8s} : {count}")


def cmd_list(index, args):
    """Liste les fichiers avec filtres optionnels."""
    files = index["fichiers"]

    # Filtres
    pilier = get_arg(args, "--pilier")
    doc_type = get_arg(args, "--type")
    sort_by = get_arg(args, "--sort", "path")
    has_content = "--content" in args
    doublons_only = "--doublons" in args

    if pilier:
        files = [f for f in files if f["pilier"] == pilier.upper()]
    if doc_type:
        files = [f for f in files if f["type"] == doc_type.lower()]
    if has_content:
        files = [f for f in files if f["contenu"]]
    if doublons_only:
        files = [f for f in files if f["est_doublon"]]

    # Tri
    if sort_by == "size":
        files = sorted(files, key=lambda x: -x["taille_octets"])
    elif sort_by == "concepts":
        files = sorted(files, key=lambda x: -x["nb_concepts"])
    elif sort_by == "name":
        files = sorted(files, key=lambda x: x["nom"].lower())
    else:
        files = sorted(files, key=lambda x: x["chemin_relatif"])

    print(f"{'Pilier':8s} {'Type':10s} {'Taille':>10s} {'Concepts':>8s}  Fichier")
    print("-" * 80)
    for f in files:
        nb = f.get("nb_concepts", 0)
        concepts_str = str(nb) if nb else "-"
        doublon_mark = " 🔄" if f.get("est_doublon") else ""
        print(f"{f['pilier']:8s} {f['type']:10s} {f['taille_lisible']:>10s} {concepts_str:>8s}  {f['nom']}{doublon_mark}")

    print(f"\n{len(files)} fichier(s)")


def cmd_show(index, args):
    """Affiche le détail d'un fichier."""
    if not args:
        print("Usage : show NOM_OU_CHEMIN")
        return

    query = normalize(" ".join(args))
    match = None
    for f in index["fichiers"]:
        if normalize(f["chemin_relatif"]) == query or normalize(f["nom"]) == query:
            match = f
            break
    if not match:
        # Recherche partielle
        candidates = [f for f in index["fichiers"] if query in normalize(f["chemin_relatif"]) or query in normalize(f["nom"])]
        if len(candidates) == 1:
            match = candidates[0]
        elif len(candidates) > 1:
            print(f"Plusieurs résultats pour '{' '.join(args)}' :")
            for c in candidates[:10]:
                print(f"  → {c['chemin_relatif']}")
            return
        else:
            print(f"Aucun fichier trouvé pour '{' '.join(args)}'")
            return

    print(f"\n{'=' * 55}")
    print(f"  {match['nom']}")
    print(f"{'=' * 55}")
    print(f"  Chemin   : {match['chemin_relatif']}")
    print(f"  Pilier   : {match['pilier']}")
    print(f"  Type     : {match['type']}")
    print(f"  Taille   : {match['taille_lisible']}")
    print(f"  Hash     : {match['hash']}")

    if match["contenu"]:
        c = match["contenu"]
        print(f"\n  📊 Contenu :")
        print(f"     Caractères  : {c['caracteres']:,}")
        print(f"     Mots        : {c['mots']:,}")
        print(f"     Paragraphes : {c['paragraphes']}")
        print(f"     Pages est.  : {c['pages_estimees']}")

    if match["concepts_detectes"]:
        print(f"\n  🔗 Concepts détectés ({match['nb_concepts']}) :")
        for concept in match["concepts_detectes"]:
            print(f"     • {concept}")

    if match["doublons_hash"]:
        print(f"\n  🔴 Doublons exacts (même hash) :")
        for d in match["doublons_hash"]:
            print(f"     → {d}")

    if match["doublons_nom"]:
        print(f"\n  🟡 Doublons potentiels (nom similaire) :")
        for d in match["doublons_nom"]:
            print(f"     → {d}")


def cmd_search(index, args):
    """Recherche dans les noms de fichiers."""
    if not args:
        print("Usage : search TERME")
        return
    query = normalize(" ".join(args))
    results = [f for f in index["fichiers"] if query in normalize(f["nom"]) or query in normalize(f["chemin_relatif"])]
    if not results:
        print(f"Aucun résultat pour '{' '.join(args)}'")
        return
    print(f"{'Pilier':8s} {'Type':10s}  Fichier")
    print("-" * 60)
    for f in results:
        print(f"{f['pilier']:8s} {f['type']:10s}  {f['chemin_relatif']}")
    print(f"\n{len(results)} résultat(s)")


def cmd_concepts(index, args):
    """Affiche les fichiers par concept détecté."""
    concept_id = get_arg(args, "--concept")

    if concept_id:
        files = [f for f in index["fichiers"] if concept_id in f.get("concepts_detectes", [])]
        print(f"Fichiers contenant le concept '{concept_id}' :")
        print("-" * 60)
        for f in sorted(files, key=lambda x: -x["nb_concepts"]):
            print(f"  [{f['pilier']:5s}] {f['nom']} ({f['nb_concepts']} concepts)")
        print(f"\n{len(files)} fichier(s)")
    else:
        # Vue d'ensemble
        concept_files = defaultdict(list)
        for f in index["fichiers"]:
            for c in f.get("concepts_detectes", []):
                concept_files[c].append(f["nom"])
        print(f"{'Concept':<35s} {'Fichiers':>8s}")
        print("-" * 45)
        for concept, files in sorted(concept_files.items(), key=lambda x: -len(x[1])):
            print(f"{concept:<35s} {len(files):>8d}")
        print(f"\n{len(concept_files)} concepts trouvés dans le corpus")


def cmd_doublons(index, args):
    """Liste les doublons détectés."""
    hash_only = "--hash" in args
    nom_only = "--nom" in args

    files = index["fichiers"]
    if hash_only:
        dupes = [f for f in files if f["doublons_hash"]]
    elif nom_only:
        dupes = [f for f in files if f["doublons_nom"]]
    else:
        dupes = [f for f in files if f["est_doublon"]]

    if not dupes:
        print("✅ Aucun doublon détecté.")
        return

    # Grouper par hash pour les doublons exacts
    seen_hashes = set()
    print("🔄 Doublons détectés :\n")

    # Hash doublons
    if not nom_only:
        hash_groups = defaultdict(list)
        for f in files:
            if f["doublons_hash"]:
                hash_groups[f["hash"]].append(f)
        for h, group in hash_groups.items():
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            print(f"  🔴 Doublons exacts ({group[0]['taille_lisible']}) :")
            for f in group:
                print(f"     → {f['chemin_relatif']}")
            print()

    # Nom doublons
    if not hash_only:
        seen_names = set()
        for f in files:
            if f["doublons_nom"] and f["chemin_relatif"] not in seen_names:
                print(f"  🟡 Noms similaires : {f['nom']}")
                print(f"     → {f['chemin_relatif']}")
                for d in f["doublons_nom"]:
                    print(f"     → {d}")
                    seen_names.add(d)
                seen_names.add(f["chemin_relatif"])
                print()

    print(f"Total : {len(dupes)} fichier(s) impliqués dans des doublons")


def cmd_piliers(index, args):
    """Répartition par pilier."""
    pilier_data = defaultdict(lambda: {"fichiers": 0, "chars": 0, "pages": 0})
    for f in index["fichiers"]:
        p = f["pilier"]
        pilier_data[p]["fichiers"] += 1
        if f["contenu"]:
            pilier_data[p]["chars"] += f["contenu"]["caracteres"]
            pilier_data[p]["pages"] += f["contenu"]["pages_estimees"]

    print(f"{'Pilier':<12s} {'Fichiers':>8s} {'Caractères':>12s} {'Pages est.':>10s}")
    print("-" * 45)
    for p, d in sorted(pilier_data.items(), key=lambda x: -x[1]["fichiers"]):
        print(f"{p:<12s} {d['fichiers']:>8d} {d['chars']:>12,} {d['pages']:>10.1f}")
    print("-" * 45)
    total_f = sum(d["fichiers"] for d in pilier_data.values())
    total_c = sum(d["chars"] for d in pilier_data.values())
    total_p = sum(d["pages"] for d in pilier_data.values())
    print(f"{'TOTAL':<12s} {total_f:>8d} {total_c:>12,} {total_p:>10.1f}")


def cmd_types(index, args):
    """Répartition par type documentaire."""
    type_data = defaultdict(lambda: {"fichiers": 0, "chars": 0})
    for f in index["fichiers"]:
        t = f["type"]
        type_data[t]["fichiers"] += 1
        if f["contenu"]:
            type_data[t]["chars"] += f["contenu"]["caracteres"]

    print(f"{'Type':<15s} {'Fichiers':>8s} {'Caractères':>12s}")
    print("-" * 37)
    for t, d in sorted(type_data.items(), key=lambda x: -x[1]["fichiers"]):
        print(f"{t:<15s} {d['fichiers']:>8d} {d['chars']:>12,}")


def cmd_top(index, args):
    """Top 20 fichiers les plus volumineux."""
    n = 20
    arg_n = get_arg(args, "--n")
    if arg_n and arg_n.isdigit():
        n = int(arg_n)

    files = sorted(index["fichiers"], key=lambda x: -x["taille_octets"])[:n]
    print(f"Top {n} fichiers par taille :\n")
    print(f"{'#':>3s}  {'Taille':>10s}  {'Pilier':8s}  Fichier")
    print("-" * 70)
    for i, f in enumerate(files, 1):
        print(f"{i:>3d}  {f['taille_lisible']:>10s}  {f['pilier']:8s}  {f['nom']}")


def cmd_coverage(index, args):
    """Couverture des concepts du glossaire dans le corpus."""
    s = index["stats"]
    coverage = s.get("concepts_couverture", {})

    # Charger le glossaire pour la liste complète
    glossaire_path = SCRIPT_DIR.parent / "glossaire_pz" / "glossaire_pz.json"
    all_concepts = []
    if glossaire_path.exists():
        with open(glossaire_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        all_concepts = [t["id"] for t in data["termes"]]

    found = set(coverage.keys())
    missing = [c for c in all_concepts if c not in found]

    print(f"Couverture des concepts du glossaire dans le corpus :")
    print(f"  ✅ Détectés : {len(found)}/{len(all_concepts)}")
    print(f"  ❌ Absents  : {len(missing)}/{len(all_concepts)}")

    print(f"\n{'Concept':<35s} {'Occurrences':>11s}")
    print("-" * 48)
    for concept, count in sorted(coverage.items(), key=lambda x: -x[1]):
        print(f"  ✅ {concept:<31s} {count:>8d}")

    if missing:
        print(f"\nConcepts non détectés :")
        for c in sorted(missing):
            print(f"  ❌ {c}")


def cmd_orphelins(index, args):
    """Fichiers sans pilier détecté."""
    orphans = [f for f in index["fichiers"] if f["pilier"] == "INCONNU"]
    if not orphans:
        print("✅ Tous les fichiers ont un pilier assigné.")
        return
    print(f"Fichiers sans pilier détecté ({len(orphans)}) :\n")
    for f in orphans:
        print(f"  {f['chemin_relatif']}")


def cmd_export(index, args):
    """Export de l'index en CSV ou Markdown."""
    fmt = get_arg(args, "--format", "csv")
    output = get_arg(args, "--output")

    if fmt == "csv":
        out_path = Path(output) if output else SCRIPT_DIR / "corpus_index.csv"
        with open(out_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["chemin", "nom", "extension", "pilier", "type", "taille_octets",
                             "caracteres", "mots", "pages_est", "nb_concepts", "est_doublon"])
            for entry in index["fichiers"]:
                c = entry["contenu"] or {}
                writer.writerow([
                    entry["chemin_relatif"], entry["nom"], entry["extension"],
                    entry["pilier"], entry["type"], entry["taille_octets"],
                    c.get("caracteres", ""), c.get("mots", ""), c.get("pages_estimees", ""),
                    entry["nb_concepts"], entry["est_doublon"],
                ])
        print(f"✅ Export CSV : {out_path}")

    elif fmt == "md":
        out_path = Path(output) if output else SCRIPT_DIR / "corpus_index.md"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# Index du Corpus VAULT VISION\n\n")
            f.write(f"*Généré le {index['date_scan'][:10]}*\n\n")
            s = index["stats"]
            f.write(f"- **{s['total_fichiers']}** fichiers\n")
            f.write(f"- **{s['total_taille_lisible']}** total\n")
            f.write(f"- **{s['total_pages_estimees']}** pages estimées\n")
            f.write(f"- **{len(s['concepts_couverture'])}**/65 concepts détectés\n\n")

            # Par pilier
            pilier_files = defaultdict(list)
            for entry in index["fichiers"]:
                pilier_files[entry["pilier"]].append(entry)

            for pilier in sorted(pilier_files.keys()):
                files = pilier_files[pilier]
                f.write(f"## {pilier} ({len(files)} fichiers)\n\n")
                f.write(f"| Fichier | Type | Taille | Concepts |\n")
                f.write(f"|---------|------|--------|----------|\n")
                for entry in sorted(files, key=lambda x: x["nom"]):
                    concepts = entry["nb_concepts"]
                    doublon = " 🔄" if entry["est_doublon"] else ""
                    f.write(f"| {entry['nom']}{doublon} | {entry['type']} | {entry['taille_lisible']} | {concepts} |\n")
                f.write("\n")
        print(f"✅ Export Markdown : {out_path}")


# --- Utilitaires ---

def get_arg(args, flag, default=None):
    """Récupère la valeur d'un argument --flag."""
    if flag in args:
        idx = args.index(flag)
        if idx + 1 < len(args) and not args[idx + 1].startswith("--"):
            return args[idx + 1]
        return True
    return default


COMMANDS = {
    "stats": cmd_stats,
    "list": cmd_list,
    "show": cmd_show,
    "search": cmd_search,
    "concepts": cmd_concepts,
    "doublons": cmd_doublons,
    "piliers": cmd_piliers,
    "types": cmd_types,
    "top": cmd_top,
    "coverage": cmd_coverage,
    "orphelins": cmd_orphelins,
    "export": cmd_export,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("--help", "-h"):
        print(__doc__)
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]

    if cmd not in COMMANDS:
        print(f"Commande inconnue : {cmd}")
        print(f"Commandes disponibles : {', '.join(COMMANDS.keys())}")
        return

    index = load_index()
    COMMANDS[cmd](index, args)


if __name__ == "__main__":
    main()
