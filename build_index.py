#!/usr/bin/env python3
"""
Corpus Indexer — Scanne le VAULT VISION et génère un index structuré.

Pour chaque fichier :
- Métadonnées : taille, extension, chemin relatif, dossier parent
- Classification : pilier, type (corpus/ébauche/export/archive/doublon potentiel)
- Contenu (.docx/.md/.txt) : nombre de caractères, mots, paragraphes
- Concepts détectés via glossaire_pz.json
- Doublons potentiels (hash MD5 pour fichiers identiques, similarité de nom)

Usage :
    python build_index.py                    # scan complet, génère corpus_index.json
    python build_index.py --vault PATH       # spécifier un autre chemin VAULT
    python build_index.py --no-content       # métadonnées seulement (rapide)
"""

import json
import hashlib
import os
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# --- Configuration ---
SCRIPT_DIR = Path(__file__).parent
VAULT_DEFAULT = Path(r"C:\Users\VISION\Documents\Projets\VAULT VISION")
GLOSSAIRE_PATH = SCRIPT_DIR.parent / "glossaire_pz" / "glossaire_pz.json"
OUTPUT_PATH = SCRIPT_DIR / "corpus_index.json"

# Extensions analysables (contenu extractible)
TEXT_EXTENSIONS = {".md", ".txt", ".csv", ".html"}
DOCX_EXTENSION = ".docx"
BINARY_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".xlsx", ".gdoc", ".pptx"}

# --- Détection de pilier ---
PILIER_PATTERNS = {
    "PZ": [r"\bPZ[_\s]", r"POINT.?ZERO", r"1_POINT ZERO"],
    "ETH": [r"\bETH[_\s]", r"ETHER.?FLUIDE", r"2_ETHER FLUIDE"],
    "GQ": [r"\bGQ[_\s]", r"GEOMETRIE.?QUALITATIVE", r"3_GEOMETRIE QUALITATIVE", r"MATRICE.?REFLECTIVE", r"\bMR[_\s]"],
    "CONSCIENCE": [r"CONSCIENCE", r"CORPS.?SUBTILS"],
    "OSS": [r"\bOSS[_\s]", r"ORGANISATION.?SYSTEMIQUE"],
    "A#": [r"SYSTEMIE.?SYMBIOTIQUE", r"DIABOL", r"SPHERE.?INVERS", r"HOLOGRAMME", r"MEMENTUM"],
    "PG": [r"PSY.?GESTATIONNAIRE", r"VOLUTION"],
    "MT": [r"MACHINE.?TEMPORELLE"],
    "MC": [r"META.?CONJUGAISON", r"\bMC[_\s]"],
    "ONR": [r"ONIRIQUE", r"\bONR[_\s]", r"VOYAGE.?EN.?SILENCE", r"ECHOS.?DE.?L.?INFINI", r"OEIL.?DE.?L.?OUBLI"],
    "INT": [r"\bINT[_\s]", r"INTEMPLE"],
    "STR": [r"\bSTR[_\s]", r"STRUCTURES.?ET.?PROJETS", r"\bONT[_\s]", r"\bMETH[_\s]"],
    "GLOSS": [r"GLOSSAIRE", r"\bGLOSS[_\s]"],
    "REF": [r"REFERENCES", r"\bREF[_\s]"],
}

# --- Détection de type documentaire ---
TYPE_PATTERNS = {
    "corpus": [r"♦️", r"COMPLET", r"MNR\s*\d", r"MNR\s+[A-Z]"],
    "synthese": [r"SYNTH", r"VUE.?D.?ENSEMBLE", r"RAPPORT", r"CARTE", r"🌐"],
    "ebauche": [r"[eé]bauche", r"BROUILLON", r"FRAGMENT", r"à.?tri", r"à.?synth"],
    "export": [r"EXPORT", r"_pdf"],
    "dialogue": [r"Dialogue.?IA", r"chat\.html", r"R-mess", r"Transcription"],
    "archive": [r"ARCHIVE", r"Fals", r"\(2\)"],
    "concept": [r"CONCEPT_"],
    "reference": [r"REF_", r"SOURCE", r"Notes.?et.?Sources"],
    "image": [r"IMAGE", r"couverture", r"bandeau"],
    "outil": [r"CDT", r"MODELE", r"TEMPLATE", r"LaTeX"],
}


def normalize(text):
    """Normalise le texte pour la comparaison (sans accents, minuscules)."""
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.lower()


PILIER_OVERRIDES = {
    # Fichiers mal classes par leur dossier parent
    "chat.html": "LAB",  # export ChatGPT 1851 conversations, pas STR
}


def detect_pilier(rel_path):
    """Détecte le pilier d'un fichier à partir de son chemin relatif."""
    filename = Path(rel_path).name
    if filename in PILIER_OVERRIDES:
        return PILIER_OVERRIDES[filename]
    path_str = str(rel_path)
    for pilier, patterns in PILIER_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, path_str, re.IGNORECASE):
                return pilier
    return "INCONNU"


