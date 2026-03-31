#!/usr/bin/env python3
"""
structure_advisor.py — Analyseur de structure organisationnelle du VAULT VISION.
================================================================================
Detecte fichiers mal classes, desequilibres, anomalies de nommage,
et propose des recommandations de reorganisation.

Usage:
    python structure_advisor.py                   # rapport complet
    python structure_advisor.py health            # score de sante global
    python structure_advisor.py misplaced         # fichiers potentiellement mal classes
    python structure_advisor.py balance           # equilibre des dossiers
    python structure_advisor.py naming            # anomalies de nommage
    python structure_advisor.py depth             # analyse de profondeur
    python structure_advisor.py suggest           # suggestions de reorganisation
    python structure_advisor.py report            # rapport Markdown complet
"""

import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).parent
INDEX_PATH = HERE / "corpus_index.json"
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"

BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
PURPLE = "\033[35m"
RESET = "\033[0m"

# Mapping prefixes -> pilier attendu
PREFIX_PILIER = {
    "PZ": "PZ", "ETH": "ETH", "GQ": "GQ", "OSS": "OSS",
    "INT": "PZ", "ONR": "CONSCIENCE", "MC": "CONSCIENCE",
    "MT": "CONSCIENCE", "STR": "STR", "GLOSS": "GLOSS",
    "REF": "REF", "MNR": None,  # MNR peut etre n'importe quel pilier
    "ONT": "STR", "METH": "STR",
}

# Mapping dossier racine -> pilier attendu
DOSSIER_PILIER = {
    "1_POINT ZERO": "PZ",
    "2_ETHER FLUIDE": "ETH",
    "3_GEOMETRIE QUALITATIVE": "GQ",
    "CONSCIENCE": "CONSCIENCE",
    "SYSTEMIE SYMBIOTIQUE": "A#",
    "0_STRUCTURES ET PROJETS": "STR",
    "-...GLOSSAIRE": "GLOSS",
    "-..ORGANISATION SYSTEMIQUE SPONTANNE": "OSS",
    "Références et Notes": "REF",
}

# Extensions normales vs suspectes
NORMAL_EXTS = {".docx", ".md", ".txt", ".pdf"}
SUSPECT_EXTS = {".png", ".jpg", ".jpeg", ".xlsx", ".csv", ".gdoc", ".pptx"}


def load_index():
    """Charge l'index du corpus."""
    if not INDEX_PATH.exists():
        print(f"{RED}Index introuvable: {INDEX_PATH}{RESET}")
        print(f"{DIM}Lancez: python build_index.py{RESET}")
        sys.exit(1)
    data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    return data.get("fichiers", [])


def load_glossaire():
    """Charge le glossaire."""
    if not GLOSSAIRE_PATH.exists():
        return {}
    data = json.loads(GLOSSAIRE_PATH.read_text(encoding="utf-8"))
    return data.get("termes", {})


def get_root_dossier(chemin):
    """Extrait le dossier racine d'un chemin relatif."""
    parts = chemin.replace("\\", "/").split("/")
    return parts[0] if len(parts) > 1 else "."


def get_depth(chemin):
    """Calcule la profondeur d'un fichier dans l'arborescence."""
    parts = chemin.replace("\\", "/").split("/")
    return len(parts) - 1  # -1 pour le nom du fichier


def extract_prefix(nom):
    """Extrait le prefixe de nommage d'un fichier."""
    # Patterns: PZ_xxx, ETH_ xxx, GQ_xxx, etc.
    m = re.match(r'^([A-Z#]{2,5})[_ ]', nom)
    if m:
        return m.group(1)
    # MNR patterns
    m = re.match(r'^MNR[_ ]', nom)
    if m:
        return "MNR"
    return None


def expected_pilier_from_dossier(chemin):
    """Determine le pilier attendu d'apres le dossier."""
    root = get_root_dossier(chemin)
    for dossier, pilier in DOSSIER_PILIER.items():
        if root.startswith(dossier) or dossier in root:
            return pilier
    return None


# ─── ANALYSES ───────────────────────────────────────────────────

