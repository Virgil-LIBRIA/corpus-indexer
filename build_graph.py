#!/usr/bin/env python3
"""
Corpus Graph — Genere un graphe interactif HTML des connexions entre fichiers du VAULT.

Les fichiers sont connectes par les concepts qu'ils partagent (via glossaire_pz).
Seuil par defaut : 5 concepts partages minimum pour creer un lien.

Usage :
    python build_graph.py                    # genere corpus_graph.html
    python build_graph.py --threshold 8      # seuil minimum de concepts partages
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
INDEX_PATH = SCRIPT_DIR / "corpus_index.json"
OUTPUT_PATH = SCRIPT_DIR / "corpus_graph.html"

# Couleurs par pilier (cohérent avec le système PZ)
PILIER_COLORS = {
    "PZ": "#FFD700",        # or
    "ETH": "#4FC3F7",       # bleu clair
    "GQ": "#AB47BC",        # violet
    "CONSCIENCE": "#66BB6A", # vert
    "OSS": "#FF7043",       # orange
    "A#": "#EF5350",        # rouge
    "PG": "#26A69A",        # teal
    "MT": "#5C6BC0",        # indigo
    "MC": "#EC407A",        # rose
    "ONR": "#8D6E63",       # brun
    "INT": "#FFA726",       # ambre
    "STR": "#78909C",       # gris-bleu
    "GLOSS": "#BDBDBD",     # gris
    "REF": "#90A4AE",       # gris clair
    "INCONNU": "#616161",   # gris fonce
}

# Niveaux d'abstraction (source : Cartographie VAULT VISION, Drive, mars 2026)
PILIER_NIVEAU = {
    "STR": 0, "GLOSS": 0,          # Niveau 0 — Meta-referentiels
    "PZ": 1, "ETH": 1, "GQ": 1,    # Niveau 1 — Ontologie
    "OSS": 2, "INT": 2,            # Niveau 2 — Processus
    "CONSCIENCE": 3, "PG": 3,      # Niveau 3 — Interface
    "A#": 4, "MT": 4,              # Niveau 4 — Applications
    "MC": 5, "ONR": 5,             # Niveau 5 — Expression
    "REF": 6, "INCONNU": 6,        # Niveau 6 — Implementation/Autre
}

# Relations inter-piliers documentees (source : Cartographie VAULT VISION)
INTER_PILIER_RELATIONS = [
    ("PZ", "ETH", "PZ = source des vibrations etheriques"),
    ("PZ", "GQ", "Zero de richesse -> Topologie chiffonnee"),
    ("PZ", "CONSCIENCE", "PZ = origine de la conscience"),
    ("PZ", "MT", "PZ = origine temporelle"),
    ("PZ", "ONR", "La Tache d'Encre = PZ narrativise"),
    ("ETH", "GQ", "Ether = structure topologique pliee"),
    ("ETH", "OSS", "Ether = substrat de l'Intelligence Idiopathique"),
    ("ETH", "INT", "Memoire Cinetique = analogie directe a l'Ether"),
    ("ETH", "CONSCIENCE", "Ether = medium de la conscience"),
    ("GQ", "A#", "Sphere Inversee = geometrie hyperbolique"),
    ("GQ", "MT", "Topologie chiffonnee = navigation temporelle"),
    ("OSS", "CONSCIENCE", "Auto-organisation = emergence consciente"),
    ("INT", "PG", "Workflow INTempts -> Transformation A->A'"),
    ("CONSCIENCE", "PG", "Conscience reflexive -> Volution"),
    ("CONSCIENCE", "MC", "Expression meta-conjuguee de la conscience"),
    ("A#", "OSS", "Diabole = miroir inverse de l'Intelligence Idiopathique"),
]

# Iles conceptuelles (source : S_glossaire_geometrie_qualitative_v5.xlsx)
ILES_CONCEPTUELLES = {
    "Ile Origine": {"pilier": "PZ", "color": "#FFD700", "concepts": ["Unimulticite", "Intrajection", "Volution"]},
    "Ile Fluidite": {"pilier": "ETH", "color": "#4FC3F7", "concepts": ["Dualite Vectorielle", "Torsion Vectorielle", "Intelligence Idiopathique"]},
    "Ile Realite Repliee": {"pilier": "GQ", "color": "#AB47BC", "concepts": ["Connexions Topologiques", "Volumes Supplementaires", "Tensegrite"]},
    "Ile Chronos": {"pilier": "MT", "color": "#5C6BC0", "concepts": ["Spheres Ubiquitaires Temporelles", "Fatalisation", "Computation Qualitative"]},
    "Ile Meta-Structure": {"pilier": "GQ", "color": "#CE93D8", "concepts": ["Nombres Hypervolumiques", "Tenseurs Dimensionnels", "Primaute de la Relation"]},
    "Ile Interconnexion": {"pilier": "STR", "color": "#78909C", "concepts": ["Teleporteur Conceptuel", "Pont Conceptuel", "Chemin de Rallongement"]},
}

# Liens geometriques speciaux (source : S_v5)
LIENS_GEOMETRIQUES = [
    ("PZ001", "EF001", "Emerge vers", ""),
    ("EF001", "UC001", "Structure de", ""),
    ("TV001", "MT001", "Mecanisme pour", ""),
    ("UC001", "MT001", "Permet", "Trou de Ver"),
    ("SUT001", "UC001", "Ancrees dans", ""),
    ("NH001", "TD001", "Depend de", "Croisement"),
    ("TD001", "NH001", "Influence", "Croisement"),
    ("TC001", "PZ001", "Connecte a", "Teleporteur"),
    ("TC001", "GQ001", "Connecte a", "Teleporteur"),
    ("PC001", "EF001", "Relie a", "Pont"),
    ("PC001", "UC001", "Relie a", "Pont"),
    ("CR001", "UM001", "Mene a via", "Rallongement"),
]

# Categories tenseur AURERABIDE (source : n-dimension.xlsx)
TENSOR_CATEGORIES = ['ONTOLOGIE', 'SECURITE', 'FLUX', 'COHERENCE', 'LINGUISTIQUE', 'PATHOLOGIE', 'META']


def build_graph_data(threshold=5):
    """Construit les donnees du graphe a partir de l'index."""
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        index = json.load(f)

    files = [f for f in index["fichiers"] if f.get("concepts_detectes")]

    # Nodes
    nodes = []
    for f in files:
        nb_concepts = f.get("nb_concepts", len(f.get("concepts_detectes", [])))
        contenu = f.get("contenu") or {}
        nodes.append({
            "id": f["chemin_relatif"],
            "name": f["nom"],
            "pilier": f["pilier"],
            "type": f["type"],
            "niveau": PILIER_NIVEAU.get(f["pilier"], 6),
            "concepts": f["concepts_detectes"],
            "nb_concepts": nb_concepts,
            "taille": f["taille_lisible"],
            "pages": contenu.get("pages_estimees", 0),
            "color": PILIER_COLORS.get(f["pilier"], "#616161"),
        })

    # Links
    links = []
    for i, a in enumerate(files):
        set_a = set(a["concepts_detectes"])
        for j, b in enumerate(files):
            if i >= j:
                continue
            shared = set_a & set(b["concepts_detectes"])
            if len(shared) >= threshold:
                links.append({
                    "source": a["chemin_relatif"],
                    "target": b["chemin_relatif"],
                    "weight": len(shared),
                    "concepts": sorted(shared),
                })

    # Stats par pilier
    pilier_stats = defaultdict(lambda: {"count": 0, "links": 0})
    for n in nodes:
        pilier_stats[n["pilier"]]["count"] += 1
    for l in links:
        src_pilier = next((n["pilier"] for n in nodes if n["id"] == l["source"]), "")
        tgt_pilier = next((n["pilier"] for n in nodes if n["id"] == l["target"]), "")
        pilier_stats[src_pilier]["links"] += 1
        pilier_stats[tgt_pilier]["links"] += 1

    return {
        "nodes": nodes,
        "links": links,
        "pilier_colors": PILIER_COLORS,
        "pilier_niveaux": PILIER_NIVEAU,
        "inter_pilier": INTER_PILIER_RELATIONS,
        "pilier_stats": dict(pilier_stats),
        "threshold": threshold,
        "iles": ILES_CONCEPTUELLES,
        "liens_geometriques": LIENS_GEOMETRIQUES,
        "tensor_categories": TENSOR_CATEGORIES,
    }


