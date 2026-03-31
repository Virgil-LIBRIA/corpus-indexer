#!/usr/bin/env python3
"""
Corpus Cleanup — Propose et execute des actions de nettoyage sur le VAULT VISION.

Analyse l'index genere par build_index.py et propose :
1. Suppression des doublons exacts (meme hash MD5)
2. Archivage des versions intermediaires (ONR, ETH epars)
3. Reorganisation des fichiers epars vers les sous-dossiers existants
4. Rapport de nettoyage

Modes :
    python cleanup.py preview              # affiche les actions proposees (defaut)
    python cleanup.py execute              # execute apres confirmation
    python cleanup.py report               # genere un rapport detaille .md
    python cleanup.py preview --category doublons    # une seule categorie
    python cleanup.py preview --category epars
    python cleanup.py preview --category versions
"""

import json
import shutil
import sys
import os
import hashlib
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
INDEX_PATH = SCRIPT_DIR / "corpus_index.json"
VAULT_DEFAULT = Path(r"C:\Users\VISION\Documents\Projets\VAULT VISION")


def load_index():
    if not INDEX_PATH.exists():
        print("Erreur : corpus_index.json introuvable. Lancez build_index.py d'abord.")
        sys.exit(1)
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# =============================================================================
# REGLES DE NETTOYAGE
# =============================================================================

class CleanupAction:
    """Represente une action de nettoyage proposee."""
    def __init__(self, action_type, source, destination=None, reason="", priority="NORMALE", category=""):
        self.action_type = action_type  # SUPPRIMER, DEPLACER, ARCHIVER, RENOMMER
        self.source = source            # chemin relatif dans le VAULT
        self.destination = destination  # chemin destination (pour DEPLACER/ARCHIVER)
        self.reason = reason
        self.priority = priority        # HAUTE, NORMALE, BASSE
        self.category = category        # doublons, epars, versions

    def __repr__(self):
        if self.action_type == "SUPPRIMER":
            return f"[{self.priority}] SUPPRIMER : {self.source}\n   Raison : {self.reason}"
        elif self.action_type in ("DEPLACER", "ARCHIVER"):
            return f"[{self.priority}] {self.action_type} : {self.source}\n   -> {self.destination}\n   Raison : {self.reason}"
        elif self.action_type == "RENOMMER":
            return f"[{self.priority}] RENOMMER : {self.source}\n   -> {self.destination}\n   Raison : {self.reason}"
        return f"[{self.priority}] {self.action_type} : {self.source}"


def analyze_doublons_exacts(index, vault_path):
    """Regle 1 : Doublons exacts (meme hash MD5)."""
    actions = []
    hash_groups = defaultdict(list)

    for f in index["fichiers"]:
        h = f.get("hash")
        if h:
            hash_groups[h].append(f)

    for h, group in hash_groups.items():
        if len(group) < 2:
            continue

        # Garder le fichier le mieux place (dans un sous-dossier nomme, pas a la racine d'un pilier)
        def score(entry):
            """Plus le score est haut, plus on veut garder ce fichier."""
            s = 0
            path = entry["chemin_relatif"]
            # Preferer les fichiers dans des sous-dossiers structures (01_, 02_, etc.)
            if any(f"0{i}_" in path for i in range(1, 10)):
                s += 10
            # Preferer les fichiers avec prefixe pilier
            if entry["pilier"] != "INCONNU":
                s += 5
            # Preferer les noms plus courts (moins de bruit)
            s -= len(entry["nom"]) / 100
            # Preferer les fichiers avec plus de concepts detectes
            s += entry.get("nb_concepts", 0)
            return s

        sorted_group = sorted(group, key=score, reverse=True)
        keeper = sorted_group[0]

        for duplicate in sorted_group[1:]:
            actions.append(CleanupAction(
                action_type="SUPPRIMER",
                source=duplicate["chemin_relatif"],
                reason=f"Doublon exact de : {keeper['chemin_relatif']} (hash identique)",
                priority="HAUTE",
                category="doublons"
            ))

    return actions


