#!/usr/bin/env python3
"""
pz — CLI unifiee de l'ecosysteme Point Zero.
=============================================
Point d'entree unique vers tous les outils du corpus.

Usage:
    pz search "pilier de marbre"              Recherche full-text dans le VAULT
    pz search "torsion" --pilier ETH          Recherche filtree par pilier
    pz search "QUALITA.*QUANTA" --regex       Recherche regex

    pz stats                                  Statistiques du corpus
    pz list                                   Lister les fichiers
    pz list --pilier PZ                       Filtrer par pilier
    pz show FICHIER                           Detail d'un fichier
    pz doublons                               Lister les doublons
    pz piliers                                Repartition par pilier
    pz top                                    Top fichiers par taille
    pz coverage                               Couverture des concepts

    pz glossaire                              Stats du glossaire
    pz glossaire show intrajection            Detail d'un terme
    pz glossaire search torsion               Chercher un terme
    pz glossaire pilier ETH                   Termes d'un pilier

    pz tensor                                 Stats du tenseur AURERABIDE
    pz tensor show point_zero                 Detail d'un concept
    pz tensor pathologies                     Concepts pathologiques
    pz tensor rules                           Regles AURERABIDE
    pz tensor query --min-security 0.8        Filtrer par seuils

    pz briefing                               Generer un briefing de session
    pz sync                                   Rapport de synchronisation
    pz suivi                                  Suivi projets hebdomadaire

    pz graph                                  Ouvrir le graphe interactif
    pz hub                                    Ouvrir le hub dashboard
    pz cleanup                                Preview du nettoyage
    pz rebuild                                Re-indexer + recacher tout
"""

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

HERE = Path(__file__).parent
GLOSSAIRE_DIR = HERE.parent / "glossaire_pz"

# Couleurs ANSI
BOLD = "\033[1m"
DIM = "\033[2m"
PURPLE = "\033[35m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
RESET = "\033[0m"


def run(script, args=None, cwd=None):
    """Execute un script Python avec les bons parametres."""
    cmd = [sys.executable, str(script)] + (args or [])
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        subprocess.run(cmd, cwd=str(cwd or HERE), env=env)
    except KeyboardInterrupt:
        pass


def cmd_search(args):
    """Recherche full-text."""
    run(HERE / "corpus_search.py", args)


def cmd_stats(args):
    """Statistiques du corpus."""
    run(HERE / "corpus_indexer.py", ["stats"] + args)


def cmd_list(args):
    """Lister les fichiers."""
    run(HERE / "corpus_indexer.py", ["list"] + args)


def cmd_show(args):
    """Detail d'un fichier."""
    run(HERE / "corpus_indexer.py", ["show"] + args)


def cmd_doublons(args):
    """Lister les doublons."""
    run(HERE / "corpus_indexer.py", ["doublons"] + args)


def cmd_piliers(args):
    """Repartition par pilier."""
    run(HERE / "corpus_indexer.py", ["piliers"] + args)


def cmd_types(args):
    """Repartition par type."""
    run(HERE / "corpus_indexer.py", ["types"] + args)


def cmd_top(args):
    """Top fichiers par taille."""
    run(HERE / "corpus_indexer.py", ["top"] + args)


def cmd_coverage(args):
    """Couverture des concepts."""
    run(HERE / "corpus_indexer.py", ["coverage"] + args)


def cmd_concepts(args):
    """Fichiers par concept."""
    run(HERE / "corpus_indexer.py", ["concepts"] + args)


def cmd_orphelins(args):
    """Fichiers sans pilier."""
    run(HERE / "corpus_indexer.py", ["orphelins"] + args)


def cmd_export(args):
    """Export de l'index."""
    run(HERE / "corpus_indexer.py", ["export"] + args)


def cmd_glossaire(args):
    """Glossaire PZ."""
    script = GLOSSAIRE_DIR / "glossaire_pz.py"
    if not script.exists():
        print(f"{RED}glossaire_pz.py introuvable dans {GLOSSAIRE_DIR}{RESET}")
        return
    if not args:
        run(script, ["stats"], cwd=GLOSSAIRE_DIR)
    else:
        run(script, args, cwd=GLOSSAIRE_DIR)