def detect_type(filename, rel_path):
    """Détecte le type documentaire."""
    combined = f"{filename} {rel_path}"
    detected = []
    for doc_type, patterns in TYPE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, combined, re.IGNORECASE):
                detected.append(doc_type)
                break
    return detected[0] if detected else "document"


def file_hash(filepath, chunk_size=8192):
    """Calcule le hash MD5 d'un fichier."""
    h = hashlib.md5()
    try:
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None


def extract_text_docx(filepath):
    """Extrait le texte brut d'un fichier .docx."""
    try:
        import docx
        doc = docx.Document(filepath)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(paragraphs)
        return text, len(paragraphs)
    except Exception as e:
        return None, 0


def extract_text_plain(filepath):
    """Extrait le texte d'un fichier texte (.md, .txt, .csv)."""
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
    for enc in encodings:
        try:
            with open(filepath, "r", encoding=enc) as f:
                text = f.read()
            paragraphs = [l for l in text.split("\n") if l.strip()]
            return text, len(paragraphs)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return None, 0


def detect_concepts(text, glossaire_terms):
    """Détecte les concepts du glossaire présents dans un texte."""
    if not text:
        return []
    text_norm = normalize(text)
    found = []
    for term_id, term_names in glossaire_terms.items():
        for name in term_names:
            name_norm = normalize(name)
            if len(name_norm) < 3:
                continue
            # Cherche le terme comme mot entier ou partie significative
            pattern = re.escape(name_norm)
            if re.search(r'\b' + pattern + r'\b', text_norm):
                found.append(term_id)
                break
            # Fallback pour les termes composés avec accents
            elif len(name_norm) > 5 and name_norm in text_norm:
                found.append(term_id)
                break
    return sorted(found)


