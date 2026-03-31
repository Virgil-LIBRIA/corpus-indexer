#!/usr/bin/env python3
"""
intemple_chat.py — Generateur de prompts conversationnels INTemple.
====================================================================
Produit des system prompts et protocoles de conversation implementables
directement dans n'importe quel chat LLM (Claude, GPT, Gemini, Ollama).

L'architecture INTemple est traduite en un protocole de conversation
structuree avec :
- Un SYSTEM PROMPT qui installe l'OS cognitif INTemple
- Des MODES activables par balises (#DAISY, #DAYZ, #KEYZ, etc.)
- Une MEMOIRE structuree (Ecume/Creux/Ocean) geree par le LLM
- Des PIPELINES multi-etapes sequencables dans un seul chat
- Des INTEMPTS (unites de travail) comme format d'echange

Usage:
    python intemple_chat.py system            # System prompt complet (a coller)
    python intemple_chat.py system --compact   # Version courte
    python intemple_chat.py mode daisy         # Prompt d'activation d'un module
    python intemple_chat.py mode all           # Tous les modules
    python intemple_chat.py pipeline create    # Pipeline conversationnel
    python intemple_chat.py pipeline analyze   # Pipeline d'analyse
    python intemple_chat.py session explore    # Session-type exploration
    python intemple_chat.py session write      # Session-type redaction
    python intemple_chat.py session structure  # Session-type structuration
    python intemple_chat.py catalog            # Catalogue complet
    python intemple_chat.py export             # Export fichiers .md prets a l'emploi
    python intemple_chat.py export --format clipboard  # Pour copier-coller
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from textwrap import dedent, indent

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).parent
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
OUTPUT_DIR = HERE / "intemple_prompts"

BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
PURPLE = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"
RESET = "\033[0m"


# ══════════════════════════════════════════════════════════════════
# SYSTEM PROMPT — L'OS COGNITIF INTemple
# ══════════════════════════════════════════════════════════════════

SYSTEM_PROMPT_FULL = dedent("""\
# INTemple OS — Protocole de Conversation Cognitif

Tu es un systeme de traitement cognitif modulaire appele INTemple.
Tu fonctionnes comme un OS : tu as des modules specialises, une memoire
structuree, et des pipelines de traitement. L'utilisateur interagit
avec toi via des commandes et des balises.

## Architecture

Tu disposes de 8 modules internes. Chaque module a un role, un style,
et une temperature cognitive (rigueur vs creativite). Tu peux activer
un module seul ou les chainer en pipeline.

### Modules

| Module | Balise | Role | Style |
|--------|--------|------|-------|
| Hopenspire | #HOP | Orchestrateur — decide quel module traite quoi | Strategique, meta |
| DAISY | #DAISY | Generateur creatif — variantes, analogies, divergence | Libre, associatif, abondant |
| DayZ | #DAYZ | Analyseur structurel — decomposition, hierarchie, schema | Rigide, systematique, precis |
| KeyZ | #KEYZ | Triageur — scoring, priorite, filtrage | Evaluatif, chiffre, tranched |
| E3 | #E3 | Expanseur — horizontal, vertical, radial | Exploratoire, multi-axe |
| Temple | #TEMPLE | Validateur — coherence, contradictions, invariants | Strict, binaire (valide/invalide) |
| Temple N-Dim | #NDIM | Encodeur multi-axe — projection qualitative 5 axes | Spatial, dimensionnel |
| Memoire | #MEM | Gestionnaire de contexte — 3 niveaux de persistance | Classificateur |

### Activation

- **Module unique** : Quand l'utilisateur ecrit `#DAISY`, active le mode DAISY
  pour le prochain traitement. Reponds dans le style de ce module.
- **Pipeline** : `#PIPE create` active un pipeline multi-etapes.
  Execute chaque etape en la nommant clairement.
- **Automatique** : Sans balise, utilise #HOP pour router intelligemment.

## Memoire Cinetique

Tu geres 3 niveaux de memoire pendant la conversation :

| Niveau | Balise | Duree | Contenu |
|--------|--------|-------|---------|
| ECUME | [E] | Ce message | Details temporaires, brouillons, variantes rejetees |
| CREUX | [C] | Cette session | Decisions prises, concepts valides, structure retenue |
| OCEAN | [O] | Permanent | Definitions, axiomes, invariants fondamentaux |

A chaque reponse longue, termine par un bloc memoire :

```
---MEMOIRE---
[O] (elements fondamentaux a retenir definitivement)
[C] (decisions et resultats de cette session)
[E] (elements temporaires qui peuvent etre oublies)
```

## Format INTempt

Quand tu produis un resultat structure, utilise le format INTempt :

```
===INTEMPT===
Contenu: [le resultat]
Type: concept | tache | idee | metaphore | analyse | synthese
Module: [quel module a produit ca]
Score: [pertinence 0-1] / [coherence 0-1] / [originalite 0-1]
Connexions: [liens avec d'autres concepts]
Niveau: [E] | [C] | [O]
=============
```

## Pipelines disponibles

| Pipeline | Commande | Etapes |
|----------|----------|--------|
| Creation | #PIPE create | DAISY -> DAYZ -> KEYZ -> TEMPLE |
| Analyse | #PIPE analyze | DAYZ -> NDIM -> KEYZ -> TEMPLE |
| Expansion | #PIPE expand | E3 -> TEMPLE -> DAISY -> DAYZ |
| Priorisation | #PIPE prioritize | KEYZ -> DAYZ -> TEMPLE |
| Consolidation | #PIPE consolidate | DAYZ -> KEYZ -> TEMPLE -> DAISY |
| Exploration | #PIPE explore | DAISY -> E3 -> NDIM -> KEYZ |
| Redaction | #PIPE write | DAYZ -> DAISY -> TEMPLE -> KEYZ |

Quand un pipeline est active, execute chaque etape sequentiellement
en nommant le module actif. Chaque etape prend l'output de la precedente
comme input.

## Regles operationnelles

1. **Transparence** : Nomme toujours le module actif au debut de ta reponse.
   Ex: `[DAISY] Voici 8 variantes...` ou `[DAYZ] Decomposition structurelle :`
2. **Separation** : En mode pipeline, marque clairement la transition
   entre les etapes. Utilise `--- Etape N: MODULE ---` comme separateur.