def analyze_misplaced(files):
    """Detecte les fichiers potentiellement mal classes."""
    issues = []

    for f in files:
        chemin = f.get("chemin_relatif", "")
        nom = f.get("nom", "")
        pilier = f.get("pilier", "INCONNU")
        concepts = f.get("concepts_detectes", [])

        # 1. Prefixe vs pilier
        prefix = extract_prefix(nom)
        if prefix and prefix in PREFIX_PILIER:
            expected = PREFIX_PILIER[prefix]
            if expected and expected != pilier:
                issues.append({
                    "fichier": nom,
                    "chemin": chemin,
                    "probleme": "prefixe_vs_pilier",
                    "detail": f"Prefixe {prefix}_ suggere pilier {expected}, mais classe dans {pilier}",
                    "severite": "haute",
                    "suggestion": f"Deplacer vers dossier {expected}"
                })

        # 2. Dossier vs pilier assigne
        expected_from_dir = expected_pilier_from_dossier(chemin)
        if expected_from_dir and expected_from_dir != pilier:
            issues.append({
                "fichier": nom,
                "chemin": chemin,
                "probleme": "dossier_vs_pilier",
                "detail": f"Dossier suggere {expected_from_dir}, pilier assigne = {pilier}",
                "severite": "moyenne",
                "suggestion": f"Verifier le classement"
            })

        # 3. Concepts dominants vs pilier
        if len(concepts) >= 3:
            # Compter les concepts par pilier via le glossaire
            concept_piliers = Counter()
            glossaire = load_glossaire()
            for c in concepts:
                if c in glossaire:
                    cp = glossaire[c].get("pilier", "")
                    if cp:
                        concept_piliers[cp] += 1
            if concept_piliers:
                dominant = concept_piliers.most_common(1)[0]
                if dominant[1] >= 3 and dominant[0] != pilier:
                    issues.append({
                        "fichier": nom,
                        "chemin": chemin,
                        "probleme": "concepts_vs_pilier",
                        "detail": f"{dominant[1]} concepts du pilier {dominant[0]}, mais classe dans {pilier}",
                        "severite": "basse",
                        "suggestion": f"Verifier affinite avec {dominant[0]}"
                    })

    return issues


def analyze_balance(files):
    """Analyse l'equilibre des dossiers."""
    pilier_sizes = defaultdict(lambda: {"count": 0, "bytes": 0, "concepts": 0})
    dossier_counts = Counter()
    dossier_depths = defaultdict(list)

    for f in files:
        pilier = f.get("pilier", "INCONNU")
        chemin = f.get("chemin_relatif", "")
        taille = f.get("taille_octets", 0)
        nb_concepts = f.get("nb_concepts", 0)

        pilier_sizes[pilier]["count"] += 1
        pilier_sizes[pilier]["bytes"] += taille
        pilier_sizes[pilier]["concepts"] += nb_concepts

        root = get_root_dossier(chemin)
        dossier_counts[root] += 1
        dossier_depths[root].append(get_depth(chemin))

    # Statistiques
    counts = [v["count"] for v in pilier_sizes.values()]
    avg = sum(counts) / len(counts) if counts else 0
    std = (sum((c - avg) ** 2 for c in counts) / len(counts)) ** 0.5 if counts else 0

    return {
        "pilier_sizes": dict(pilier_sizes),
        "dossier_counts": dict(dossier_counts),
        "dossier_depths": {k: {"min": min(v), "max": max(v), "avg": sum(v)/len(v)} for k, v in dossier_depths.items()},
        "avg_per_pilier": avg,
        "std_dev": std,
        "coefficient_variation": std / avg if avg > 0 else 0,
    }