def load_glossaire():
    """Charge le glossaire et retourne un dict {id: [terme, aliases...]}."""
    if not GLOSSAIRE_PATH.exists():
        print(f"⚠ Glossaire non trouvé : {GLOSSAIRE_PATH}")
        return {}
    with open(GLOSSAIRE_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    terms = {}
    for t in data["termes"]:
        names = [t["terme"]] + t.get("aliases", [])
        terms[t["id"]] = names
    return terms


def find_duplicates(files_data):
    """Identifie les doublons par hash MD5."""
    hash_groups = defaultdict(list)
    for entry in files_data:
        h = entry.get("hash")
        if h:
            hash_groups[h].append(entry["chemin_relatif"])

    duplicates = {}
    for h, paths in hash_groups.items():
        if len(paths) > 1:
            for p in paths:
                others = [x for x in paths if x != p]
                duplicates[p] = others
    return duplicates


def find_name_similar(files_data):
    """Trouve des fichiers au nom très similaire (doublons potentiels par nom)."""
    # Normalise les noms et groupe
    name_groups = defaultdict(list)
    for entry in files_data:
        name = entry["nom"]
        # Retire les préfixes numériques, emojis, espaces supplémentaires
        clean = re.sub(r'^[\d_]+', '', name)
        clean = re.sub(r'[♦️🌐🟥🟦🟫✨☀️👉]+', '', clean)
        clean = re.sub(r'\s+', ' ', clean).strip()
        # Retire l'extension
        clean = Path(clean).stem
        clean_norm = normalize(clean)
        if len(clean_norm) > 3:
            name_groups[clean_norm].append(entry["chemin_relatif"])

    similar = {}
    for key, paths in name_groups.items():
        if len(paths) > 1:
            for p in paths:
                others = [x for x in paths if x != p]
                if p not in similar:
                    similar[p] = []
                similar[p].extend(others)
    return similar


def scan_vault(vault_path, extract_content=True):
    """Scanne le VAULT et retourne la liste des fichiers indexés."""
    vault = Path(vault_path)
    if not vault.exists():
        print(f"❌ VAULT introuvable : {vault}")
        sys.exit(1)

    glossaire_terms = load_glossaire()
    files_data = []
    total = 0
    processed = 0

    # Compter les fichiers
    all_files = list(vault.rglob("*"))
    all_files = [f for f in all_files if f.is_file()]
    total = len(all_files)
    print(f"📂 Scan de {vault}")
    print(f"   {total} fichiers à indexer")
    print(f"   Glossaire : {len(glossaire_terms)} termes chargés")
    print()

    for filepath in sorted(all_files):
        processed += 1
        rel_path = filepath.relative_to(vault)
        ext = filepath.suffix.lower()
        size = filepath.stat().st_size

        entry = {
            "chemin_relatif": str(rel_path),
            "nom": filepath.name,
            "extension": ext,
            "taille_octets": size,
            "taille_lisible": format_size(size),
            "dossier": str(rel_path.parent),
            "pilier": detect_pilier(rel_path),
            "type": detect_type(filepath.name, str(rel_path)),
            "hash": file_hash(filepath),
        }

        # Extraction de contenu
        text = None
        nb_paragraphes = 0

        if extract_content:
            if ext == DOCX_EXTENSION:
                text, nb_paragraphes = extract_text_docx(filepath)
                if processed % 10 == 0:
                    print(f"   [{processed}/{total}] {filepath.name}")
            elif ext in TEXT_EXTENSIONS:
                text, nb_paragraphes = extract_text_plain(filepath)

        if text:
            nb_chars = len(text)
            nb_mots = len(text.split())
            entry["contenu"] = {
                "caracteres": nb_chars,
                "mots": nb_mots,
                "paragraphes": nb_paragraphes,
                "pages_estimees": round(nb_chars / 4000, 1),
            }
            # Détection de concepts
            concepts = detect_concepts(text, glossaire_terms)
            if concepts:
                entry["concepts_detectes"] = concepts
                entry["nb_concepts"] = len(concepts)
        else:
            entry["contenu"] = None
            entry["concepts_detectes"] = []
            entry["nb_concepts"] = 0

        files_data.append(entry)

    return files_data


def format_size(size_bytes):
    """Formate une taille en octets en format lisible."""
    for unit in ["o", "Ko", "Mo", "Go"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} To"


def compute_stats(files_data, duplicates_hash, duplicates_name):
    """Calcule les statistiques globales."""
    stats = {
        "total_fichiers": len(files_data),
        "total_taille": sum(f["taille_octets"] for f in files_data),
        "par_extension": defaultdict(int),
        "par_pilier": defaultdict(int),
        "par_type": defaultdict(int),
        "fichiers_avec_contenu": 0,
        "total_caracteres": 0,
        "total_mots": 0,
        "total_paragraphes": 0,
        "total_pages_estimees": 0,
        "doublons_hash": len(duplicates_hash),
        "doublons_nom_similaire": len(duplicates_name),
        "concepts_couverture": defaultdict(int),
    }

    for f in files_data:
        stats["par_extension"][f["extension"]] += 1
        stats["par_pilier"][f["pilier"]] += 1
        stats["par_type"][f["type"]] += 1

        if f["contenu"]:
            stats["fichiers_avec_contenu"] += 1
            stats["total_caracteres"] += f["contenu"]["caracteres"]
            stats["total_mots"] += f["contenu"]["mots"]
            stats["total_paragraphes"] += f["contenu"]["paragraphes"]
            stats["total_pages_estimees"] += f["contenu"]["pages_estimees"]

        for c in f.get("concepts_detectes", []):
            stats["concepts_couverture"][c] += 1

    # Convertir defaultdicts en dicts pour JSON
    stats["par_extension"] = dict(stats["par_extension"])
    stats["par_pilier"] = dict(stats["par_pilier"])
    stats["par_type"] = dict(stats["par_type"])
    stats["concepts_couverture"] = dict(stats["concepts_couverture"])
    stats["total_taille_lisible"] = format_size(stats["total_taille"])
    stats["total_pages_estimees"] = round(stats["total_pages_estimees"], 1)

    return stats


def build_index(vault_path=None, extract_content=True):
    """Point d'entrée principal : construit l'index complet."""
    vault = Path(vault_path) if vault_path else VAULT_DEFAULT

    print("=" * 60)
    print("  CORPUS INDEXER — VAULT VISION")
    print("=" * 60)
    print()

    # Scan
    files_data = scan_vault(vault, extract_content)

    # Doublons
    print("\n🔍 Détection des doublons...")
    duplicates_hash = find_duplicates(files_data)
    duplicates_name = find_name_similar(files_data)

    # Marquer les doublons dans les données
    for f in files_data:
        path = f["chemin_relatif"]
        f["doublons_hash"] = duplicates_hash.get(path, [])
        f["doublons_nom"] = duplicates_name.get(path, [])
        f["est_doublon"] = bool(f["doublons_hash"] or f["doublons_nom"])

    # Stats
    stats = compute_stats(files_data, duplicates_hash, duplicates_name)

    # Construction de l'index
    index = {
        "version": "1.0.0",
        "date_scan": datetime.now().isoformat(),
        "vault_path": str(vault),
        "stats": stats,
        "fichiers": files_data,
    }

    # Écriture
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Index généré : {OUTPUT_PATH}")
    print(f"   {stats['total_fichiers']} fichiers indexés")
    print(f"   {stats['fichiers_avec_contenu']} fichiers avec contenu extrait")
    print(f"   {stats['total_pages_estimees']} pages estimées")
    print(f"   {stats['doublons_hash']} doublons exacts (hash)")
    print(f"   {stats['doublons_nom_similaire']} doublons potentiels (nom)")
    print(f"   {len(stats['concepts_couverture'])} concepts détectés dans le corpus")

    return index


if __name__ == "__main__":
    vault_path = None
    extract_content = True

    for arg in sys.argv[1:]:
        if arg == "--no-content":
            extract_content = False
        elif arg == "--vault":
            idx = sys.argv.index("--vault")
            if idx + 1 < len(sys.argv):
                vault_path = sys.argv[idx + 1]
        elif arg == "--help":
            print(__doc__)
            sys.exit(0)

    build_index(vault_path, extract_content)