def cmd_tensor(args):
    """Tenseur AURERABIDE."""
    if not args:
        run(HERE / "n_dimension.py", ["stats"])
    else:
        run(HERE / "n_dimension.py", args)


def cmd_briefing(args):
    """Generer un briefing."""
    run(HERE / "briefing.py", ["session"] + args)


def cmd_sync(args):
    """Rapport de synchronisation."""
    run(HERE / "briefing.py", ["sync"] + args)


def cmd_suivi(args):
    """Suivi projets."""
    run(HERE / "briefing.py", ["suivi"] + args)


def cmd_graph(args):
    """Ouvrir le graphe interactif."""
    graph = HERE / "corpus_graph.html"
    if graph.exists():
        webbrowser.open(str(graph))
        print(f"{GREEN}Graphe ouvert dans le navigateur{RESET}")
    else:
        print(f"{RED}corpus_graph.html introuvable. Lancez: pz build-graph{RESET}")


def cmd_hub(args):
    """Ouvrir le hub dashboard."""
    hub = HERE / "hub_pz.html"
    if hub.exists():
        webbrowser.open(str(hub))
        print(f"{GREEN}Hub ouvert dans le navigateur{RESET}")
    else:
        print(f"{RED}hub_pz.html introuvable. Lancez: python build_hub.py{RESET}")


def cmd_cleanup(args):
    """Preview du nettoyage."""
    if not args:
        args = ["preview"]
    run(HERE / "cleanup.py", args)


def cmd_obsidian(args):
    """Export vers Obsidian."""
    if not args:
        args = ["export"]
    run(HERE / "obsidian_bridge.py", args)


def cmd_rebuild(args):
    """Re-indexer et recacher tout."""
    print(f"{CYAN}[1/4] Re-indexation du corpus...{RESET}")
    run(HERE / "build_index.py")
    print(f"{CYAN}[2/4] Reconstruction du cache de recherche...{RESET}")
    run(HERE / "corpus_search.py", ["--rebuild"])
    print(f"{CYAN}[3/4] Regeneration du graphe...{RESET}")
    run(HERE / "build_graph.py")
    print(f"{CYAN}[4/4] Regeneration du hub...{RESET}")
    run(HERE / "build_hub.py")
    print(f"\n{GREEN}Tout est a jour.{RESET}")


def cmd_build_graph(args):
    """Regenerer le graphe."""
    run(HERE / "build_graph.py", args)


def cmd_build_hub(args):
    """Regenerer le hub."""
    run(HERE / "build_hub.py", args)


def cmd_cdt(args):
    """Analyse CDT d'un fichier."""
    scripts_dir = HERE.parent / "Scripts_Python"
    if not args:
        print(f"{YELLOW}Usage: pz cdt fichier.txt [--summary] [--pilier] [--output all]{RESET}")
        return
    run(scripts_dir / "cdt_tool.py", args, cwd=scripts_dir)


def cmd_cdt_batch(args):
    """Analyse CDT batch du VAULT complet."""
    run(HERE / "cdt_batch.py", args)


def cmd_network(args):
    """Reseau conceptuel."""
    if not args:
        args = ["report"]
    run(HERE / "concept_network.py", args)


def cmd_redundancy(args):
    """Carte de redondance."""
    if not args:
        args = ["scan"]
    run(HERE / "redundancy_map.py", args)


def cmd_extract(args):
    """Extraction thematique."""
    if not args:
        print(f'{YELLOW}Usage: pz extract "concept" [--deep] [--pilier PZ]{RESET}')
        return
    run(HERE / "topic_extract.py", args)


def cmd_forge(args):
    """Prompt Forge — generateur de prompts techniques."""
    if not args:
        args = ["glossary"]
    run(HERE / "prompt_forge.py", args)


def cmd_structure(args):
    """Analyseur de structure organisationnelle."""
    if not args:
        run(HERE / "structure_advisor.py")
    else:
        run(HERE / "structure_advisor.py", args)


def cmd_chat(args):
    """INTemple Chat — prompts conversationnels."""
    if not args:
        args = ["catalog"]
    run(HERE / "intemple_chat.py", args)