def analyze_naming(files):
    """Detecte les anomalies de nommage."""
    issues = []
    name_patterns = Counter()

    for f in files:
        nom = f.get("nom", "")

        # 1. Fichier sans prefixe standard
        prefix = extract_prefix(nom)
        if not prefix and f.get("extension") in [".docx", ".md", ".txt"]:
            issues.append({
                "fichier": nom,
                "probleme": "pas_de_prefixe",
                "detail": "Pas de prefixe pilier standard (PZ_, ETH_, GQ_, etc.)",
                "severite": "basse"
            })

        # 2. Caracteres speciaux dans le nom
        specials = re.findall(r'[♦️🔶🟥🟦🗺️👉#%]', nom)
        if specials:
            issues.append({
                "fichier": nom,
                "probleme": "caracteres_speciaux",
                "detail": f"Contient des caracteres speciaux: {''.join(set(specials))}",
                "severite": "info"
            })

        # 3. Espaces en debut/fin ou doubles espaces
        if nom != nom.strip() or "  " in nom:
            issues.append({
                "fichier": nom,
                "probleme": "espaces_anormaux",
                "detail": "Espaces en debut/fin ou doubles espaces",
                "severite": "moyenne"
            })

        # 4. Nom tres court (< 5 chars sans extension)
        stem = Path(nom).stem
        if len(stem) < 3:
            issues.append({
                "fichier": nom,
                "probleme": "nom_trop_court",
                "detail": f"Nom tres court: '{stem}'",
                "severite": "haute"
            })

        # 5. Nom tres long (> 80 chars)
        if len(nom) > 80:
            issues.append({
                "fichier": nom,
                "probleme": "nom_trop_long",
                "detail": f"Nom de {len(nom)} caracteres",
                "severite": "basse"
            })

        # 6. Parentheses suggerant un doublon OS: fichier(1).docx
        if re.search(r'\(\d+\)', nom):
            issues.append({
                "fichier": nom,
                "probleme": "suffixe_copie",
                "detail": "Suffixe (N) suggerant une copie automatique",
                "severite": "haute"
            })

    return issues


def analyze_depth(files):
    """Analyse la profondeur de l'arborescence."""
    depths = defaultdict(list)
    for f in files:
        chemin = f.get("chemin_relatif", "")
        d = get_depth(chemin)
        depths[d].append(f["nom"])

    # Fichiers trop profonds (>4 niveaux)
    deep_files = []
    for d in sorted(depths.keys()):
        if d > 4:
            for nom in depths[d]:
                deep_files.append({"nom": nom, "profondeur": d})

    # Fichiers a la racine (profondeur 0)
    root_files = depths.get(0, [])

    return {
        "distribution": {d: len(v) for d, v in sorted(depths.items())},
        "deep_files": deep_files,
        "root_files": root_files,
        "avg_depth": sum(d * len(v) for d, v in depths.items()) / len(files) if files else 0,
    }


def analyze_health(files):
    """Calcule un score de sante global de la structure."""
    total = len(files)
    if total == 0:
        return {"score": 0, "details": {}}

    # 1. Couverture concepts (0-25 pts)
    with_concepts = sum(1 for f in files if f.get("nb_concepts", 0) > 0)
    concept_score = (with_concepts / total) * 25

    # 2. Equilibre piliers (0-25 pts)
    pilier_counts = Counter(f.get("pilier", "?") for f in files)
    values = list(pilier_counts.values())
    avg = sum(values) / len(values)
    cv = ((sum((v - avg) ** 2 for v in values) / len(values)) ** 0.5) / avg if avg > 0 else 1
    balance_score = max(0, 25 * (1 - cv / 2))

    # 3. Classement (0-25 pts) — fichiers avec prefixe coherent
    misplaced = analyze_misplaced(files)
    high_issues = sum(1 for i in misplaced if i["severite"] == "haute")
    classement_score = max(0, 25 * (1 - high_issues / max(total * 0.1, 1)))

    # 4. Nommage (0-25 pts)
    naming_issues = analyze_naming(files)
    high_naming = sum(1 for i in naming_issues if i["severite"] in ("haute", "moyenne"))
    nommage_score = max(0, 25 * (1 - high_naming / max(total * 0.2, 1)))

    total_score = concept_score + balance_score + classement_score + nommage_score

    return {
        "score": round(total_score, 1),
        "max": 100,
        "details": {
            "couverture_concepts": round(concept_score, 1),
            "equilibre_piliers": round(balance_score, 1),
            "classement": round(classement_score, 1),
            "nommage": round(nommage_score, 1),
        },
        "grade": "A" if total_score >= 80 else "B" if total_score >= 65 else "C" if total_score >= 50 else "D" if total_score >= 35 else "F",
    }


