#!/usr/bin/env python3
"""
build_hub.py — Genere hub_pz.html avec les donnees embarquees.
Charge corpus_index.json, glossaire_pz.json, _excel_data.json
et injecte le tout dans un HTML standalone.

Usage:
    python build_hub.py
"""

import json
from pathlib import Path

HERE = Path(__file__).parent
CORPUS_PATH = HERE / "corpus_index.json"
GLOSSAIRE_PATH = HERE.parent / "glossaire_pz" / "glossaire_pz.json"
TENSOR_PATH = HERE / "_excel_data.json"
OUTPUT_PATH = HERE / "hub_pz.html"


def load_data():
    with open(CORPUS_PATH, encoding="utf-8") as f:
        corpus = json.load(f)
    with open(GLOSSAIRE_PATH, encoding="utf-8") as f:
        glossaire = json.load(f)
    with open(TENSOR_PATH, encoding="utf-8") as f:
        tensor = json.load(f)

    # Alleger corpus (pas besoin de la liste de fichiers)
    corpus_light = {
        "stats": corpus["stats"],
        "version": corpus.get("version", "1.0.0"),
        "date_scan": corpus.get("date_scan", ""),
    }
    glossaire_light = {
        "version": glossaire["version"],
        "termes": glossaire["termes"],
    }
    return corpus_light, glossaire_light, tensor


def build_html(corpus, glossaire, tensor):
    corpus_json = json.dumps(corpus, ensure_ascii=False, separators=(",", ":"))
    glossaire_json = json.dumps(glossaire, ensure_ascii=False, separators=(",", ":"))
    tensor_json = json.dumps(tensor, ensure_ascii=False, separators=(",", ":"))

    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Hub PZ — Tableau de Bord</title>
<style>
:root {{
  --bg: #0a0a0f;
  --surface: #12121a;
  --surface2: #1a1a28;
  --border: #2a2a3a;
  --text: #e0e0e8;
  --text2: #8888a0;
  --accent: #6c5ce7;
  --accent2: #a29bfe;
  --green: #00b894;
  --orange: #fdcb6e;
  --red: #e17055;
  --cyan: #00cec9;
  --pink: #fd79a8;
}}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  font-family: 'Segoe UI', system-ui, sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height: 100vh;
}}
.header {{
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 32px;
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}}
.header h1 {{ font-size: 1.6em; font-weight: 300; letter-spacing: 4px; text-transform: uppercase; }}
.header h1 span {{ color: var(--accent2); font-weight: 600; }}
.header-right {{ display: flex; gap: 16px; align-items: center; }}
.header-right .status {{ display: flex; gap: 6px; align-items: center; font-size: 0.85em; color: var(--text2); }}
.header-right .dot {{ width:8px; height:8px; border-radius:50%; background:var(--green); }}
.nav-btn {{
  padding: 8px 16px; background: var(--surface2); border: 1px solid var(--border);
  color: var(--text); border-radius: 6px; cursor: pointer; font-size: 0.85em; transition: all 0.2s;
}}
.nav-btn:hover {{ border-color: var(--accent); color: var(--accent2); }}

.stats-row {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 16px; padding: 24px 32px 0; max-width: 1600px; margin: 0 auto;
}}
.stat-box {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 10px; padding: 16px 20px; text-align: center;
}}
.stat-box .value {{ font-size: 2em; font-weight: 700; color: var(--accent2); line-height: 1.1; }}
.stat-box .label {{ font-size: 0.78em; color: var(--text2); text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }}

.dashboard {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 20px; padding: 24px 32px; max-width: 1600px; margin: 0 auto;
}}
.card {{
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 12px; overflow: hidden; transition: border-color 0.2s;
}}
.card:hover {{ border-color: var(--accent); }}
.card-header {{
  display: flex; align-items: center; justify-content: space-between;
  padding: 16px 20px; border-bottom: 1px solid var(--border);
  font-size: 0.9em; font-weight: 600; text-transform: uppercase; letter-spacing: 1.5px; color: var(--text2);
}}
.card-header .badge {{
  background: var(--accent); color: #fff; font-size: 0.75em;
  padding: 2px 8px; border-radius: 10px; font-weight: 600;
}}
.card-body {{ padding: 20px; }}