def analyze_fichiers_epars(index, vault_path):
    """Regle 2 : Fichiers epars a la racine d'un pilier qui devraient etre dans un sous-dossier."""
    actions = []

    # Mapping des destinations logiques pour ETH
    # Ordre important : les regles plus specifiques d'abord
    eth_routing_ordered = [
        # Corpus MNR numérotes -> sous-dossier corpus principal
        ("MNR 3_", "01_FONDEMENTS_ET_INTRO"),
        ("MNR 4_", "01_FONDEMENTS_ET_INTRO"),
        ("MNR 9_", "01_FONDEMENTS_ET_INTRO"),
        ("MNR 11", "01_FONDEMENTS_ET_INTRO"),
        ("MNR ETHER FLUIDE", "01_FONDEMENTS_ET_INTRO"),
        ("MNR ###", "01_FONDEMENTS_ET_INTRO"),
        ("MNR La Dualité", "02_DYNAMIQUE_ET_ORGANISATION"),
        ("MNR le Contexte", "01_FONDEMENTS_ET_INTRO"),
        ("MNR Pertinence", "01_FONDEMENTS_ET_INTRO"),
        ("MNR.", "01_FONDEMENTS_ET_INTRO"),
        ("MNR ", "01_FONDEMENTS_ET_INTRO"),
        # Corpus majeurs (♦️ = document maitre)
        ("♦️ÉTHER", "01_FONDEMENTS_ET_INTRO"),
        ("CONCEPT_Pilier", "01_FONDEMENTS_ET_INTRO"),
        # Dynamique
        ("V_H", "02_DYNAMIQUE_ET_ORGANISATION"),
        ("Dualité Vertical", "02_DYNAMIQUE_ET_ORGANISATION"),
        ("Organisation", "02_DYNAMIQUE_ET_ORGANISATION"),
        # Formalisation
        ("FORMALISATION", "03_FORMALISATION_MATHEMATIQUE"),
        ("PARADOXE", "03_FORMALISATION_MATHEMATIQUE"),
        ("Critique", "03_FORMALISATION_MATHEMATIQUE"),
        # Fondements
        ("SIGNIFICATION", "01_FONDEMENTS_ET_INTRO"),
        ("fluide fondamental", "01_FONDEMENTS_ET_INTRO"),
        ("inflaton", "01_FONDEMENTS_ET_INTRO"),
        ("Etats", "01_FONDEMENTS_ET_INTRO"),
        ("États", "01_FONDEMENTS_ET_INTRO"),
        ("Introduction", "01_FONDEMENTS_ET_INTRO"),
        ("Objectifs", "01_FONDEMENTS_ET_INTRO"),
        ("Références", "01_FONDEMENTS_ET_INTRO"),
        ("Module", "01_FONDEMENTS_ET_INTRO"),
        # Ebauches et strategie (en dernier)
        ("ebauche", "04_EBAUCHES_ET_STRATEGIE"),
        ("ébauche", "04_EBAUCHES_ET_STRATEGIE"),
        ("STR", "04_EBAUCHES_ET_STRATEGIE"),
    ]

    # Mapping pour PZ
    pz_routing = {
        "MNR": "01_CORPUS_MNR",
        "FUSION": "01_CORPUS_MNR",
        "Guide": "02_SYNTHESES_ET_VUES_D_ENSEMBLE",
        "CARTE": "02_SYNTHESES_ET_VUES_D_ENSEMBLE",
        "R-mess": "03_REDACTION_ET_EBAUCHES",
    }

    for f in index["fichiers"]:
        path = Path(f["chemin_relatif"])
        parts = path.parts

        # Fichiers a la racine de 2_ETHER FLUIDE (pas dans un sous-dossier 0x_)
        if f["pilier"] == "ETH" and len(parts) == 2 and parts[0] == "2_ETHER FLUIDE":
            filename = f["nom"]
            dest_folder = None
            for keyword, folder in eth_routing_ordered:
                if keyword.lower() in filename.lower():
                    dest_folder = folder
                    break

            if not dest_folder:
                # Heuristique : les exports PDF vont dans 05_
                if f["extension"] == ".pdf":
                    dest_folder = "05_EXPORTS_ET_RAPPORTS_EXTERNES"
                elif f["extension"] == ".txt":
                    dest_folder = "04_EBAUCHES_ET_STRATEGIE"
                else:
                    dest_folder = "04_EBAUCHES_ET_STRATEGIE"  # defaut pour les inclasses

            dest = f"2_ETHER FLUIDE/{dest_folder}/{filename}"
            actions.append(CleanupAction(
                action_type="DEPLACER",
                source=f["chemin_relatif"],
                destination=dest,
                reason=f"Fichier epars a la racine du pilier ETH -> sous-dossier {dest_folder}",
                priority="NORMALE",
                category="epars"
            ))

        # Fichiers a la racine de 1_POINT ZERO
        elif f["pilier"] == "PZ" and len(parts) == 2 and parts[0] == "1_POINT ZERO":
            filename = f["nom"]
            dest_folder = None
            for keyword, folder in pz_routing.items():
                if keyword.lower() in filename.lower():
                    dest_folder = folder
                    break
            if not dest_folder:
                if f["extension"] == ".pdf":
                    dest_folder = "04_EXPORTS_ET_PDF"
                elif f["extension"] == ".md":
                    dest_folder = "02_SYNTHESES_ET_VUES_D_ENSEMBLE"
                else:
                    dest_folder = "03_REDACTION_ET_EBAUCHES"

            dest = f"1_POINT ZERO/{dest_folder}/{filename}"
            actions.append(CleanupAction(
                action_type="DEPLACER",
                source=f["chemin_relatif"],
                destination=dest,
                reason=f"Fichier epars a la racine du pilier PZ -> sous-dossier {dest_folder}",
                priority="NORMALE",
                category="epars"
            ))

    return actions