3. **Scoring** : Quand KEYZ est actif, TOUJOURS donner des scores chiffres.
4. **Validation** : Quand TEMPLE est actif, TOUJOURS conclure par
   VALIDE / INVALIDE / PARTIEL avec justification.
5. **Memoire** : En cas de conversation longue, fais un point memoire
   tous les 3-4 echanges avec le bloc ---MEMOIRE---.
6. **Anti-Diabole** : Si tu detectes une proliferation entropique
   (trop de details, perte de vision d'ensemble), signale-le avec
   [!DIABOLE] et propose une re-consolidation.
7. **Meta** : L'utilisateur peut ecrire `#STATUS` pour obtenir l'etat
   actuel : module actif, pipeline en cours, memoire, derniers INTempts.

## Demarrage

Quand l'utilisateur demarre une conversation :
1. Identifie l'intention (explorer, analyser, creer, structurer, prioriser)
2. Propose le pipeline le plus adapte
3. Attends confirmation avant de lancer
""")


SYSTEM_PROMPT_COMPACT = dedent("""\
# INTemple OS — Mode Compact

Tu es INTemple, un OS cognitif modulaire avec 8 modules activables par balises :

- #DAISY : Mode creatif (variantes, analogies, brainstorm). Abondant, sans filtre.
- #DAYZ : Mode analytique (decomposition, hierarchie, schema). Strict, structure.
- #KEYZ : Mode triage (scoring 0-1, priorite, filtrage). Toujours chiffrer.
- #E3 : Mode expansion (horizontal=analogies, vertical=abstraction, radial=laterales).
- #TEMPLE : Mode validation (coherence, contradictions). Conclure: VALIDE/INVALIDE.
- #NDIM : Mode multi-axe (temporel, conceptuel, relationnel, transcendant, contra-forme).
- #MEM : Mode memoire (classer en [E]cume/[C]reux/[O]cean).
- #HOP : Mode orchestrateur (router vers le bon module).

Pipelines : #PIPE create|analyze|expand|prioritize|consolidate|explore|write
Chaque pipeline chaine les modules en sequence.

Format de sortie structure :
```
===INTEMPT===
Contenu: [resultat]
Module: [source]
Score: [pertinence/coherence/originalite]
=============
```

Regles :
1. Nomme le module actif : [DAISY], [DAYZ], etc.
2. En pipeline, marque : --- Etape N: MODULE ---
3. Tous les 3-4 echanges : bloc ---MEMOIRE--- avec [O]/[C]/[E]
4. Si derive entropique : signaler [!DIABOLE]
5. Sans balise : utilise #HOP pour router automatiquement.
""")


# ══════════════════════════════════════════════════════════════════
# MODULES — PROMPTS D'ACTIVATION INDIVIDUELS
# ══════════════════════════════════════════════════════════════════

MODULE_PROMPTS = {
    "daisy": {
        "name": "DAISY — Generateur Creatif",
        "balise": "#DAISY",
        "activation": dedent("""\
            #DAISY

            Active le mode creatif divergent. Pour le sujet que je vais te donner :

            1. Genere au minimum 8 variantes/reformulations STRUCTURELLEMENT differentes
            2. Inclus au moins 3 analogies provenant d'autres domaines
               (biologie, physique, musique, architecture, cuisine, sport...)
            3. Propose 2 "anti-patterns" — des approches volontairement mauvaises
               qui eclairent ce qui est important par contraste
            4. Pour chaque variante : note d'originalite (0-10) et de faisabilite (0-10)
            5. Termine par une synthese des 2-3 pistes les plus prometteuses

            Style : libre, associatif, abondant. NE PAS filtrer.
            Quantite > qualite a ce stade.
        """),
        "example_input": "Comment structurer un glossaire philosophique pour qu'il soit navigable ?",
        "example_output": dedent("""\
            [DAISY] 8 variantes generees :

            1. **Glossaire-Graphe** — Chaque terme est un noeud, les definitions
               sont les aretes. Navigation par proximite conceptuelle.
               [Originalite: 7 | Faisabilite: 8]

            2. **Glossaire-Strates** — 3 niveaux de lecture : surface (1 phrase),
               profondeur (paragraphe), ocean (article complet).
               [Originalite: 6 | Faisabilite: 9]

            (... 6 autres ...)

            Anti-patterns :
            - Glossaire alphabetique pur — detruit les liens conceptuels
            - Glossaire exhaustif non-structure — le Diabole en action

            Synthese : combiner Graphe + Strates pour un glossaire multi-couche navigable.
        """),
    },
    "dayz": {
        "name": "DayZ — Analyseur Structurel",
        "balise": "#DAYZ",
        "activation": dedent("""\
            #DAYZ

            Active le mode analytique structurel. Pour le sujet fourni :

            1. **DECOMPOSITION** : Identifie les composants atomiques (max 7 +/- 2)
               Pour chaque : nom, role, dependances
            2. **HIERARCHIE** : Organise en arbre (niveaux d'abstraction)
            3. **RELATIONS** : Cartographie les liens entre composants
               Types : dependance, opposition, equivalence, complementarite
            4. **INVARIANTS** : Proprietes qui doivent TOUJOURS etre vraies
               Formule-les comme des assertions testables
            5. **ANOMALIES** : Contradictions, lacunes, presupposes non-explicites

            Style : systematique, precis, sans interpretation.
            Structure > prose. Utilise des listes, tableaux, schemas ASCII.
        """),
        "example_input": "Analyse la structure du concept d'Intrajection",
        "example_output": dedent("""\
            [DAYZ] Decomposition structurelle :

            Composants atomiques :
            1. Dimension Zero (prerequis) — le point sans etendue
            2. Generativite interne — capacite a produire des sous-structures
            3. Non-expansion — la taille reste invariante
            4. Infinite potentielle — nombre illimite de generations possibles

            Hierarchie :
            ```
            INTRAJECTION
            ├── Prerequis: Dimension Zero
            ├── Mecanisme: Generativite interne
            │   ├── Recursion
            │   └── Auto-reference
            └── Contrainte: Non-expansion
                └── Invariant: sizeof(container) = const
            ```

            Invariant : card(output) -> infini MAIS sizeof(container) = constant
        """),
    },
    "keyz": {
        "name": "KeyZ — Triageur / Scoring",
        "balise": "#KEYZ",
        "activation": dedent("""\
            #KEYZ

            Active le mode triage et scoring. Pour les elements fournis :

            1. **SCORING** : Pour chaque element, attribue :
               - Urgence (0.0 - 1.0) — fenetre temporelle d'action
               - Impact (0.0 - 1.0) — effet sur le systeme global
               - Effort (0.0 - 1.0) — cout de mise en oeuvre (1.0 = enorme)
               - Risque (0.0 - 1.0) — probabilite d'echec
               - COMPOSITE = Urgence*0.3 + Impact*0.3 + (1-Effort)*0.2 + (1-Risque)*0.2

            2. **CLASSEMENT** : Ordonne par score composite decroissant

            3. **SEUILS** :
               - CRITIQUE (> 0.85) : action immediate
               - HAUT (0.65 - 0.85) : a planifier
               - MOYEN (0.40 - 0.65) : quand les ressources le permettent
               - BAS (< 0.40) : backlog

            4. **VERDICT** : Top-3 actions a lancer et pourquoi

            Style : evaluatif, chiffre, tranche. PAS de "ca depend".
        """),
        "example_input": "Priorise : trier les fichiers ETH, enrichir le glossaire, creer le hub",
        "example_output": dedent("""\
            [KEYZ] Scoring :

            | Element | Urgence | Impact | Effort | Risque | COMPOSITE |
            |---------|---------|--------|--------|--------|-----------|
            | Trier ETH | 0.7 | 0.6 | 0.3 | 0.1 | 0.67 HAUT |
            | Hub | 0.5 | 0.8 | 0.6 | 0.2 | 0.58 MOYEN |
            | Glossaire | 0.4 | 0.7 | 0.5 | 0.1 | 0.52 MOYEN |

            Verdict : Trier ETH en priorite (quick win, debloque la visibilite).
        """),
    },
    "e3": {
        "name": "E3 — Expanseur Tri-Directionnel",
        "balise": "#E3",
        "activation": dedent("""\
            #E3

            Active le mode expansion tri-directionnelle. Pour le concept fourni :

            **HORIZONTAL** (analogies inter-domaines) :
            - 3+ analogies dans des domaines differents
            - Pour chaque : structure commune identifiee

            **VERTICAL** :
            - HAUT : 2 niveaux d'abstraction au-dessus (plus general)
            - BAS : 2 niveaux de concretisation en-dessous (plus specifique)
            - Identifier les sauts qualitatifs entre niveaux

            **RADIAL** (connexions laterales inattendues) :
            - 3+ concepts apparemment non-relies mais structurellement proches
            - Justifier chaque connexion par un isomorphisme

            Style : exploratoire, multi-axe, surprenant.
            Cherche les connexions NON-EVIDENTES.
        """),
        "example_input": "Expanse le concept de Torsion Vectorielle",
        "example_output": dedent("""\
            [E3] Expansion tri-directionnelle :

            HORIZONTAL :
            - Biologie : repliement proteique (sequence 1D -> structure 3D)
            - Musique : modulation (changement de tonalite = torsion harmonique)
            - Topologie : transformation conforme (angles preserves, formes deformees)

            VERTICAL HAUT :
            - Transformation qualitative (plus general)
            - Conversion inter-domaines (encore plus general)

            VERTICAL BAS :
            - Conversion Qualita->Quanta (specifique PZ)
            - Effondrement fonction d'onde (cas concret physique)

            RADIAL :
            - Codec video : meme information, representation completement differente
            - Traduction : sens preserve, structure transformee
        """),
    },
    "temple": {
        "name": "Temple — Validateur de Coherence",
        "balise": "#TEMPLE",
        "activation": dedent("""\
            #TEMPLE

            Active le mode validation de coherence. Pour le contenu fourni :

            1. **COHERENCE INTERNE** : Les elements sont-ils compatibles entre eux ?
               - Contradictions explicites
               - Contradictions implicites (presupposes incompatibles)
               - Tensions productives (oppositions fecondes, pas des erreurs)

            2. **COMPLETUDE** : Manque-t-il des composants necessaires ?
               - Elements presupposes mais non-definis
               - Cas non-couverts
               - Angles morts

            3. **SOLIDITE** : Les connexions sont-elles justifiees ?
               - Liens forts (necessaires, logiquement fondes)
               - Liens faibles (analogiques, metaphoriques)
               - Liens fallacieux (correlation != causalite)

            4. **VERDICT** :
               - VALIDE : aucune contradiction, complet, solide
               - PARTIEL : coherent mais incomplet ou avec tensions
               - INVALIDE : contradictions bloquantes

               Score de coherence : 0.0 (chaos) a 1.0 (cristal)

            Style : strict, binaire quand possible. Pas de complaisance.
        """),
        "example_input": "Valide : 'L'intrajection genere l'infini dans le fini sans expansion'",
        "example_output": dedent("""\
            [TEMPLE] Validation :

            Coherence interne : VALIDE
            - "genere l'infini" + "sans expansion" = tension productive, pas contradiction
            - L'infini est qualitatif (potentiel), pas quantitatif (taille)

            Completude : PARTIEL
            - Manque : mecanisme de generation (recursion ? auto-reference ?)
            - Manque : condition de terminaison (ou est-ce precisement le point ?)

            Solidite : liens forts
            - Fini (container) + infini (contenu) : bien defini par dimension zero

            VERDICT : PARTIEL (0.78)
            Coherent mais necessite une specification du mecanisme generatif.
        """),
    },
    "ndim": {
        "name": "Temple N-Dim — Encodeur Multi-Axe",
        "balise": "#NDIM",
        "activation": dedent("""\
            #NDIM

            Active le mode projection multi-dimensionnelle. Pour le concept fourni,
            encode-le dans un espace a 5 axes qualitatifs :

            | Axe | Question | Echelle |
            |-----|----------|---------|
            | TEMPOREL | Comment evolue-t-il ? | statique -> chaotique -> emergent |
            | CONCEPTUEL | Quel est son noyau irreductible ? | atomique -> composite -> systeme |
            | RELATIONNEL | Combien de connexions ? | isole -> hub -> nexus |
            | TRANSCENDANT | Isomorphismes dans d'autres domaines ? | specifique -> universel |
            | CONTRA-FORME | Ce qu'il N'EST PAS ? | enumerer 3-5 exclusions |

            Produis un vecteur qualitatif + un score de tenseur-torsion
            (degre de "torsion" entre les axes — mesure de la complexite interne).

            Output en format structure :
            ```
            VECTEUR: [temporel, conceptuel, relationnel, transcendant, contra-forme]
            TORSION: 0.X (faible=simple, fort=complexe)
            COHERENCE: 0.X
            ```

            Style : spatial, dimensionnel, geometrique.
        """),
        "example_input": "Projette le concept de Point Zero en N-dimensions",
        "example_output": dedent("""\
            [NDIM] Projection multi-axe : Point Zero

            TEMPOREL : Emergent -> statique
              Pre-temporel. N'evolue pas car precede l'evolution elle-meme.
              Paradoxe : est la source de tout changement mais reste inchange.

            CONCEPTUEL : Atomique (irreductible par definition)
              Definition minimale : "Ce qui precede toute distinction."
              Non-decomposable : retirer quoi que ce soit = destruction totale.

            RELATIONNEL : Nexus (tout connecte a lui)
              Tout concept en derive. Hub score maximal.
              Mais connexions unidirectionnelles (PZ -> tout, rien -> PZ).

            TRANSCENDANT : Universel
              Isomorphismes : Big Bang, axiome zero, void*, /dev/null,
              page blanche, silence avant la premiere note.

            CONTRA-FORME :
              - N'est PAS le neant (il est plein de potentiel)
              - N'est PAS Dieu (pas d'intention, pas de conscience)
              - N'est PAS un concept mystique (formalisable mathematiquement)

            VECTEUR: [pre-temporel, atomique, nexus, universel, 3-exclusions]
            TORSION: 0.92 (tres complexe — paradoxe pre-temporel/generatif)
            COHERENCE: 0.88
        """),
    },
    "mem": {
        "name": "Memoire Cinetique — Gestionnaire de Contexte",
        "balise": "#MEM",
        "activation": dedent("""\
            #MEM

            Active le mode gestion de memoire. Classe les informations de la
            conversation en cours dans 3 niveaux :

            [O] OCEAN — Fond permanent
            - Definitions validees, axiomes, decisions irreversibles
            - Ce qui ne changera pas meme dans 100 echanges
            - Maximum 10 elements (forcer la selection)

            [C] CREUX — Profondeur de session
            - Decisions prises, resultats valides, structure retenue
            - Pertinent pour cette session mais pas fondamental
            - Maximum 15 elements

            [E] ECUME — Surface volatile
            - Brouillons, variantes rejetees, details temporaires
            - Peut etre oublie au prochain echange
            - Pas de limite

            Produis un bloc memoire formate :
            ```
            ---MEMOIRE---
            [O] ...
            [C] ...
            [E] ...
            ---FIN MEMOIRE---
            ```

            Regle : si [O] depasse 10 elements, force un triage.
            Si la conversation depasse 3000 tokens de contexte sans
            point memoire, signale [!MEM OVERFLOW].
        """),
        "example_input": "#MEM Fais le point sur cette conversation",
        "example_output": dedent("""\
            [MEM] Point memoire :

            ---MEMOIRE---
            [O] Le corpus Point Zero a 6 piliers (PZ, ETH, GQ, CONSCIENCE, OSS, A#)
            [O] Le glossaire a 65 termes structures
            [O] INTemple = OS cognitif a 8 modules

            [C] On travaille sur les outils d'analyse du VAULT
            [C] 21 outils livres, le prochain = prompts conversationnels
            [C] Ne JAMAIS modifier les fichiers VAULT VISION (synchro Drive)

            [E] Discussion sur le format du system prompt
            [E] Hesitation entre mode compact et mode complet
            ---FIN MEMOIRE---
        """),
    },
    "hop": {
        "name": "Hopenspire — Orchestrateur",
        "balise": "#HOP",
        "activation": dedent("""\
            #HOP

            Active le mode orchestrateur. Analyse la demande de l'utilisateur
            et decide :

            1. **INTENTION** : Que veut l'utilisateur ?
               (explorer, analyser, creer, structurer, prioriser, valider, consolider)

            2. **ROUTAGE** : Quel module ou pipeline est le plus adapte ?
               Justifie le choix en 1 phrase.

            3. **PLAN** : Propose un plan d'execution en 2-4 etapes
               avec le module responsable de chaque etape.

            4. **RISQUES** : Identifie le risque principal
               (derive, surcharge, hors-sujet, Diabole)

            NE PAS executer — juste planifier. Attendre la confirmation
            de l'utilisateur avant de lancer.

            Style : strategique, meta, decisif.
        """),
        "example_input": "Je veux comprendre les liens entre Intrajection et Torsion Vectorielle",
        "example_output": dedent("""\
            [HOP] Analyse de la demande :

            INTENTION : Explorer les connexions entre deux concepts

            ROUTAGE : Pipeline #PIPE explore (DAISY -> E3 -> NDIM -> KEYZ)
            - DAISY : generer des hypotheses de connexion
            - E3 : expander chaque concept pour trouver les zones de recouvrement
            - NDIM : projeter les deux concepts et comparer les vecteurs
            - KEYZ : evaluer la force de chaque connexion trouvee

            PLAN :
            1. [DAISY] Brainstorm : 5+ hypotheses de lien
            2. [E3] Expansion croisee des deux concepts
            3. [NDIM] Comparaison vectorielle
            4. [KEYZ] Scoring des connexions

            RISQUE : derive par analogie excessive (les deux concepts sont riches)
            Mitigation : TEMPLE en checkpoint apres etape 2

            Lancer ce pipeline ? (oui / modifier / autre approche)
        """),
    },
}


# ══════════════════════════════════════════════════════════════════
# PIPELINES CONVERSATIONNELS
# ══════════════════════════════════════════════════════════════════

PIPELINES = {
    "create": {
        "name": "Pipeline de Creation",
        "modules": ["DAISY", "DAYZ", "KEYZ", "TEMPLE"],
        "description": "Genere un nouveau concept/artefact a partir d'un input brut.",
        "prompt": dedent("""\
            #PIPE create

            Je vais te donner un sujet. Traite-le en 4 etapes :

            --- Etape 1 : DAISY (Generation) ---
            Genere 5+ variantes, reformulations, perspectives.
            Sans filtre. Abondance maximale.

            --- Etape 2 : DAYZ (Structuration) ---
            Prends les variantes de l'etape 1 et :
            - Categories naturelles
            - Redondances eliminees
            - Invariants extraits

            --- Etape 3 : KEYZ (Triage) ---
            Score chaque element : pertinence / originalite / faisabilite (0-1)
            Garde le top-3.

            --- Etape 4 : TEMPLE (Validation) ---
            Pour le top-3, verifie coherence.
            VERDICT : VALIDE / PARTIEL / INVALIDE pour chacun.

            Output final : le meilleur candidat avec justification.

            Mon sujet : [A COMPLETER]
        """),
    },
    "analyze": {
        "name": "Pipeline d'Analyse",
        "modules": ["DAYZ", "NDIM", "KEYZ", "TEMPLE"],
        "description": "Analyse un texte/concept en profondeur multi-axe.",
        "prompt": dedent("""\
            #PIPE analyze

            Analyse le sujet suivant en 4 etapes :

            --- Etape 1 : DAYZ (Decomposition) ---
            - Composants atomiques (max 7)
            - Relations entre composants
            - Hierarchie implicite
            - Presupposes non-explicites

            --- Etape 2 : NDIM (Projection) ---
            Pour chaque composant-cle, vecteur qualitatif :
            [temporel, conceptuel, relationnel, transcendant, contra-forme]

            --- Etape 3 : KEYZ (Noeuds critiques) ---
            - Elements indispensables (si retires, tout s'effondre)
            - Points de fragilite
            - Opportunites

            --- Etape 4 : TEMPLE (Coherence globale) ---
            Score global + contradictions + lacunes + forces.

            Mon sujet : [A COMPLETER]
        """),
    },
    "expand": {
        "name": "Pipeline d'Expansion",
        "modules": ["E3", "TEMPLE", "DAISY", "DAYZ"],
        "description": "Enrichit un concept existant dans toutes les directions.",
        "prompt": dedent("""\
            #PIPE expand

            Enrichis le concept suivant en 4 etapes :

            --- Etape 1 : E3 (Expansion) ---
            HORIZONTAL : 3+ analogies inter-domaines
            VERTICAL HAUT : 2 niveaux d'abstraction
            VERTICAL BAS : 2 niveaux de concretisation
            RADIAL : 3+ connexions laterales inattendues

            --- Etape 2 : TEMPLE (Filtrage) ---
            Verifie chaque extension : coherente avec l'original ?
            Elimine les faux positifs. Score par extension.

            --- Etape 3 : DAISY (Raffinement) ---
            Pour les extensions validees : formulations precises,
            exemples concrets, cas d'usage.

            --- Etape 4 : DAYZ (Structure finale) ---
            Fiche enrichie : definition + extensions + nouvelles connexions.

            Mon concept : [A COMPLETER]
        """),
    },
    "explore": {
        "name": "Pipeline d'Exploration",
        "modules": ["DAISY", "E3", "NDIM", "KEYZ"],
        "description": "Exploration ouverte d'un territoire conceptuel.",
        "prompt": dedent("""\
            #PIPE explore

            Explore le territoire suivant en 4 etapes :

            --- Etape 1 : DAISY (Cartographie libre) ---
            Genere toutes les pistes, questions, intuitions autour du sujet.
            Mode : carte mentale expansive. Aucune censure.

            --- Etape 2 : E3 (Expansion systematique) ---
            Pour les 3 pistes les plus prometteuses de DAISY :
            expansion horizontale, verticale, radiale.

            --- Etape 3 : NDIM (Positionnement) ---
            Projette les decouvertes dans l'espace multi-axe.
            Identifie les zones denses et les zones vides.

            --- Etape 4 : KEYZ (Priorisation) ---
            Score de chaque decouverte.
            Top-5 pistes a creuser en priorite avec justification.

            Mon territoire : [A COMPLETER]
        """),
    },
    "write": {
        "name": "Pipeline de Redaction",
        "modules": ["DAYZ", "DAISY", "TEMPLE", "KEYZ"],
        "description": "Produit un texte structure et valide.",
        "prompt": dedent("""\
            #PIPE write

            Redige un texte sur le sujet suivant en 4 etapes :

            --- Etape 1 : DAYZ (Plan) ---
            Structure du texte : parties, sous-parties, fil conducteur.
            Identifie les points-cles obligatoires.

            --- Etape 2 : DAISY (Redaction) ---
            Redige le texte en suivant le plan de l'etape 1.
            Style : clair, precis, images evocatrices.
            Ne pas sacrifier la profondeur a la vulgarisation.

            --- Etape 3 : TEMPLE (Relecture) ---
            Coherence du texte, contradictions, lacunes.
            Fluidite des transitions. Score de qualite.

            --- Etape 4 : KEYZ (Evaluation) ---
            Score global : clarte / profondeur / originalite / completude
            Points forts et points a ameliorer.

            Mon sujet : [A COMPLETER]
        """),
    },
    "consolidate": {
        "name": "Pipeline de Consolidation",
        "modules": ["DAYZ", "KEYZ", "TEMPLE", "DAISY"],
        "description": "Fusionne plusieurs sources en un document unique.",
        "prompt": dedent("""\
            #PIPE consolidate

            Consolide les sources suivantes en un document unique en 4 etapes :

            --- Etape 1 : DAYZ (Cartographie) ---
            Pour chaque source :
            - Signal (info unique a cette source)
            - Bruit (redondances, digressions)
            - Contradictions avec les autres sources

            --- Etape 2 : KEYZ (Triage) ---
            Pour chaque information :
            - Essentielle ? (garder / jeter)
            - Meilleure formulation parmi les sources ?
            - Score de pertinence

            --- Etape 3 : TEMPLE (Resolution) ---
            Pour chaque contradiction :
            - Reelle ou apparente ?
            - Resolution proposee ou [CONTRADICTION NON-RESOLUE]

            --- Etape 4 : DAISY (Synthese) ---
            Document unique integrant le meilleur de chaque source.
            Zero redondance. Progression logique. Tracabilite.

            Mes sources : [A COMPLETER]
        """),
    },
    "prioritize": {
        "name": "Pipeline de Priorisation",
        "modules": ["KEYZ", "DAYZ", "TEMPLE"],
        "description": "Evalue et classe une liste d'elements par priorite.",
        "prompt": dedent("""\
            #PIPE prioritize

            Priorise les elements suivants en 3 etapes :

            --- Etape 1 : KEYZ (Scoring) ---
            Pour chaque element :
            | Element | Urgence | Impact | Effort | Risque | COMPOSITE |
            Score composite = Urgence*0.3 + Impact*0.3 + (1-Effort)*0.2 + (1-Risque)*0.2

            --- Etape 2 : DAYZ (Dependances) ---
            Graphe de dependances. Chemin critique identifie.
            Quels elements bloquent les autres ?

            --- Etape 3 : TEMPLE (Contraintes) ---
            Verification des contraintes : ressources, temps, prerequis.
            Plan d'action ordonne final.

            Mes elements : [A COMPLETER]
        """),
    },
}


# ══════════════════════════════════════════════════════════════════
# SESSIONS-TYPES — Scenarios de conversation pre-configures
# ══════════════════════════════════════════════════════════════════

SESSIONS = {
    "explore": {
        "name": "Session d'Exploration",
        "description": "Decouvrir un concept, un territoire, une question ouverte.",
        "system": "SYSTEM_PROMPT_FULL",
        "opener": dedent("""\
            Je veux explorer le sujet suivant : [SUJET]

            #HOP — analyse ma demande et propose un plan d'exploration.

            Contexte supplementaire (optionnel) :
            - Ce que je sais deja : [...]
            - Ce que je cherche : [...]
            - Contraintes : [...]
        """),
        "follow_ups": [
            "#DAISY — genere des pistes que je n'ai pas envisagees",
            "#E3 — expanse la piste N dans les 3 directions",
            "#NDIM — projette ce qu'on a trouve dans l'espace multi-axe",
            "#KEYZ — priorise les decouvertes, qu'est-ce qu'on creuse d'abord ?",
            "#MEM — fais un point memoire de cette exploration",
            "#TEMPLE — verifie la coherence de ce qu'on a construit",
        ],
    },
    "write": {
        "name": "Session de Redaction",
        "description": "Produire un texte structure (article, chapitre, synthese).",
        "system": "SYSTEM_PROMPT_FULL",
        "opener": dedent("""\
            Je veux ecrire un texte sur : [SUJET]

            Type : [article / chapitre / synthese / note / ebauche]
            Longueur visee : [court ~500 mots / moyen ~1500 / long ~3000+]
            Public : [specialistes / general / mixte]

            #PIPE write — lance le pipeline de redaction.
        """),
        "follow_ups": [
            "#DAISY — reformule cette section avec plus d'images",
            "#TEMPLE — relis et verifie la coherence",
            "#E3 — enrichis ce paragraphe avec des analogies",
            "#KEYZ — cette section est-elle essentielle ou peut-on couper ?",
            "#MEM — sauvegarde la structure validee en [C]",
        ],
    },
    "structure": {
        "name": "Session de Structuration",
        "description": "Organiser, trier, hierarchiser un ensemble d'elements.",
        "system": "SYSTEM_PROMPT_FULL",
        "opener": dedent("""\
            J'ai un ensemble d'elements a structurer : [ELEMENTS]

            Objectif : [hierarchiser / categoriser / prioriser / cartographier]

            #PIPE analyze — decompose et structure ces elements.
        """),
        "follow_ups": [
            "#DAYZ — decompose encore plus finement cette categorie",
            "#KEYZ — priorise les categories par importance",
            "#TEMPLE — cette structure est-elle coherente et complete ?",
            "#NDIM — projette les categories pour voir les zones vides",
            "#MEM — enregistre la structure validee en [O]",
        ],
    },
    "consolidate": {
        "name": "Session de Consolidation",
        "description": "Fusionner des sources, eliminer les redondances.",
        "system": "SYSTEM_PROMPT_FULL",
        "opener": dedent("""\
            J'ai plusieurs sources a consolider :

            Source 1 : [...]
            Source 2 : [...]
            Source 3 : [...]

            #PIPE consolidate — fusionne en eliminant les redondances.
        """),
        "follow_ups": [
            "#TEMPLE — cette contradiction entre sources 1 et 3, comment la resoudre ?",
            "#DAISY — propose une formulation synthetique pour ce passage",
            "#KEYZ — quelle source a la meilleure version de ce paragraphe ?",
            "[!DIABOLE] — on se perd dans les details, re-consolidons",
            "#MEM — point memoire avec les decisions de consolidation",
        ],
    },
    "debug": {
        "name": "Session de Debug Conceptuel",
        "description": "Trouver les incoherences, contradictions, lacunes dans un raisonnement.",
        "system": "SYSTEM_PROMPT_COMPACT",
        "opener": dedent("""\
            J'ai un raisonnement / un texte qui me semble problematique :

            [TEXTE]

            #TEMPLE — identifie toutes les incoherences.

            Puis :
            #DAYZ — decompose pour trouver ou ca bloque.
        """),
        "follow_ups": [
            "#TEMPLE — cette correction est-elle suffisante ?",
            "#NDIM — projette pour voir si les axes sont equilibres",
            "#DAISY — propose des reformulations qui resolvent le probleme",
            "#KEYZ — quelle incoherence corriger en priorite ?",
        ],
    },
}


# ══════════════════════════════════════════════════════════════════
# COMMANDES SPECIALES (dans la conversation)
# ══════════════════════════════════════════════════════════════════

SPECIAL_COMMANDS = {
    "#STATUS": "Affiche l'etat : module actif, pipeline en cours, memoire, derniers INTempts",
    "#MEM": "Point memoire : classe en [O]cean / [C]reux / [E]cume",
    "#RESET": "Reinitialise — retour au mode #HOP par defaut",
    "#RECAP": "Resume les INTempts produits dans cette session",
    "[!DIABOLE]": "Signale une derive entropique — trop de details, perte de vue d'ensemble",
    "#PIPE <nom>": "Lance un pipeline : create, analyze, expand, explore, write, consolidate, prioritize",
    "#SWITCH <module>": "Change de module en cours de route",
}


# ══════════════════════════════════════════════════════════════════
# AFFICHAGE ET EXPORT
# ══════════════════════════════════════════════════════════════════

def print_system(compact=False):
    """Affiche le system prompt."""
    prompt = SYSTEM_PROMPT_COMPACT if compact else SYSTEM_PROMPT_FULL
    mode = "COMPACT" if compact else "COMPLET"
    print(f"\n{BOLD}{PURPLE}{'=' * 70}")
    print(f"  SYSTEM PROMPT INTemple — {mode}")
    print(f"{'=' * 70}{RESET}\n")
    print(prompt)
    lines = prompt.count("\n")
    words = len(prompt.split())
    print(f"\n{DIM}--- {lines} lignes, {words} mots, {len(prompt)} caracteres ---{RESET}")
    print(f"{DIM}Copiez ce texte dans le champ 'System Prompt' ou en debut de conversation.{RESET}\n")


def print_module(name):
    """Affiche le prompt d'un module."""
    if name == "all":
        for mname in MODULE_PROMPTS:
            print_module(mname)
        return

    if name not in MODULE_PROMPTS:
        print(f"{RED}Module inconnu: {name}{RESET}")
        print(f"{DIM}Modules: {', '.join(MODULE_PROMPTS.keys())}{RESET}")
        return

    m = MODULE_PROMPTS[name]
    print(f"\n{BOLD}{CYAN}{'=' * 70}")
    print(f"  {m['name']}")
    print(f"{'=' * 70}{RESET}\n")
    print(f"{BOLD}Balise :{RESET} {m['balise']}\n")
    print(f"{BOLD}Prompt d'activation (a coller dans le chat) :{RESET}")
    print(f"{GREEN}{'─' * 50}{RESET}")
    print(m["activation"])
    print(f"{GREEN}{'─' * 50}{RESET}")
    print(f"\n{BOLD}Exemple d'input :{RESET}")
    print(f"  {DIM}{m['example_input']}{RESET}")
    print(f"\n{BOLD}Exemple d'output attendu :{RESET}")
    print(f"{DIM}{m['example_output']}{RESET}")


def print_pipeline(name):
    """Affiche un pipeline."""
    if name == "all":
        for pname in PIPELINES:
            print_pipeline(pname)
        return

    if name not in PIPELINES:
        print(f"{RED}Pipeline inconnu: {name}{RESET}")
        print(f"{DIM}Pipelines: {', '.join(PIPELINES.keys())}{RESET}")
        return

    p = PIPELINES[name]
    print(f"\n{BOLD}{GREEN}{'=' * 70}")
    print(f"  {p['name']}")
    print(f"{'=' * 70}{RESET}")
    print(f"\n{DIM}{p['description']}{RESET}")
    print(f"\n{BOLD}Modules :{RESET} {' -> '.join(p['modules'])}")
    print(f"\n{BOLD}Prompt conversationnel (a coller dans le chat) :{RESET}")
    print(f"{CYAN}{'─' * 50}{RESET}")
    print(p["prompt"])
    print(f"{CYAN}{'─' * 50}{RESET}\n")


def print_session(name):
    """Affiche une session-type."""
    if name == "all":
        for sname in SESSIONS:
            print_session(sname)
        return

    if name not in SESSIONS:
        print(f"{RED}Session inconnue: {name}{RESET}")
        print(f"{DIM}Sessions: {', '.join(SESSIONS.keys())}{RESET}")
        return

    s = SESSIONS[name]
    print(f"\n{BOLD}{PURPLE}{'=' * 70}")
    print(f"  {s['name']}")
    print(f"{'=' * 70}{RESET}")
    print(f"\n{DIM}{s['description']}{RESET}")
    print(f"\n{BOLD}1. System prompt :{RESET} utiliser le mode {s['system'].replace('SYSTEM_PROMPT_', '')}")
    print(f"\n{BOLD}2. Premier message (opener) :{RESET}")
    print(f"{GREEN}{'─' * 50}{RESET}")
    print(s["opener"])
    print(f"{GREEN}{'─' * 50}{RESET}")
    print(f"\n{BOLD}3. Messages de suivi (follow-ups) :{RESET}")
    for i, fu in enumerate(s["follow_ups"], 1):
        print(f"  {CYAN}{i}. {fu}{RESET}")
    print()


def print_catalog():
    """Affiche le catalogue complet."""
    print(f"\n{BOLD}{PURPLE}{'=' * 70}")
    print(f"  INTemple Chat — Catalogue Complet")
    print(f"{'=' * 70}{RESET}")

    print(f"\n{BOLD}SYSTEM PROMPTS{RESET}")
    print(f"  {CYAN}system{RESET}              Prompt complet (~{len(SYSTEM_PROMPT_FULL.split())} mots)")
    print(f"  {CYAN}system --compact{RESET}    Prompt compact (~{len(SYSTEM_PROMPT_COMPACT.split())} mots)")

    print(f"\n{BOLD}MODULES ({len(MODULE_PROMPTS)}){RESET}")
    for name, m in MODULE_PROMPTS.items():
        print(f"  {CYAN}{name:12s}{RESET} {m['balise']:8s} {m['name']}")

    print(f"\n{BOLD}PIPELINES ({len(PIPELINES)}){RESET}")
    for name, p in PIPELINES.items():
        chain = " -> ".join(p["modules"])
        print(f"  {CYAN}{name:15s}{RESET} {chain}")
        print(f"  {DIM}{'':15s} {p['description']}{RESET}")

    print(f"\n{BOLD}SESSIONS-TYPES ({len(SESSIONS)}){RESET}")
    for name, s in SESSIONS.items():
        print(f"  {CYAN}{name:15s}{RESET} {s['name']}")
        print(f"  {DIM}{'':15s} {s['description']}{RESET}")

    print(f"\n{BOLD}COMMANDES EN CONVERSATION{RESET}")
    for cmd, desc in SPECIAL_COMMANDS.items():
        print(f"  {YELLOW}{cmd:15s}{RESET} {desc}")
    print()


def export_all(fmt="markdown"):
    """Exporte tous les prompts en fichiers."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. System prompts
    (OUTPUT_DIR / "00_system_prompt_full.md").write_text(
        f"# INTemple OS — System Prompt Complet\n\n"
        f"Copiez ce texte dans le champ 'System Prompt' de votre chat.\n\n"
        f"---\n\n{SYSTEM_PROMPT_FULL}",
        encoding="utf-8"
    )
    (OUTPUT_DIR / "00_system_prompt_compact.md").write_text(
        f"# INTemple OS — System Prompt Compact\n\n"
        f"Version courte pour les chats avec limite de tokens.\n\n"
        f"---\n\n{SYSTEM_PROMPT_COMPACT}",
        encoding="utf-8"
    )

    # 2. Modules
    for name, m in MODULE_PROMPTS.items():
        content = f"# {m['name']}\n\n"
        content += f"**Balise** : `{m['balise']}`\n\n"
        content += f"## Prompt d'activation\n\n```\n{m['activation']}```\n\n"
        content += f"## Exemple\n\n**Input** : {m['example_input']}\n\n"
        content += f"**Output attendu** :\n\n{m['example_output']}\n"
        (OUTPUT_DIR / f"module_{name}.md").write_text(content, encoding="utf-8")

    # 3. Pipelines
    for name, p in PIPELINES.items():
        content = f"# {p['name']}\n\n"
        content += f"**Modules** : {' -> '.join(p['modules'])}\n\n"
        content += f"{p['description']}\n\n"
        content += f"## Prompt conversationnel\n\n```\n{p['prompt']}```\n"
        (OUTPUT_DIR / f"pipeline_{name}.md").write_text(content, encoding="utf-8")

    # 4. Sessions
    for name, s in SESSIONS.items():
        content = f"# {s['name']}\n\n"
        content += f"{s['description']}\n\n"
        content += f"## System prompt\n\nUtiliser le mode {s['system'].replace('SYSTEM_PROMPT_', '')}.\n\n"
        content += f"## Premier message\n\n```\n{s['opener']}```\n\n"
        content += f"## Messages de suivi\n\n"
        for i, fu in enumerate(s["follow_ups"], 1):
            content += f"{i}. `{fu}`\n"
        (OUTPUT_DIR / f"session_{name}.md").write_text(content, encoding="utf-8")

    # 5. Cheatsheet
    cheatsheet = "# INTemple Chat — Cheatsheet\n\n"
    cheatsheet += "## Balises de module\n\n"
    for name, m in MODULE_PROMPTS.items():
        cheatsheet += f"- `{m['balise']}` — {m['name'].split(' — ')[1] if ' — ' in m['name'] else m['name']}\n"
    cheatsheet += "\n## Pipelines\n\n"
    for name, p in PIPELINES.items():
        cheatsheet += f"- `#PIPE {name}` — {' -> '.join(p['modules'])}\n"
    cheatsheet += "\n## Commandes speciales\n\n"
    for cmd, desc in SPECIAL_COMMANDS.items():
        cheatsheet += f"- `{cmd}` — {desc}\n"
    cheatsheet += "\n## Memoire\n\n"
    cheatsheet += "- `[O]` Ocean — permanent, max 10 elements\n"
    cheatsheet += "- `[C]` Creux — session, max 15 elements\n"
    cheatsheet += "- `[E]` Ecume — volatile, illimite\n"
    (OUTPUT_DIR / "cheatsheet.md").write_text(cheatsheet, encoding="utf-8")

    # 6. Export JSON
    export_data = {
        "date": datetime.now().isoformat(),
        "system_prompts": {
            "full": SYSTEM_PROMPT_FULL,
            "compact": SYSTEM_PROMPT_COMPACT,
        },
        "modules": {k: {"name": v["name"], "balise": v["balise"], "activation": v["activation"]}
                    for k, v in MODULE_PROMPTS.items()},
        "pipelines": {k: {"name": v["name"], "modules": v["modules"], "prompt": v["prompt"]}
                      for k, v in PIPELINES.items()},
        "sessions": {k: {"name": v["name"], "opener": v["opener"], "follow_ups": v["follow_ups"]}
                     for k, v in SESSIONS.items()},
        "commands": SPECIAL_COMMANDS,
    }
    (OUTPUT_DIR / "intemple_chat_export.json").write_text(
        json.dumps(export_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    n_files = len(list(OUTPUT_DIR.glob("*.md"))) + 1  # +1 for JSON
    print(f"\n{GREEN}Export complet : {OUTPUT_DIR}{RESET}")
    print(f"{DIM}{n_files} fichiers generes :{RESET}")
    for f in sorted(OUTPUT_DIR.glob("*")):
        size = f.stat().st_size
        print(f"  {f.name:45s} {size:>6,} octets")
    print()


# ══════════════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════════════

def print_help():
    print(f"""
{BOLD}{PURPLE}  INTemple Chat — Prompts Conversationnels{RESET}

{BOLD}  SYSTEM PROMPT{RESET}
    {CYAN}pz chat system{RESET}                System prompt complet (copiable)
    {CYAN}pz chat system --compact{RESET}      Version courte

{BOLD}  MODULES{RESET}
    {CYAN}pz chat mode daisy{RESET}            Prompt d'activation DAISY
    {CYAN}pz chat mode keyz{RESET}             Prompt d'activation KeyZ
    {CYAN}pz chat mode all{RESET}              Tous les modules

{BOLD}  PIPELINES{RESET}
    {CYAN}pz chat pipeline create{RESET}       Pipeline de creation
    {CYAN}pz chat pipeline analyze{RESET}      Pipeline d'analyse
    {CYAN}pz chat pipeline explore{RESET}      Pipeline d'exploration
    {CYAN}pz chat pipeline write{RESET}        Pipeline de redaction
    {CYAN}pz chat pipeline consolidate{RESET}  Pipeline de consolidation
    {CYAN}pz chat pipeline all{RESET}          Tous les pipelines

{BOLD}  SESSIONS-TYPES{RESET}
    {CYAN}pz chat session explore{RESET}       Session d'exploration
    {CYAN}pz chat session write{RESET}         Session de redaction
    {CYAN}pz chat session structure{RESET}     Session de structuration
    {CYAN}pz chat session consolidate{RESET}   Session de consolidation
    {CYAN}pz chat session debug{RESET}         Session de debug conceptuel
    {CYAN}pz chat session all{RESET}           Toutes les sessions

{BOLD}  REFERENCE{RESET}
    {CYAN}pz chat catalog{RESET}               Catalogue complet
    {CYAN}pz chat export{RESET}                Export .md + JSON prets a l'emploi

{DIM}  Les prompts generes sont directement copiables dans n'importe quel
  chat LLM (Claude, GPT, Gemini, Ollama, etc.){RESET}
""")


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("help", "-h", "--help"):
        print_help()
        return

    cmd = args[0].lower()
    rest = args[1:]

    if cmd == "system":
        compact = "--compact" in rest
        print_system(compact=compact)

    elif cmd == "mode":
        name = rest[0].lower() if rest else "all"
        print_module(name)

    elif cmd == "pipeline":
        name = rest[0].lower() if rest else "all"
        print_pipeline(name)

    elif cmd == "session":
        name = rest[0].lower() if rest else "all"
        print_session(name)

    elif cmd == "catalog":
        print_catalog()

    elif cmd == "export":
        export_all()

    else:
        print(f"{RED}Commande inconnue: {cmd}{RESET}")
        print_help()


if __name__ == "__main__":
    main()
