#!/usr/bin/env python3
"""
concept_network.py — Analyseur de reseau conceptuel du corpus
==============================================================
Analyse les co-occurrences de concepts (glossaire PZ) a travers le VAULT,
detecte les ponts inter-piliers, les clusters conceptuels, et les concepts isoles.

Usage:
    python concept_network.py                     # rapport complet
    python concept_network.py matrix              # matrice de co-occurrence
    python concept_network.py bridges             # ponts inter-piliers
    python concept_network.py clusters            # clusters conceptuels
    python concept_network.py isolated            # concepts isoles
    python concept_network.py concept intrajection   # reseau d'un concept
    python concept_network.py pilier ETH          # reseau d'un pilier
    python concept_network.py heatmap             # generer heatmap HTML
    python concept_network.py export              # export JSON complet
"""

import argparse
import json
import math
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
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
CACHE_PATH = HERE / "_search_cache.json"
INDEX_PATH = HERE / "corpus_index.json"
OUTPUT_DIR = HERE / "concept_network_output"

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

PILIER_COLORS_ANSI = {
    "PZ": RED, "ETH": BLUE, "GQ": GREEN, "CONSCIENCE": PURPLE,
    "OSS": YELLOW, "A#": YELLOW, "INT": CYAN, "PG": DIM, "MT": DIM, "MC": DIM,
}

# ── Chargement des donnees ───────────────────────────────────────────

def load_glossaire():
    """Charge le glossaire et construit les patterns."""
    if not GLOSSAIRE_PATH.exists():
        print(f"{RED}Glossaire introuvable: {GLOSSAIRE_PATH}{RESET}")
        return {}, []

    with open(GLOSSAIRE_PATH, encoding="utf-8") as f:
        data = json.load(f)

    termes = {}
    patterns = []

    for t in data.get("termes", []):
        tid = t["id"]
        termes[tid] = t
        all_names = [t["terme"]] + t.get("aliases", [])
        for n in all_names:
            escaped = re.escape(n)
            escaped = escaped.replace("e", "[eéèê]").replace("E", "[EÉÈÊ]")
            escaped = escaped.replace("a", "[aàâ]").replace("A", "[AÀÂÄ]")
            escaped = escaped.replace("i", "[iîï]").replace("I", "[IÎÏÌ]")
            escaped = escaped.replace("o", "[oôö]").replace("O", "[OÔÖÒ]")
            escaped = escaped.replace("u", "[uùûü]").replace("U", "[UÙÛÜ]")
            patterns.append((re.compile(r'\b' + escaped + r'\b', re.IGNORECASE), tid))

        # Abbreviations courantes
        abbrevs = {
            "point-zero": [r'\bPZ\b', r'\bpoint\s*z[eéè]ro\b'],
            "ether-fluidique": [r'\b[eéè]th[eéè]r\b', r'\bETH\b'],
            "geometrie-qualitative": [r'\bGQ\b'],
            "intelligence-idiopathique": [r'\bII\b'],
            "organisation-systemique-spontanee": [r'\bOSS\b'],
            "intrajection": [r'\bintraject\w*\b'],
            "unimultiplicite": [r'\bunimultiplic\w*\b', r'\bunimulticit[eéè]\b'],
            "torsion-vectorielle": [r'\btorsion\w*\b'],
            "neguentropie": [r'\bn[eéè]gu?entrop\w*\b'],
            "volution": [r'\bvolution\b'],
            "dimension-zero": [r'\bdimension\s*z[eéè]ro\b'],
            "qualita": [r'\bQUALITA\b'],
            "quanta": [r'\bQUANTA\b'],
        }
        if tid in abbrevs:
            for pat_str in abbrevs[tid]:
                patterns.append((re.compile(pat_str, re.IGNORECASE), tid))

    return termes, patterns