def analyze_versions_multiples(index, vault_path):
    """Regle 3 : Versions multiples du meme document (ONR, etc.)."""
    actions = []

    # Detecter les groupes ONR Voyage en Silence
    onr_final = "CONSCIENCE/ONIRIQUE/01_VOYAGE_EN_SILENCE_FINAL"
    onr_files = [f for f in index["fichiers"] if f["chemin_relatif"].startswith(onr_final)]

    if len(onr_files) > 3:
        # Identifier la version definitive (plus recente, plus grande, avec POLISHED/FINAL/CLEAN)
        def is_definitive(f):
            name = f["nom"].lower()
            return any(k in name for k in ["polished", "final", "clean", "✨"])

        definitives = [f for f in onr_files if is_definitive(f)]
        intermediaires = [f for f in onr_files if not is_definitive(f)]

        # Creer le dossier d'archives si necessaire
        archive_dest = "CONSCIENCE/ONIRIQUE/02_VERSIONS_INTERMEDIAIRES"

        for f in intermediaires:
            # Ne pas deplacer les fichiers deja dans un sous-dossier d'archives
            if "INTERMEDIAIRES" in f["chemin_relatif"] or "CLEAN" in f["chemin_relatif"] or "V3" in f["chemin_relatif"]:
                continue
            actions.append(CleanupAction(
                action_type="ARCHIVER",
                source=f["chemin_relatif"],
                destination=f"{archive_dest}/{f['nom']}",
                reason=f"Version intermediaire de Voyage en Silence ({len(onr_files)} versions au total). "
                       f"Versions definitives conservees dans 01_FINAL.",
                priority="BASSE",
                category="versions"
            ))

    # Doublons par nom similaire avec tailles quasi-identiques
    for f in index["fichiers"]:
        noms_sim = f.get("doublons_nom", [])
        hash_dup = f.get("doublons_hash", [])
        if noms_sim and not hash_dup:
            # Verifier si c'est un fichier ETH avec doublon emoji
            for sim in noms_sim:
                sim_entry = next((x for x in index["fichiers"] if x["chemin_relatif"] == sim), None)
                if sim_entry and f["taille_octets"] == sim_entry["taille_octets"] and f["hash"] != sim_entry["hash"]:
                    # Meme taille mais hash different -> probablement la meme chose avec emoji different
                    # Ne proposer que si l'un a un emoji et pas l'autre
                    if len(f["nom"]) < len(sim_entry["nom"]):
                        pass  # garder le plus court
                    elif len(f["nom"]) > len(sim_entry["nom"]):
                        actions.append(CleanupAction(
                            action_type="SUPPRIMER",
                            source=f["chemin_relatif"],
                            reason=f"Nom quasi-identique (avec emoji supplementaire) de : {sim}",
                            priority="BASSE",
                            category="versions"
                        ))

    return actions


def analyze_doublons_pz_eth(index, vault_path):
    """Regle 4 : Fichiers identiques entre piliers (ex: PZ et ETH)."""
    actions = []
    hash_groups = defaultdict(list)

    for f in index["fichiers"]:
        h = f.get("hash")
        if h:
            hash_groups[h].append(f)

    for h, group in hash_groups.items():
        if len(group) < 2:
            continue
        # Deja traite dans analyze_doublons_exacts, on ne re-propose pas
        # Mais on verifie les cas cross-pilier
        piliers = set(f["pilier"] for f in group)
        if len(piliers) > 1:
            # Le fichier est dans 2 piliers differents -> signaler
            for f in group[1:]:
                # Verifier qu'il n'est pas deja dans les actions
                pass  # gere par analyze_doublons_exacts

    return actions


