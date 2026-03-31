# Corpus Indexer — CLI pour le VAULT Point Zero

CLI unifiee `pz` pour explorer, chercher, analyser et cartographier le corpus philosophique Point Zero. 20 modules Python, 12 000+ lignes de code, un index pre-construit de 168 fichiers.

## Commandes

```bash
# Recherche
pz search "pilier de marbre"              # recherche full-text
pz search "torsion" --pilier ETH          # filtrer par pilier
pz search "QUALITA.*QUANTA" --regex       # recherche regex

# Statistiques et exploration
pz stats                                  # statistiques du corpus
pz list                                   # lister les fichiers
pz list --pilier PZ                       # filtrer par pilier
pz show FICHIER                           # detail d'un fichier
pz doublons                               # lister les doublons
pz piliers                                # repartition par pilier
pz top                                    # top fichiers par taille
pz coverage                               # couverture des concepts

# Glossaire
pz glossaire                              # stats du glossaire
pz glossaire show intrajection            # detail d'un terme
pz glossaire search torsion               # chercher un terme
pz glossaire pilier ETH                   # termes d'un pilier

# Tenseur AURERABIDE
pz tensor                                 # stats du tenseur
pz tensor show point_zero                 # detail d'un concept
pz tensor pathologies                     # concepts pathologiques
pz tensor rules                           # regles AURERABIDE
pz tensor query --min-security 0.8        # filtrer par seuils

# Generation et rapports
pz briefing                               # briefing de session
pz sync                                   # rapport de synchronisation
pz suivi                                  # suivi projets hebdomadaire

# Outils visuels
pz graph                                  # graphe interactif HTML
pz hub                                    # hub dashboard HTML
pz cleanup                                # preview du nettoyage
pz rebuild                                # re-indexer tout
```

## Architecture

20 modules Python specialises, orchestres par `pz.py` :

| Module | Lignes | Role |
|--------|--------|------|
| `pz.py` | 445 | CLI unifiee — point d'entree vers tous les outils |
| `corpus_indexer.py` | 462 | Consultation et analyse de l'index |
| `corpus_search.py` | 422 | Moteur de recherche full-text |
| `build_index.py` | 426 | Scanne le VAULT et genere l'index structure |
| `build_graph.py` | 827 | Genere un graphe interactif HTML des connexions |
| `build_hub.py` | 443 | Genere le hub dashboard HTML |
| `build_ndarray.py` | 669 | Construit le N-Dimensional Array unifie |
| `concept_network.py` | 854 | Analyseur de reseau conceptuel |
| `corpus_timeline.py` | 783 | Chronologie du corpus |
| `redundancy_map.py` | 644 | Detecteur de redondance de contenu |
| `structure_advisor.py` | 757 | Analyseur de structure organisationnelle |
| `topic_extract.py` | 619 | Extracteur thematique |
| `cdt_batch.py` | 460 | Analyse CDT batch du corpus |
| `n_dimension.py` | 288 | Module tenseur AURERABIDE |
| `intemple_chat.py` | 1246 | Generateur de prompts conversationnels INTemple |
| `prompt_forge.py` | 909 | Generateur de prompts techniques |
| `briefing.py` | 499 | Generateur de briefings et rapports |
| `sync_checker.py` | 442 | Comparateur Drive vs VAULT local |
| `cleanup.py` | 559 | Propose des actions de nettoyage |
| `obsidian_bridge.py` | 495 | Export glossaire et metadonnees vers Obsidian |

## Donnees

`corpus_index.json` — index pre-construit du VAULT VISION :

- **168 fichiers** indexes (116 .docx, 27 .pdf, 8 .md, 5 .txt...)
- **15,4 millions de caracteres** extraits
- **2,3 millions de mots**
- **~3 850 pages** estimees
- **67/88 concepts** du glossaire detectes
- **6 piliers** : CONSCIENCE (43 fichiers), PZ (39), ETH (36), STR (24), GQ (10), A# (7)
- Detection de doublons (hash exact + noms similaires)

L'index permet d'explorer le corpus sans avoir acces au VAULT original.

## Dependances

Python 3.8+, stdlib uniquement pour la majorite des modules. Quelques modules optionnels :

- `build_index.py` utilise `python-docx` pour l'extraction de contenu des .docx
- `intemple_chat.py` et `prompt_forge.py` peuvent utiliser Ollama pour la generation

## Statut

Cet ecosysteme a ete concu pour travailler avec un VAULT VISION local (corpus de fichiers .docx/.md/.pdf). L'index pre-construit (`corpus_index.json`) permet d'explorer les metadonnees, statistiques, doublons et concepts sans le VAULT.

Certains chemins dans le code referencent une structure locale specifique. Les commandes de lecture/recherche de contenu (`pz search`, `pz show`) necessitent le VAULT original pour fonctionner pleinement.

## Voir aussi

- [glossaire-point-zero](https://github.com/Virgil-LIBRIA/glossaire-point-zero) — glossaire structure (88 termes)
- [cdt-tool](https://github.com/Virgil-LIBRIA/cdt-tool) — analyseur de dimensionnalite textuelle
- [navigation-point-zero](https://github.com/Virgil-LIBRIA/navigation-point-zero) — carte de navigation du corpus
- [intemple-tools](https://github.com/Virgil-LIBRIA/intemple-tools) — interfaces INTemple

## Auteur

Virgil — Systeme Point Zero

## Licence

[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
