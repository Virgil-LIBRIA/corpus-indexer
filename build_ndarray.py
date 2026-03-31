#!/usr/bin/env python3
"""
build_ndarray.py — Construit le N-Dimensional Array unifie
==========================================================
Fusionne le tensor AURERABIDE (50 concepts operationnels) avec le
glossaire PZ (81 termes philosophiques) en un espace vectoriel unique.

Architecture (fidele au doc Drive "Architecture Excel N-Dimensionnel") :
  - Couche VISIBLE : valeurs explicites (security, coherence, resonance, saturation, dimension_f)
  - Couche GHOST   : contre-forme calculee (modulation fantome)
  - Couche LIENS   : tunnels conceptuels (trous de ver entre concepts)
  - Couche META    : pilier, ile, categorie, strate

Sources :
  - _excel_data.json (tensor 50 × 6 + categories)
  - glossaire_pz.json (81 termes + relations)
  - kernel_pz.json (liens, piliers, iles)

Sorties :
  - ndarray_pz.json      — Array complet (visible + ghost + liens + meta)
  - ndarray_pz.xlsx      — Export Excel navigable (si openpyxl disponible)

Usage:
  python build_ndarray.py              # construire
  python build_ndarray.py --stats      # stats uniquement
  python build_ndarray.py --export     # + export Excel
"""

import json
import sys
import io
import math
from pathlib import Path
from datetime import datetime
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = Path(__file__).parent
EXCEL_DATA = HERE / "_excel_data.json"
GLOSSAIRE = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
KERNEL = HERE.parent / "chambre_reverberante" / "kernel_pz.json"
OUTPUT = HERE / "ndarray_pz.json"

# === Pilier weights (from ingester_pz_v1.1.py strate system) ===
PILIER_WEIGHTS = {
    "PZ":         {"strate": 0, "coord_n": 1.0,  "base_security": 0.9, "base_coherence": 0.95},
    "GLOSS":      {"strate": 0, "coord_n": 1.0,  "base_security": 0.9, "base_coherence": 1.0},
    "GQ":         {"strate": 0, "coord_n": 1.0,  "base_security": 0.8, "base_coherence": 0.9},
    "ETH":        {"strate": 1, "coord_n": 0.9,  "base_security": 0.7, "base_coherence": 0.85},
    "OSS":        {"strate": 1, "coord_n": 0.8,  "base_security": 0.7, "base_coherence": 0.8},
    "CONSCIENCE":  {"strate": 2, "coord_n": 0.85, "base_security": 0.6, "base_coherence": 0.8},
    "MT":         {"strate": 2, "coord_n": 0.75, "base_security": 0.5, "base_coherence": 0.75},
    "PG":         {"strate": 2, "coord_n": 0.7,  "base_security": 0.5, "base_coherence": 0.75},
    "A#":         {"strate": 2, "coord_n": 0.75, "base_security": 0.6, "base_coherence": 0.8},
    "INT":        {"strate": 3, "coord_n": 0.7,  "base_security": 0.6, "base_coherence": 0.7},
    "MC":         {"strate": 3, "coord_n": 0.65, "base_security": 0.5, "base_coherence": 0.7},
}