def generate_html(graph_data):
    """Genere le fichier HTML interactif."""
    nodes_json = json.dumps(graph_data["nodes"], ensure_ascii=False)
    links_json = json.dumps(graph_data["links"], ensure_ascii=False)
    colors_json = json.dumps(graph_data["pilier_colors"], ensure_ascii=False)
    niveaux_json = json.dumps(graph_data["pilier_niveaux"], ensure_ascii=False)
    inter_json = json.dumps(graph_data["inter_pilier"], ensure_ascii=False)
    iles_json = json.dumps(graph_data["iles"], ensure_ascii=False)
    liens_geo_json = json.dumps(graph_data["liens_geometriques"], ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Corpus Graph — VAULT VISION</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    background: #0a0a0f;
    color: #e0e0e0;
    font-family: 'Segoe UI', system-ui, sans-serif;
    overflow: hidden;
}}
#container {{
    display: flex;
    height: 100vh;
}}
#sidebar {{
    width: 320px;
    min-width: 320px;
    background: #12121a;
    border-right: 1px solid #2a2a3a;
    overflow-y: auto;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 16px;
}}
#graph-container {{
    flex: 1;
    position: relative;
}}
svg {{
    width: 100%;
    height: 100%;
}}
h1 {{
    font-size: 18px;
    color: #FFD700;
    border-bottom: 1px solid #2a2a3a;
    padding-bottom: 8px;
}}
h2 {{
    font-size: 14px;
    color: #aaa;
    margin-bottom: 6px;
}}
.stats {{
    font-size: 12px;
    color: #888;
    line-height: 1.6;
}}
.stats b {{
    color: #ccc;
}}
.control-group {{
    display: flex;
    flex-direction: column;
    gap: 6px;
}}
.control-group label {{
    font-size: 12px;
    color: #999;
}}
.slider-row {{
    display: flex;
    align-items: center;
    gap: 8px;
}}
.slider-row input[type="range"] {{
    flex: 1;
    accent-color: #FFD700;
}}
.slider-value {{
    font-size: 14px;
    font-weight: bold;
    color: #FFD700;
    min-width: 30px;
    text-align: right;
}}
.legend {{
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
}}
.legend-item {{
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    padding: 2px 6px;
    border-radius: 4px;
    cursor: pointer;
    transition: opacity 0.2s;
}}
.legend-item:hover {{
    opacity: 0.8;
}}
.legend-item.disabled {{
    opacity: 0.3;
}}
.legend-dot {{
    width: 10px;
    height: 10px;
    border-radius: 50%;
}}
#tooltip {{
    position: absolute;
    background: #1a1a2e;
    border: 1px solid #3a3a5a;
    border-radius: 8px;
    padding: 12px;
    font-size: 12px;
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.15s;
    max-width: 350px;
    z-index: 100;
    box-shadow: 0 4px 20px rgba(0,0,0,0.5);
}}
#tooltip h3 {{
    color: #FFD700;
    font-size: 13px;
    margin-bottom: 6px;
    word-break: break-word;
}}
#tooltip .meta {{
    color: #aaa;
    margin-bottom: 4px;
}}
#tooltip .concepts-list {{
    display: flex;
    flex-wrap: wrap;
    gap: 3px;
    margin-top: 6px;
}}
#tooltip .concept-tag {{
    background: #2a2a4a;
    padding: 1px 6px;
    border-radius: 3px;
    font-size: 10px;
    color: #ccc;
}}
#detail-panel {{
    display: none;
    background: #1a1a2e;
    border: 1px solid #3a3a5a;
    border-radius: 8px;
    padding: 12px;
    font-size: 12px;
    max-height: 300px;
    overflow-y: auto;
}}
#detail-panel.visible {{
    display: block;
}}
#detail-panel h3 {{
    color: #FFD700;
    font-size: 13px;
    margin-bottom: 8px;
}}
#detail-panel .detail-row {{
    display: flex;
    justify-content: space-between;
    padding: 2px 0;
    border-bottom: 1px solid #2a2a3a;
}}
#detail-panel .detail-label {{
    color: #888;
}}
#detail-panel .detail-value {{
    color: #ddd;
}}
.link-info {{
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid #2a2a3a;
}}
.link-info .shared-concept {{
    display: inline-block;
    background: #2a3a2a;
    color: #8f8;
    padding: 1px 5px;
    border-radius: 3px;
    font-size: 10px;
    margin: 1px;
}}
.btn {{
    padding: 6px 12px;
    background: #2a2a4a;
    border: 1px solid #3a3a5a;
    color: #ccc;
    border-radius: 4px;
    cursor: pointer;
    font-size: 11px;
}}
.btn:hover {{ background: #3a3a5a; }}
.btn-row {{ display: flex; gap: 6px; flex-wrap: wrap; }}
</style>
</head>
<body>
<div id="container">
    <div id="sidebar">
        <h1>Corpus Graph</h1>
        <div class="stats" id="stats-box"></div>

        <div class="control-group">
            <h2>Seuil de connexion</h2>
            <div class="slider-row">
                <input type="range" id="threshold" min="1" max="25" value="5">
                <span class="slider-value" id="threshold-val">5</span>
            </div>
            <label id="link-count"></label>
        </div>

        <div class="control-group">
            <h2>Taille des noeuds</h2>
            <div class="slider-row">
                <input type="range" id="node-size" min="1" max="10" value="4">
                <span class="slider-value" id="node-size-val">4</span>
            </div>
        </div>

        <div class="control-group">
            <h2>Force de repulsion</h2>
            <div class="slider-row">
                <input type="range" id="charge" min="-500" max="-10" value="-120">
                <span class="slider-value" id="charge-val">120</span>
            </div>
        </div>

        <div class="control-group">
            <h2>Piliers</h2>
            <div class="legend" id="legend"></div>
        </div>

        <div class="btn-row">
            <button class="btn" onclick="resetZoom()">Reset zoom</button>
            <button class="btn" onclick="toggleLabels()">Labels</button>
            <button class="btn" onclick="freezeGraph()">Figer</button>
            <button class="btn" id="btn-archi" onclick="toggleArchitecture()">Architecture</button>
        </div>

        <div id="detail-panel"></div>
    </div>
    <div id="graph-container">
        <div id="tooltip"></div>
    </div>
</div>

<script src="https://d3js.org/d3.v7.min.js"></script>
<script>
// --- Data ---
const allNodes = {nodes_json};
const allLinks = {links_json};
const pilierColors = {colors_json};
const pilierNiveaux = {niveaux_json};
const interPilier = {inter_json};
const iles = {iles_json};
const liensGeo = {liens_geo_json};
const niveauLabels = {{0:"Meta-referentiel",1:"Ontologie",2:"Processus",3:"Interface",4:"Applications",5:"Expression",6:"Implementation"}};

let currentThreshold = 5;
let showLabels = false;
let frozen = false;
let disabledPiliers = new Set();
let simulation, svg, g, linkElements, nodeElements, labelElements;

// --- Init ---
function init() {{
    const container = document.getElementById('graph-container');
    const width = container.clientWidth;
    const height = container.clientHeight;

    svg = d3.select('#graph-container')
        .append('svg')
        .attr('width', width)
        .attr('height', height);

    g = svg.append('g');

    // Zoom
    const zoom = d3.zoom()
        .scaleExtent([0.1, 8])
        .on('zoom', (e) => g.attr('transform', e.transform));
    svg.call(zoom);
    window._zoom = zoom;

    // Links layer
    g.append('g').attr('class', 'links');
    // Nodes layer
    g.append('g').attr('class', 'nodes');
    // Labels layer
    g.append('g').attr('class', 'labels');

    // Stats
    updateStats();

    // Legend
    buildLegend();

    // Controls
    document.getElementById('threshold').addEventListener('input', (e) => {{
        currentThreshold = +e.target.value;
        document.getElementById('threshold-val').textContent = currentThreshold;
        updateGraph();
    }});
    document.getElementById('node-size').addEventListener('input', (e) => {{
        const val = +e.target.value;
        document.getElementById('node-size-val').textContent = val;
        if (nodeElements) {{
            nodeElements.attr('r', d => Math.max(val, Math.sqrt(d.nb_concepts) * val / 2));
        }}
    }});
    document.getElementById('charge').addEventListener('input', (e) => {{
        const val = +e.target.value;
        document.getElementById('charge-val').textContent = Math.abs(val);
        if (simulation) {{
            simulation.force('charge', d3.forceManyBody().strength(val));
            simulation.alpha(0.3).restart();
        }}
    }});

    updateGraph();
}}

function updateStats() {{
    const box = document.getElementById('stats-box');
    const niveauCounts = {{}};
    allNodes.forEach(n => {{
        const niv = n.niveau ?? 6;
        niveauCounts[niv] = (niveauCounts[niv] || 0) + 1;
    }});
    let nivHtml = Object.entries(niveauCounts).sort((a,b)=>a[0]-b[0])
        .map(([k,v]) => `N${{k}} ${{niveauLabels[k]||'?'}}: <b>${{v}}</b>`).join('<br>');
    const ilesHtml = Object.entries(iles).map(([name, info]) =>
        `<span style="color:${{info.color}}">\u25CF</span> ${{name}} (${{info.concepts.length}})`
    ).join('<br>');
    box.innerHTML = `
        <b>${{allNodes.length}}</b> fichiers avec concepts<br>
        <b>${{allLinks.length}}</b> liens totaux (seuil 5)<br>
        <b>66</b> concepts (glossaire + Excel)<br>
        <b>${{interPilier.length}}</b> relations inter-piliers<br>
        <b>${{liensGeo.length}}</b> liens geometriques<br>
        <hr style="border-color:#333;margin:6px 0">
        <b>Architecture (6 niveaux)</b><br>
        <span style="font-size:11px">${{nivHtml}}</span>
        <hr style="border-color:#333;margin:6px 0">
        <b>Iles conceptuelles (v5)</b><br>
        <span style="font-size:11px">${{ilesHtml}}</span>
    `;
}}

function buildLegend() {{
    const legend = document.getElementById('legend');
    const pilierCounts = {{}};
    allNodes.forEach(n => {{
        pilierCounts[n.pilier] = (pilierCounts[n.pilier] || 0) + 1;
    }});
    Object.entries(pilierCounts)
        .sort((a, b) => b[1] - a[1])
        .forEach(([pilier, count]) => {{
            const item = document.createElement('div');
            item.className = 'legend-item';
            item.innerHTML = `<div class="legend-dot" style="background:${{pilierColors[pilier] || '#616161'}}"></div>${{pilier}} (${{count}})`;
            item.addEventListener('click', () => {{
                if (disabledPiliers.has(pilier)) {{
                    disabledPiliers.delete(pilier);
                    item.classList.remove('disabled');
                }} else {{
                    disabledPiliers.add(pilier);
                    item.classList.add('disabled');
                }}
                updateGraph();
            }});
            legend.appendChild(item);
        }});
}}

function getFilteredData() {{
    const nodes = allNodes.filter(n => !disabledPiliers.has(n.pilier));
    const nodeIds = new Set(nodes.map(n => n.id));
    const links = allLinks.filter(l =>
        l.weight >= currentThreshold &&
        nodeIds.has(l.source?.id || l.source) &&
        nodeIds.has(l.target?.id || l.target)
    );
    // Only keep nodes that have at least one link
    const linkedIds = new Set();
    links.forEach(l => {{
        linkedIds.add(l.source?.id || l.source);
        linkedIds.add(l.target?.id || l.target);
    }});
    const filteredNodes = nodes.filter(n => linkedIds.has(n.id));
    return {{ nodes: filteredNodes, links }};
}}

function updateGraph() {{
    const {{ nodes, links }} = getFilteredData();
    const sizeVal = +document.getElementById('node-size').value;
    const chargeVal = +document.getElementById('charge').value;

    document.getElementById('link-count').textContent =
        `${{nodes.length}} noeuds, ${{links.length}} liens`;

    // Stop previous simulation
    if (simulation) simulation.stop();

    const container = document.getElementById('graph-container');
    const width = container.clientWidth;
    const height = container.clientHeight;

    // Links
    const linkG = g.select('.links');
    linkElements = linkG.selectAll('line').data(links, d => `${{d.source?.id||d.source}}-${{d.target?.id||d.target}}`);
    linkElements.exit().remove();
    const linkEnter = linkElements.enter().append('line');
    linkElements = linkEnter.merge(linkElements)
        .attr('stroke', '#ffffff')
        .attr('stroke-opacity', d => Math.min(0.6, d.weight / 30))
        .attr('stroke-width', d => Math.max(0.5, d.weight / 10));

    // Nodes
    const nodeG = g.select('.nodes');
    nodeElements = nodeG.selectAll('circle').data(nodes, d => d.id);
    nodeElements.exit().remove();
    const nodeEnter = nodeElements.enter().append('circle');
    nodeElements = nodeEnter.merge(nodeElements)
        .attr('r', d => Math.max(sizeVal, Math.sqrt(d.nb_concepts) * sizeVal / 2))
        .attr('fill', d => d.color)
        .attr('stroke', '#fff')
        .attr('stroke-width', 0.5)
        .attr('opacity', 0.85)
        .style('cursor', 'pointer')
        .on('mouseover', showTooltip)
        .on('mouseout', hideTooltip)
        .on('click', showDetail)
        .call(d3.drag()
            .on('start', dragStart)
            .on('drag', dragging)
            .on('end', dragEnd));

    // Labels
    const labelG = g.select('.labels');
    labelElements = labelG.selectAll('text').data(nodes, d => d.id);
    labelElements.exit().remove();
    const labelEnter = labelElements.enter().append('text');
    labelElements = labelEnter.merge(labelElements)
        .text(d => d.name.replace(/\\.[^.]+$/, '').substring(0, 25))
        .attr('font-size', '8px')
        .attr('fill', '#888')
        .attr('dx', 8)
        .attr('dy', 3)
        .attr('display', showLabels ? 'block' : 'none');

    // Simulation
    simulation = d3.forceSimulation(nodes)
        .force('link', d3.forceLink(links).id(d => d.id).distance(d => 100 - d.weight * 2))
        .force('charge', d3.forceManyBody().strength(chargeVal))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(d => Math.sqrt(d.nb_concepts) * sizeVal / 2 + 2))
        .on('tick', ticked);

    if (frozen) simulation.stop();
}}

function ticked() {{
    linkElements
        .attr('x1', d => d.source.x)
        .attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x)
        .attr('y2', d => d.target.y);
    nodeElements
        .attr('cx', d => d.x)
        .attr('cy', d => d.y);
    labelElements
        .attr('x', d => d.x)
        .attr('y', d => d.y);
}}