def cmd_timeline(args):
    """Chronologie du corpus."""
    if not args:
        args = ["stats"]
    run(HERE / "corpus_timeline.py", args)


# Registre des commandes
COMMANDS = {
    "search":      (cmd_search,     "Recherche full-text dans le VAULT"),
    "stats":       (cmd_stats,      "Statistiques du corpus"),
    "list":        (cmd_list,       "Lister les fichiers"),
    "show":        (cmd_show,       "Detail d'un fichier"),
    "doublons":    (cmd_doublons,   "Lister les doublons"),
    "piliers":     (cmd_piliers,    "Repartition par pilier"),
    "types":       (cmd_types,      "Repartition par type"),
    "top":         (cmd_top,        "Top fichiers par taille"),
    "coverage":    (cmd_coverage,   "Couverture des concepts"),
    "concepts":    (cmd_concepts,   "Fichiers par concept"),
    "orphelins":   (cmd_orphelins,  "Fichiers sans pilier"),
    "export":      (cmd_export,     "Export de l'index"),
    "glossaire":   (cmd_glossaire,  "Glossaire PZ (65 termes)"),
    "tensor":      (cmd_tensor,     "Tenseur AURERABIDE (50 concepts)"),
    "briefing":    (cmd_briefing,   "Generer un briefing de session"),
    "sync":        (cmd_sync,       "Rapport de synchronisation"),
    "suivi":       (cmd_suivi,      "Suivi projets hebdomadaire"),
    "graph":       (cmd_graph,      "Ouvrir le graphe interactif"),
    "hub":         (cmd_hub,        "Ouvrir le hub dashboard"),
    "cleanup":     (cmd_cleanup,    "Preview/execution du nettoyage"),
    "rebuild":     (cmd_rebuild,    "Re-indexer + recacher + regenerer tout"),
    "build-graph": (cmd_build_graph, "Regenerer le graphe"),
    "build-hub":   (cmd_build_hub,  "Regenerer le hub"),
    "obsidian":    (cmd_obsidian,   "Export vers Obsidian (77 notes)"),
    "cdt":         (cmd_cdt,        "Analyse CDT d'un fichier"),
    "cdt-batch":   (cmd_cdt_batch,  "Analyse CDT batch du VAULT"),
    "network":     (cmd_network,    "Reseau conceptuel (co-occurrences, ponts, clusters)"),
    "redundancy":  (cmd_redundancy, "Carte de redondance contenu"),
    "extract":     (cmd_extract,    "Extraction thematique (consolide les passages)"),
    "forge":       (cmd_forge,      "Prompt Forge (traduction PZ -> ingenierie)"),
    "structure":   (cmd_structure,  "Analyse structure organisationnelle"),
    "chat":        (cmd_chat,       "INTemple Chat (prompts conversationnels)"),
    "timeline":    (cmd_timeline,   "Chronologie du corpus"),
}

# Aliases
ALIASES = {
    "s": "search",
    "g": "glossaire",
    "t": "tensor",
    "b": "briefing",
    "d": "doublons",
    "c": "concepts",
    "p": "piliers",
    "n": "network",
    "r": "redundancy",
    "e": "extract",
    "f": "forge",
    "x": "structure",
    "ch": "chat",
    "tl": "timeline",
}


