#!/usr/bin/env python3
"""
prompt_forge.py — Generateur de prompts INTemple pour techniciens
==================================================================
Traduit l'architecture INTemple (OS cognitif) en prompts structures
avec terminologie ingenierie. Chaque concept PZ est "compile" en
instructions LLM exploitables par un public technique.

Architecture INTemple -> Prompt Engineering :
  Hopenspire  -> Orchestrateur (pipeline, workflow, scheduler)
  DAISY       -> Module creatif (brainstorm, divergent, temperature haute)
  DayZ        -> Module analytique (parseur, validateur, schema strict)
  KeyZ        -> Module priorite (triage, scoring, filtrage)
  E3          -> Module expansion (enrichissement, cross-reference, scaling)
  Temple      -> Module coherence (validation, type-checking, constraints)
  Temple N-Dim -> Espace multi-axes (tensor, embedding, feature space)
  Memoire Cin -> Cache adaptatif (hot/warm/cold, TTL, eviction)
  INTempt     -> Unite de travail (task, payload, message, ticket)

Usage:
    python prompt_forge.py generate "analyser un concept"        # prompt complet
    python prompt_forge.py generate "comparer deux theories" --mode analytical
    python prompt_forge.py generate "trouver des connexions" --mode creative
    python prompt_forge.py workflow create                        # workflow INTemple
    python prompt_forge.py workflow expand --concept intrajection
    python prompt_forge.py template                               # tous les templates
    python prompt_forge.py template analytical                    # un template
    python prompt_forge.py glossary                               # traduction PZ -> tech
    python prompt_forge.py export                                 # export JSON des prompts
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from textwrap import dedent

# UTF-8 Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = Path(__file__).parent
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
TENSOR_PATH = HERE / "_excel_data.json"
OUTPUT_DIR = HERE / "prompts_output"

BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
PURPLE = "\033[35m"
CYAN = "\033[36m"
RESET = "\033[0m"


# ══════════════════════════════════════════════════════════════════════
# GLOSSAIRE PZ -> INGENIERIE
# ══════════════════════════════════════════════════════════════════════

PZ_TO_TECH = {
    # Concepts fondamentaux -> terminologie technique
    "point-zero": {
        "pz": "Point Zero",
        "tech": "Kernel / Noyau d'initialisation",
        "desc": "Etat initial du systeme avant toute instanciation. Contient tous les etats potentiels en superposition. Equivalent du zero-state dans un automate.",
        "analogy": "Le bootloader d'un OS : il n'est aucun processus mais les contient tous en potentiel.",
    },
    "intrajection": {
        "pz": "Intrajection",
        "tech": "Encapsulation generative / Compression informationnelle",
        "desc": "Processus par lequel un systeme genere une infinite de sous-structures sans augmenter sa taille. L'inverse du deballage recursif.",
        "analogy": "Un conteneur Docker : espace fini, mais peut instancier un nombre arbitraire de services internes.",
    },
    "ether-fluidique": {
        "pz": "Ether Fluidique",
        "tech": "Bus de communication / Middleware / Fabric",
        "desc": "Le medium de propagation de toute information entre composants. Non pas un canal mais le substrat meme de la connectivite.",
        "analogy": "Le reseau mesh : pas de cable fixe, mais une connectivite emergente entre tous les noeuds.",
    },
    "intelligence-idiopathique": {
        "pz": "Intelligence Idiopathique",
        "tech": "Auto-configuration / Self-healing / Pattern emergent",
        "desc": "Capacite d'un systeme a s'organiser sans agent de controle externe. L'ordre emerge des contraintes locales.",
        "analogy": "Un cluster Kubernetes qui se re-equilibre automatiquement apres un crash de noeud.",
    },
    "torsion-vectorielle": {
        "pz": "Torsion Vectorielle",
        "tech": "Transformation de coordonnees / Mapping inter-domaines",
        "desc": "Point de conversion entre deux espaces de representation. Le signal change de nature en traversant la frontiere.",
        "analogy": "Un codec qui transforme un flux video en flux audio : meme information, domaine radicalement different.",
    },
    "qualita": {
        "pz": "QUALITA",
        "tech": "Espace latent / Feature space qualitatif",
        "desc": "Domaine des proprietes non-mesurables mais structurantes. Les features qui ne rentrent pas dans un float mais influencent le systeme.",
        "analogy": "Les embeddings : un vecteur de 768 dimensions dont aucune n'a de signification isolee mais dont l'ensemble encode le sens.",
    },
    "quanta": {
        "pz": "QUANTA",
        "tech": "Espace observable / Metriques / Output mesurable",
        "desc": "Domaine du mesurable, du quantifiable. Les metriques de monitoring, les KPI, les valeurs serialisables.",
        "analogy": "Les metriques Prometheus : tout ce qui peut etre graphe.",
    },
    "emergence-qualitative": {
        "pz": "Emergence Qualitative",
        "tech": "Propriete emergente / Effet systeme / Gain de complexite",
        "desc": "Apparition d'un comportement au niveau N+1 qui n'existe dans aucun composant au niveau N.",
        "analogy": "La conscience n'est dans aucun neurone individuel. Un LLM n'a pas de 'comprehension' dans ses poids individuels.",
    },
    "auto-organisation": {
        "pz": "Auto-organisation",
        "tech": "Self-assembly / Consensus distribue / Emergent structure",
        "desc": "Formation spontanee de patterns organises sans orchestrateur central.",
        "analogy": "Le protocole Raft/PBFT : les noeuds convergent vers un consensus sans coordinateur unique.",
    },
    "neguentropie": {
        "pz": "Neguentropie",
        "tech": "Signal-to-noise / Compression / Refactoring",
        "desc": "Force qui augmente l'ordre et reduit le bruit. L'inverse de la dette technique.",
        "analogy": "Un refactoring qui reduit 1000 lignes en 200 sans perte de fonctionnalite.",
    },
    "cascades-emergence": {
        "pz": "Cascades d'Emergence",
        "tech": "Pipeline de transformation / Event cascade / Chain of responsibility",
        "desc": "Chaque etape de traitement produit une sortie qualitativement differente de son entree.",
        "analogy": "Un pipeline CI/CD : code -> build -> test -> deploy, chaque etape change la nature de l'artefact.",
    },
    "dimension-zero": {
        "pz": "Dimension Zero",
        "tech": "Singleton / Etat fondamental / Bootstrap state",
        "desc": "Le point sans etendue qui contient le potentiel de toutes les dimensions.",
        "analogy": "Le `main()` d'un programme : un seul point d'entree d'ou emerge toute l'execution.",
    },
    "unimultiplicite": {
        "pz": "Unimultiplicite",
        "tech": "Polymorphisme / Interface unifiee multi-implementation",
        "desc": "Capacite d'une entite a etre simultanement unique et multiple sans contradiction.",
        "analogy": "Une interface avec N implementations : une seule signature, N comportements concrets.",
    },
    "computation-qualitative": {
        "pz": "Computation Qualitative",
        "tech": "Inference non-numerique / Symbolic AI / Reasoning engine",
        "desc": "Traitement d'information ou les valeurs sont contextuelles, les operations relationnelles, le resultat qualitatif.",
        "analogy": "Un moteur de regles Prolog : pas de calcul numerique, mais des chaines de deduction logique.",
    },
    "volution": {
        "pz": "Volution",
        "tech": "Cycle de vie bidirectionnel / Deploy-rollback continuum",
        "desc": "Fusion de l'involution (repli) et de l'evolution (deploiement) en un seul processus.",
        "analogy": "Git : chaque commit est a la fois une evolution du code et une involution (snapshot qui peut etre restaure).",
    },
    "diabole": {
        "pz": "Diabole",
        "tech": "Entropie / Technical debt / Feature creep / Scope explosion",
        "desc": "Force qui multiplie les details, fragmente la vision d'ensemble, complexifie au-dela du necessaire.",
        "analogy": "Un microservice qui se subdivise en 50 sous-services sans gain fonctionnel. Le refactoring qu'on repousse.",
    },
    "syntonie": {
        "pz": "Syntonie",
        "tech": "Synchronisation / Lock-step / Phase alignment",
        "desc": "Alignement spontane de frequences entre composants distribues.",
        "analogy": "Le NTP (Network Time Protocol) : des horloges independantes qui convergent vers le meme temps.",
    },
    "matrice-reflective": {
        "pz": "Matrice Reflective",
        "tech": "Dual buffer / Shadow copy / Read-write mirror",
        "desc": "Structure ou chaque element a son reflet inverse. L'information est doublee par son absence.",
        "analogy": "Le double-buffering graphique : un frame visible, un frame en preparation. Ou un RAID-1 miroir.",
    },
}

# ══════════════════════════════════════════════════════════════════════
# MODULES INTemple -> COMPOSANTS TECHNIQUES
# ══════════════════════════════════════════════════════════════════════

MODULES_TECH = {
    "hopenspire": {
        "pz_name": "Hopenspire",
        "tech_name": "Orchestrateur / Pipeline Manager",
        "role": "Coordonne les modules, gere les workflows, route les INTempts entre composants.",
        "tech_equiv": "Apache Airflow, Prefect, ou un event bus (Kafka). Decide QUI traite QUOI et QUAND.",
        "prompt_role": "Tu es un orchestrateur de pipeline. Tu recois une tache et tu decides quel module la traite, dans quel ordre, avec quelles dependances.",
    },
    "daisy": {
        "pz_name": "DAISY",
        "tech_name": "Module Creatif / Generateur divergent",
        "role": "Generation creative, exploration divergente, brainstorming. Temperature haute (0.8).",
        "tech_equiv": "Un LLM en mode temperature elevee + top_p large. Maximise la diversite des outputs.",
        "prompt_role": "Tu es un generateur d'hypotheses. Tu produis un MAXIMUM de variantes, analogies, perspectives inattendues. Pas de filtre, pas de censure. Quantite avant qualite.",
    },
    "dayz": {
        "pz_name": "DayZ",
        "tech_name": "Module Analytique / Parseur-Validateur",
        "role": "Structuration logique, analyse hierarchique, schema strict. Temperature basse (0.3).",
        "tech_equiv": "Un compilateur + linter. Prend du texte libre et produit un AST structure.",
        "prompt_role": "Tu es un analyseur structurel. Tu recois du contenu brut et tu produis : 1) Une taxonomie hierarchique, 2) Les invariants identifies, 3) Les contradictions detectees, 4) Un schema de dependances.",
    },
    "keyz": {
        "pz_name": "KeyZ",
        "tech_name": "Module Triage / Scoring Engine",
        "role": "Evaluation de priorite, identification des elements critiques, filtrage.",
        "tech_equiv": "Un systeme de scoring ML avec seuils configurables. CRITICAL > HIGH > MEDIUM > LOW > MINIMAL.",
        "prompt_role": "Tu es un triageur. Pour chaque element, attribue un score de priorite (0.0-1.0) avec justification. Criteres : urgence, impact, dependances, risque. Signale les elements > 0.9 comme CRITIQUES.",
    },
    "e3": {
        "pz_name": "E3",
        "tech_name": "Module Expansion / Enrichissement",
        "role": "Etend un concept dans 3 directions : horizontal (analogies), vertical (abstraction), radial (contexte).",
        "tech_equiv": "Un systeme de recommandation multi-axe + knowledge graph traversal.",
        "prompt_role": "Tu es un enrichisseur. Prends le concept et etends-le dans 3 directions : HORIZONTAL (analogies dans d'autres domaines), VERTICAL (monte en abstraction OU descends en implementation), RADIAL (connexions laterales inattendues).",
    },
    "temple": {
        "pz_name": "Temple",
        "tech_name": "Module Coherence / Constraint Checker",
        "role": "Verifie la coherence contextuelle, detecte les contradictions, valide les connexions.",
        "tech_equiv": "Un type-checker + constraint solver. Rejette les compositions invalides.",
        "prompt_role": "Tu es un validateur de coherence. Verifie que les elements sont compatibles, que les connexions sont justifiees, que les contradictions sont explicites. Score de coherence : 0.0 (incoherent) a 1.0 (parfaitement aligne).",
    },
    "temple_ndim": {
        "pz_name": "Temple N-Dimensionnel",
        "tech_name": "Feature Space / Espace multi-axes",
        "role": "Projette chaque concept dans un espace a N dimensions qualitatives.",
        "tech_equiv": "Un embedding space avec dimensions interpretables : temporelle, conceptuelle, relationnelle, transcendante, contra-forme (ce que le concept N'EST PAS).",
        "prompt_role": "Tu es un encodeur multi-axe. Pour chaque concept, genere un vecteur qualitatif : [TEMPOREL: comment il evolue, CONCEPTUEL: son essence, RELATIONNEL: ses connexions, TRANSCENDANT: ses isomorphismes, CONTRA-FORME: ce qu'il n'est PAS].",
    },
    "memoire_cinetique": {
        "pz_name": "Memoire Cinetique",
        "tech_name": "Cache Adaptatif 3 niveaux",
        "role": "Gestion de memoire par niveaux de persistance : ECUME (L1, volatile), CREUX (L2, stable), OCEAN (L3, permanent).",
        "tech_equiv": "Architecture CPU cache : L1 (registres, rapide, petit) -> L2 (SRAM) -> L3 (DRAM). Avec eviction par flottabilite.",
        "prompt_role": "Tu es un gestionnaire de contexte. Classe les informations en 3 niveaux : SURFACE (pertinent maintenant, jetable apres), PROFONDEUR (important, a garder en session), FOND (fondamental, a persister). Evince les elements de surface quand le contexte deborde.",
    },
}


# ══════════════════════════════════════════════════════════════════════
# WORKFLOWS INTemple -> PIPELINES
# ══════════════════════════════════════════════════════════════════════

WORKFLOWS = {
    "create": {
        "name": "Pipeline de Creation",
        "description": "Genere un nouveau concept/artefact a partir d'un input brut.",
        "steps": [
            ("daisy", "Generer N variantes divergentes de l'input"),
            ("dayz", "Structurer et categoriser les variantes"),
            ("keyz", "Trier par priorite et pertinence"),
            ("temple", "Valider la coherence du top-3"),
        ],
        "prompt": dedent("""\
            ## Pipeline CREATE

            Tu vas traiter l'input suivant en 4 etapes sequentielles.
            Chaque etape produit un output qui alimente la suivante.

            ### Etape 1 — GENERATION (mode divergent, temperature haute)
            Genere au minimum 5 variantes, reformulations, perspectives differentes.
            Ne filtre rien. Quantite > qualite.

            ### Etape 2 — STRUCTURATION (mode analytique, temperature basse)
            Prends les variantes et :
            - Identifie les categories naturelles
            - Detecte les redondances
            - Extrait les invariants (ce qui revient dans toutes les variantes)

            ### Etape 3 — TRIAGE (mode scoring)
            Attribue a chaque element :
            - Score de pertinence (0-1)
            - Score d'originalite (0-1)
            - Score d'implementabilite (0-1)
            Garde le top-3 composite.

            ### Etape 4 — VALIDATION (mode coherence)
            Pour le top-3, verifie :
            - Pas de contradiction interne
            - Compatible avec le contexte
            - Actionnable

            OUTPUT FINAL : le meilleur candidat avec justification.
        """),
    },
    "expand": {
        "name": "Pipeline d'Expansion",
        "description": "Enrichit un concept existant dans toutes les directions.",
        "steps": [
            ("e3", "Expansion horizontale, verticale et radiale"),
            ("temple", "Valider la coherence des extensions"),
            ("daisy", "Raffiner creativement les meilleures extensions"),
            ("dayz", "Structurer le resultat enrichi"),
        ],
        "prompt": dedent("""\
            ## Pipeline EXPAND

            Tu vas enrichir le concept fourni en 4 etapes.

            ### Etape 1 — EXPANSION TRI-DIRECTIONNELLE
            Pour le concept donne, genere :

            **HORIZONTAL** (analogies inter-domaines) :
            - 3 analogies dans d'autres disciplines (physique, biologie, informatique, art...)
            - Pour chaque : en quoi la structure est similaire

            **VERTICAL** (niveaux d'abstraction) :
            - 2 niveaux au-dessus (plus abstrait, plus general)
            - 2 niveaux en-dessous (plus concret, plus specifique)

            **RADIAL** (connexions laterales) :
            - 3 concepts apparemment non-relies mais structurellement proches
            - Justifie chaque connexion

            ### Etape 2 — VALIDATION COHERENCE
            Verifie que chaque extension est coherente avec le concept original.
            Elimine les faux positifs.

            ### Etape 3 — RAFFINEMENT CREATIF
            Pour les extensions validees, ajoute des formulations plus precises,
            des exemples concrets, des cas d'usage.

            ### Etape 4 — STRUCTURATION FINALE
            Produis une fiche enrichie avec :
            - Definition originale
            - Extensions validees (par direction)
            - Nouvelles connexions identifiees
            - Suggestions d'investigation
        """),
    },
    "analyze": {
        "name": "Pipeline d'Analyse",
        "description": "Analyse un texte/concept en profondeur multi-axe.",
        "steps": [
            ("dayz", "Decomposer en composants structurels"),
            ("temple_ndim", "Projeter dans l'espace multi-axe"),
            ("keyz", "Identifier les elements critiques"),
            ("temple", "Verifier la coherence globale"),
        ],
        "prompt": dedent("""\
            ## Pipeline ANALYZE

            Analyse approfondie en 4 etapes.

            ### Etape 1 — DECOMPOSITION STRUCTURELLE
            Parse l'input et identifie :
            - Les concepts-cles (avec definitions operationnelles)
            - Les relations entre concepts (dependance, opposition, equivalence)
            - La hierarchie implicite
            - Les presupposes non-explicites

            ### Etape 2 — PROJECTION MULTI-AXE
            Pour chaque concept-cle, evalue sur 5 axes :
            | Axe | Question | Echelle |
            |-----|----------|---------|
            | TEMPOREL | Comment evolue-t-il ? | statique -> dynamique |
            | CONCEPTUEL | Quel est son noyau invariant ? | simple -> compose |
            | RELATIONNEL | Combien de connexions actives ? | isole -> hub |
            | TRANSCENDANT | Existe-t-il un isomorphisme ? | specifique -> universel |
            | CONTRA-FORME | Que n'est-il PAS ? | (enumerer les exclusions) |

            ### Etape 3 — TRIAGE CRITIQUE
            Identifie :
            - Les noeuds critiques (si retires, le systeme s'effondre)
            - Les points de fragilite
            - Les opportunites d'amelioration

            ### Etape 4 — COHERENCE GLOBALE
            Score de coherence (0-1) avec :
            - Contradictions detectees
            - Lacunes identifiees
            - Forces structurelles
        """),
    },
    "prioritize": {
        "name": "Pipeline de Priorisation",
        "description": "Evalue et classe une liste d'elements par priorite.",
        "steps": [
            ("keyz", "Scoring multi-critere"),
            ("dayz", "Analyse des dependances"),
            ("temple", "Validation des contraintes"),
        ],
        "prompt": dedent("""\
            ## Pipeline PRIORITIZE

            ### Etape 1 — SCORING MULTI-CRITERE
            Pour chaque element, evalue :
            - **URGENCE** (0-1) : fenetre temporelle d'action
            - **IMPACT** (0-1) : effet sur le systeme global
            - **EFFORT** (0-1, inverse) : cout d'implementation
            - **RISQUE** (0-1, inverse) : probabilite d'echec
            - **DEPENDANCES** : bloque-t-il d'autres elements ?

            Score composite = URGENCE*0.3 + IMPACT*0.3 + (1-EFFORT)*0.2 + (1-RISQUE)*0.1 + DEPS*0.1

            ### Etape 2 — ANALYSE DES DEPENDANCES
            Construis le graphe de dependances.
            Identifie le chemin critique.

            ### Etape 3 — CONTRAINTES
            Verifie les contraintes :
            - Ressources disponibles
            - Compatibilite temporelle
            - Prerequis non-remplis

            OUTPUT : Liste ordonnee avec scores + justifications + plan d'action
        """),
    },
    "consolidate": {
        "name": "Pipeline de Consolidation",
        "description": "Fusionne plusieurs sources en un document coherent.",
        "steps": [
            ("dayz", "Cartographier les chevauchements"),
            ("keyz", "Identifier les elements essentiels"),
            ("temple", "Resoudre les contradictions"),
            ("daisy", "Synthetiser en un document fluide"),
        ],
        "prompt": dedent("""\
            ## Pipeline CONSOLIDATE

            ### Etape 1 — CARTOGRAPHIE DES CHEVAUCHEMENTS
            Compare les sources et identifie :
            - Les passages redondants (meme info, formulations differentes)
            - Les passages complementaires (info unique a une source)
            - Les contradictions (info opposee entre sources)

            ### Etape 2 — TRIAGE
            Pour chaque information :
            - Est-elle essentielle au sujet ? (garder/jeter)
            - Quelle source a la meilleure formulation ?
            - Y a-t-il une progression logique entre les sources ?

            ### Etape 3 — RESOLUTION
            Pour chaque contradiction :
            - Identifier le contexte de chaque affirmation
            - Determiner si la contradiction est reelle ou apparente
            - Proposer une resolution ou signaler l'ambiguite

            ### Etape 4 — SYNTHESE
            Produire un document unique qui :
            - Integre le meilleur de chaque source
            - Elimine les redondances
            - Signale les contradictions non-resolues
            - Suit une progression logique coherente
        """),
    },
}

# ══════════════════════════════════════════════════════════════════════
# TEMPLATES DE PROMPTS
# ══════════════════════════════════════════════════════════════════════

TEMPLATES = {
    "analytical": {
        "name": "Analyse structurelle",
        "description": "Decompose un sujet comme un ingenieur decompose un systeme.",
        "template": dedent("""\
            # Analyse structurelle : {subject}

            ## Contexte systeme
            Tu es un ingenieur systeme qui analyse un composant complexe.
            Ton objectif : produire une specification technique du sujet.

            ## Consignes
            1. **DECOMPOSITION** : Identifie les sous-composants (max 7 +/- 2).
               Pour chaque sous-composant : nom, role, interfaces (entrees/sorties).

            2. **DEPENDANCES** : Diagramme de dependances entre composants.
               Identifie les couplages forts (danger) et faibles (bien).

            3. **INVARIANTS** : Quelles proprietes doivent TOUJOURS etre vraies ?
               Formule-les comme des assertions testables.

            4. **CAS LIMITES** : Que se passe-t-il aux extremes ?
               - Input vide / null
               - Surcharge / overflow
               - Configuration contradictoire

            5. **METRIQUES** : Comment mesurer la qualite/sante du systeme ?
               Definis 3-5 KPIs concrets.

            ## Format de sortie
            ```yaml
            composants:
              - nom: ...
                role: ...
                entrees: [...]
                sorties: [...]
            dependances:
              - source: ...
                cible: ...
                type: fort|faible
            invariants:
              - assertion: ...
                test: ...
            ```
        """),
    },
    "creative": {
        "name": "Exploration divergente",
        "description": "Brainstorming structure avec scoring.",
        "template": dedent("""\
            # Exploration divergente : {subject}

            ## Contexte systeme
            Tu es un R&D engineer en phase d'ideation.
            Objectif : generer le maximum d'approches DIFFERENTES.

            ## Consignes
            1. **DIVERGENCE** : Genere au minimum 8 approches differentes.
               Chaque approche doit etre STRUCTURELLEMENT differente des autres
               (pas juste des variantes de surface).

            2. **CROSS-DOMAINE** : Au moins 3 approches doivent venir
               d'un domaine completement different du sujet.
               Exemples : biologie, musique, architecture, cuisine, sport...

            3. **ANTI-PATTERN** : Inclure 2 approches volontairement "mauvaises"
               qui eclairent par contraste ce qui est important.

            4. **SCORING** : Pour chaque approche :
               - Originalite (0-10)
               - Faisabilite (0-10)
               - Impact potentiel (0-10)

            5. **SYNTHESE** : Identifie les 2-3 approches les plus prometteuses.
               Propose une approche hybride combinant les meilleurs elements.
        """),
    },
    "comparison": {
        "name": "Comparaison multi-axes",
        "description": "Compare N elements sur M axes structures.",
        "template": dedent("""\
            # Comparaison multi-axes : {subject}

            ## Contexte systeme
            Tu es un architecte systeme qui evalue des alternatives.

            ## Consignes
            1. **IDENTIFICATION** : Liste les elements a comparer.

            2. **AXES** : Definis 5-7 axes de comparaison pertinents.
               Chaque axe doit etre INDEPENDANT des autres.
               Chaque axe doit avoir une echelle claire.

            3. **MATRICE** : Remplis la matrice element x axe.
               Justifie chaque score en 1 phrase.

            4. **PROFIL RADAR** : Pour chaque element, decris son profil
               (forces, faiblesses, cas d'usage ideal).

            5. **VERDICT** : Pas de "ca depend" — donne une recommandation
               claire avec les conditions de validite.

            ## Format
            | Element | Axe 1 | Axe 2 | ... | Score |
            |---------|-------|-------|-----|-------|
        """),
    },
    "consolidation": {
        "name": "Consolidation de sources",
        "description": "Fusionne plusieurs sources en un document unique.",
        "template": dedent("""\
            # Consolidation : {subject}

            ## Contexte systeme
            Tu es un editeur technique qui unifie des sources fragmentees.
            Anti-pattern a combattre : le {diabole} (multiplication entropique
            des details qui noie la vision d'ensemble).

            ## Consignes
            1. **CARTOGRAPHIE** : Pour chaque source, identifie :
               - Le signal (info essentielle unique a cette source)
               - Le bruit (redondances, digressions)
               - Les contradictions avec les autres sources

            2. **DEDUPLICATION** : Merge les passages equivalents.
               Garde la meilleure formulation.

            3. **RESOLUTION** : Pour chaque contradiction :
               - Contexte de chaque affirmation
               - Resolution ou flag [CONTRADICTION NON-RESOLUE]

            4. **SYNTHESE** : Document unique avec :
               - Structure logique coherente
               - Zero redondance
               - Tracabilite (quelle source pour quelle info)

            5. **META** : Score de consolidation (0-1) :
               couverture, coherence, densite informationnelle.
        """),
    },
    "ndim_analysis": {
        "name": "Analyse N-dimensionnelle",
        "description": "Projette un concept dans l'espace multi-axe INTemple.",
        "template": dedent("""\
            # Analyse N-dimensionnelle : {subject}

            ## Contexte systeme
            Tu es un ingenieur de feature space qui encode des concepts
            dans un espace multidimensionnel qualitatif.

            ## Axes d'encodage

            ### 1. AXE TEMPOREL (comment le concept evolue)
            - Statique / Cyclique / Lineaire / Chaotique / Emergent
            - Echelle de temps : instantane -> epoques
            - Points de phase transition

            ### 2. AXE CONCEPTUEL (noyau invariant)
            - Definition minimale irreductible (1 phrase)
            - Composants atomiques (non-decomposables)
            - Degre de composition : atomique -> composite -> systeme

            ### 3. AXE RELATIONNEL (connectivite)
            - Nombre de connexions actives
            - Types : dependance, equivalence, opposition, complementarite
            - Hub score : central ou peripherique ?

            ### 4. AXE TRANSCENDANT (universalite)
            - Isomorphismes detectes (meme structure dans d'autres domaines)
            - Niveau d'abstraction : specifique -> universel
            - Capacite de transfert inter-domaine

            ### 5. AXE CONTRA-FORME (frontiere negative)
            - Ce que le concept N'EST PAS (3-5 exclusions explicites)
            - Les confusions frequentes a eviter
            - La frontiere floue la plus dangereuse

            ## Output
            ```json
            {{
              "concept": "...",
              "vecteur": {{
                "temporel": {{ "type": "...", "echelle": "...", "transitions": [...] }},
                "conceptuel": {{ "definition_min": "...", "atomiques": [...], "composition": "..." }},
                "relationnel": {{ "connexions": N, "types": [...], "hub_score": 0.X }},
                "transcendant": {{ "isomorphismes": [...], "abstraction": "...", "transferabilite": 0.X }},
                "contra_forme": {{ "exclusions": [...], "confusions": [...], "frontiere": "..." }}
              }},
              "tenseur_torsion": 0.X,
              "coherence": 0.X
            }}
            ```
        """),
    },
    "intempt": {
        "name": "Generation d'INTempt",
        "description": "Cree une unite de travail INTemple structuree.",
        "template": dedent("""\
            # INTempt : {subject}

            ## Contexte systeme
            Un INTempt est une unite atomique de travail dans le systeme INTemple.
            C'est l'equivalent d'un ticket JIRA + un embedding + un score de priorite.

            ## Genere l'INTempt suivant

            ```yaml
            intempt:
              contenu: "{subject}"
              type: concept|tache|idee|metaphore
              statut: emergent

              # Scoring (module KeyZ)
              priorite:
                urgence: 0.X       # fenetre temporelle
                impact: 0.X        # effet systeme
                effort: 0.X        # cout d'implementation
                risque: 0.X        # probabilite d'echec
                composite: 0.X     # score global

              # Projection N-dim (module Temple)
              vecteur:
                temporel: "..."
                conceptuel: "..."
                relationnel: "..."
                transcendant: "..."
                contra_forme: "..."

              # Expansion (module E3)
              extensions:
                horizontal: ["...", "...", "..."]     # analogies
                vertical_up: ["...", "..."]           # abstractions
                vertical_down: ["...", "..."]         # concretisations
                radial: ["...", "...", "..."]          # connexions laterales

              # Coherence (module Temple)
              coherence_score: 0.X
              contradictions: []
              connexions:
                - cible: "..."
                  type: dependance|opposition|equivalence
                  force: 0.X

              # Cache (module Memoire Cinetique)
              niveau_memoire: SURFACE|PROFONDEUR|FOND
              flottabilite: 0.X
            ```
        """),
    },
}


# ══════════════════════════════════════════════════════════════════════
# GENERATION DE PROMPTS
# ══════════════════════════════════════════════════════════════════════

def load_glossaire():
    if not GLOSSAIRE_PATH.exists():
        return {}
    with open(GLOSSAIRE_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return {t["id"]: t for t in data.get("termes", [])}


def generate_prompt(subject, mode="analytical", concept_id=None, workflow=None, glossaire=None):
    """Genere un prompt complet base sur le mode et le sujet."""
    glossaire = glossaire or {}

    # Enrichir avec le glossaire si concept connu
    concept_info = ""
    if concept_id and concept_id in glossaire:
        g = glossaire[concept_id]
        tech = PZ_TO_TECH.get(concept_id, {})
        concept_info = f"""
## Contexte conceptuel (corpus Point Zero)
- **Terme original** : {g.get('terme', concept_id)}
- **Equivalent technique** : {tech.get('tech', g.get('terme', concept_id))}
- **Definition** : {g.get('definition', g.get('definition_courte', ''))}
- **Traduction ingenierie** : {tech.get('desc', '')}
- **Analogie** : {tech.get('analogy', '')}
- **Pilier** : {g.get('pilier', '?')} | Categorie : {g.get('categorie', '?')}
"""

    # Workflow ou template ?
    if workflow and workflow in WORKFLOWS:
        wf = WORKFLOWS[workflow]
        prompt = f"# {wf['name']}\n\n{wf['description']}\n"
        prompt += concept_info
        prompt += f"\n## Input\n{subject}\n\n"
        prompt += wf["prompt"]
        return prompt

    if mode in TEMPLATES:
        tmpl = TEMPLATES[mode]
        prompt = tmpl["template"].replace("{subject}", subject)
        prompt = prompt.replace("{diabole}", "Diabole (entropie documentaire)")
        if concept_info:
            prompt = prompt.split("\n## Consignes")[0] + concept_info + "\n## Consignes" + \
                     prompt.split("## Consignes")[1] if "## Consignes" in prompt else prompt + concept_info
        return prompt

    # Mode generique
    return f"""# Analyse : {subject}
{concept_info}
Analyse le sujet ci-dessus en suivant une approche d'ingenierie structurelle.
Decompose, categorise, evalue, synthetise.
"""


# ══════════════════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Prompt Forge — Generateur INTemple pour techniciens")
    parser.add_argument("command", nargs="?", default="help",
                        choices=["generate", "workflow", "template", "glossary", "modules", "export", "help"],
                        help="Commande")
    parser.add_argument("args", nargs="*", help="Arguments")
    parser.add_argument("--mode", choices=list(TEMPLATES.keys()), default="analytical",
                        help="Mode de template")
    parser.add_argument("--concept", default=None, help="ID concept du glossaire")
    parser.add_argument("--output", default=None, help="Fichier de sortie")
    parser.add_argument("--clipboard", action="store_true", help="Copier dans le presse-papier")

    args = parser.parse_args()
    glossaire = load_glossaire()

    if args.command == "help" or (args.command == "generate" and not args.args):
        print(f"""
{BOLD}{PURPLE}  Prompt Forge — INTemple pour techniciens{RESET}

{BOLD}  GENERATION{RESET}
    {CYAN}pz forge{RESET} generate "sujet"                  Prompt analytique
    {CYAN}pz forge{RESET} generate "sujet" --mode creative  Brainstorming
    {CYAN}pz forge{RESET} generate "sujet" --mode comparison Comparaison
    {CYAN}pz forge{RESET} generate "sujet" --mode ndim_analysis  Analyse N-dim
    {CYAN}pz forge{RESET} generate "sujet" --mode intempt   Generer un INTempt
    {CYAN}pz forge{RESET} generate "sujet" --concept intrajection  Avec contexte glossaire

{BOLD}  WORKFLOWS{RESET}
    {CYAN}pz forge{RESET} workflow create                   Pipeline creation
    {CYAN}pz forge{RESET} workflow expand                   Pipeline expansion
    {CYAN}pz forge{RESET} workflow analyze                  Pipeline analyse
    {CYAN}pz forge{RESET} workflow prioritize               Pipeline priorisation
    {CYAN}pz forge{RESET} workflow consolidate              Pipeline consolidation

{BOLD}  REFERENCE{RESET}
    {CYAN}pz forge{RESET} template                          Tous les templates
    {CYAN}pz forge{RESET} template analytical               Un template specifique
    {CYAN}pz forge{RESET} glossary                          Traduction PZ -> tech
    {CYAN}pz forge{RESET} modules                           Modules INTemple -> tech

{BOLD}  OPTIONS{RESET}
    --output fichier.md                     Sauvegarder dans un fichier
    --concept intrajection                  Enrichir avec le glossaire PZ
""")
        return 0

    if args.command == "generate":
        subject = " ".join(args.args)
        concept_id = args.concept

        # Auto-detect concept from glossaire
        if not concept_id:
            subj_lower = subject.lower()
            for cid, t in glossaire.items():
                if t.get("terme", "").lower() in subj_lower or cid in subj_lower:
                    concept_id = cid
                    break

        prompt = generate_prompt(subject, mode=args.mode, concept_id=concept_id, glossaire=glossaire)

        print(f"\n{BOLD}{GREEN}{'=' * 60}")
        print(f"  PROMPT GENERE — {args.mode.upper()}")
        print(f"{'=' * 60}{RESET}\n")
        print(prompt)

        if args.output:
            Path(args.output).write_text(prompt, encoding="utf-8")
            print(f"\n{DIM}Sauvegarde: {args.output}{RESET}")

    elif args.command == "workflow":
        wf_name = args.args[0] if args.args else None
        if wf_name and wf_name in WORKFLOWS:
            subject = " ".join(args.args[1:]) if len(args.args) > 1 else "[VOTRE SUJET ICI]"
            prompt = generate_prompt(subject, workflow=wf_name, concept_id=args.concept, glossaire=glossaire)
            print(f"\n{BOLD}{GREEN}{'=' * 60}")
            print(f"  WORKFLOW {wf_name.upper()}")
            print(f"{'=' * 60}{RESET}\n")
            print(prompt)
            if args.output:
                Path(args.output).write_text(prompt, encoding="utf-8")
        else:
            print(f"\n{BOLD}Workflows disponibles{RESET}\n")
            for wname, wf in WORKFLOWS.items():
                steps = " -> ".join(s[0].upper() for s in wf["steps"])
                print(f"  {CYAN}{wname:15s}{RESET} {wf['name']}")
                print(f"  {DIM}               {steps}{RESET}")
                print(f"  {DIM}               {wf['description']}{RESET}\n")

    elif args.command == "template":
        tname = args.args[0] if args.args else None
        if tname and tname in TEMPLATES:
            t = TEMPLATES[tname]
            print(f"\n{BOLD}{t['name']}{RESET}")
            print(f"{DIM}{t['description']}{RESET}\n")
            print(t["template"].replace("{subject}", "[SUJET]"))
        else:
            print(f"\n{BOLD}Templates disponibles{RESET}\n")
            for tname, t in TEMPLATES.items():
                print(f"  {CYAN}{tname:20s}{RESET} {t['name']}")
                print(f"  {DIM}{'':20s} {t['description']}{RESET}\n")

    elif args.command == "glossary":
        print(f"\n{BOLD}Traduction Point Zero -> Ingenierie{RESET}\n")
        print(f"{'Concept PZ':28s} {'Equivalent technique':40s}")
        print("-" * 72)
        for cid, data in sorted(PZ_TO_TECH.items()):
            pz = data["pz"]
            tech = data["tech"]
            print(f"  {PURPLE}{pz:26s}{RESET} {CYAN}{tech:38s}{RESET}")
            print(f"  {DIM}{'':26s} {data['analogy'][:70]}{RESET}\n")

    elif args.command == "modules":
        print(f"\n{BOLD}Modules INTemple -> Composants techniques{RESET}\n")
        for mname, m in MODULES_TECH.items():
            print(f"  {PURPLE}{m['pz_name']:20s}{RESET} -> {CYAN}{m['tech_name']}{RESET}")
            print(f"  {DIM}{'':20s} {m['role'][:70]}{RESET}")
            print(f"  {DIM}{'':20s} Tech: {m['tech_equiv'][:60]}{RESET}\n")

    elif args.command == "export":
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        export = {
            "date": datetime.now().isoformat(),
            "glossary": PZ_TO_TECH,
            "modules": MODULES_TECH,
            "workflows": {k: {kk: vv for kk, vv in v.items() if kk != "prompt"}
                          for k, v in WORKFLOWS.items()},
            "templates": {k: {"name": v["name"], "description": v["description"]}
                          for k, v in TEMPLATES.items()},
        }
        path = OUTPUT_DIR / "prompt_forge_export.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(export, f, indent=2, ensure_ascii=False)
        print(f"[FORGE] Export: {path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