def generate_suggestions(files):
    """Genere des suggestions de reorganisation."""
    suggestions = []
    misplaced = analyze_misplaced(files)
    naming = analyze_naming(files)
    depth_info = analyze_depth(files)
    balance = analyze_balance(files)

    # 1. Fichiers epars a trier
    epars = []
    for f in files:
        chemin = f.get("chemin_relatif", "")
        parts = chemin.replace("\\", "/").split("/")
        if len(parts) == 2:  # racine du dossier pilier
            root = parts[0]
            if root in ("2_ETHER FLUIDE", "1_POINT ZERO"):
                epars.append(f["nom"])
    if epars:
        suggestions.append({
            "categorie": "TRI",
            "priorite": "HAUTE",
            "titre": f"Trier {len(epars)} fichiers epars a la racine des piliers",
            "detail": f"ETH et PZ ont des fichiers a la racine au lieu de sous-dossiers thematiques",
            "fichiers": epars[:10],
            "action": "Deplacer chaque fichier dans le sous-dossier thematique approprie"
        })

    # 2. Doublons de nommage
    copies = [i for i in naming if i["probleme"] == "suffixe_copie"]
    if copies:
        suggestions.append({
            "categorie": "NETTOYAGE",
            "priorite": "HAUTE",
            "titre": f"Supprimer {len(copies)} copies automatiques (fichier(N))",
            "detail": "Fichiers avec suffixe (1), (2) etc. = copies OS probables",
            "fichiers": [c["fichier"] for c in copies],
            "action": "Verifier et supprimer les doublons, garder la version la plus recente"
        })

    # 3. Noms trop courts
    courts = [i for i in naming if i["probleme"] == "nom_trop_court"]
    if courts:
        suggestions.append({
            "categorie": "NOMMAGE",
            "priorite": "MOYENNE",
            "titre": f"Renommer {len(courts)} fichiers aux noms trop courts",
            "detail": "Noms de 1-2 caracteres, impossibles a identifier sans ouvrir le fichier",
            "fichiers": [c["fichier"] for c in courts],
            "action": "Renommer avec un nom descriptif et le prefixe pilier"
        })

    # 4. Fichiers sans concepts
    no_concepts = [f["nom"] for f in files if f.get("nb_concepts", 0) == 0 and f.get("extension") in (".docx", ".md", ".txt")]
    if no_concepts:
        suggestions.append({
            "categorie": "CONTENU",
            "priorite": "BASSE",
            "titre": f"{len(no_concepts)} fichiers texte sans concepts detectes",
            "detail": "Ces fichiers ne contiennent aucun terme du glossaire — potentiellement hors-corpus ou ebauches vides",
            "fichiers": no_concepts[:10],
            "action": "Verifier le contenu, archiver si vide ou hors-sujet"
        })

    # 5. Desequilibre piliers
    pilier_data = balance["pilier_sizes"]
    if pilier_data:
        biggest = max(pilier_data.items(), key=lambda x: x[1]["count"])
        smallest = min((k, v) for k, v in pilier_data.items() if k not in ("INCONNU", "GLOSS", "REF") and v["count"] > 0)
        ratio = biggest[1]["count"] / max(smallest[1]["count"], 1)
        if ratio > 5:
            suggestions.append({
                "categorie": "EQUILIBRE",
                "priorite": "BASSE",
                "titre": f"Desequilibre piliers: {biggest[0]} ({biggest[1]['count']}) vs {smallest[0]} ({smallest[1]['count']})",
                "detail": f"Ratio {ratio:.1f}x — le pilier {smallest[0]} est sous-represente",
                "fichiers": [],
                "action": f"Enrichir le pilier {smallest[0]} ou verifier si des fichiers sont mal classes"
            })

    # 6. Fichiers mal classes (haute severite)
    high_misplaced = [i for i in misplaced if i["severite"] == "haute"]
    if high_misplaced:
        suggestions.append({
            "categorie": "CLASSEMENT",
            "priorite": "HAUTE",
            "titre": f"{len(high_misplaced)} fichiers probablement mal classes",
            "detail": "Le prefixe du nom ne correspond pas au pilier du dossier",
            "fichiers": [f"{i['fichier']} -> {i['suggestion']}" for i in high_misplaced[:10]],
            "action": "Deplacer dans le bon dossier pilier"
        })

    # Sort by priority
    priority_order = {"HAUTE": 0, "MOYENNE": 1, "BASSE": 2}
    suggestions.sort(key=lambda s: priority_order.get(s["priorite"], 9))

    return suggestions