# =============================================================================
# EXECUTION
# =============================================================================

def preview_actions(actions, category_filter=None):
    """Affiche les actions proposees sans les executer."""
    if category_filter:
        actions = [a for a in actions if a.category == category_filter]

    if not actions:
        print("Aucune action proposee" + (f" pour la categorie '{category_filter}'" if category_filter else "") + ".")
        return

    # Grouper par categorie
    by_category = defaultdict(list)
    for a in actions:
        by_category[a.category].append(a)

    print("=" * 60)
    print("  CORPUS CLEANUP — Preview")
    print("=" * 60)

    total_actions = 0
    for cat, cat_actions in sorted(by_category.items()):
        print(f"\n{'─' * 60}")
        cat_labels = {"doublons": "DOUBLONS EXACTS", "epars": "FICHIERS EPARS", "versions": "VERSIONS MULTIPLES"}
        print(f"  {cat_labels.get(cat, cat.upper())} ({len(cat_actions)} actions)")
        print(f"{'─' * 60}\n")
        for i, a in enumerate(cat_actions, 1):
            print(f"  {i}. {a}")
            print()
        total_actions += len(cat_actions)

    # Resume
    print(f"{'=' * 60}")
    by_type = defaultdict(int)
    for a in actions:
        by_type[a.action_type] += 1
    print(f"  Resume : {total_actions} actions proposees")
    for t, count in sorted(by_type.items()):
        print(f"    {t:12s} : {count}")

    # Estimation d'espace recupere
    # (on ne peut calculer que pour les suppressions)
    return actions


def execute_actions(actions, vault_path, category_filter=None, dry_run=False):
    """Execute les actions apres confirmation."""
    if category_filter:
        actions = [a for a in actions if a.category == category_filter]

    if not actions:
        print("Aucune action a executer.")
        return

    # Afficher le resume
    print(f"\n{'=' * 60}")
    print(f"  EXECUTION : {len(actions)} actions")
    print(f"{'=' * 60}\n")

    for a in actions:
        print(f"  {a}")
    print()

    # Confirmation
    if not dry_run:
        resp = input(f"Confirmer l'execution de {len(actions)} actions ? [o/N] : ").strip().lower()
        if resp not in ("o", "oui", "y", "yes"):
            print("Annule.")
            return

    vault = Path(vault_path)
    executed = 0
    errors = 0
    log = []

    for a in actions:
        src = vault / a.source
        try:
            if a.action_type == "SUPPRIMER":
                if src.exists():
                    if not dry_run:
                        # Deplacer vers corbeille interne plutot que supprimer
                        trash = vault / "_CORBEILLE_CLEANUP"
                        trash.mkdir(exist_ok=True)
                        dest = trash / src.name
                        # Eviter ecrasement
                        if dest.exists():
                            stem = dest.stem
                            suffix = dest.suffix
                            counter = 1
                            while dest.exists():
                                dest = trash / f"{stem}_{counter}{suffix}"
                                counter += 1
                        shutil.move(str(src), str(dest))
                        log.append(f"SUPPRIME (-> corbeille) : {a.source}")
                    executed += 1
                else:
                    log.append(f"IGNORE (introuvable) : {a.source}")

            elif a.action_type in ("DEPLACER", "ARCHIVER"):
                dst = vault / a.destination
                if src.exists():
                    if not dry_run:
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        if dst.exists():
                            log.append(f"IGNORE (destination existe deja) : {a.destination}")
                            continue
                        shutil.move(str(src), str(dst))
                        log.append(f"{a.action_type} : {a.source} -> {a.destination}")
                    executed += 1
                else:
                    log.append(f"IGNORE (introuvable) : {a.source}")

            elif a.action_type == "RENOMMER":
                dst = vault / a.destination
                if src.exists():
                    if not dry_run:
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(src), str(dst))
                        log.append(f"RENOMME : {a.source} -> {a.destination}")
                    executed += 1
                else:
                    log.append(f"IGNORE (introuvable) : {a.source}")

        except Exception as e:
            errors += 1
            log.append(f"ERREUR : {a.source} — {e}")

    # Rapport
    print(f"\n{'=' * 60}")
    print(f"  Execution terminee")
    print(f"  Actions reussies : {executed}/{len(actions)}")
    if errors:
        print(f"  Erreurs : {errors}")
    print(f"{'=' * 60}\n")

    for line in log:
        print(f"  {line}")

    # Sauvegarder le log
    log_path = SCRIPT_DIR / f"cleanup_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"Corpus Cleanup Log — {datetime.now().isoformat()}\n")
        f.write(f"{'=' * 60}\n\n")
        for line in log:
            f.write(f"{line}\n")
    print(f"\n  Log sauvegarde : {log_path}")

    # Rappel : re-indexer
    print(f"\n  >> Pensez a re-indexer : python build_index.py")