.bar-chart {{ display: flex; flex-direction: column; gap: 8px; }}
.bar-row {{ display: flex; align-items: center; gap: 10px; }}
.bar-label {{ width: 100px; font-size: 0.82em; color: var(--text2); text-align: right; white-space: nowrap; }}
.bar-track {{ flex: 1; height: 22px; background: var(--surface2); border-radius: 4px; overflow: hidden; }}
.bar-fill {{
  height: 100%; border-radius: 4px; transition: width 0.6s ease;
  display: flex; align-items: center; padding-left: 8px;
  font-size: 0.75em; font-weight: 600; color: rgba(255,255,255,0.9); min-width: 28px;
}}

.donut-container {{ display: flex; align-items: center; gap: 20px; }}
.donut-svg {{ width: 140px; height: 140px; }}
.donut-legend {{ display: flex; flex-direction: column; gap: 4px; flex: 1; }}
.donut-legend-item {{ display: flex; align-items: center; gap: 8px; font-size: 0.82em; }}
.donut-legend-item .swatch {{ width:12px; height:12px; border-radius:3px; flex-shrink:0; }}

.tag {{
  display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.78em; font-weight: 500;
}}
.tag-ontologie {{ background: rgba(108,92,231,0.2); color: var(--accent2); }}
.tag-securite {{ background: rgba(231,76,60,0.2); color: #e74c3c; }}
.tag-flux {{ background: rgba(0,206,201,0.2); color: var(--cyan); }}
.tag-coherence {{ background: rgba(0,184,148,0.2); color: var(--green); }}
.tag-pathologie {{ background: rgba(225,112,85,0.2); color: var(--red); }}
.tag-linguistique {{ background: rgba(253,203,110,0.2); color: var(--orange); }}
.tag-meta {{ background: rgba(253,121,168,0.2); color: var(--pink); }}

.health-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
.health-item {{
  padding: 12px; background: var(--surface2); border-radius: 8px;
  display: flex; flex-direction: column; gap: 4px;
}}
.health-item .h-label {{ font-size: 0.78em; color: var(--text2); text-transform: uppercase; }}
.health-item .h-value {{ font-size: 1.2em; font-weight: 600; }}
.h-good {{ color: var(--green); }}
.h-warn {{ color: var(--orange); }}
.h-bad {{ color: var(--red); }}

.islands-grid {{ display: flex; flex-wrap: wrap; gap: 10px; }}
.island-card {{
  flex: 1 1 140px; padding: 12px; background: var(--surface2);
  border-radius: 8px; border-left: 3px solid var(--accent); text-align: center;
}}
.island-card .island-name {{ font-size: 0.85em; font-weight: 600; margin-bottom: 4px; }}
.island-card .island-concepts {{ font-size: 0.75em; color: var(--text2); }}

.actions {{ display: flex; flex-wrap: wrap; gap: 10px; }}
.action-btn {{
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; background: var(--surface2); border: 1px solid var(--border);
  border-radius: 8px; color: var(--text); text-decoration: none;
  font-size: 0.85em; cursor: pointer; transition: all 0.2s;
}}
.action-btn:hover {{ border-color: var(--accent); color: var(--accent2); transform: translateY(-1px); }}

.scrollable {{ max-height: 280px; overflow-y: auto; }}
.scrollable::-webkit-scrollbar {{ width: 6px; }}
.scrollable::-webkit-scrollbar-track {{ background: var(--surface2); }}
.scrollable::-webkit-scrollbar-thumb {{ background: var(--border); border-radius: 3px; }}
</style>
</head>
<body>
<div class="header">
  <h1><span>Hub</span> Point Zero</h1>
  <div class="header-right">
    <div class="status"><div class="dot"></div> <span id="date-display"></span></div>
    <button class="nav-btn" onclick="window.open('corpus_graph.html','_blank')">Graphe</button>
  </div>
</div>
<div class="stats-row" id="stats-row"></div>
<div class="dashboard" id="dashboard"></div>

<script>
const CORPUS = {corpus_json};
const GLOSSAIRE = {glossaire_json};
const TENSOR = {tensor_json};

const PC = {{
  PZ:'#e74c3c', ETH:'#3498db', GQ:'#2ecc71', CONSCIENCE:'#9b59b6',
  OSS:'#f39c12', STR:'#1abc9c', 'A#':'#e67e22', GLOSS:'#95a5a6',
  REF:'#7f8c8d', INCONNU:'#636e72', MC:'#fd79a8', MT:'#00cec9',
  PG:'#dfe6e9', INT:'#ffeaa7', ONR:'#fab1a0'
}};

document.getElementById('date-display').textContent = new Date().toLocaleDateString('fr-FR',{{
  weekday:'long', day:'numeric', month:'long', year:'numeric'
}});

// Stats row
(function() {{
  const s = CORPUS.stats;
  const g = GLOSSAIRE.termes.length;
  const t = TENSOR.tensor ? TENSOR.tensor.length : 0;
  const pages = Math.round(s.total_pages_estimees);
  const mots = Math.round(s.total_mots / 1000);
  const doublons = s.doublons_hash + s.doublons_nom_similaire;
  const stats = [
    {{ v: s.total_fichiers, l: 'Fichiers' }},
    {{ v: pages.toLocaleString('fr'), l: 'Pages' }},
    {{ v: mots + 'K', l: 'Mots' }},
    {{ v: Object.keys(s.par_pilier).length, l: 'Piliers' }},
    {{ v: g, l: 'Concepts' }},
    {{ v: t, l: 'Tenseur' }},
    {{ v: doublons, l: 'Doublons' }},
  ];
  document.getElementById('stats-row').innerHTML = stats.map(s =>
    '<div class="stat-box"><div class="value">'+s.v+'</div><div class="label">'+s.l+'</div></div>'
  ).join('');
}})();

// Dashboard
(function() {{
  const d = document.getElementById('dashboard');
  const s = CORPUS.stats;
  const termes = GLOSSAIRE.termes;
  const tensor = TENSOR.tensor || [];
  const concepts_t = TENSOR.concepts || [];

  // --- Card: Piliers (donut) ---
  const piliers = s.par_pilier;
  const totalP = Object.values(piliers).reduce((a,b) => a+b, 0);
  const sortedP = Object.entries(piliers).sort((a,b) => b[1] - a[1]);

  d.innerHTML += '<div class="card"><div class="card-header">Piliers <span class="badge">'+Object.keys(piliers).length+'</span></div><div class="card-body"><div class="donut-container"><svg class="donut-svg" id="donut-svg" viewBox="0 0 140 140"></svg><div class="donut-legend">' +
    sortedP.map(function(e) {{ return '<div class="donut-legend-item"><div class="swatch" style="background:'+(PC[e[0]]||'#666')+'"></div><span>'+e[0]+'</span><span style="margin-left:auto;color:var(--text2)">'+e[1]+' ('+Math.round(e[1]/totalP*100)+'%)</span></div>'; }}).join('') +
    '</div></div></div></div>';

  // --- Card: Types ---
  const types = s.par_type;
  const sortedT = Object.entries(types).sort((a,b) => b[1] - a[1]);
  const maxT = sortedT[0][1];
  const tc = {{corpus:'#6c5ce7', document:'#3498db', synthese:'#2ecc71', concept:'#e74c3c', export:'#f39c12', outil:'#00cec9', ebauche:'#fd79a8', archive:'#95a5a6', image:'#dfe6e9', dialogue:'#fdcb6e', reference:'#7f8c8d'}};

  d.innerHTML += '<div class="card"><div class="card-header">Types de fichiers <span class="badge">'+Object.values(types).reduce((a,b)=>a+b,0)+'</span></div><div class="card-body"><div class="bar-chart">' +
    sortedT.map(function(e) {{ return '<div class="bar-row"><div class="bar-label">'+e[0]+'</div><div class="bar-track"><div class="bar-fill" style="width:'+(e[1]/maxT*100)+'%;background:'+(tc[e[0]]||'#666')+'">'+e[1]+'</div></div></div>'; }}).join('') +
    '</div></div></div>';

  // --- Card: Glossaire ---
  const byPilier = {{}};
  termes.forEach(function(t) {{ byPilier[t.pilier] = (byPilier[t.pilier]||0) + 1; }});
  const totalRel = termes.reduce(function(s,t) {{ return s + (t.relations||[]).length; }}, 0);
  const withTensor = termes.filter(function(t) {{ return t.tensor; }}).length;
  const withProps = termes.filter(function(t) {{ return t.proprietes && Object.keys(t.proprietes).length > 0; }}).length;
  const sortedGP = Object.entries(byPilier).sort((a,b) => b[1] - a[1]);

  d.innerHTML += '<div class="card"><div class="card-header">Glossaire PZ <span class="badge">v'+GLOSSAIRE.version+'</span></div><div class="card-body">' +
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px">' +
    '<div class="health-item"><div class="h-label">Termes</div><div class="h-value" style="color:var(--accent2)">'+termes.length+'</div></div>' +
    '<div class="health-item"><div class="h-label">Relations</div><div class="h-value" style="color:var(--cyan)">'+totalRel+'</div></div>' +
    '<div class="health-item"><div class="h-label">Avec tenseur</div><div class="h-value" style="color:var(--green)">'+withTensor+'</div></div>' +
    '<div class="health-item"><div class="h-label">Props geo</div><div class="h-value" style="color:var(--orange)">'+withProps+'</div></div></div>' +
    '<div class="bar-chart">' + sortedGP.slice(0,6).map(function(e) {{ return '<div class="bar-row"><div class="bar-label">'+e[0]+'</div><div class="bar-track"><div class="bar-fill" style="width:'+(e[1]/sortedGP[0][1]*100)+'%;background:'+(PC[e[0]]||'#666')+'">'+e[1]+'</div></div></div>'; }}).join('') +
    '</div></div></div>';

  // --- Card: Tenseur AURERABIDE ---
  const byCat = {{}};
  concepts_t.forEach(function(c) {{ byCat[c.category] = (byCat[c.category]||0) + 1; }});
  const pathos = tensor.filter(function(t) {{ return t.dimension_f > 0; }});
  const hardRules = tensor.filter(function(t) {{ return t.security === 1.0 && t.coherence === 1.0; }});
  const forbidden = tensor.filter(function(t) {{ return t.security === 0.0; }});
  const avg = function(key) {{ return (tensor.reduce(function(s,t) {{ return s + t[key]; }}, 0) / tensor.length).toFixed(2); }};

  d.innerHTML += '<div class="card"><div class="card-header">Tenseur AURERABIDE <span class="badge">'+tensor.length+' concepts</span></div><div class="card-body">' +
    '<div style="display:flex;gap:16px;align-items:flex-start"><svg id="radar-svg" viewBox="0 0 200 200" style="width:180px;height:180px;flex-shrink:0"></svg>' +
    '<div style="flex:1"><div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--text2)">Security</span><span>'+avg('security')+'</span></div>' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--text2)">Coherence</span><span>'+avg('coherence')+'</span></div>' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--text2)">Resonance</span><span>'+avg('resonance')+'</span></div>' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--text2)">Saturation</span><span>'+avg('saturation')+'</span></div>' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--text2)">Dimension F</span><span>'+avg('dimension_f')+'</span></div>' +
    '<div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border)">' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--green)">Hard Rules</span><span>'+hardRules.length+'</span></div>' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--red)">Pathologies</span><span>'+pathos.length+'</span></div>' +
    '<div style="display:flex;justify-content:space-between;padding:3px 0;font-size:0.82em"><span style="color:var(--orange)">Interdits</span><span>'+forbidden.length+'</span></div>' +
    '</div></div></div>' +
    '<div style="margin-top:16px;display:flex;flex-wrap:wrap;gap:6px">' +
    Object.entries(byCat).sort((a,b)=>b[1]-a[1]).map(function(e) {{ return '<span class="tag tag-'+e[0].toLowerCase()+'">'+e[0]+' ('+e[1]+')</span>'; }}).join('') +
    '</div></div></div>';

  // --- Card: Sante ---
  const dH = s.doublons_hash;
  const dN = s.doublons_nom_similaire;
  const totalSize = (s.total_taille / (1024*1024)).toFixed(0);
  const avgSize = (s.total_taille / s.total_fichiers / 1024).toFixed(0);
  const couv = s.concepts_couverture || {{}};
  const couverts = Object.keys(couv).length;
  const couvPct = Math.round(couverts / termes.length * 100);
  const hc = function(v) {{ return v > 75 ? 'h-good' : v > 40 ? 'h-warn' : 'h-bad'; }};

  d.innerHTML += '<div class="card"><div class="card-header">Sante du corpus</div><div class="card-body"><div class="health-grid">' +
    '<div class="health-item"><div class="h-label">Taille totale</div><div class="h-value">'+totalSize+' Mo</div></div>' +
    '<div class="health-item"><div class="h-label">Taille moyenne</div><div class="h-value">'+avgSize+' Ko</div></div>' +
    '<div class="health-item"><div class="h-label">Doublons exacts</div><div class="h-value '+(dH>5?'h-bad':dH>0?'h-warn':'h-good')+'">'+dH+'</div></div>' +
    '<div class="health-item"><div class="h-label">Noms similaires</div><div class="h-value '+(dN>20?'h-bad':dN>10?'h-warn':'h-good')+'">'+dN+'</div></div>' +
    '<div class="health-item"><div class="h-label">Couverture glossaire</div><div class="h-value '+hc(couvPct)+'">'+couvPct+'%</div></div>' +
    '<div class="health-item"><div class="h-label">Fichiers indexes</div><div class="h-value h-good">'+s.fichiers_avec_contenu+'/'+s.total_fichiers+'</div></div>' +
    '</div></div></div>';

  // --- Card: Iles ---
  const islands = {{}};
  termes.forEach(function(t) {{ if (t.ile) {{ if (!islands[t.ile]) islands[t.ile] = []; islands[t.ile].push(t.terme); }} }});
  const iColors = {{'Ile Origine':'#e74c3c','Ile Fluidite':'#3498db','Ile Realite Repliee':'#2ecc71','Ile Chronos':'#00cec9','Ile Meta-Structure':'#9b59b6','Ile Interconnexion':'#fd79a8'}};

  if (Object.keys(islands).length > 0) {{
    d.innerHTML += '<div class="card"><div class="card-header">Iles conceptuelles <span class="badge">'+Object.keys(islands).length+'</span></div><div class="card-body"><div class="islands-grid">' +
      Object.entries(islands).map(function(e) {{ return '<div class="island-card" style="border-left-color:'+(iColors[e[0]]||'var(--accent)')+'"><div class="island-name">'+e[0]+'</div><div class="island-concepts">'+e[1].slice(0,3).join(', ')+(e[1].length>3?'...':'')+'</div></div>'; }}).join('') +
      '</div></div></div>';
  }}

  // --- Card: Top concepts ---
  const sortedC = Object.entries(couv).sort((a,b) => b[1] - a[1]).slice(0, 15);
  const maxC = sortedC[0] ? sortedC[0][1] : 1;
  const termMap = {{}};
  termes.forEach(function(t) {{ termMap[t.id] = t; }});

  d.innerHTML += '<div class="card"><div class="card-header">Top concepts <span class="badge">par nb fichiers</span></div><div class="card-body scrollable"><div class="bar-chart">' +
    sortedC.map(function(e) {{
      const t = termMap[e[0]];
      const color = t ? PC[t.pilier] || '#666' : '#666';
      const label = t ? t.terme : e[0];
      const short = label.length > 20 ? label.slice(0,18)+'..' : label;
      return '<div class="bar-row"><div class="bar-label" title="'+label+'">'+short+'</div><div class="bar-track"><div class="bar-fill" style="width:'+(e[1]/maxC*100)+'%;background:'+color+'">'+e[1]+'</div></div></div>';
    }}).join('') +
    '</div></div></div>';

  // --- Card: Actions ---
  d.innerHTML += '<div class="card"><div class="card-header">Actions rapides</div><div class="card-body"><div class="actions">' +
    '<a class="action-btn" href="corpus_graph.html" target="_blank"><span style="font-size:1.2em">&#9673;</span> Graphe interactif</a>' +
    '<div class="action-btn" onclick="cc(\\'python corpus_indexer.py stats\\')"><span style="font-size:1.2em">&#9654;</span> corpus stats</div>' +
    '<div class="action-btn" onclick="cc(\\'python corpus_indexer.py doublons\\')"><span style="font-size:1.2em">&#9888;</span> doublons</div>' +
    '<div class="action-btn" onclick="cc(\\'python cleanup.py preview\\')"><span style="font-size:1.2em">&#9851;</span> cleanup</div>' +
    '<div class="action-btn" onclick="cc(\\'python n_dimension.py pathologies\\')"><span style="font-size:1.2em">&#9763;</span> pathologies</div>' +
    '<div class="action-btn" onclick="cc(\\'python glossaire_pz.py stats\\')"><span style="font-size:1.2em">&#9733;</span> glossaire</div>' +
    '<div class="action-btn" onclick="cc(\\'python n_dimension.py rules\\')"><span style="font-size:1.2em">&#9881;</span> AURERABIDE</div>' +
    '<div class="action-btn" onclick="cc(\\'PYTHONIOENCODING=utf-8 python build_index.py\\')"><span style="font-size:1.2em">&#8635;</span> re-indexer</div>' +
    '</div><div id="copy-msg" style="margin-top:10px;font-size:0.8em;color:var(--green);opacity:0;transition:opacity 0.3s"></div></div></div>';

  // --- SVG: Donut ---
  setTimeout(function() {{
    const svg = document.getElementById('donut-svg');
    const cx=70, cy=70, r=55, sw=18;
    let angle = -90;
    let html = '';
    sortedP.forEach(function(e) {{
      const pct = e[1] / totalP;
      const a1 = angle * Math.PI / 180;
      angle += pct * 360;
      const a2 = angle * Math.PI / 180;
      const large = pct > 0.5 ? 1 : 0;
      html += '<path d="M'+(cx+r*Math.cos(a1))+','+(cy+r*Math.sin(a1))+' A'+r+','+r+' 0 '+large+',1 '+(cx+r*Math.cos(a2))+','+(cy+r*Math.sin(a2))+'" fill="none" stroke="'+(PC[e[0]]||'#666')+'" stroke-width="'+sw+'" opacity="0.85"/>';
    }});
    html += '<text x="'+cx+'" y="'+(cy-4)+'" text-anchor="middle" fill="var(--text)" font-size="22" font-weight="700">'+totalP+'</text>';
    html += '<text x="'+cx+'" y="'+(cy+14)+'" text-anchor="middle" fill="var(--text2)" font-size="10">fichiers</text>';
    svg.innerHTML = html;

    // Radar
    const rsvg = document.getElementById('radar-svg');
    const axes = ['security','coherence','resonance','saturation','dimension_f'];
    const labels = ['SEC','COH','RES','SAT','DIM'];
    const rcx=100, rcy=100, maxR=75, n=5;
    let rhtml = '';
    [0.25,0.5,0.75,1.0].forEach(function(level) {{
      const rr = maxR * level;
      const pts = [];
      for (let i=0; i<n; i++) {{
        const a = (Math.PI*2*i/n) - Math.PI/2;
        pts.push((rcx+rr*Math.cos(a))+','+(rcy+rr*Math.sin(a)));
      }}
      rhtml += '<polygon points="'+pts.join(' ')+'" fill="none" stroke="var(--border)" stroke-width="0.5"/>';
    }});
    for (let i=0; i<n; i++) {{
      const a = (Math.PI*2*i/n) - Math.PI/2;
      rhtml += '<line x1="'+rcx+'" y1="'+rcy+'" x2="'+(rcx+maxR*Math.cos(a))+'" y2="'+(rcy+maxR*Math.sin(a))+'" stroke="var(--border)" stroke-width="0.5"/>';
      const lx=rcx+(maxR+14)*Math.cos(a), ly=rcy+(maxR+14)*Math.sin(a);
      rhtml += '<text x="'+lx+'" y="'+ly+'" text-anchor="middle" dominant-baseline="middle" fill="var(--text2)" font-size="9">'+labels[i]+'</text>';
    }}
    const avgs = axes.map(function(ax) {{ return tensor.reduce(function(s,t) {{ return s+t[ax]; }},0)/tensor.length; }});
    const avgPts = [];
    for (let i=0; i<n; i++) {{
      const a = (Math.PI*2*i/n) - Math.PI/2;
      avgPts.push((rcx+maxR*avgs[i]*Math.cos(a))+','+(rcy+maxR*avgs[i]*Math.sin(a)));
    }}
    rhtml += '<polygon points="'+avgPts.join(' ')+'" fill="rgba(108,92,231,0.2)" stroke="var(--accent2)" stroke-width="2"/>';
    const hr = tensor.find(function(t) {{ return t.concept === 'aurerabide'; }});
    if (hr) {{
      const hrPts = [];
      for (let i=0; i<n; i++) {{
        const a = (Math.PI*2*i/n) - Math.PI/2;
        hrPts.push((rcx+maxR*hr[axes[i]]*Math.cos(a))+','+(rcy+maxR*hr[axes[i]]*Math.sin(a)));
      }}
      rhtml += '<polygon points="'+hrPts.join(' ')+'" fill="none" stroke="var(--green)" stroke-width="1.5" stroke-dasharray="4,3" opacity="0.6"/>';
    }}
    rsvg.innerHTML = rhtml;
  }}, 50);
}})();

function cc(cmd) {{
  navigator.clipboard.writeText(cmd).then(function() {{
    const m = document.getElementById('copy-msg');
    m.textContent = 'Copie : ' + cmd;
    m.style.opacity = 1;
    setTimeout(function() {{ m.style.opacity = 0; }}, 2000);
  }});
}}
</script>
</body>
</html>'''


def main():
    corpus, glossaire, tensor = load_data()
    html = build_html(corpus, glossaire, tensor)
    OUTPUT_PATH.write_text(html, encoding="utf-8")
    size_kb = OUTPUT_PATH.stat().st_size / 1024
    print(f"Hub genere: {OUTPUT_PATH}")
    print(f"Taille: {size_kb:.0f} Ko")
    print(f"Donnees: {len(glossaire['termes'])} termes, {len(tensor.get('tensor',[]))} tenseurs, {corpus['stats']['total_fichiers']} fichiers")


if __name__ == "__main__":
    main()