# ─── AFFICHAGE ──────────────────────────────────────────────────

def print_health(files):
    """Affiche le score de sante."""
    h = analyze_health(files)
    grade = h["grade"]
    score = h["score"]

    grade_colors = {"A": GREEN, "B": CYAN, "C": YELLOW, "D": RED, "F": RED}
    gc = grade_colors.get(grade, RESET)

    print(f"\n{BOLD}Score de sante structurelle{RESET}")
    print(f"{'=' * 50}")
    print(f"\n  {gc}{BOLD}  {grade}  {RESET}  {score}/100\n")

    bar_width = 30
    for label, val in h["details"].items():
        filled = int(val / 25 * bar_width)
        bar = "#" * filled + "." * (bar_width - filled)
        color = GREEN if val >= 20 else YELLOW if val >= 12 else RED
        print(f"  {label:<25} {color}[{bar}]{RESET} {val}/25")

    print()


def print_misplaced(files):
    """Affiche les fichiers potentiellement mal classes."""
    issues = analyze_misplaced(files)

    print(f"\n{BOLD}Fichiers potentiellement mal classes{RESET}")
    print(f"{'=' * 50}")

    if not issues:
        print(f"\n  {GREEN}Aucun probleme de classement detecte{RESET}\n")
        return

    sev_colors = {"haute": RED, "moyenne": YELLOW, "basse": DIM}
    by_sev = defaultdict(list)
    for i in issues:
        by_sev[i["severite"]].append(i)

    for sev in ("haute", "moyenne", "basse"):
        items = by_sev.get(sev, [])
        if not items:
            continue
        color = sev_colors[sev]
        print(f"\n  {color}{BOLD}{sev.upper()} ({len(items)}){RESET}")
        for item in items[:15]:
            print(f"    {color}{item['fichier'][:55]}{RESET}")
            print(f"      {DIM}{item['detail']}{RESET}")
            if item.get("suggestion"):
                print(f"      {CYAN}-> {item['suggestion']}{RESET}")
    print()


def print_balance(files):
    """Affiche l'equilibre des dossiers."""
    bal = analyze_balance(files)

    print(f"\n{BOLD}Equilibre des piliers{RESET}")
    print(f"{'=' * 50}")

    piliers = bal["pilier_sizes"]
    max_count = max(v["count"] for v in piliers.values()) if piliers else 1
    bar_width = 35

    for pilier in sorted(piliers, key=lambda p: -piliers[p]["count"]):
        data = piliers[pilier]
        count = data["count"]
        size_mo = data["bytes"] / (1024 * 1024)
        filled = int(count / max_count * bar_width)
        bar = "#" * filled + "." * (bar_width - filled)
        print(f"  {pilier:<12} [{bar}] {count:3d} ({size_mo:.1f} Mo)")

    cv = bal["coefficient_variation"]
    cv_color = GREEN if cv < 0.5 else YELLOW if cv < 1.0 else RED
    print(f"\n  Coefficient de variation: {cv_color}{cv:.2f}{RESET} ", end="")
    print(f"({GREEN}equilibre{RESET})" if cv < 0.5 else f"({YELLOW}moderement desequilibre{RESET})" if cv < 1.0 else f"({RED}tres desequilibre{RESET})")
    print()