// --- Interactions ---
function showTooltip(event, d) {{
    const tooltip = document.getElementById('tooltip');
    const concepts = d.concepts.map(c => `<span class="concept-tag">${{c}}</span>`).join('');
    tooltip.innerHTML = `
        <h3>${{d.name}}</h3>
        <div class="meta">${{d.pilier}} (N${{d.niveau}} ${{niveauLabels[d.niveau]||''}}) | ${{d.type}} | ${{d.taille}} | ${{d.pages}} pages</div>
        <div class="meta">${{d.nb_concepts}} concepts</div>
        <div class="concepts-list">${{concepts}}</div>
    `;
    tooltip.style.opacity = 1;
    tooltip.style.left = (event.clientX - 320 + 15) + 'px';
    tooltip.style.top = (event.clientY + 15) + 'px';

    // Highlight connected
    const connectedIds = new Set();
    allLinks.forEach(l => {{
        const sid = l.source?.id || l.source;
        const tid = l.target?.id || l.target;
        if (sid === d.id) connectedIds.add(tid);
        if (tid === d.id) connectedIds.add(sid);
    }});
    nodeElements.attr('opacity', n => n.id === d.id || connectedIds.has(n.id) ? 1 : 0.15);
    linkElements.attr('stroke-opacity', l => {{
        const sid = l.source?.id || l.source;
        const tid = l.target?.id || l.target;
        return (sid === d.id || tid === d.id) ? 0.8 : 0.03;
    }});
}}