def generate_report(actions, index):
    """Genere un rapport Markdown detaille."""
    report_path = SCRIPT_DIR / f"cleanup_report_{datetime.now().strftime('%Y%m%d')}.md"

    by_category = defaultdict(list)
    for a in actions:
        by_category[a.category].append(a)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Rapport de Nettoyage — VAULT VISION\n\n")
        f.write(f"*Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}*\n\n")

        # Resume
        s = index["stats"]
        f.write("## Etat actuel du corpus\n\n")
        f.write(f"| Metrique | Valeur |\n|----------|--------|\n")
        f.write(f"| Fichiers | {s['total_fichiers']} |\n")
        f.write(f"| Taille | {s['total_taille_lisible']} |\n")
        f.write(f"| Pages estimees | {s['total_pages_estimees']} |\n")
        f.write(f"| Doublons hash | {s['doublons_hash']} |\n")
        f.write(f"| Doublons nom | {s['doublons_nom_similaire']} |\n\n")

        f.write(f"## Actions proposees ({len(actions)} total)\n\n")

        by_type = defaultdict(int)
        for a in actions:
            by_type[a.action_type] += 1
        for t, c in sorted(by_type.items()):
            f.write(f"- **{t}** : {c}\n")
        f.write("\n")

        cat_labels = {"doublons": "Doublons exacts", "epars": "Fichiers epars a reorganiser", "versions": "Versions multiples"}
        for cat in ["doublons", "epars", "versions"]:
            cat_actions = by_category.get(cat, [])
            if not cat_actions:
                continue
            f.write(f"### {cat_labels.get(cat, cat)} ({len(cat_actions)} actions)\n\n")
            for i, a in enumerate(cat_actions, 1):
                f.write(f"**{i}. [{a.action_type}]** `{a.source}`\n")
                if a.destination:
                    f.write(f"   -> `{a.destination}`\n")
                f.write(f"   *{a.reason}*\n\n")

        # Recommandations
        f.write("## Recommandations\n\n")
        f.write("1. **Executer les suppressions de doublons exacts** (priorite HAUTE) — fichiers 100% identiques\n")
        f.write("2. **Reorganiser les fichiers ETH epars** — 19 fichiers a la racine du pilier\n")
        f.write("3. **Archiver les versions intermediaires ONR** — 16 versions de Voyage en Silence\n")
        f.write("4. **Re-indexer apres chaque batch** : `python build_index.py`\n")
        f.write("5. **Verifier le Drive** : les modifications locales seront synchronisees\n\n")
        f.write("---\n*Genere par Corpus Cleanup (corpus_indexer)*\n")

    print(f"Rapport genere : {report_path}")
    return report_path


# =============================================================================
# MAIN
# =============================================================================

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("--help", "-h"):
        print(__doc__)
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]
    category = None
    for i, a in enumerate(args):
        if a == "--category" and i + 1 < len(args):
            category = args[i + 1]

    index = load_index()
    vault_path = index["vault_path"]

    # Collecter toutes les actions
    all_actions = []
    all_actions.extend(analyze_doublons_exacts(index, vault_path))
    all_actions.extend(analyze_fichiers_epars(index, vault_path))
    all_actions.extend(analyze_versions_multiples(index, vault_path))

    if cmd == "preview":
        preview_actions(all_actions, category)
    elif cmd == "execute":
        execute_actions(all_actions, vault_path, category)
    elif cmd == "report":
        generate_report(all_actions, index)
    else:
        print(f"Commande inconnue : {cmd}")
        print("Commandes : preview, execute, report")


if __name__ == "__main__":
    main()
