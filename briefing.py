#!/usr/bin/env python3
"""
briefing.py — Generateur de briefings et rapports.
====================================================
Consolide corpus_index.json, glossaire_pz.json, _excel_data.json
et l'etat du VAULT VISION pour generer des rapports structures.

Usage:
    python briefing.py session              # Briefing de session -> Suivi/briefing-YYYY-MM-DD.md
    python briefing.py sync                 # Rapport de synchro  -> Suivi/sync-report-YYYY-MM-DD.md
    python briefing.py suivi                # Suivi hebdo         -> Suivi/suivi-projets-YYYY-MM-DD.md
    python briefing.py all                  # Les 3 d'un coup
    python briefing.py session --stdout     # Afficher sans ecrire
    python briefing.py session --dry-run    # Montrer ce qui serait genere
    python briefing.py session --days 7     # Fenetre d'activite (defaut: 3)
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).parent
VAULT_PATH = HERE.parent / "VAULT VISION"
SUIVI_PATH = HERE.parent.parent / "Suivi"
CORPUS_INDEX = HERE / "corpus_index.json"
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
TENSOR_PATH = HERE / "_excel_data.json"

# Jours et mois en francais
JOURS = {"Monday": "lundi", "Tuesday": "mardi", "Wednesday": "mercredi",
         "Thursday": "jeudi", "Friday": "vendredi", "Saturday": "samedi", "Sunday": "dimanche"}
MOIS = {"January": "janvier", "February": "fevrier", "March": "mars", "April": "avril",
        "May": "mai", "June": "juin", "July": "juillet", "August": "aout",
        "September": "septembre", "October": "octobre", "November": "novembre", "December": "decembre"}


def load_json(path):
    if not path.exists():
        print(f"Avertissement: {path} introuvable", file=sys.stderr)
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def date_fr(dt):
    s = dt.strftime("%A %d %B %Y")
    for en, fr in {**JOURS, **MOIS}.items():
        s = s.replace(en, fr)
    return s


def format_size(b):
    return f"{b/(1024*1024):.1f} Mo" if b > 1024*1024 else f"{b/1024:.0f} Ko"


def bar(val, mx, w=20):
    if mx == 0: return "░" * w
    f = int(val / mx * w)
    return "█" * f + "░" * (w - f)


def scan_vault_recent(days=3):
    cutoff = datetime.now() - timedelta(days=days)
    recent = []
    if not VAULT_PATH.exists():
        return recent
    for f in VAULT_PATH.rglob("*"):
        if f.is_file() and not f.name.startswith("."):
            try:
                mt = datetime.fromtimestamp(f.stat().st_mtime)
                if mt > cutoff:
                    rel = str(f.relative_to(VAULT_PATH))
                    recent.append({
                        "path": rel, "name": f.name,
                        "size": f.stat().st_size, "modified": mt,
                        "ext": f.suffix.lower(), "pilier": detect_pilier(rel),
                    })
            except (OSError, ValueError):
                pass
    recent.sort(key=lambda x: x["modified"], reverse=True)
    return recent


def detect_pilier(relpath):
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


# ============================================================
# BRIEFING DE SESSION
# ============================================================
def generate_session_briefing(days=3):
    now = datetime.now()
    ds = now.strftime("%Y-%m-%d")
    corpus = load_json(CORPUS_INDEX)
    glossaire = load_json(GLOSSAIRE_PATH)
    tensor = load_json(TENSOR_PATH)
    recent = scan_vault_recent(days=days)

    L = []
    L.append(f"# Briefing de session — {ds} ({date_fr(now)})")
    L.append("")

    # Etat du corpus
    L.append("## Etat du corpus")
    L.append("")
    if corpus:
        s = corpus["stats"]
        g_count = len(glossaire["termes"]) if glossaire else "?"
        g_ver = glossaire.get("version", "?") if glossaire else "?"
        t_count = len(tensor.get("tensor", [])) if tensor else 0
        doublons = s.get("doublons_hash", 0) + s.get("doublons_nom_similaire", 0)
        couv = s.get("concepts_couverture", {})
        couv_pct = round(len(couv) / max(g_count if isinstance(g_count, int) else 65, 1) * 100)

        t_sec, t_coh = "?", "?"
        if tensor and tensor.get("tensor"):
            tt = tensor["tensor"]
            t_sec = f"{sum(t['security'] for t in tt)/len(tt):.2f}"
            t_coh = f"{sum(t['coherence'] for t in tt)/len(tt):.2f}"

        L += [
            "| Metrique | Valeur |",
            "|----------|--------|",
            f"| Fichiers | **{s['total_fichiers']}** ({s.get('fichiers_avec_contenu', '?')} indexes) |",
            f"| Pages estimees | **{round(s.get('total_pages_estimees', 0)):,}** |".replace(",", " "),
            f"| Mots | **{s.get('total_mots', 0):,}** |".replace(",", " "),
            f"| Taille | **{format_size(s.get('total_taille', 0))}** |",
            f"| Piliers | **{len(s.get('par_pilier', {}))}** |",
            f"| Glossaire | **{g_count} termes** (v{g_ver}) |",
            f"| Couverture glossaire | **{couv_pct}%** |",
            f"| Tenseur AURERABIDE | **{t_count} concepts** (sec:{t_sec}, coh:{t_coh}) |",
            f"| Doublons | **{doublons}** ({s.get('doublons_hash', 0)} exacts + {s.get('doublons_nom_similaire', 0)} noms similaires) |",
            "",
        ]

        # Repartition par pilier
        L.append("### Repartition par pilier")
        L.append("")
        pp = s.get("par_pilier", {})
        total = sum(pp.values())
        mx = max(pp.values()) if pp else 1
        for pil, n in sorted(pp.items(), key=lambda x: -x[1]):
            L.append(f"- **{pil:<12}** `{bar(n, mx)}` {n} ({round(n/total*100)}%)")
        L.append("")

    # Activite recente
    L.append(f"## Activite recente ({days} derniers jours)")
    L.append("")
    if recent:
        by_p = defaultdict(list)
        for f in recent:
            by_p[f["pilier"]].append(f)
        for pil, files in sorted(by_p.items(), key=lambda x: -len(x[1])):
            L.append(f"**{pil}** ({len(files)} fichier{'s' if len(files)>1 else ''}) :")
            for f in files[:5]:
                L.append(f"- `{f['name']}` — {format_size(f['size'])} — {f['modified'].strftime('%d/%m %H:%M')}")
            if len(files) > 5:
                L.append(f"- *...et {len(files)-5} autres*")
            L.append("")
    else:
        L += ["*Aucune modification detectee dans le VAULT local.*", ""]

    # Top concepts
    if corpus and corpus["stats"].get("concepts_couverture"):
        couv = corpus["stats"]["concepts_couverture"]
        term_map = {}
        if glossaire:
            for t in glossaire["termes"]:
                term_map[t["id"]] = t["terme"]
        L += ["## Top 10 concepts (par nb de fichiers)", "", "| Concept | Fichiers |", "|---------|----------|"]
        for cid, cnt in sorted(couv.items(), key=lambda x: -x[1])[:10]:
            L.append(f"| {term_map.get(cid, cid.replace('-',' ').title())} | {cnt} |")
        L.append("")

    # Sante
    L.append("## Sante du systeme")
    L.append("")
    alerts = []
    if corpus:
        s = corpus["stats"]
        if s.get("doublons_hash", 0) > 0:
            alerts.append(f"⚠ {s['doublons_hash']} doublons exacts a nettoyer")
        if s.get("doublons_nom_similaire", 0) > 20:
            alerts.append(f"⚠ {s['doublons_nom_similaire']} noms similaires")
        idx_pct = round(s.get("fichiers_avec_contenu", 0) / max(s["total_fichiers"], 1) * 100)
        if idx_pct < 90:
            alerts.append(f"⚠ Seulement {idx_pct}% indexes")
    if tensor and tensor.get("tensor"):
        pathos = [t for t in tensor["tensor"] if t.get("dimension_f", 0) > 0]
        if pathos:
            alerts.append(f"⚠ {len(pathos)} concepts pathologiques dans le tenseur")
    L += [f"- {a}" for a in alerts] if alerts else ["- ✅ Tout est nominal"]
    L.append("")

    # Outils
    L.append("## Outils disponibles")
    L.append("")
    for script, desc in [
        ("corpus_indexer.py", "CLI corpus (13 commandes)"),
        ("glossaire_pz.py", "Glossaire PZ"),
        ("n_dimension.py", "Tenseur AURERABIDE"),
        ("build_graph.py", "Graphe D3.js"),
        ("build_hub.py", "Hub dashboard"),
        ("cleanup.py", "Nettoyeur doublons"),
        ("briefing.py", "Ce generateur"),
    ]:
        path = HERE / script
        if script == "glossaire_pz.py":
            path = HERE.parent / "glossaire_pz" / script
        st = "✅" if path.exists() else "❌"
        L.append(f"- {st} `{script}` — {desc}")
    L.append("")

    # Suggestions
    L.append("## Pistes de travail suggerees")
    L.append("")
    suggs = []
    if corpus:
        s = corpus["stats"]
        if s.get("doublons_hash", 0) > 0:
            suggs.append("Lancer `python cleanup.py preview` pour examiner les doublons exacts")
        if s.get("doublons_nom_similaire", 0) > 20:
            suggs.append("Examiner les noms similaires : `python corpus_indexer.py doublons`")
        small = [p for p, n in s.get("par_pilier", {}).items() if n <= 3 and p not in ("INCONNU", "REF")]
        if small:
            suggs.append(f"Piliers sous-representes localement : {', '.join(small)}")
    if glossaire:
        no_t = [t for t in glossaire["termes"] if not t.get("tensor")]
        if len(no_t) > 50:
            suggs.append(f"{len(no_t)} termes sans tenseur AURERABIDE — enrichissement possible")
    if not suggs:
        suggs.append("Le systeme est en bon etat — continuer le travail de structuration")
    for i, sg in enumerate(suggs, 1):
        L.append(f"{i}. {sg}")
    L.append("")

    L += ["---", f"*Briefing genere par `briefing.py` — {now.strftime('%d/%m/%Y %H:%M')}*", ""]
    return "\n".join(L), f"briefing-{ds}.md"


# ============================================================
# RAPPORT DE SYNCHRONISATION
# ============================================================
def generate_sync_report(**_):
    now = datetime.now()
    ds = now.strftime("%Y-%m-%d")
    corpus = load_json(CORPUS_INDEX)

    local_files = set()
    local_sizes = {}
    by_ext = defaultdict(lambda: {"count": 0, "size": 0})

    if VAULT_PATH.exists():
        for f in VAULT_PATH.rglob("*"):
            if f.is_file() and not f.name.startswith("."):
                rel = str(f.relative_to(VAULT_PATH))
                local_files.add(rel)
                sz = f.stat().st_size
                local_sizes[rel] = sz
                ext = f.suffix.lower()
                by_ext[ext]["count"] += 1
                by_ext[ext]["size"] += sz

    index_files = set()
    if corpus and "fichiers" in corpus:
        for fich in corpus["fichiers"]:
            index_files.add(fich.get("chemin_relatif", fich.get("path", "")))

    only_local = local_files - index_files if index_files else set()
    only_index = index_files - local_files if local_files else set()
    total_size = sum(local_sizes.values())
    gdoc_files = [f for f in local_files if f.lower().endswith(".gdoc")]

    old_cutoff = datetime.now() - timedelta(days=90)
    old_files = []
    if VAULT_PATH.exists():
        for f in VAULT_PATH.rglob("*"):
            if f.is_file() and not f.name.startswith("."):
                try:
                    if datetime.fromtimestamp(f.stat().st_mtime) < old_cutoff:
                        old_files.append(str(f.relative_to(VAULT_PATH)))
                except (OSError, ValueError):
                    pass

    L = [f"# Rapport de synchronisation — {ds}", "",
         "## Resume", "",
         "| Metrique | Valeur |",
         "|----------|--------|",
         f"| Fichiers locaux | {len(local_files)} |",
         f"| Fichiers dans l'index | {len(index_files) if index_files else 'N/A'} |",
         f"| Taille totale | {format_size(total_size)} |",
         f"| Non indexes (locaux) | {len(only_local)} |",
         f"| Absents localement (index) | {len(only_index)} |",
         f"| Fichiers .gdoc | {len(gdoc_files)} |",
         f"| Non modifies >90j | {len(old_files)} |",
         f"| Date index | {corpus.get('date_scan', '?') if corpus else '?'} |",
         ""]

    L.append("## Synchronisation")
    L.append("")
    if not only_local and not only_index:
        L.append("✅ Index et VAULT parfaitement synchronises.")
    else:
        if only_local:
            L.append(f"⚠ **{len(only_local)} fichier(s) non indexes** :")
            for f in sorted(only_local)[:15]:
                L.append(f"- `{f}`")
            if len(only_local) > 15:
                L.append(f"- *...et {len(only_local)-15} autres*")
        if only_index:
            L.append(f"⚠ **{len(only_index)} fichier(s) dans l'index mais absents localement** :")
            for f in sorted(only_index)[:15]:
                L.append(f"- `{f}`")
        L += ["", "→ Relancer `python build_index.py` pour re-synchroniser."]
    L.append("")

    L += ["## Repartition par extension", "",
          "| Extension | Fichiers | Taille |",
          "|-----------|----------|--------|"]
    for ext, d in sorted(by_ext.items(), key=lambda x: -x[1]["size"]):
        L.append(f"| {ext} | {d['count']} | {format_size(d['size'])} |")
    L.append("")

    top = sorted(local_sizes.items(), key=lambda x: -x[1])[:10]
    if top:
        L += ["## Top 10 fichiers par taille", ""]
        for i, (p, sz) in enumerate(top, 1):
            L.append(f"{i}. **{format_size(sz)}** — `{p}`")
        L.append("")

    if gdoc_files:
        L += [f"## Fichiers .gdoc ({len(gdoc_files)})", "",
              "Raccourcis Google Docs — non editables localement."]
        for f in sorted(gdoc_files):
            L.append(f"- `{f}`")
        L.append("")

    if old_files:
        L += [f"## Fichiers non modifies depuis 90+ jours ({len(old_files)})", ""]
        for f in sorted(old_files)[:20]:
            L.append(f"- `{f}`")
        if len(old_files) > 20:
            L.append(f"- *...et {len(old_files)-20} autres*")
        L.append("")

    L += ["---", f"*Rapport par `briefing.py sync` — {now.strftime('%d/%m/%Y %H:%M')}*", ""]
    return "\n".join(L), f"sync-report-{ds}.md"


# ============================================================
# SUIVI PROJETS HEBDOMADAIRE
# ============================================================
def generate_suivi(**_):
    now = datetime.now()
    ds = now.strftime("%Y-%m-%d")
    recent_7 = scan_vault_recent(days=7)

    # Scan projets
    projets_path = HERE.parent
    projets_activity = {}
    for dirname, label in [
        ("Scripts_Python", "Scripts Python"), ("INTemple_OS_v2", "INTemple OS v2"),
        ("INTemple", "INTemple (corpus)"), ("INTemple_PoC", "INTemple PoC"),
        ("Interfaces_HTML", "Interfaces HTML"), ("corpus_indexer", "Corpus Indexer"),
        ("glossaire_pz", "Glossaire PZ"), ("VAULT VISION", "VAULT VISION (sync)"),
    ]:
        dp = projets_path / dirname
        if not dp.exists():
            continue
        latest = None
        count = 0
        for f in dp.rglob("*"):
            if f.is_file() and not f.name.startswith(".") and "__pycache__" not in str(f):
                try:
                    mt = datetime.fromtimestamp(f.stat().st_mtime)
                    count += 1
                    if latest is None or mt > latest:
                        latest = mt
                except (OSError, ValueError):
                    pass
        if latest:
            da = (now - latest).days
            act = "Tres forte" if da <= 1 else "Active" if da <= 3 else "Moderee" if da <= 7 else "Faible" if da <= 30 else "Aucune"
            projets_activity[label] = {"last": latest, "act": act, "files": count, "days": da}

    L = [f"# Suivi Projets — {ds} ({date_fr(now)})", ""]
    ws = now - timedelta(days=7)
    L += [f"## Resume de la semaine ({ws.strftime('%d/%m')} — {now.strftime('%d/%m/%Y')})", ""]

    # Activite VAULT
    L += ["### Activite VAULT VISION (7 derniers jours)", ""]
    if recent_7:
        by_p = defaultdict(list)
        for f in recent_7:
            by_p[f["pilier"]].append(f)
        for pil, files in sorted(by_p.items(), key=lambda x: -len(x[1])):
            L.append(f"**{pil}** — {len(files)} fichier{'s' if len(files)>1 else ''}")
            for f in files[:3]:
                L.append(f"- `{f['name']}` ({f['modified'].strftime('%d/%m')})")
            if len(files) > 3:
                L.append(f"- *+{len(files)-3} autres*")
            L.append("")
    else:
        L += ["*Aucune modification dans le VAULT cette semaine.*", ""]

    # Bilan par projet
    L += ["### Bilan par projet", "",
          "| Projet | Activite | Derniere modif | Fichiers |",
          "|--------|----------|----------------|----------|"]
    emojis = {"Tres forte": "🔥", "Active": "🟢", "Moderee": "🟡", "Faible": "🟠", "Aucune": "🔴"}
    for label, info in sorted(projets_activity.items(), key=lambda x: x[1]["days"]):
        L.append(f"| {label} | {emojis.get(info['act'],'')} {info['act']} | {info['last'].strftime('%d/%m/%Y')} | {info['files']} |")
    L.append("")

    # Historique rapports
    suivi_files = sorted(SUIVI_PATH.glob("*.md")) if SUIVI_PATH.exists() else []
    if suivi_files:
        L += ["### Historique des rapports", ""]
        for sf in suivi_files[-10:]:
            L.append(f"- `{sf.name}`")
        L.append("")

    # Observations
    L += ["### Observations", ""]
    obs = []
    if recent_7:
        pc = defaultdict(int)
        for f in recent_7:
            pc[f["pilier"]] += 1
        top = max(pc.items(), key=lambda x: x[1])
        obs.append(f"Pilier le plus actif : **{top[0]}** ({top[1]} modifications)")

    inactive = [l for l, i in projets_activity.items() if i["days"] > 30]
    if inactive:
        obs.append(f"Projets inactifs (>30j) : {', '.join(inactive)}")

    corpus = load_json(CORPUS_INDEX)
    if corpus and corpus["stats"].get("doublons_hash", 0) > 0:
        obs.append(f"{corpus['stats']['doublons_hash']} doublons exacts non nettoyes")

    if not obs:
        obs.append("Tout est nominal cette semaine.")
    L += [f"- {o}" for o in obs]
    L.append("")

    L += ["---", f"*Rapport par `briefing.py suivi` — {now.strftime('%d/%m/%Y %H:%M')}*", ""]
    return "\n".join(L), f"suivi-projets-{ds}.md"


# ============================================================
# MAIN
# ============================================================
def main():
    parser = argparse.ArgumentParser(description="Generateur de briefings PZ")
    parser.add_argument("mode", choices=["session", "sync", "suivi", "all"])
    parser.add_argument("--stdout", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--days", type=int, default=3)
    args = parser.parse_args()

    SUIVI_PATH.mkdir(parents=True, exist_ok=True)

    gens = {
        "session": lambda: generate_session_briefing(days=args.days),
        "sync": generate_sync_report,
        "suivi": generate_suivi,
    }

    modes = [args.mode] if args.mode != "all" else ["session", "sync", "suivi"]
    for mode in modes:
        content, filename = gens[mode]()
        if args.dry_run:
            print(f"--- {mode.upper()} → {SUIVI_PATH / filename} ({len(content)} chars, {content.count(chr(10))} lignes) ---")
        elif args.stdout:
            print(content)
        else:
            out = SUIVI_PATH / filename
            out.write_text(content, encoding="utf-8")
            print(f"✅ {mode}: {out} ({len(content)} chars)")


if __name__ == "__main__":
    main()