function hideTooltip() {{
    document.getElementById('tooltip').style.opacity = 0;
    nodeElements.attr('opacity', 0.85);
    linkElements.attr('stroke-opacity', d => Math.min(0.6, d.weight / 30));
}}

function showDetail(event, d) {{
    const panel = document.getElementById('detail-panel');
    // Find connected files
    const connections = [];
    allLinks.forEach(l => {{
        const sid = l.source?.id || l.source;
        const tid = l.target?.id || l.target;
        if (sid === d.id) connections.push({{ file: tid, weight: l.weight, concepts: l.concepts }});
        if (tid === d.id) connections.push({{ file: sid, weight: l.weight, concepts: l.concepts }});
    }});
    connections.sort((a, b) => b.weight - a.weight);

    let html = `<h3>${{d.name}}</h3>`;
    html += `<div class="detail-row"><span class="detail-label">Pilier</span><span class="detail-value">${{d.pilier}}</span></div>`;
    html += `<div class="detail-row"><span class="detail-label">Type</span><span class="detail-value">${{d.type}}</span></div>`;
    html += `<div class="detail-row"><span class="detail-label">Taille</span><span class="detail-value">${{d.taille}}</span></div>`;
    html += `<div class="detail-row"><span class="detail-label">Pages</span><span class="detail-value">${{d.pages}}</span></div>`;
    html += `<div class="detail-row"><span class="detail-label">Concepts</span><span class="detail-value">${{d.nb_concepts}}</span></div>`;
    html += `<div class="detail-row"><span class="detail-label">Connexions</span><span class="detail-value">${{connections.length}}</span></div>`;

    if (connections.length > 0) {{
        html += `<div class="link-info"><b>Top connexions :</b><br>`;
        connections.slice(0, 8).forEach(c => {{
            const fname = c.file.split('\\\\').pop().split('/').pop();
            const shared = c.concepts.map(x => `<span class="shared-concept">${{x}}</span>`).join(' ');
            html += `<div style="margin:4px 0"><b>${{fname}}</b> (${{c.weight}} concepts)<br>${{shared}}</div>`;
        }});
        html += `</div>`;
    }}

    panel.innerHTML = html;
    panel.className = 'visible';
}}