# === -LEXIQUE- (Drive: Carte ⚫_STRUCTURES ET PROJETS) ===
# Systeme de prefixes et nomenclature du corpus SYSTM
LEXIQUE = {
    # Prefixes Piliers (couche conceptuelle)
    "PZ_":      {"label": "Point Zero",                    "type": "pilier",     "hard": True},
    "ETH_":     {"label": "Ether Fluide",                  "type": "pilier",     "hard": True},
    "GQ_":      {"label": "Geometrie Qualitative",         "type": "pilier",     "hard": True},
    "CQ_":      {"label": "Computation Qualitative",       "type": "pilier",     "hard": True},
    "OSS_":     {"label": "Organisation Systemique Spontanee", "type": "pilier", "hard": True},
    "MR_":      {"label": "Matrice Reflective",            "type": "pilier",     "hard": True},
    "INT_":     {"label": "INTemple",                      "type": "pilier",     "hard": False},
    "MT_":      {"label": "Machine Temporelle",            "type": "pilier",     "hard": False},
    "PG_":      {"label": "Psychologie Gestationnaire",    "type": "pilier",     "hard": False},
    "GLOSS_":   {"label": "Glossaire",                     "type": "pilier",     "hard": True},
    # Prefixes Systemiques (couche infrastructure)
    "BIOS_":    {"label": "SYSTM (Unsupervised Logic)",    "type": "systeme",    "hard": True,
                 "fonction": "Gestion du bruit thermique informationnel"},
    "KERNEL_":  {"label": "Accumulation des signaux",      "type": "systeme",    "hard": True},
    "Shadow-Kernel_": {"label": "Systemie Symbiotique",    "type": "systeme",    "hard": False},
    "CPU_":     {"label": "LLM (Ghost in the SHELL)",      "type": "systeme",    "hard": False},
    # Prefixes Structurels (couche organisation)
    "DM_":      {"label": "Document Maitre",               "type": "structure",  "hard": True,
                 "alias": "diamant"},
    "CDT_":     {"label": "Cartographie Dimensionnelle Textuelle", "type": "structure", "hard": False},
    "ONT_":     {"label": "Ontologie",                     "type": "structure",  "hard": True},
    "METH_":    {"label": "Methodologie",                  "type": "structure",  "hard": False},
    "STR_":     {"label": "Structure/Strategie",           "type": "structure",  "hard": False},
    "FRAG_":    {"label": "Fragments",                     "type": "structure",  "hard": False},
    "CONCEPT_": {"label": "Concepts",                      "type": "structure",  "hard": False},
    # Prefixes Format (couche technique)
    "HTML_":    {"label": "Format HTML",                   "type": "format",     "hard": False},
    "EXCEL_":   {"label": "Format Excel",                  "type": "format",     "hard": False},
    "MD_":      {"label": "Format Markdown",               "type": "format",     "hard": False},
}

# Regle de fusion Drive: HARD_ > SOFT_
FUSION_RULE = "Priorite aux donnees HARD_ (invariants) sur les donnees SOFT_ (contextuelles)"

# Category mapping for glossaire categories -> AURERABIDE categories
CATEGORY_MAP = {
    "ontologie": "ONTOLOGIE",
    "physique": "ONTOLOGIE",
    "geometrie": "COHERENCE",
    "dynamique": "FLUX",
    "conscience": "ONTOLOGIE",
    "computation": "COHERENCE",
    "mathematique": "COHERENCE",
    "application": "META",
    "epistemologie": "META",
}


def load_json(path):
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def ghost_modulation(visible):
    """Calcule la contre-forme fantome (Modulation Fantome du doc Drive).
    Chaque axe fantome = 1 - valeur_visible, avec ponderation."""
    return {
        "ghost_security": round(1.0 - visible.get("security", 0.5), 3),
        "ghost_coherence": round(1.0 - visible.get("coherence", 0.5), 3),
        "ghost_resonance": round(1.0 - visible.get("resonance", 0.5), 3),
        "ghost_saturation": round(1.0 - visible.get("saturation", 0.5), 3),
        "ghost_dimension_f": round(max(0, visible.get("dimension_f", 0) * -1 + 0.1), 3),
        # Densité fantôme = ce qui n'est PAS dit
        "ghost_density": round(1.0 - (visible.get("security", 0) + visible.get("coherence", 0)) / 2, 3),
        "active": (1.0 - visible.get("security", 0.5)) > 0.5,
    }


