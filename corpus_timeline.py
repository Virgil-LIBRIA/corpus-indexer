#!/usr/bin/env python3
"""
corpus_timeline.py — Chronologie du corpus Point Zero
======================================================
Analyse les dates de creation/modification de tous les fichiers du VAULT,
detecte les phases d'ecriture, les pics d'activite, et l'evolution
par pilier. Produit une frise chronologique interactive en HTML.

Usage:
    python corpus_timeline.py scan               # Analyse le VAULT
    python corpus_timeline.py report              # Rapport Markdown
    python corpus_timeline.py timeline            # Frise interactive HTML
    python corpus_timeline.py pilier ETH          # Chronologie d'un pilier
    python corpus_timeline.py phases              # Detection des phases
    python corpus_timeline.py stats               # Statistiques temporelles
    python corpus_timeline.py export              # Export JSON complet
"""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).parent
VAULT_PATH = HERE.parent / "VAULT VISION"
CACHE_PATH = HERE / "_search_cache.json"
OUTPUT_DIR = HERE / "timeline_output"

BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
PURPLE = "\033[35m"
CYAN = "\033[36m"
RESET = "\033[0m"

# Prefixes de piliers
PILIER_PREFIXES = {
    "PZ": ["PZ_", "MNR PZ", "MNR_PZ", "POINT ZERO", "1_POINT ZERO"],
    "ETH": ["ETH_", "ETHER", "MNR ETH", "2_ETHER"],
    "GQ": ["GQ_", "GEOMETRIE", "MNR GQ", "3_GEOMETRIE", "MATRICE REFLECTIVE", "N-spin"],
    "CONSCIENCE": ["CONSCIENCE", "PSY GESTATIONNAIRE", "MACHINE TEMPORELLE",
                   "ONIRIQUE", "CORPS SUBTILS", "ALTA MAJOR", "META-CONJUGAISON", "MC_"],
    "OSS": ["OSS_", "ORGANISATION SYSTEMIQUE"],
    "A#": ["SYSTEMIE SYMBIOTIQUE", "SPHERE INVERSE", "DIABOLE", "HOLOGRAMME", "MEMENTUM"],
}

PILIER_COLORS = {
    "PZ": "#FFD700",
    "ETH": "#4FC3F7",
    "GQ": "#81C784",
    "CONSCIENCE": "#CE93D8",
    "OSS": "#FFB74D",
    "A#": "#EF5350",
    "AUTRE": "#90A4AE",
}

EXTENSIONS = {".docx", ".md", ".txt", ".pdf", ".py", ".html", ".json", ".csv", ".xlsx", ".pptx"}


def detect_pilier(filepath):
    """Detecte le pilier d'un fichier par son chemin et son nom."""
    path_str = str(filepath).upper()
    name = Path(filepath).stem.upper()

    for pilier, prefixes in PILIER_PREFIXES.items():
        for prefix in prefixes:
            if prefix.upper() in path_str or prefix.upper() in name:
                return pilier
    return "AUTRE"


def scan_vault():
    """Scanne le VAULT et collecte les metadonnees temporelles."""
    if not VAULT_PATH.exists():
        print(f"{RED}VAULT non trouve: {VAULT_PATH}{RESET}")
        return []

    files = []
    for root, dirs, filenames in os.walk(VAULT_PATH):
        # Skip hidden dirs
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fname in filenames:
            ext = Path(fname).suffix.lower()
            if ext not in EXTENSIONS:
                continue
            fpath = Path(root) / fname
            try:
                stat = fpath.stat()
                created = datetime.fromtimestamp(stat.st_ctime)
                modified = datetime.fromtimestamp(stat.st_mtime)
                size = stat.st_size
                pilier = detect_pilier(fpath)
                rel_path = fpath.relative_to(VAULT_PATH)

                files.append({
                    "name": fname,
                    "path": str(rel_path),
                    "ext": ext,
                    "pilier": pilier,
                    "created": created.isoformat(),
                    "modified": modified.isoformat(),
                    "created_date": created.strftime("%Y-%m-%d"),
                    "modified_date": modified.strftime("%Y-%m-%d"),
                    "created_month": created.strftime("%Y-%m"),
                    "modified_month": modified.strftime("%Y-%m"),
                    "size": size,
                    "age_days": (datetime.now() - modified).days,
                })
            except (OSError, PermissionError):
                continue

    files.sort(key=lambda f: f["modified"], reverse=True)
    return files