function dragStart(event, d) {{
    if (!event.active && simulation) simulation.alphaTarget(0.3).restart();
    d.fx = d.x;
    d.fy = d.y;
}}
function dragging(event, d) {{
    d.fx = event.x;
    d.fy = event.y;
}}
function dragEnd(event, d) {{
    if (!event.active && simulation) simulation.alphaTarget(0);
    d.fx = null;
    d.fy = null;
}}

function resetZoom() {{
    const container = document.getElementById('graph-container');
    svg.transition().duration(500).call(
        window._zoom.transform,
        d3.zoomIdentity.translate(container.clientWidth/2, container.clientHeight/2).scale(0.8).translate(-container.clientWidth/2, -container.clientHeight/2)
    );
}}

function toggleLabels() {{
    showLabels = !showLabels;
    if (labelElements) labelElements.attr('display', showLabels ? 'block' : 'none');
}}

function freezeGraph() {{
    frozen = !frozen;
    if (frozen) {{
        simulation.stop();
    }} else {{
        simulation.alpha(0.3).restart();
    }}
}}

let archiMode = false;
function toggleArchitecture() {{
    archiMode = !archiMode;
    const btn = document.getElementById('btn-archi');
    btn.style.background = archiMode ? '#FFD700' : '#2a2a4a';
    btn.style.color = archiMode ? '#000' : '#ccc';

    if (archiMode) {{
        // Arrange par niveaux (Y) avec spread horizontal (X)
        const container = document.getElementById('graph-container');
        const width = container.clientWidth;
        const height = container.clientHeight;
        const niveaux = {{}};
        nodeElements.each(function(d) {{
            const niv = d.niveau ?? 6;
            if (!niveaux[niv]) niveaux[niv] = [];
            niveaux[niv].push(d);
        }});
        const nivKeys = Object.keys(niveaux).sort((a,b) => a - b);
        const nivCount = nivKeys.length;
        const yStep = height / (nivCount + 1);

        nivKeys.forEach((niv, yi) => {{
            const nodes = niveaux[niv];
            const xStep = width / (nodes.length + 1);
            nodes.forEach((d, xi) => {{
                d.fx = xStep * (xi + 1);
                d.fy = yStep * (yi + 1);
            }});
        }});
        simulation.alpha(0.3).restart();
    }} else {{
        // Release all fixed positions
        nodeElements.each(function(d) {{
            d.fx = null;
            d.fy = null;
        }});
        simulation.alpha(0.5).restart();
    }}
}}

// --- Start ---
init();
</script>
</body>
</html>"""

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Graphe genere : {OUTPUT_PATH}")
    print(f"  {len(graph_data['nodes'])} noeuds")
    print(f"  {len(graph_data['links'])} liens (seuil >= {graph_data['threshold']})")


if __name__ == "__main__":
    threshold = 5
    for i, arg in enumerate(sys.argv[1:]):
        if arg == "--threshold" and i + 1 < len(sys.argv[1:]):
            threshold = int(sys.argv[i + 2])

    data = build_graph_data(threshold)
    generate_html(data)