def compute_resonance(term_data, all_terms_ids, kernel_liens):
    """Calcule la resonance basee sur la connectivite du concept."""
    tid = term_data.get("id", "")
    relations = term_data.get("relations", [])

    # Nombre de relations existantes (vers des concepts qui existent)
    valid_rels = sum(1 for r in relations if r in all_terms_ids)
    total_rels = len(relations)

    # Cross-domain bonus
    cross = 0
    if kernel_liens:
        for l in kernel_liens:
            if (l.get("de") == tid or l.get("vers") == tid) and l.get("cross_domain"):
                cross += 1

    # Resonance = connectivity ratio + cross-domain bonus
    base = min(valid_rels / max(total_rels, 1), 1.0)
    bonus = min(cross * 0.1, 0.3)
    return round(min(base + bonus, 1.0), 3)


def compute_saturation(term_data, corpus_hits):
    """Saturation basee sur le nombre de fichiers mentionnant le concept."""
    hits = corpus_hits.get(term_data.get("id", ""), 0)
    # Plus un concept est present partout, plus il sature
    return round(min(hits / 50, 1.0), 3)


def build_ndarray():
    print("=" * 60)
    print("  N-DIMENSIONAL ARRAY — Construction")
    print("=" * 60)

    # Load sources
    excel = load_json(EXCEL_DATA)
    glossaire = load_json(GLOSSAIRE)
    kernel = load_json(KERNEL)

    if not glossaire:
        print("ERREUR: glossaire introuvable")
        sys.exit(1)

    # Build existing tensor index
    existing_tensor = {}
    cat_map = {}
    if excel:
        for e in excel.get("tensor", []):
            key = e["concept"].lower().replace(" ", "_")
            existing_tensor[key] = e
        for c in excel.get("tensor_categories", []):
            cat_map[c["keyword"].lower().replace(" ", "_")] = c["category"]

    # Kernel liens
    kernel_liens = kernel.get("liens", []) if kernel else []

    # Corpus hits (how many files mention each concept)
    corpus_hits = {}
    if kernel:
        for path, fdata in kernel.get("fichiers", {}).items():
            for cid in fdata.get("concepts_detectes", []):
                corpus_hits[cid] = corpus_hits.get(cid, 0) + 1

    # All glossaire term IDs
    all_ids = {t["id"] for t in glossaire["termes"]}

    # === BUILD UNIFIED ARRAY ===
    ndarray = {}

    # Layer 1: Existing AURERABIDE tensor concepts
    print(f"\n[1/3] Tensor AURERABIDE existant: {len(existing_tensor)} concepts")
    for key, entry in existing_tensor.items():
        visible = {
            "security": entry.get("security", 0),
            "coherence": entry.get("coherence", 0),
            "resonance": entry.get("resonance", 0),
            "saturation": entry.get("saturation", 0),
            "dimension_f": entry.get("dimension_f", 0),
        }
        ghost = ghost_modulation(visible)
        category = cat_map.get(key, "INCONNU")

        ndarray[key] = {
            "id": key,
            "source": "tensor",
            "category": category,
            "visible": visible,
            "ghost": ghost,
            "meta": {
                "pilier": None,
                "strate": None,
                "ile": None,
                "glossaire_id": None,
            },
            "flags": {
                "hard_rule": visible["security"] >= 1.0 and visible["coherence"] >= 1.0,
                "pathological": visible["dimension_f"] > 0,
                "forbidden": visible["security"] == 0.0,
                "stable": visible["resonance"] > 0.8 and visible["coherence"] > 0.8,
                "saturated": visible["saturation"] > 0.7,
            },
        }

    # Layer 2: Glossaire terms (philosophical layer)
    print(f"[2/3] Glossaire PZ: {len(glossaire['termes'])} termes")
    for term in glossaire["termes"]:
        tid = term["id"]
        slug = tid.replace("-", "_")
        pilier = term.get("pilier", "PZ")
        pw = PILIER_WEIGHTS.get(pilier, PILIER_WEIGHTS["PZ"])

        # Check if already in tensor
        if slug in ndarray:
            # Enrich existing tensor entry with glossaire metadata
            ndarray[slug]["meta"]["pilier"] = pilier
            ndarray[slug]["meta"]["strate"] = pw["strate"]
            ndarray[slug]["meta"]["ile"] = term.get("ile")
            ndarray[slug]["meta"]["glossaire_id"] = tid
            ndarray[slug]["meta"]["terme"] = term["terme"]
            ndarray[slug]["meta"]["definition_courte"] = term.get("definition_courte", "")
            ndarray[slug]["meta"]["relations"] = term.get("relations", [])
            continue

        # Compute values for new glossaire term
        resonance = compute_resonance(term, all_ids, kernel_liens)
        saturation = compute_saturation(term, corpus_hits)

        # Existing tensor data from glossaire enrichment?
        tensor_data = term.get("tensor")
        if tensor_data:
            visible = {
                "security": tensor_data.get("security", pw["base_security"]),
                "coherence": tensor_data.get("coherence", pw["base_coherence"]),
                "resonance": tensor_data.get("resonance", resonance),
                "saturation": tensor_data.get("saturation", saturation),
                "dimension_f": tensor_data.get("dimension_f", 0),
            }
        else:
            visible = {
                "security": pw["base_security"],
                "coherence": pw["base_coherence"],
                "resonance": resonance,
                "saturation": saturation,
                "dimension_f": 0.0,
            }

        ghost = ghost_modulation(visible)
        category = CATEGORY_MAP.get(term.get("categorie", ""), "META")

        # Tunnels (wormholes) = cross-domain relations
        tunnels = []
        for rel in term.get("relations", []):
            rel_term = next((t for t in glossaire["termes"] if t["id"] == rel), None)
            if rel_term and rel_term.get("pilier") != pilier:
                tunnels.append({
                    "vers": rel,
                    "pilier_vers": rel_term["pilier"],
                    "type": term.get("type_lien_special") or "relation",
                })

        ndarray[slug] = {
            "id": slug,
            "source": "glossaire",
            "category": category,
            "visible": visible,
            "ghost": ghost,
            "meta": {
                "pilier": pilier,
                "strate": pw["strate"],
                "coord_n": pw["coord_n"],
                "ile": term.get("ile"),
                "glossaire_id": tid,
                "terme": term["terme"],
                "definition_courte": term.get("definition_courte", ""),
                "relations": term.get("relations", []),
            },
            "tunnels": tunnels,
            "flags": {
                "hard_rule": visible["security"] >= 1.0 and visible["coherence"] >= 1.0,
                "pathological": visible["dimension_f"] > 0,
                "forbidden": visible["security"] == 0.0,
                "stable": visible["resonance"] > 0.8 and visible["coherence"] > 0.8,
                "saturated": visible["saturation"] > 0.7,
            },
        }

    # Layer 3: Compute global stats
    print(f"[3/3] Statistiques globales...")

    all_entries = list(ndarray.values())
    by_source = defaultdict(int)
    by_category = defaultdict(int)
    by_pilier = defaultdict(int)
    hard_rules = []
    pathologicals = []
    forbidden = []
    tunnels_total = 0

    for e in all_entries:
        by_source[e["source"]] += 1
        by_category[e["category"]] += 1
        p = e.get("meta", {}).get("pilier")
        if p:
            by_pilier[p] += 1
        if e["flags"]["hard_rule"]:
            hard_rules.append(e["id"])
        if e["flags"]["pathological"]:
            pathologicals.append(e["id"])
        if e["flags"]["forbidden"]:
            forbidden.append(e["id"])
        tunnels_total += len(e.get("tunnels", []))

    avg_visible = {
        "security": round(sum(e["visible"]["security"] for e in all_entries) / len(all_entries), 4),
        "coherence": round(sum(e["visible"]["coherence"] for e in all_entries) / len(all_entries), 4),
        "resonance": round(sum(e["visible"]["resonance"] for e in all_entries) / len(all_entries), 4),
        "saturation": round(sum(e["visible"]["saturation"] for e in all_entries) / len(all_entries), 4),
    }

    # === Layer 4: Matrice Reflective sort ===
    # Tri par modulations primaires (4 cadrans) et secondaires (visible/fantome)
    # Cadran 1: HARD (tau_0) — invariants du systeme
    # Cadran 2: STABLE — resonants et coherents
    # Cadran 3: ACTIF — en zone de travail (ni hard ni pathologique)
    # Cadran 4: PATHOLOGIQUE — dimension_f > 0, zone d'ombre
    for key, entry in ndarray.items():
        v = entry["visible"]
        g = entry["ghost"]
        # Modulation Primaire (cadran)
        if entry["flags"]["hard_rule"]:
            cadran = 1
        elif entry["flags"]["forbidden"] or entry["flags"]["pathological"]:
            cadran = 4
        elif entry["flags"]["stable"]:
            cadran = 2
        else:
            cadran = 3
        # Modulation Secondaire (visible dominant ou fantome dominant)
        mod_sec = "VISIBLE" if not g.get("active") else "GHOST"
        # Score MR (projection conscience lecture)
        # = (security + coherence) * coord_n - dimension_f
        coord_n = entry.get("meta", {}).get("coord_n", 0.7)
        mr_score = round((v["security"] + v["coherence"]) * coord_n - v["dimension_f"], 4)
        # Configuration cyclique (16 configs = 4 cadrans × 2 mod_sec × 2 source)
        config = f"C{cadran}_{mod_sec}_{entry['source'][:4].upper()}"

        entry["matrice_reflective"] = {
            "cadran": cadran,
            "modulation_secondaire": mod_sec,
            "mr_score": mr_score,
            "configuration": config,
            "hard_soft": "HARD" if entry["flags"]["hard_rule"] or cadran <= 2 else "SOFT",
        }

    # Detect LEXIQUE prefix for each concept (match fichiers to prefixes)
    lexique_stats = defaultdict(int)
    for key, entry in ndarray.items():
        pilier = entry.get("meta", {}).get("pilier")
        prefix = f"{pilier}_" if pilier else None
        if prefix and prefix in LEXIQUE:
            entry["lexique_prefix"] = prefix
            entry["lexique_type"] = LEXIQUE[prefix]["type"]
            entry["lexique_hard"] = LEXIQUE[prefix]["hard"]
            lexique_stats[prefix] += 1

    result = {
        "version": "2.0.0",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "architecture": "N-Dimensional Array (Visible + Ghost + Tunnels + MR + Lexique)",
        "stats": {
            "total_concepts": len(ndarray),
            "by_source": dict(by_source),
            "by_category": dict(by_category),
            "by_pilier": dict(by_pilier),
            "by_cadran": {
                f"C{i}": sum(1 for e in ndarray.values()
                             if e.get("matrice_reflective", {}).get("cadran") == i)
                for i in range(1, 5)
            },
            "hard_rules": hard_rules,
            "pathologicals": pathologicals,
            "forbidden": forbidden,
            "tunnels": tunnels_total,
            "averages": avg_visible,
            "lexique_coverage": dict(lexique_stats),
        },
        "rules": [
            "dimension_f > 0 -> pathologique",
            "security = 0.0 -> interdit",
            "security >= 1.0 AND coherence >= 1.0 -> Hard Rule (tau_0)",
            "saturation > 0.7 -> alerte surcharge",
            "resonance > 0.8 AND coherence > 0.8 -> stable et resonant",
            "ghost.active = true -> zone d'ombre (fantome dominant)",
            "tunnels.length > 0 -> trous de ver cross-domain actifs",
            "HARD_ > SOFT_ (regle de fusion Drive)",
        ],
        "lexique": LEXIQUE,
        "fusion_rule": FUSION_RULE,
        "matrice_reflective": {
            "cadran_1_HARD": "Invariants tau_0 (security=1 + coherence=1)",
            "cadran_2_STABLE": "Resonants et coherents (R>0.8 + C>0.8)",
            "cadran_3_ACTIF": "Zone de travail (ni hard ni pathologique)",
            "cadran_4_PATHO": "Pathologiques et interdits (dim_f>0 ou sec=0)",
            "modulation_secondaire": "VISIBLE (fantome passif) / GHOST (fantome dominant)",
            "mr_score": "(security + coherence) * coord_n - dimension_f",
        },
        "concepts": ndarray,
    }

    # Save
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    size_kb = OUTPUT.stat().st_size / 1024
    print(f"\n       ndarray_pz.json ecrit ({size_kb:.0f} Ko)")

    print_stats(result)
    return result