def print_help():
    """Affiche l'aide."""
    print(f"""
{BOLD}{PURPLE}  ╔═══════════════════════════════════════╗
  ║         PZ — Point Zero CLI          ║
  ╚═══════════════════════════════════════╝{RESET}

{BOLD}  RECHERCHE{RESET}
    {CYAN}pz search{RESET} "terme"          Recherche full-text
    {CYAN}pz search{RESET} "x" --pilier PZ  Filtrer par pilier
    {CYAN}pz search{RESET} "x" --regex      Mode regex

{BOLD}  CORPUS{RESET}
    {CYAN}pz stats{RESET}                   Vue d'ensemble
    {CYAN}pz list{RESET}                    Lister les fichiers
    {CYAN}pz show{RESET} NOM               Detail d'un fichier
    {CYAN}pz doublons{RESET}                Doublons detectes
    {CYAN}pz piliers{RESET}                 Repartition par pilier
    {CYAN}pz top{RESET}                     Top fichiers par taille
    {CYAN}pz coverage{RESET}                Couverture glossaire
    {CYAN}pz concepts{RESET}                Fichiers par concept

{BOLD}  GLOSSAIRE & TENSEUR{RESET}
    {CYAN}pz glossaire{RESET}               Stats du glossaire
    {CYAN}pz glossaire show{RESET} TERME    Detail d'un terme
    {CYAN}pz tensor{RESET}                  Stats AURERABIDE
    {CYAN}pz tensor show{RESET} CONCEPT     Detail d'un concept
    {CYAN}pz tensor pathologies{RESET}      Concepts pathologiques

{BOLD}  RAPPORTS{RESET}
    {CYAN}pz briefing{RESET}                Briefing de session
    {CYAN}pz sync{RESET}                    Rapport synchronisation
    {CYAN}pz suivi{RESET}                   Suivi projets hebdo

{BOLD}  ANALYSE{RESET}
    {CYAN}pz cdt{RESET} fichier.txt         Analyse CDT d'un fichier
    {CYAN}pz cdt-batch{RESET}               Analyse CDT du VAULT complet
    {CYAN}pz network{RESET}                 Reseau conceptuel complet
    {CYAN}pz network{RESET} concept X       Reseau d'un concept
    {CYAN}pz network{RESET} bridges         Ponts inter-piliers
    {CYAN}pz network{RESET} heatmap         Heatmap HTML
    {CYAN}pz redundancy{RESET}              Carte de redondance
    {CYAN}pz redundancy{RESET} file NOM     Redondances d'un fichier
    {CYAN}pz redundancy{RESET} cross        Inter-piliers
    {CYAN}pz extract{RESET} "concept"       Extraction thematique
    {CYAN}pz extract{RESET} "x" --deep      Avec concepts relies
    {CYAN}pz forge{RESET}                   Glossaire PZ -> ingenierie
    {CYAN}pz forge{RESET} generate "X"      Prompt technique pour un concept
    {CYAN}pz forge{RESET} workflow create   Pipeline de creation
    {CYAN}pz forge{RESET} modules           Modules INTemple -> tech
    {CYAN}pz structure{RESET}                Sante structurelle globale
    {CYAN}pz structure{RESET} misplaced      Fichiers mal classes
    {CYAN}pz structure{RESET} balance        Equilibre des piliers
    {CYAN}pz structure{RESET} suggest        Suggestions reorganisation
    {CYAN}pz chat{RESET}                     Catalogue prompts INTemple
    {CYAN}pz chat{RESET} system              System prompt (copiable)
    {CYAN}pz chat{RESET} session explore     Session d'exploration
    {CYAN}pz chat{RESET} pipeline create     Pipeline de creation
    {CYAN}pz chat{RESET} export              Export .md prets a l'emploi

{BOLD}  OUTILS{RESET}
    {CYAN}pz graph{RESET}                   Ouvrir le graphe D3.js
    {CYAN}pz hub{RESET}                     Ouvrir le hub dashboard
    {CYAN}pz cleanup{RESET}                 Preview du nettoyage
    {CYAN}pz rebuild{RESET}                 Re-indexer + recacher tout

{DIM}  Aliases: s=search, g=glossaire, t=tensor, b=briefing, d=doublons, c=concepts, p=piliers, f=forge, x=structure, ch=chat{RESET}
""")


def main():
    if len(sys.argv) < 2:
        print_help()
        return

    cmd = sys.argv[1].lower()
    rest = sys.argv[2:]

    if cmd in ("help", "-h", "--help"):
        print_help()
        return

    # Resolve alias
    cmd = ALIASES.get(cmd, cmd)

    if cmd in COMMANDS:
        func, _ = COMMANDS[cmd]
        func(rest)
    else:
        print(f"{RED}Commande inconnue: {cmd}{RESET}")
        print(f"{DIM}Tapez 'pz help' pour voir les commandes disponibles{RESET}")
        # Suggestion
        from difflib import get_close_matches
        matches = get_close_matches(cmd, COMMANDS.keys(), n=3, cutoff=0.5)
        if matches:
            print(f"\nVouliez-vous dire : {', '.join(CYAN + m + RESET for m in matches)} ?")


if __name__ == "__main__":
    main()