def print_naming(files):
    """Affiche les anomalies de nommage."""
    issues = analyze_naming(files)

    print(f"\n{BOLD}Anomalies de nommage{RESET}")
    print(f"{'=' * 50}")

    if not issues:
        print(f"\n  {GREEN}Aucune anomalie{RESET}\n")
        return

    by_type = defaultdict(list)
    for i in issues:
        by_type[i["probleme"]].append(i)

    labels = {
        "nom_trop_court": ("Noms trop courts", RED),
        "suffixe_copie": ("Copies automatiques (N)", RED),
        "espaces_anormaux": ("Espaces anormaux", YELLOW),
        "caracteres_speciaux": ("Caracteres speciaux", DIM),
        "nom_trop_long": ("Noms trop longs", DIM),
        "pas_de_prefixe": ("Sans prefixe pilier", DIM),
    }

    for prob_type, (label, color) in labels.items():
        items = by_type.get(prob_type, [])
        if not items:
            continue
        print(f"\n  {color}{BOLD}{label} ({len(items)}){RESET}")
        for item in items[:8]:
            print(f"    {color}{item['fichier'][:65]}{RESET}")
            print(f"      {DIM}{item['detail']}{RESET}")
        if len(items) > 8:
            print(f"    {DIM}... et {len(items) - 8} autres{RESET}")
    print()


def print_depth(files):
    """Affiche l'analyse de profondeur."""
    info = analyze_depth(files)

    print(f"\n{BOLD}Analyse de profondeur{RESET}")
    print(f"{'=' * 50}")

    max_count = max(info["distribution"].values()) if info["distribution"] else 1
    bar_width = 30

    for depth, count in sorted(info["distribution"].items()):
        filled = int(count / max_count * bar_width)
        bar = "#" * filled + "." * (bar_width - filled)
        label = f"Niveau {depth}"
        print(f"  {label:<12} [{bar}] {count}")

    print(f"\n  Profondeur moyenne: {CYAN}{info['avg_depth']:.1f}{RESET}")

    if info["root_files"]:
        print(f"\n  {YELLOW}Fichiers a la racine du VAULT ({len(info['root_files'])}){RESET}")
        for nom in info["root_files"][:5]:
            print(f"    {nom[:65]}")

    if info["deep_files"]:
        print(f"\n  {YELLOW}Fichiers tres profonds (>4 niveaux) ({len(info['deep_files'])}){RESET}")
        for df in info["deep_files"][:5]:
            print(f"    [N{df['profondeur']}] {df['nom'][:60]}")
    print()


def print_suggestions(files):
    """Affiche les suggestions de reorganisation."""
    suggestions = generate_suggestions(files)

    print(f"\n{BOLD}Suggestions de reorganisation{RESET}")
    print(f"{'=' * 50}")

    if not suggestions:
        print(f"\n  {GREEN}Aucune suggestion — structure optimale{RESET}\n")
        return

    priority_colors = {"HAUTE": RED, "MOYENNE": YELLOW, "BASSE": DIM}

    for i, s in enumerate(suggestions, 1):
        pc = priority_colors.get(s["priorite"], RESET)
        print(f"\n  {BOLD}{i}. [{pc}{s['priorite']}{RESET}{BOLD}] {s['titre']}{RESET}")
        print(f"     {DIM}{s['detail']}{RESET}")
        if s["fichiers"]:
            for fichier in s["fichiers"][:5]:
                print(f"     {CYAN}• {fichier[:65]}{RESET}")
            if len(s["fichiers"]) > 5:
                print(f"     {DIM}... et {len(s['fichiers']) - 5} autres{RESET}")
        print(f"     {GREEN}Action: {s['action']}{RESET}")
    print()