def print_stats(result):
    s = result["stats"]
    print("\n" + "=" * 60)
    print("  N-DIMENSIONAL ARRAY — Statistiques")
    print("=" * 60)
    print(f"  Total concepts    : {s['total_concepts']}")
    print(f"  Sources           : {s['by_source']}")
    print(f"  Hard Rules        : {len(s['hard_rules'])} {s['hard_rules']}")
    print(f"  Pathologiques     : {len(s['pathologicals'])}")
    print(f"  Interdits         : {len(s['forbidden'])}")
    print(f"  Tunnels (trous de ver) : {s['tunnels']}")
    print(f"  Moyennes visibles : S={s['averages']['security']:.2f} C={s['averages']['coherence']:.2f} R={s['averages']['resonance']:.2f}")

    # Matrice Reflective cadrans
    by_cadran = s.get("by_cadran", {})
    if by_cadran:
        print(f"\n  Matrice Reflective (4 cadrans) :")
        labels = {"C1": "HARD (tau_0)", "C2": "STABLE", "C3": "ACTIF", "C4": "PATHO"}
        for c in ["C1", "C2", "C3", "C4"]:
            n = by_cadran.get(c, 0)
            bar = "#" * n
            print(f"    {c} {labels[c]:<15} {n:>3}  {bar}")

    print(f"\n  Par categorie :")
    for cat in sorted(s["by_category"], key=lambda x: -s["by_category"][x]):
        print(f"    {cat:<15} {s['by_category'][cat]:>3}")

    print(f"\n  Par pilier :")
    for p in sorted(s["by_pilier"], key=lambda x: -s["by_pilier"][x]):
        bar = "#" * s["by_pilier"][p]
        print(f"    {p:<12} {s['by_pilier'][p]:>3}  {bar}")

    print("=" * 60)