def detect_phases(files):
    """Detecte les phases d'activite (clusters de modifications)."""
    if not files:
        return []

    # Grouper par semaine
    week_counts = Counter()
    week_files = defaultdict(list)
    for f in files:
        mod = datetime.fromisoformat(f["modified"])
        week_key = mod.strftime("%Y-W%W")
        week_counts[week_key] += 1
        week_files[week_key].append(f)

    if not week_counts:
        return []

    # Moyenne et seuil
    avg = sum(week_counts.values()) / len(week_counts)
    threshold = max(avg * 1.5, 3)

    # Detecter les phases (semaines consecutives au-dessus du seuil)
    sorted_weeks = sorted(week_counts.keys())
    phases = []
    current_phase = None

    for week in sorted_weeks:
        count = week_counts[week]
        if count >= threshold:
            if current_phase is None:
                current_phase = {
                    "start": week,
                    "end": week,
                    "files_count": count,
                    "weeks": 1,
                    "piliers": Counter(),
                    "files": [],
                }
            else:
                current_phase["end"] = week
                current_phase["files_count"] += count
                current_phase["weeks"] += 1

            for f in week_files[week]:
                current_phase["piliers"][f["pilier"]] += 1
                current_phase["files"].append(f["name"])
        else:
            if current_phase:
                current_phase["dominant_pilier"] = current_phase["piliers"].most_common(1)[0][0] if current_phase["piliers"] else "AUTRE"
                current_phase["piliers"] = dict(current_phase["piliers"])
                phases.append(current_phase)
                current_phase = None

    if current_phase:
        current_phase["dominant_pilier"] = current_phase["piliers"].most_common(1)[0][0] if current_phase["piliers"] else "AUTRE"
        current_phase["piliers"] = dict(current_phase["piliers"])
        phases.append(current_phase)

    return phases


def compute_stats(files):
    """Calcule les statistiques temporelles."""
    if not files:
        return {}

    dates = [datetime.fromisoformat(f["modified"]) for f in files]
    dates_created = [datetime.fromisoformat(f["created"]) for f in files]

    oldest_mod = min(dates)
    newest_mod = max(dates)
    oldest_cre = min(dates_created)
    span_days = (newest_mod - oldest_cre).days

    # Par pilier
    pilier_stats = {}
    for pilier in list(PILIER_COLORS.keys()):
        pfiles = [f for f in files if f["pilier"] == pilier]
        if not pfiles:
            continue
        pdates = [datetime.fromisoformat(f["modified"]) for f in pfiles]
        pilier_stats[pilier] = {
            "count": len(pfiles),
            "total_size": sum(f["size"] for f in pfiles),
            "oldest": min(pdates).strftime("%Y-%m-%d"),
            "newest": max(pdates).strftime("%Y-%m-%d"),
            "avg_age_days": sum(f["age_days"] for f in pfiles) // len(pfiles),
        }

    # Par mois
    monthly = Counter(f["modified_month"] for f in files)

    # Par extension
    ext_counts = Counter(f["ext"] for f in files)

    # Fichiers les plus recents
    recent = files[:10]

    # Fichiers les plus anciens (par modification)
    oldest = sorted(files, key=lambda f: f["modified"])[:10]

    return {
        "total_files": len(files),
        "total_size": sum(f["size"] for f in files),
        "span_days": span_days,
        "oldest_created": oldest_cre.strftime("%Y-%m-%d"),
        "oldest_modified": oldest_mod.strftime("%Y-%m-%d"),
        "newest_modified": newest_mod.strftime("%Y-%m-%d"),
        "piliers": pilier_stats,
        "monthly": dict(sorted(monthly.items())),
        "extensions": dict(ext_counts.most_common()),
        "recent_files": [{"name": f["name"], "date": f["modified_date"], "pilier": f["pilier"]} for f in recent],
        "oldest_files": [{"name": f["name"], "date": f["modified_date"], "pilier": f["pilier"]} for f in oldest],
    }