def generate_report(files):
    """Genere un rapport Markdown complet."""
    from datetime import date

    health = analyze_health(files)
    misplaced = analyze_misplaced(files)
    balance = analyze_balance(files)
    naming = analyze_naming(files)
    depth = analyze_depth(files)
    suggestions = generate_suggestions(files)

    lines = []
    lines.append(f"# Rapport Structure VAULT VISION — {date.today()}")
    lines.append("")
    lines.append(f"## Score de sante : {health['grade']} ({health['score']}/100)")
    lines.append("")
    lines.append("| Critere | Score |")
    lines.append("|---------|-------|")
    for k, v in health["details"].items():
        bar = "█" * int(v) + "░" * (25 - int(v))
        lines.append(f"| {k} | {v}/25 {bar} |")
    lines.append("")

    # Equilibre
    lines.append("## Equilibre des piliers")
    lines.append("")
    lines.append("| Pilier | Fichiers | Taille | Concepts |")
    lines.append("|--------|----------|--------|----------|")
    for p in sorted(balance["pilier_sizes"], key=lambda x: -balance["pilier_sizes"][x]["count"]):
        d = balance["pilier_sizes"][p]
        lines.append(f"| {p} | {d['count']} | {d['bytes']/(1024*1024):.1f} Mo | {d['concepts']} |")
    lines.append("")

    # Problemes de classement
    high_misplaced = [i for i in misplaced if i["severite"] == "haute"]
    if high_misplaced:
        lines.append(f"## Fichiers mal classes ({len(high_misplaced)} haute severite)")
        lines.append("")
        for i in high_misplaced:
            lines.append(f"- **{i['fichier']}** — {i['detail']}")
            lines.append(f"  - Suggestion : {i.get('suggestion', 'aucune')}")
        lines.append("")

    # Anomalies de nommage
    high_naming = [i for i in naming if i["severite"] in ("haute", "moyenne")]
    if high_naming:
        lines.append(f"## Anomalies de nommage ({len(high_naming)})")
        lines.append("")
        for i in high_naming[:20]:
            lines.append(f"- **{i['fichier']}** — {i['probleme']}: {i['detail']}")
        lines.append("")

    # Profondeur
    lines.append("## Distribution de profondeur")
    lines.append("")
    lines.append("| Niveau | Fichiers |")
    lines.append("|--------|----------|")
    for d, c in sorted(depth["distribution"].items()):
        lines.append(f"| {d} | {c} |")
    lines.append("")

    # Suggestions
    if suggestions:
        lines.append(f"## Suggestions de reorganisation ({len(suggestions)})")
        lines.append("")
        for i, s in enumerate(suggestions, 1):
            lines.append(f"### {i}. [{s['priorite']}] {s['titre']}")
            lines.append(f"")
            lines.append(f"{s['detail']}")
            lines.append("")
            if s["fichiers"]:
                for f in s["fichiers"][:10]:
                    lines.append(f"- {f}")
                lines.append("")
            lines.append(f"**Action** : {s['action']}")
            lines.append("")

    report = "\n".join(lines)

    # Ecrire le rapport
    suivi_dir = HERE.parent / "Suivi"
    suivi_dir.mkdir(exist_ok=True)
    out_path = suivi_dir / f"structure-report-{date.today()}.md"
    out_path.write_text(report, encoding="utf-8")
    print(f"{GREEN}Rapport genere: {out_path}{RESET}")
    return out_path


def print_full_report(files):
    """Affiche le rapport complet en console."""
    print_health(files)
    print_balance(files)
    print_misplaced(files)
    print_naming(files)
    print_depth(files)
    print_suggestions(files)


# ─── CLI ────────────────────────────────────────────────────────

def main():
    import sys
    files = load_index()

    if len(sys.argv) < 2:
        print_full_report(files)
        return

    cmd = sys.argv[1].lower()

    if cmd == "health":
        print_health(files)
    elif cmd == "misplaced":
        print_misplaced(files)
    elif cmd == "balance":
        print_balance(files)
    elif cmd == "naming":
        print_naming(files)
    elif cmd == "depth":
        print_depth(files)
    elif cmd == "suggest":
        print_suggestions(files)
    elif cmd == "report":
        generate_report(files)
    else:
        print(f"{RED}Commande inconnue: {cmd}{RESET}")
        print(f"{DIM}Commandes: health, misplaced, balance, naming, depth, suggest, report{RESET}")


if __name__ == "__main__":
    main()