def export_excel(result):
    """Export vers Excel avec onglets Visible, Ghost, Tunnels."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    except ImportError:
        print("openpyxl non installe. pip install openpyxl")
        return

    wb = Workbook()

    # --- Sheet 1: MATRICE REFLECTIVE (tri par cadran) ---
    ws = wb.active
    ws.title = "MATRICE_REFLECTIVE"
    headers = ["Cadran", "Config", "MR_Score", "HARD/SOFT",
               "Concept", "Pilier", "Category",
               "Security", "Coherence", "Resonance", "Saturation", "Dim_F",
               "Mod_Sec", "Flags", "Ile", "Definition"]

    # Header styling
    header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
    header_font = Font(color="e0e0e0", bold=True, size=11)

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    # Data — sorted by Cadran ASC then MR_Score DESC (Matrice Reflective order)
    # Cadran fills
    c1_fill = PatternFill(start_color="FFF8E1", end_color="FFF8E1", fill_type="solid")  # gold clair
    c2_fill = PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid")  # vert clair
    c3_fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")  # blanc
    c4_fill = PatternFill(start_color="FFEBEE", end_color="FFEBEE", fill_type="solid")  # rouge clair
    cadran_fills = {1: c1_fill, 2: c2_fill, 3: c3_fill, 4: c4_fill}

    # Cadran label font colors
    c1_font = Font(color="B8860B", bold=True)   # or fonce
    c2_font = Font(color="2E7D32", bold=True)   # vert fonce
    c3_font = Font(color="333333", bold=False)   # gris
    c4_font = Font(color="C62828", bold=True)   # rouge fonce
    cadran_fonts = {1: c1_font, 2: c2_font, 3: c3_font, 4: c4_font}
    cadran_labels = {1: "C1 HARD", 2: "C2 STABLE", 3: "C3 ACTIF", 4: "C4 PATHO"}

    concepts = sorted(result["concepts"].values(),
                      key=lambda x: (
                          x.get("matrice_reflective", {}).get("cadran", 3),
                          -x.get("matrice_reflective", {}).get("mr_score", 0),
                      ))

    for row, c in enumerate(concepts, 2):
        v = c["visible"]
        m = c.get("meta", {})
        mr = c.get("matrice_reflective", {})
        cadran = mr.get("cadran", 3)

        flags = []
        if c["flags"]["hard_rule"]: flags.append("HARD")
        if c["flags"]["pathological"]: flags.append("PATHO")
        if c["flags"]["forbidden"]: flags.append("INTERDIT")
        if c["flags"]["stable"]: flags.append("STABLE")
        if c["flags"]["saturated"]: flags.append("SATURE")

        # 16 columns: Cadran, Config, MR_Score, HARD/SOFT, Concept, Pilier, Category,
        #             Security, Coherence, Resonance, Saturation, Dim_F,
        #             Mod_Sec, Flags, Ile, Definition
        ws.cell(row=row, column=1, value=cadran_labels.get(cadran, f"C{cadran}"))
        ws.cell(row=row, column=2, value=mr.get("configuration", ""))
        ws.cell(row=row, column=3, value=mr.get("mr_score", 0))
        ws.cell(row=row, column=4, value=mr.get("hard_soft", "SOFT"))
        ws.cell(row=row, column=5, value=m.get("terme", c["id"]))
        ws.cell(row=row, column=6, value=m.get("pilier", ""))
        ws.cell(row=row, column=7, value=c["category"])
        ws.cell(row=row, column=8, value=v["security"])
        ws.cell(row=row, column=9, value=v["coherence"])
        ws.cell(row=row, column=10, value=v["resonance"])
        ws.cell(row=row, column=11, value=v["saturation"])
        ws.cell(row=row, column=12, value=v["dimension_f"])
        ws.cell(row=row, column=13, value=mr.get("modulation_secondaire", "VISIBLE"))
        ws.cell(row=row, column=14, value=", ".join(flags))
        ws.cell(row=row, column=15, value=m.get("ile", ""))
        ws.cell(row=row, column=16, value=m.get("definition_courte", ""))

        # Row coloring by cadran
        row_fill = cadran_fills.get(cadran, c3_fill)
        row_font = cadran_fonts.get(cadran, c3_font)
        for col in range(1, 17):
            ws.cell(row=row, column=col).fill = row_fill
        ws.cell(row=row, column=1).font = row_font  # cadran label colored

    # Column widths
    ws.column_dimensions['A'].width = 12   # Cadran
    ws.column_dimensions['B'].width = 22   # Config
    ws.column_dimensions['C'].width = 10   # MR_Score
    ws.column_dimensions['D'].width = 10   # HARD/SOFT
    ws.column_dimensions['E'].width = 30   # Concept
    ws.column_dimensions['F'].width = 10   # Pilier
    ws.column_dimensions['G'].width = 15   # Category
    ws.column_dimensions['H'].width = 9    # Security
    ws.column_dimensions['I'].width = 9    # Coherence
    ws.column_dimensions['J'].width = 9    # Resonance
    ws.column_dimensions['K'].width = 9    # Saturation
    ws.column_dimensions['L'].width = 8    # Dim_F
    ws.column_dimensions['M'].width = 10   # Mod_Sec
    ws.column_dimensions['N'].width = 20   # Flags
    ws.column_dimensions['O'].width = 20   # Ile
    ws.column_dimensions['P'].width = 50   # Definition

    # --- Sheet 2: GHOST (couche fantome) ---
    ws2 = wb.create_sheet("GHOST")
    ghost_headers = ["Concept", "G_Security", "G_Coherence", "G_Resonance",
                     "G_Saturation", "G_Dim_F", "Ghost_Density", "Active"]

    for col, h in enumerate(ghost_headers, 1):
        cell = ws2.cell(row=1, column=col, value=h)
        cell.fill = PatternFill(start_color="2d1b69", end_color="2d1b69", fill_type="solid")
        cell.font = Font(color="e0e0e0", bold=True)

    for row, c in enumerate(concepts, 2):
        g = c["ghost"]
        ws2.cell(row=row, column=1, value=c.get("meta", {}).get("terme", c["id"]))
        ws2.cell(row=row, column=2, value=g.get("ghost_security", 0))
        ws2.cell(row=row, column=3, value=g.get("ghost_coherence", 0))
        ws2.cell(row=row, column=4, value=g.get("ghost_resonance", 0))
        ws2.cell(row=row, column=5, value=g.get("ghost_saturation", 0))
        ws2.cell(row=row, column=6, value=g.get("ghost_dimension_f", 0))
        ws2.cell(row=row, column=7, value=g.get("ghost_density", 0))
        ws2.cell(row=row, column=8, value="OUI" if g.get("active") else "")

    ws2.column_dimensions['A'].width = 30

    # --- Sheet 3: TUNNELS (trous de ver) ---
    ws3 = wb.create_sheet("TUNNELS")
    tunnel_headers = ["De", "Pilier_De", "Vers", "Pilier_Vers", "Type"]

    for col, h in enumerate(tunnel_headers, 1):
        cell = ws3.cell(row=1, column=col, value=h)
        cell.fill = PatternFill(start_color="1b4332", end_color="1b4332", fill_type="solid")
        cell.font = Font(color="e0e0e0", bold=True)

    row = 2
    for c in concepts:
        for t in c.get("tunnels", []):
            ws3.cell(row=row, column=1, value=c.get("meta", {}).get("terme", c["id"]))
            ws3.cell(row=row, column=2, value=c.get("meta", {}).get("pilier", ""))
            ws3.cell(row=row, column=3, value=t["vers"])
            ws3.cell(row=row, column=4, value=t["pilier_vers"])
            ws3.cell(row=row, column=5, value=t["type"])
            row += 1

    ws3.column_dimensions['A'].width = 30
    ws3.column_dimensions['C'].width = 30

    # --- Sheet 4: STATS ---
    ws4 = wb.create_sheet("STATS")
    ws4.cell(row=1, column=1, value="N-DIMENSIONAL ARRAY PZ").font = Font(bold=True, size=14)
    ws4.cell(row=2, column=1, value=f"Date: {result['date']}")
    ws4.cell(row=3, column=1, value=f"Total: {result['stats']['total_concepts']} concepts")

    row = 5
    for rule in result["rules"]:
        ws4.cell(row=row, column=1, value=rule)
        row += 1

    xlsx_path = HERE / "ndarray_pz.xlsx"
    wb.save(xlsx_path)
    print(f"\n  ndarray_pz.xlsx exporte ({xlsx_path.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    if "--stats" in sys.argv:
        data = load_json(OUTPUT)
        if data:
            print_stats(data)
        else:
            print("ndarray_pz.json introuvable. Lancer sans --stats d'abord.")
    else:
        result = build_ndarray()
        if "--export" in sys.argv:
            export_excel(result)