def print_stats(stats):
    """Affiche les statistiques."""
    if not stats:
        print(f"{RED}Aucune donnee.{RESET}")
        return

    print(f"\n{BOLD}{PURPLE}{'=' * 70}")
    print(f"  Chronologie du Corpus — Statistiques")
    print(f"{'=' * 70}{RESET}\n")

    total_mb = stats["total_size"] / (1024 * 1024)
    print(f"  {BOLD}Fichiers :{RESET}  {stats['total_files']}")
    print(f"  {BOLD}Volume  :{RESET}  {total_mb:.1f} Mo")
    print(f"  {BOLD}Etendue :{RESET}  {stats['span_days']} jours ({stats['span_days'] // 365} ans {stats['span_days'] % 365} jours)")
    print(f"  {BOLD}Premier :{RESET}  {stats['oldest_created']}")
    print(f"  {BOLD}Dernier :{RESET}  {stats['newest_modified']}")

    print(f"\n{BOLD}Par pilier :{RESET}\n")
    print(f"  {'Pilier':12s} {'Fichiers':>8s} {'Mo':>8s} {'Plus ancien':>12s} {'Plus recent':>12s} {'Age moyen':>10s}")
    print(f"  {'─' * 70}")
    for pilier, ps in sorted(stats["piliers"].items(), key=lambda x: x[1]["count"], reverse=True):
        mb = ps["total_size"] / (1024 * 1024)
        age = f"{ps['avg_age_days']}j"
        print(f"  {pilier:12s} {ps['count']:>8d} {mb:>7.1f} {ps['oldest']:>12s} {ps['newest']:>12s} {age:>10s}")

    print(f"\n{BOLD}Par extension :{RESET}\n")
    for ext, count in stats["extensions"].items():
        bar = "#" * min(count, 40)
        print(f"  {ext:6s} {count:>4d} {DIM}{bar}{RESET}")

    print(f"\n{BOLD}10 fichiers les plus recents :{RESET}\n")
    for f in stats["recent_files"]:
        print(f"  {f['date']}  {CYAN}{f['pilier']:12s}{RESET}  {f['name']}")

    print(f"\n{BOLD}10 fichiers les plus anciens (par modification) :{RESET}\n")
    for f in stats["oldest_files"]:
        print(f"  {f['date']}  {CYAN}{f['pilier']:12s}{RESET}  {f['name']}")
    print()


def print_phases(phases):
    """Affiche les phases detectees."""
    if not phases:
        print(f"{YELLOW}Aucune phase d'activite intense detectee.{RESET}")
        return

    print(f"\n{BOLD}{PURPLE}{'=' * 70}")
    print(f"  Phases d'Activite Detectees")
    print(f"{'=' * 70}{RESET}\n")

    for i, phase in enumerate(phases, 1):
        color = PILIER_COLORS.get(phase["dominant_pilier"], "#999")
        print(f"  {BOLD}Phase {i}{RESET} : {GREEN}{phase['start']}{RESET} -> {GREEN}{phase['end']}{RESET}")
        print(f"    {phase['files_count']} fichiers sur {phase['weeks']} semaine(s)")
        print(f"    Pilier dominant : {CYAN}{phase['dominant_pilier']}{RESET}")
        pilier_str = ", ".join(f"{p}: {c}" for p, c in sorted(phase["piliers"].items(), key=lambda x: -x[1]))
        print(f"    {DIM}Distribution : {pilier_str}{RESET}")
        print()


def print_pilier(files, pilier_name):
    """Affiche la chronologie d'un pilier."""
    pfiles = [f for f in files if f["pilier"] == pilier_name.upper()]
    if not pfiles:
        print(f"{RED}Aucun fichier pour le pilier {pilier_name}{RESET}")
        return

    pfiles.sort(key=lambda f: f["modified"])
    print(f"\n{BOLD}{PURPLE}{'=' * 70}")
    print(f"  Chronologie — Pilier {pilier_name.upper()}")
    print(f"{'=' * 70}{RESET}\n")
    print(f"  {len(pfiles)} fichiers\n")

    current_month = ""
    for f in pfiles:
        month = f["modified_month"]
        if month != current_month:
            print(f"\n  {BOLD}{month}{RESET}")
            current_month = month
        size_kb = f["size"] / 1024
        print(f"    {f['modified_date']}  {size_kb:>7.0f} Ko  {f['name']}")
    print()