def load_search_cache():
    """Charge le cache de recherche (texte extrait par fichier)."""
    if not CACHE_PATH.exists():
        print(f"{YELLOW}Cache introuvable. Lancez: python corpus_search.py --rebuild{RESET}")
        return {}
    with open(CACHE_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_index():
    """Charge l'index du corpus."""
    if not INDEX_PATH.exists():
        return {}
    with open(INDEX_PATH, encoding="utf-8") as f:
        return json.load(f)


# ── Analyse du reseau ────────────────────────────────────────────────

def detect_concepts_in_text(text, patterns):
    """Detecte les concepts dans un texte, retourne {concept_id: count}."""
    found = defaultdict(int)
    for pattern, tid in patterns:
        matches = pattern.findall(text)
        if matches:
            found[tid] += len(matches)
    return dict(found)


def build_concept_network(termes, patterns, cache, index_data):
    """
    Construit le reseau complet :
    - presence[concept] = {fichier: count}
    - cooccurrence[concept_a][concept_b] = nb_fichiers
    - file_concepts[fichier] = {concept: count}
    """
    file_concepts = {}
    presence = defaultdict(dict)  # concept -> {file: count}

    files_info = {}
    if index_data:
        for f in index_data.get("fichiers", []):
            files_info[f.get("nom", "")] = f

    # Le cache peut etre {files: {name: {text, ...}}} ou {name: text}
    if isinstance(cache, dict) and "files" in cache:
        file_entries = cache["files"]
    else:
        file_entries = cache

    total = len(file_entries)
    for i, (filepath, entry) in enumerate(file_entries.items()):
        # Extraire le texte selon le format
        if isinstance(entry, dict):
            text = entry.get("text", "")
        elif isinstance(entry, str):
            text = entry
        else:
            continue

        if not text or len(text) < 50:
            continue

        concepts = detect_concepts_in_text(text, patterns)
        if concepts:
            fname = Path(filepath).name
            file_concepts[fname] = concepts
            for cid, count in concepts.items():
                presence[cid][fname] = count

        if (i + 1) % 20 == 0:
            print(f"  {i+1}/{total} fichiers scannes...", end="\r")

    print(f"  {total} fichiers scannes.                    ")

    # Matrice de co-occurrence (nb de fichiers partages)
    concept_ids = sorted(presence.keys())
    cooccurrence = defaultdict(lambda: defaultdict(int))

    for fname, concepts in file_concepts.items():
        cids = list(concepts.keys())
        for i in range(len(cids)):
            for j in range(i + 1, len(cids)):
                a, b = cids[i], cids[j]
                cooccurrence[a][b] += 1
                cooccurrence[b][a] += 1

    return presence, cooccurrence, file_concepts, concept_ids


def compute_bridges(termes, cooccurrence, presence):
    """Detecte les ponts inter-piliers (concepts qui connectent des piliers differents)."""
    bridges = []

    for cid_a, coocs in cooccurrence.items():
        t_a = termes.get(cid_a, {})
        pil_a = t_a.get("pilier", "?")

        for cid_b, count in coocs.items():
            t_b = termes.get(cid_b, {})
            pil_b = t_b.get("pilier", "?")

            if pil_a != pil_b and pil_a != "?" and pil_b != "?":
                pair = tuple(sorted([cid_a, cid_b]))
                bridges.append({
                    "pair": pair,
                    "piliers": tuple(sorted([pil_a, pil_b])),
                    "files_shared": count,
                    "concept_a": t_a.get("terme", cid_a),
                    "concept_b": t_b.get("terme", cid_b),
                    "pilier_a": pil_a,
                    "pilier_b": pil_b,
                })

    # Deduplicate
    seen = set()
    unique = []
    for b in bridges:
        if b["pair"] not in seen:
            seen.add(b["pair"])
            unique.append(b)

    return sorted(unique, key=lambda x: -x["files_shared"])


def compute_clusters(termes, cooccurrence, min_strength=5):
    """Detecte les clusters de concepts fortement lies."""
    # Simple: concepts partageant au moins min_strength fichiers
    clusters = []
    visited = set()

    concept_ids = list(cooccurrence.keys())

    for seed in concept_ids:
        if seed in visited:
            continue

        cluster = {seed}
        queue = [seed]
        while queue:
            current = queue.pop(0)
            for neighbor, count in cooccurrence.get(current, {}).items():
                if neighbor not in cluster and count >= min_strength:
                    cluster.add(neighbor)
                    queue.append(neighbor)

        if len(cluster) >= 3:
            # Calculer force interne
            internal_links = 0
            total_strength = 0
            for c in cluster:
                for c2 in cluster:
                    if c < c2 and cooccurrence.get(c, {}).get(c2, 0) >= min_strength:
                        internal_links += 1
                        total_strength += cooccurrence[c][c2]

            piliers = set()
            for c in cluster:
                p = termes.get(c, {}).get("pilier", "?")
                if p != "?":
                    piliers.add(p)

            clusters.append({
                "concepts": sorted(cluster),
                "size": len(cluster),
                "internal_links": internal_links,
                "total_strength": total_strength,
                "piliers": sorted(piliers),
                "names": [termes.get(c, {}).get("terme", c) for c in sorted(cluster)],
            })
            visited.update(cluster)

    return sorted(clusters, key=lambda x: -x["total_strength"])


def compute_isolated(termes, presence, cooccurrence, max_files=2, max_cooc=1):
    """Trouve les concepts isoles (peu de fichiers, peu de co-occurrences)."""
    isolated = []
    for cid in termes:
        n_files = len(presence.get(cid, {}))
        n_cooc = sum(1 for v in cooccurrence.get(cid, {}).values() if v > 0)
        if n_files <= max_files or n_cooc <= max_cooc:
            t = termes[cid]
            isolated.append({
                "id": cid,
                "terme": t.get("terme", cid),
                "pilier": t.get("pilier", "?"),
                "files": n_files,
                "cooccurrences": n_cooc,
            })
    return sorted(isolated, key=lambda x: x["files"])


# ── Affichage ────────────────────────────────────────────────────────

def print_matrix_top(termes, cooccurrence, top_n=30):
    """Affiche les paires les plus co-occurrentes."""
    pairs = []
    seen = set()
    for a, coocs in cooccurrence.items():
        for b, count in coocs.items():
            pair = tuple(sorted([a, b]))
            if pair not in seen:
                seen.add(pair)
                pairs.append((a, b, count))

    pairs.sort(key=lambda x: -x[2])

    print(f"\n{BOLD}Top {top_n} paires co-occurrentes{RESET}")
    print(f"{'Concept A':30s} {'Concept B':30s} {'Fichiers':>8s} {'Piliers':>12s}")
    print("-" * 85)
    for a, b, count in pairs[:top_n]:
        ta = termes.get(a, {})
        tb = termes.get(b, {})
        na = ta.get("terme", a)[:28]
        nb = tb.get("terme", b)[:28]
        pa = ta.get("pilier", "?")
        pb = tb.get("pilier", "?")
        cross = "*" if pa != pb else " "
        color_a = PILIER_COLORS_ANSI.get(pa, "")
        color_b = PILIER_COLORS_ANSI.get(pb, "")
        print(f"  {color_a}{na:28s}{RESET}  {color_b}{nb:28s}{RESET}  {count:6d}   {pa}-{pb} {cross}")


def print_bridges(bridges, top_n=25):
    """Affiche les ponts inter-piliers."""
    print(f"\n{BOLD}Top {top_n} ponts inter-piliers{RESET}")
    print(f"{'Concept A':28s} {'Pilier':5s}  {'Concept B':28s} {'Pilier':5s}  {'Fichiers':>8s}")
    print("-" * 85)

    # Grouper par paire de piliers
    by_pilier_pair = defaultdict(list)
    for b in bridges[:top_n]:
        by_pilier_pair[b["piliers"]].append(b)

    for pils, bs in sorted(by_pilier_pair.items(), key=lambda x: -sum(b["files_shared"] for b in x[1])):
        print(f"\n  {BOLD}{pils[0]} <-> {pils[1]}{RESET}")
        for b in sorted(bs, key=lambda x: -x["files_shared"])[:8]:
            ca = PILIER_COLORS_ANSI.get(b["pilier_a"], "")
            cb = PILIER_COLORS_ANSI.get(b["pilier_b"], "")
            print(f"    {ca}{b['concept_a'][:26]:26s}{RESET} {b['pilier_a']:4s}  "
                  f"{cb}{b['concept_b'][:26]:26s}{RESET} {b['pilier_b']:4s}  "
                  f"{b['files_shared']:6d}")


def print_clusters(clusters):
    """Affiche les clusters."""
    print(f"\n{BOLD}Clusters conceptuels{RESET} (concepts partageant 5+ fichiers)\n")
    for i, cl in enumerate(clusters, 1):
        pils = ", ".join(cl["piliers"])
        print(f"  {BOLD}Cluster #{i}{RESET} — {cl['size']} concepts, {cl['internal_links']} liens, "
              f"force={cl['total_strength']}, piliers: {pils}")
        for name in cl["names"]:
            print(f"    {CYAN}{name}{RESET}")
        print()


def print_isolated(isolated):
    """Affiche les concepts isoles."""
    print(f"\n{BOLD}Concepts isoles{RESET} (<=2 fichiers ou <=1 co-occurrence)\n")
    for c in isolated:
        color = PILIER_COLORS_ANSI.get(c["pilier"], "")
        print(f"  {color}{c['terme']:35s}{RESET} [{c['pilier']:4s}]  "
              f"{c['files']} fichiers, {c['cooccurrences']} co-occ")


def print_concept_network(cid, termes, presence, cooccurrence, top_n=15):
    """Affiche le reseau d'un concept specifique."""
    t = termes.get(cid)
    if not t:
        # Chercher par nom
        for tid, tv in termes.items():
            if cid.lower() in tv.get("terme", "").lower() or cid.lower() == tid:
                t = tv
                cid = tid
                break
    if not t:
        print(f"{RED}Concept '{cid}' non trouve.{RESET}")
        return

    print(f"\n{BOLD}Reseau de : {t['terme']}{RESET}")
    print(f"  Pilier: {t.get('pilier', '?')} | Categorie: {t.get('categorie', '?')}")
    print(f"  Present dans {len(presence.get(cid, {}))} fichiers")

    # Top fichiers
    files = presence.get(cid, {})
    if files:
        print(f"\n  {BOLD}Top fichiers{RESET}")
        for fname, count in sorted(files.items(), key=lambda x: -x[1])[:10]:
            print(f"    {fname[:50]:50s} {count:4d} occ")

    # Top co-occurrences
    coocs = cooccurrence.get(cid, {})
    if coocs:
        print(f"\n  {BOLD}Top co-occurrences{RESET}")
        for other_cid, count in sorted(coocs.items(), key=lambda x: -x[1])[:top_n]:
            ot = termes.get(other_cid, {})
            name = ot.get("terme", other_cid)
            pil = ot.get("pilier", "?")
            color = PILIER_COLORS_ANSI.get(pil, "")
            same = " " if pil == t.get("pilier") else "*"
            print(f"    {color}{name[:35]:35s}{RESET} [{pil:4s}]  {count:4d} fichiers {same}")

    # Relations declarees dans le glossaire
    rels = t.get("relations", [])
    if rels:
        print(f"\n  {BOLD}Relations declarees (glossaire){RESET}")
        for rid in rels:
            rt = termes.get(rid, {})
            rname = rt.get("terme", rid)
            rpil = rt.get("pilier", "?")
            actual = coocs.get(rid, 0)
            color = PILIER_COLORS_ANSI.get(rpil, "")
            status = f"{actual} fichiers" if actual > 0 else f"{RED}non observe{RESET}"
            print(f"    {color}{rname[:35]:35s}{RESET} [{rpil:4s}]  {status}")


def print_pilier_network(pilier, termes, cooccurrence, presence):
    """Affiche le reseau d'un pilier."""
    pil_concepts = [cid for cid, t in termes.items() if t.get("pilier") == pilier]
    if not pil_concepts:
        print(f"{RED}Pilier '{pilier}' non trouve.{RESET}")
        return

    print(f"\n{BOLD}Reseau du pilier {pilier}{RESET} ({len(pil_concepts)} concepts)")

    # Concepts du pilier avec leur nb de fichiers
    print(f"\n  {BOLD}Concepts{RESET}")
    for cid in sorted(pil_concepts, key=lambda c: -len(presence.get(c, {}))):
        t = termes[cid]
        n = len(presence.get(cid, {}))
        print(f"    {t['terme'][:35]:35s}  {n:3d} fichiers")

    # Connexions avec d'autres piliers
    print(f"\n  {BOLD}Connexions inter-piliers{RESET}")
    inter = defaultdict(int)
    for cid in pil_concepts:
        for other, count in cooccurrence.get(cid, {}).items():
            other_pil = termes.get(other, {}).get("pilier", "?")
            if other_pil != pilier and other_pil != "?":
                inter[other_pil] += count

    for other_pil, strength in sorted(inter.items(), key=lambda x: -x[1]):
        color = PILIER_COLORS_ANSI.get(other_pil, "")
        bar = "#" * min(int(strength / 10), 40)
        print(f"    {color}{other_pil:12s}{RESET} force={strength:5d} {bar}")


def generate_heatmap(termes, cooccurrence, presence, output_path):
    """Genere une heatmap HTML interactive des co-occurrences."""
    # Selectionner les concepts avec au moins 3 fichiers
    active = sorted(
        [cid for cid in termes if len(presence.get(cid, {})) >= 3],
        key=lambda c: termes[c].get("pilier", "ZZZ") + termes[c].get("terme", c)
    )

    n = len(active)
    id_to_idx = {cid: i for i, cid in enumerate(active)}

    # Construire la matrice
    matrix = []
    for i, a in enumerate(active):
        for j, b in enumerate(active):
            if i == j:
                val = len(presence.get(a, {}))
            else:
                val = cooccurrence.get(a, {}).get(b, 0)
            if val > 0:
                matrix.append({"x": j, "y": i, "v": val})

    labels = []
    for cid in active:
        t = termes[cid]
        labels.append({
            "id": cid,
            "name": t.get("terme", cid),
            "pilier": t.get("pilier", "?"),
            "short": t.get("terme", cid)[:20],
        })

    pilier_colors = {
        "PZ": "#e74c3c", "ETH": "#3498db", "GQ": "#2ecc71", "CONSCIENCE": "#9b59b6",
        "OSS": "#f39c12", "A#": "#e67e22", "INT": "#1abc9c", "PG": "#95a5a6",
        "MT": "#7f8c8d", "MC": "#bdc3c7",
    }

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Heatmap Conceptuelle — Point Zero</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: #0a0a0f; color: #e0e0e0; font-family: 'Segoe UI', sans-serif; padding: 20px; }}
h1 {{ text-align: center; color: #bb86fc; margin-bottom: 5px; }}
.subtitle {{ text-align: center; color: #666; margin-bottom: 20px; font-size: 0.9em; }}
.container {{ display: flex; gap: 20px; }}
.heatmap-wrap {{ flex: 1; overflow: auto; }}
.sidebar {{ width: 320px; background: #1a1a2e; border-radius: 12px; padding: 16px; max-height: 85vh; overflow-y: auto; }}
.sidebar h3 {{ color: #bb86fc; margin-bottom: 10px; }}
.stat {{ margin: 4px 0; font-size: 0.85em; }}
.stat-val {{ color: #03dac6; font-weight: bold; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0; }}
.legend span {{ padding: 2px 8px; border-radius: 4px; font-size: 0.75em; }}
canvas {{ cursor: crosshair; }}
#tooltip {{ position: fixed; background: #1a1a2e; border: 1px solid #bb86fc; border-radius: 8px;
  padding: 10px; display: none; pointer-events: none; z-index: 999; max-width: 300px; font-size: 0.85em; }}
</style>
</head>
<body>
<h1>Heatmap Conceptuelle</h1>
<div class="subtitle">{n} concepts actifs | Corpus Point Zero | {datetime.now().strftime('%Y-%m-%d')}</div>
<div class="container">
<div class="heatmap-wrap">
  <canvas id="heatmap" width="{n * 14 + 200}" height="{n * 14 + 200}"></canvas>
</div>
<div class="sidebar">
  <h3>Legende des piliers</h3>
  <div class="legend" id="legend"></div>
  <h3>Info</h3>
  <div id="info">Survolez la heatmap pour voir les details.</div>
  <h3 style="margin-top:16px">Top paires</h3>
  <div id="top-pairs"></div>
</div>
</div>
<div id="tooltip"></div>

<script>
const LABELS = {json.dumps(labels, ensure_ascii=False)};
const MATRIX = {json.dumps(matrix)};
const PILIER_COLORS = {json.dumps(pilier_colors)};
const N = {n};
const CELL = 14;
const OFFSET = 180;

// Legend
const legendEl = document.getElementById('legend');
const piliers = [...new Set(LABELS.map(l => l.pilier))];
piliers.forEach(p => {{
  const s = document.createElement('span');
  s.textContent = p;
  s.style.background = PILIER_COLORS[p] || '#555';
  s.style.color = '#fff';
  legendEl.appendChild(s);
}});

// Top pairs
const topPairsEl = document.getElementById('top-pairs');
const pairsSorted = MATRIX.filter(m => m.x !== m.y).sort((a,b) => b.v - a.v).slice(0, 20);
pairsSorted.forEach(m => {{
  const d = document.createElement('div');
  d.className = 'stat';
  const la = LABELS[m.y], lb = LABELS[m.x];
  d.innerHTML = `<span class="stat-val">${{m.v}}</span> ${{la.short}} <-> ${{lb.short}}`;
  topPairsEl.appendChild(d);
}});

// Draw heatmap
const canvas = document.getElementById('heatmap');
const ctx = canvas.getContext('2d');

// Max value for color scaling
const maxVal = Math.max(...MATRIX.map(m => m.v));
const logMax = Math.log(maxVal + 1);

function valToColor(v, pilierA, pilierB) {{
  if (v === 0) return '#111';
  const intensity = Math.log(v + 1) / logMax;
  if (pilierA === pilierB) {{
    const c = PILIER_COLORS[pilierA] || '#bb86fc';
    // Parse hex
    const r = parseInt(c.slice(1,3), 16);
    const g = parseInt(c.slice(3,5), 16);
    const b = parseInt(c.slice(5,7), 16);
    const f = 0.2 + intensity * 0.8;
    return `rgb(${{Math.round(r*f)}},${{Math.round(g*f)}},${{Math.round(b*f)}})`;
  }} else {{
    const f = 0.3 + intensity * 0.7;
    return `rgb(${{Math.round(255*f)}},${{Math.round(200*f*0.5)}},${{Math.round(50*f)}})`;
  }}
}}

// Draw labels
ctx.fillStyle = '#666';
ctx.font = '10px monospace';
LABELS.forEach((l, i) => {{
  ctx.save();
  ctx.translate(OFFSET + i * CELL + CELL/2, OFFSET - 4);
  ctx.rotate(-Math.PI/3);
  ctx.fillStyle = PILIER_COLORS[l.pilier] || '#888';
  ctx.fillText(l.short, 0, 0);
  ctx.restore();

  ctx.fillStyle = PILIER_COLORS[l.pilier] || '#888';
  ctx.textAlign = 'right';
  ctx.fillText(l.short, OFFSET - 4, OFFSET + i * CELL + CELL - 2);
  ctx.textAlign = 'left';
}});

// Build lookup
const matrixLookup = {{}};
MATRIX.forEach(m => {{ matrixLookup[m.y + ',' + m.x] = m.v; }});

// Draw cells
for (let i = 0; i < N; i++) {{
  for (let j = 0; j < N; j++) {{
    const v = matrixLookup[i + ',' + j] || 0;
    const pa = LABELS[i].pilier, pb = LABELS[j].pilier;
    ctx.fillStyle = valToColor(v, pa, pb);
    ctx.fillRect(OFFSET + j * CELL, OFFSET + i * CELL, CELL - 1, CELL - 1);
  }}
}}

// Tooltip
const tooltip = document.getElementById('tooltip');
const infoEl = document.getElementById('info');

canvas.addEventListener('mousemove', (e) => {{
  const rect = canvas.getBoundingClientRect();
  const x = e.clientX - rect.left;
  const y = e.clientY - rect.top;
  const col = Math.floor((x - OFFSET) / CELL);
  const row = Math.floor((y - OFFSET) / CELL);

  if (col >= 0 && col < N && row >= 0 && row < N) {{
    const la = LABELS[row], lb = LABELS[col];
    const v = matrixLookup[row + ',' + col] || 0;
    const label = row === col ? `${{la.name}} : present dans ${{v}} fichiers` :
      `${{la.name}} <-> ${{lb.name}} : ${{v}} fichiers en commun`;
    tooltip.style.display = 'block';
    tooltip.style.left = (e.clientX + 15) + 'px';
    tooltip.style.top = (e.clientY + 15) + 'px';
    tooltip.innerHTML = `<strong>${{label}}</strong><br><small>${{la.pilier}} / ${{lb.pilier}}</small>`;
    infoEl.innerHTML = `<div class="stat"><strong>${{la.name}}</strong> [${{la.pilier}}]</div>` +
      `<div class="stat"><strong>${{lb.name}}</strong> [${{lb.pilier}}]</div>` +
      `<div class="stat">Co-occurrence: <span class="stat-val">${{v}}</span> fichiers</div>`;
  }} else {{
    tooltip.style.display = 'none';
  }}
}});

canvas.addEventListener('mouseleave', () => {{ tooltip.style.display = 'none'; }});
</script>
</body>
</html>"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"[NETWORK] Heatmap: {output_path} ({n} concepts)")


def generate_report(termes, presence, cooccurrence, file_concepts, bridges, clusters, isolated):
    """Genere un rapport Markdown complet."""
    lines = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines.append(f"# Rapport Reseau Conceptuel — {now}")
    lines.append("")
    lines.append(f"## Vue d'ensemble")
    lines.append(f"- Concepts dans le glossaire : {len(termes)}")
    lines.append(f"- Concepts detectes dans le corpus : {len(presence)}")
    lines.append(f"- Fichiers analyses : {len(file_concepts)}")
    lines.append("")

    # Top 30 co-occurrences
    pairs = []
    seen = set()
    for a, coocs in cooccurrence.items():
        for b, count in coocs.items():
            pair = tuple(sorted([a, b]))
            if pair not in seen:
                seen.add(pair)
                pairs.append((a, b, count))
    pairs.sort(key=lambda x: -x[2])

    lines.append("## Top 30 paires co-occurrentes")
    lines.append("")
    lines.append("| Concept A | Concept B | Fichiers | Piliers |")
    lines.append("|-----------|-----------|----------|---------|")
    for a, b, count in pairs[:30]:
        ta = termes.get(a, {})
        tb = termes.get(b, {})
        cross = "**PONT**" if ta.get("pilier") != tb.get("pilier") else ""
        lines.append(f"| {ta.get('terme', a)} | {tb.get('terme', b)} | {count} | "
                     f"{ta.get('pilier','?')}-{tb.get('pilier','?')} {cross} |")
    lines.append("")

    # Ponts
    lines.append("## Ponts inter-piliers")
    lines.append("")
    by_pair = defaultdict(list)
    for b in bridges[:50]:
        by_pair[b["piliers"]].append(b)
    for pils, bs in sorted(by_pair.items(), key=lambda x: -sum(b["files_shared"] for b in x[1])):
        lines.append(f"### {pils[0]} <-> {pils[1]}")
        lines.append("")
        for b in sorted(bs, key=lambda x: -x["files_shared"])[:10]:
            lines.append(f"- **{b['concept_a']}** ({b['pilier_a']}) <-> "
                         f"**{b['concept_b']}** ({b['pilier_b']}) — {b['files_shared']} fichiers")
        lines.append("")

    # Clusters
    lines.append("## Clusters conceptuels")
    lines.append("")
    for i, cl in enumerate(clusters, 1):
        lines.append(f"### Cluster #{i} ({cl['size']} concepts, piliers: {', '.join(cl['piliers'])})")
        lines.append(f"Force interne: {cl['total_strength']} ({cl['internal_links']} liens)")
        lines.append("")
        for name in cl["names"]:
            lines.append(f"- {name}")
        lines.append("")

    # Isoles
    if isolated:
        lines.append("## Concepts isoles")
        lines.append("")
        for c in isolated:
            lines.append(f"- **{c['terme']}** [{c['pilier']}] — {c['files']} fichiers, "
                         f"{c['cooccurrences']} co-occurrences")
        lines.append("")

    return "\n".join(lines)


# ── CLI ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Analyseur de reseau conceptuel PZ")
    parser.add_argument("command", nargs="?", default="report",
                        choices=["report", "matrix", "bridges", "clusters", "isolated",
                                 "concept", "pilier", "heatmap", "export"],
                        help="Commande (defaut: report)")
    parser.add_argument("arg", nargs="?", default=None, help="Argument (concept/pilier)")
    parser.add_argument("--top", type=int, default=30, help="Nombre de resultats")
    parser.add_argument("--min-strength", type=int, default=5, help="Force min pour clusters")
    parser.add_argument("--output-dir", default=None, help="Dossier de sortie")

    args = parser.parse_args()
    output_dir = Path(args.output_dir) if args.output_dir else OUTPUT_DIR

    # Charger les donnees
    print(f"{DIM}Chargement des donnees...{RESET}")
    termes, patterns = load_glossaire()
    cache = load_search_cache()
    index_data = load_index()

    if not termes or not cache:
        return 1

    # Construire le reseau
    print(f"{DIM}Construction du reseau conceptuel...{RESET}")
    presence, cooccurrence, file_concepts, concept_ids = build_concept_network(
        termes, patterns, cache, index_data
    )

    print(f"{GREEN}Reseau construit: {len(presence)} concepts actifs, "
          f"{len(file_concepts)} fichiers{RESET}")

    # Executer la commande
    if args.command == "matrix":
        print_matrix_top(termes, cooccurrence, args.top)

    elif args.command == "bridges":
        bridges = compute_bridges(termes, cooccurrence, presence)
        print_bridges(bridges, args.top)

    elif args.command == "clusters":
        clusters = compute_clusters(termes, cooccurrence, args.min_strength)
        print_clusters(clusters)

    elif args.command == "isolated":
        isolated = compute_isolated(termes, presence, cooccurrence)
        print_isolated(isolated)

    elif args.command == "concept":
        if not args.arg:
            print(f"{YELLOW}Usage: concept_network.py concept <nom_concept>{RESET}")
            return 1
        print_concept_network(args.arg, termes, presence, cooccurrence)

    elif args.command == "pilier":
        if not args.arg:
            print(f"{YELLOW}Usage: concept_network.py pilier <PZ|ETH|GQ|...>{RESET}")
            return 1
        print_pilier_network(args.arg.upper(), termes, cooccurrence, presence)

    elif args.command == "heatmap":
        heatmap_path = output_dir / "concept_heatmap.html"
        generate_heatmap(termes, cooccurrence, presence, heatmap_path)

    elif args.command == "export":
        bridges = compute_bridges(termes, cooccurrence, presence)
        clusters = compute_clusters(termes, cooccurrence, args.min_strength)
        isolated = compute_isolated(termes, presence, cooccurrence)

        export = {
            "date": datetime.now().isoformat(),
            "concepts_actifs": len(presence),
            "fichiers": len(file_concepts),
            "presence": {cid: dict(files) for cid, files in presence.items()},
            "top_cooccurrences": [
                {"a": a, "b": b, "count": c}
                for a, b, c in sorted(
                    [(a, b, cooccurrence[a][b]) for a in cooccurrence for b in cooccurrence[a]
                     if a < b],
                    key=lambda x: -x[2]
                )[:100]
            ],
            "bridges": bridges[:50],
            "clusters": clusters,
            "isolated": isolated,
        }
        output_dir.mkdir(parents=True, exist_ok=True)
        export_path = output_dir / "concept_network.json"
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(export, f, indent=2, ensure_ascii=False, default=str)
        print(f"[NETWORK] Export JSON: {export_path}")

    elif args.command == "report":
        bridges = compute_bridges(termes, cooccurrence, presence)
        clusters = compute_clusters(termes, cooccurrence, args.min_strength)
        isolated = compute_isolated(termes, presence, cooccurrence)

        # Console
        print_matrix_top(termes, cooccurrence, 15)
        print_bridges(bridges, 20)
        print_clusters(clusters)
        print_isolated(isolated)

        # Rapport MD
        report = generate_report(termes, presence, cooccurrence, file_concepts,
                                bridges, clusters, isolated)
        output_dir.mkdir(parents=True, exist_ok=True)
        md_path = output_dir / f"concept_network_{datetime.now().strftime('%Y-%m-%d')}.md"
        md_path.write_text(report, encoding="utf-8")
        print(f"\n[NETWORK] Rapport: {md_path}")

        # Heatmap
        heatmap_path = output_dir / "concept_heatmap.html"
        generate_heatmap(termes, cooccurrence, presence, heatmap_path)

    return 0


if __name__ == "__main__":
    sys.exit(main())