def generate_report(files, stats, phases):
    """Genere un rapport Markdown."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append(f"# Chronologie du Corpus Point Zero")
    lines.append(f"")
    lines.append(f"*Genere le {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
    lines.append(f"")

    lines.append(f"## Vue d'ensemble")
    lines.append(f"")
    lines.append(f"| Metrique | Valeur |")
    lines.append(f"|----------|--------|")
    lines.append(f"| Fichiers | {stats['total_files']} |")
    total_mb = stats["total_size"] / (1024 * 1024)
    lines.append(f"| Volume | {total_mb:.1f} Mo |")
    lines.append(f"| Etendue | {stats['span_days']} jours |")
    lines.append(f"| Premier fichier | {stats['oldest_created']} |")
    lines.append(f"| Derniere modification | {stats['newest_modified']} |")
    lines.append(f"")

    lines.append(f"## Par pilier")
    lines.append(f"")
    lines.append(f"| Pilier | Fichiers | Mo | Plus ancien | Plus recent | Age moyen |")
    lines.append(f"|--------|----------|-----|------------|-------------|-----------|")
    for pilier, ps in sorted(stats["piliers"].items(), key=lambda x: -x[1]["count"]):
        mb = ps["total_size"] / (1024 * 1024)
        lines.append(f"| {pilier} | {ps['count']} | {mb:.1f} | {ps['oldest']} | {ps['newest']} | {ps['avg_age_days']}j |")
    lines.append(f"")

    lines.append(f"## Activite mensuelle")
    lines.append(f"")
    lines.append(f"| Mois | Fichiers |")
    lines.append(f"|------|----------|")
    for month, count in stats["monthly"].items():
        bar = "#" * min(count, 30)
        lines.append(f"| {month} | {count} {bar} |")
    lines.append(f"")

    if phases:
        lines.append(f"## Phases d'activite")
        lines.append(f"")
        for i, phase in enumerate(phases, 1):
            lines.append(f"### Phase {i} : {phase['start']} -> {phase['end']}")
            lines.append(f"- {phase['files_count']} fichiers, {phase['weeks']} semaine(s)")
            lines.append(f"- Pilier dominant : **{phase['dominant_pilier']}**")
            pilier_str = ", ".join(f"{p}: {c}" for p, c in sorted(phase["piliers"].items(), key=lambda x: -x[1]))
            lines.append(f"- Distribution : {pilier_str}")
            lines.append(f"")

    lines.append(f"## Fichiers recents")
    lines.append(f"")
    for f in stats["recent_files"]:
        lines.append(f"- **{f['date']}** [{f['pilier']}] {f['name']}")
    lines.append(f"")

    lines.append(f"## Fichiers les plus anciens")
    lines.append(f"")
    for f in stats["oldest_files"]:
        lines.append(f"- **{f['date']}** [{f['pilier']}] {f['name']}")

    path = OUTPUT_DIR / "chronologie_corpus.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n{GREEN}Rapport : {path}{RESET}")
    return path


def generate_timeline_html(files, stats, phases):
    """Genere une frise chronologique interactive en HTML."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Preparer les donnees par mois et pilier
    monthly_pilier = defaultdict(lambda: defaultdict(int))
    monthly_size = defaultdict(lambda: defaultdict(int))
    for f in files:
        month = f["modified_month"]
        pilier = f["pilier"]
        monthly_pilier[month][pilier] += 1
        monthly_size[month][pilier] += f["size"]

    months = sorted(monthly_pilier.keys())
    piliers = sorted(set(f["pilier"] for f in files))

    # Donnees pour le graphe
    chart_data = []
    for month in months:
        entry = {"month": month}
        for pilier in piliers:
            entry[pilier] = monthly_pilier[month].get(pilier, 0)
        chart_data.append(entry)

    # Donnees fichiers pour la liste
    files_json = json.dumps([{
        "name": f["name"],
        "path": f["path"],
        "pilier": f["pilier"],
        "modified": f["modified_date"],
        "month": f["modified_month"],
        "size": f["size"],
        "ext": f["ext"],
    } for f in files], ensure_ascii=False)

    phases_json = json.dumps(phases, ensure_ascii=False, default=str)
    colors_json = json.dumps(PILIER_COLORS, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Chronologie — Corpus Point Zero</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: #0a0a0f; color: #c8c8d0; font-family: 'Segoe UI', system-ui, sans-serif; }}
.header {{ background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); padding: 30px 40px; border-bottom: 1px solid #333; }}
.header h1 {{ color: #e0e0e0; font-size: 24px; margin-bottom: 5px; }}
.header .subtitle {{ color: #888; font-size: 14px; }}
.stats-bar {{ display: flex; gap: 30px; padding: 15px 40px; background: #111118; border-bottom: 1px solid #222; flex-wrap: wrap; }}
.stat {{ text-align: center; }}
.stat .value {{ font-size: 22px; font-weight: bold; color: #FFD700; }}
.stat .label {{ font-size: 11px; color: #888; text-transform: uppercase; }}
.content {{ display: flex; height: calc(100vh - 180px); }}
.chart-panel {{ flex: 2; padding: 20px; overflow-y: auto; }}
.list-panel {{ flex: 1; border-left: 1px solid #222; overflow-y: auto; padding: 15px; min-width: 350px; }}
.controls {{ display: flex; gap: 10px; margin-bottom: 15px; flex-wrap: wrap; align-items: center; }}
.controls input {{ background: #1a1a24; border: 1px solid #333; color: #c8c8d0; padding: 6px 12px; border-radius: 4px; font-size: 13px; width: 200px; }}
.pill {{ padding: 4px 12px; border-radius: 12px; font-size: 12px; cursor: pointer; border: 1px solid #333; background: transparent; color: #888; transition: all 0.2s; }}
.pill.active {{ color: #fff; border-color: transparent; }}
.pill:hover {{ opacity: 0.85; }}
canvas {{ width: 100%; background: #0e0e16; border-radius: 8px; }}
.month-group {{ margin-bottom: 5px; }}
.month-header {{ font-size: 13px; font-weight: 600; color: #aaa; padding: 8px 0 4px; border-bottom: 1px solid #1a1a24; cursor: pointer; user-select: none; }}
.month-header:hover {{ color: #FFD700; }}
.month-header .count {{ float: right; color: #666; font-weight: normal; font-size: 12px; }}
.file-item {{ padding: 4px 0 4px 10px; font-size: 12px; border-left: 3px solid transparent; }}
.file-item:hover {{ background: #1a1a24; }}
.file-item .fname {{ color: #c8c8d0; }}
.file-item .fmeta {{ color: #666; font-size: 11px; }}
.phase-bar {{ background: rgba(255,215,0,0.1); border: 1px solid rgba(255,215,0,0.3); border-radius: 6px; padding: 10px 15px; margin-bottom: 10px; }}
.phase-bar h3 {{ color: #FFD700; font-size: 14px; margin-bottom: 5px; }}
.phase-bar p {{ font-size: 12px; color: #999; }}
.hidden {{ display: none; }}
</style>
</head>
<body>
<div class="header">
    <h1>Chronologie du Corpus Point Zero</h1>
    <div class="subtitle">Genere le {datetime.now().strftime('%Y-%m-%d %H:%M')} — {len(files)} fichiers analyses</div>
</div>

<div class="stats-bar">
    <div class="stat"><div class="value">{stats['total_files']}</div><div class="label">Fichiers</div></div>
    <div class="stat"><div class="value">{stats['total_size'] / (1024*1024):.0f} Mo</div><div class="label">Volume</div></div>
    <div class="stat"><div class="value">{stats['span_days']}</div><div class="label">Jours</div></div>
    <div class="stat"><div class="value">{len(phases)}</div><div class="label">Phases</div></div>
    <div class="stat"><div class="value">{len(stats.get('piliers', {}))}</div><div class="label">Piliers</div></div>
</div>

<div class="content">
    <div class="chart-panel">
        <div class="controls">
            <input type="text" id="search" placeholder="Filtrer les fichiers...">
            <span id="pilier-pills"></span>
        </div>

        <canvas id="chart" height="300"></canvas>

        <div id="phases-container" style="margin-top: 20px;"></div>
    </div>

    <div class="list-panel">
        <div style="font-weight: 600; margin-bottom: 10px; color: #aaa;">
            Fichiers par mois <span id="file-count" style="color: #666;"></span>
        </div>
        <div id="file-list"></div>
    </div>
</div>

<script>
const FILES = {files_json};
const PHASES = {phases_json};
const COLORS = {colors_json};
const CHART_DATA = {json.dumps(chart_data, ensure_ascii=False)};
const PILIERS = {json.dumps(piliers, ensure_ascii=False)};

let activePiliers = new Set(PILIERS);
let searchFilter = "";

// Pills
const pillsContainer = document.getElementById("pilier-pills");
PILIERS.forEach(p => {{
    const pill = document.createElement("span");
    pill.className = "pill active";
    pill.textContent = p;
    pill.style.backgroundColor = COLORS[p] || "#666";
    pill.style.borderColor = COLORS[p] || "#666";
    pill.onclick = () => {{
        if (activePiliers.has(p)) {{
            activePiliers.delete(p);
            pill.classList.remove("active");
            pill.style.backgroundColor = "transparent";
            pill.style.color = "#888";
        }} else {{
            activePiliers.add(p);
            pill.classList.add("active");
            pill.style.backgroundColor = COLORS[p] || "#666";
            pill.style.color = "#fff";
        }}
        render();
    }};
    pillsContainer.appendChild(pill);
}});

// Search
document.getElementById("search").addEventListener("input", e => {{
    searchFilter = e.target.value.toLowerCase();
    render();
}});

// Chart
function drawChart() {{
    const canvas = document.getElementById("chart");
    const ctx = canvas.getContext("2d");
    const dpr = window.devicePixelRatio || 1;

    canvas.width = canvas.offsetWidth * dpr;
    canvas.height = 300 * dpr;
    ctx.scale(dpr, dpr);

    const W = canvas.offsetWidth;
    const H = 300;
    const pad = {{ top: 30, right: 20, bottom: 50, left: 45 }};
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;

    ctx.clearRect(0, 0, W, H);

    if (CHART_DATA.length === 0) return;

    // Calcul max empile
    let maxVal = 0;
    CHART_DATA.forEach(d => {{
        let sum = 0;
        PILIERS.forEach(p => {{ if (activePiliers.has(p)) sum += (d[p] || 0); }});
        if (sum > maxVal) maxVal = sum;
    }});
    if (maxVal === 0) maxVal = 1;

    const barW = Math.max(2, (plotW / CHART_DATA.length) - 2);

    // Barres empilees
    CHART_DATA.forEach((d, i) => {{
        const x = pad.left + (i / CHART_DATA.length) * plotW;
        let y = pad.top + plotH;

        PILIERS.forEach(p => {{
            if (!activePiliers.has(p)) return;
            const val = d[p] || 0;
            if (val === 0) return;
            const h = (val / maxVal) * plotH;
            y -= h;
            ctx.fillStyle = COLORS[p] || "#666";
            ctx.fillRect(x, y, barW, h);
        }});
    }});

    // Axe X (mois)
    ctx.fillStyle = "#666";
    ctx.font = "10px sans-serif";
    ctx.textAlign = "center";
    const step = Math.max(1, Math.floor(CHART_DATA.length / 12));
    CHART_DATA.forEach((d, i) => {{
        if (i % step === 0) {{
            const x = pad.left + (i / CHART_DATA.length) * plotW + barW / 2;
            ctx.save();
            ctx.translate(x, H - 5);
            ctx.rotate(-Math.PI / 4);
            ctx.fillText(d.month, 0, 0);
            ctx.restore();
        }}
    }});

    // Axe Y
    ctx.textAlign = "right";
    for (let v = 0; v <= maxVal; v += Math.max(1, Math.ceil(maxVal / 5))) {{
        const y = pad.top + plotH - (v / maxVal) * plotH;
        ctx.fillStyle = "#444";
        ctx.fillRect(pad.left, y, plotW, 0.5);
        ctx.fillStyle = "#666";
        ctx.fillText(v.toString(), pad.left - 5, y + 3);
    }}

    // Titre
    ctx.fillStyle = "#888";
    ctx.font = "12px sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("Fichiers modifies par mois (empile par pilier)", pad.left, 15);
}}

// Phases
function renderPhases() {{
    const container = document.getElementById("phases-container");
    if (PHASES.length === 0) {{
        container.innerHTML = '<p style="color:#666;">Aucune phase d\\'activite intense detectee.</p>';
        return;
    }}
    container.innerHTML = '<h3 style="color:#aaa;margin-bottom:10px;">Phases d\\'activite</h3>';
    PHASES.forEach((ph, i) => {{
        const div = document.createElement("div");
        div.className = "phase-bar";
        const color = COLORS[ph.dominant_pilier] || "#FFD700";
        div.style.borderColor = color + "66";
        div.style.backgroundColor = color + "11";
        div.innerHTML = '<h3 style="color:' + color + '">Phase ' + (i+1) + ' : ' + ph.start + ' -> ' + ph.end + '</h3>' +
            '<p>' + ph.files_count + ' fichiers, ' + ph.weeks + ' semaine(s) — Pilier dominant : <strong>' + ph.dominant_pilier + '</strong></p>';
        container.appendChild(div);
    }});
}}

// File list
function renderFileList() {{
    const container = document.getElementById("file-list");
    container.innerHTML = "";

    let filtered = FILES.filter(f => activePiliers.has(f.pilier));
    if (searchFilter) {{
        filtered = filtered.filter(f => f.name.toLowerCase().includes(searchFilter) || f.path.toLowerCase().includes(searchFilter));
    }}

    document.getElementById("file-count").textContent = "(" + filtered.length + ")";

    // Grouper par mois
    const byMonth = {{}};
    filtered.forEach(f => {{
        if (!byMonth[f.month]) byMonth[f.month] = [];
        byMonth[f.month].push(f);
    }});

    const months = Object.keys(byMonth).sort().reverse();
    months.forEach(month => {{
        const group = document.createElement("div");
        group.className = "month-group";

        const header = document.createElement("div");
        header.className = "month-header";
        header.innerHTML = month + '<span class="count">' + byMonth[month].length + '</span>';

        const items = document.createElement("div");
        items.className = "hidden";

        byMonth[month].forEach(f => {{
            const item = document.createElement("div");
            item.className = "file-item";
            item.style.borderLeftColor = COLORS[f.pilier] || "#666";
            const sizeKb = (f.size / 1024).toFixed(0);
            item.innerHTML = '<div class="fname">' + f.name + '</div>' +
                '<div class="fmeta">' + f.modified + ' | ' + f.pilier + ' | ' + sizeKb + ' Ko</div>';
            items.appendChild(item);
        }});

        header.onclick = () => items.classList.toggle("hidden");
        group.appendChild(header);
        group.appendChild(items);
        container.appendChild(group);
    }});

    // Ouvrir le premier mois
    const firstItems = container.querySelector(".month-group .hidden");
    if (firstItems) firstItems.classList.remove("hidden");
}}

function render() {{
    drawChart();
    renderFileList();
}}

window.addEventListener("load", () => {{
    render();
    renderPhases();
}});
window.addEventListener("resize", drawChart);
</script>
</body>
</html>"""

    path = OUTPUT_DIR / "chronologie.html"
    path.write_text(html, encoding="utf-8")
    print(f"\n{GREEN}Frise interactive : {path}{RESET}")
    return path


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("help", "-h", "--help"):
        print(f"""
{BOLD}{PURPLE}  Corpus Timeline — Chronologie du VAULT{RESET}

{BOLD}  COMMANDES{RESET}
    {CYAN}pz timeline{RESET} scan               Scanne et affiche les statistiques
    {CYAN}pz timeline{RESET} stats              Statistiques temporelles detaillees
    {CYAN}pz timeline{RESET} phases             Detection des phases d'activite
    {CYAN}pz timeline{RESET} pilier ETH         Chronologie d'un pilier
    {CYAN}pz timeline{RESET} timeline           Frise interactive HTML
    {CYAN}pz timeline{RESET} report             Rapport Markdown complet
    {CYAN}pz timeline{RESET} export             Export JSON des donnees
""")
        return

    cmd = args[0].lower()

    # Scan toujours necessaire
    print(f"{DIM}Scan du VAULT...{RESET}")
    files = scan_vault()
    print(f"{DIM}{len(files)} fichiers trouves.{RESET}")

    stats = compute_stats(files)
    phases = detect_phases(files)

    if cmd == "scan" or cmd == "stats":
        print_stats(stats)

    elif cmd == "phases":
        print_phases(phases)

    elif cmd == "pilier":
        pilier = args[1] if len(args) > 1 else "PZ"
        print_pilier(files, pilier)

    elif cmd == "timeline":
        generate_timeline_html(files, stats, phases)
        print_stats(stats)

    elif cmd == "report":
        generate_report(files, stats, phases)
        print_stats(stats)

    elif cmd == "export":
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        export = {
            "date": datetime.now().isoformat(),
            "stats": stats,
            "phases": phases,
            "files": files,
        }
        path = OUTPUT_DIR / "timeline_export.json"
        path.write_text(json.dumps(export, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        print(f"\n{GREEN}Export : {path}{RESET}")

    else:
        print(f"{RED}Commande inconnue: {cmd}{RESET}")


if __name__ == "__main__":
    main()
