#!/usr/bin/env python3
"""
n_dimension.py — Module tenseur AURERABIDE
==========================================
Charge et interroge le referentiel n-dimension (50 concepts x 6 axes).
Source : Google Drive n-dimension.xlsx (AURERABIDE-Core v1.0.0)

Usage CLI:
    python n_dimension.py list                      # tous les concepts
    python n_dimension.py list --category ONTOLOGIE  # filtrer par categorie
    python n_dimension.py show point_zero            # detail d'un concept
    python n_dimension.py query --min-security 0.8   # filtrer par seuils
    python n_dimension.py pathologies                # concepts pathologiques
    python n_dimension.py rules                      # regles AURERABIDE
    python n_dimension.py stats                      # statistiques
    python n_dimension.py export --format json       # export JSON
    python n_dimension.py export --format csv        # export CSV

Usage Python:
    from n_dimension import load_tensor, query_tensor, is_pathological
    tensor = load_tensor()
    safe = query_tensor(tensor, min_security=0.8)
    is_pathological(tensor['paradoxe'])  # True
"""

import argparse
import csv
import io
import json
import sys
from pathlib import Path

TENSOR_PATH = Path(__file__).parent / "_excel_data.json"

# Categories
CATEGORIES = ['ONTOLOGIE', 'SECURITE', 'FLUX', 'COHERENCE', 'LINGUISTIQUE', 'PATHOLOGIE', 'META']

# AURERABIDE Rules
RULES = [
    "Si dimension_f > 0 -> concept pathologique (paradoxe, boucle)",
    "Si security = 0.0 -> interdiction absolue",
    "Si security = 1.0 + coherence = 1.0 -> Hard Rule (noyau du systeme)",
    "Si saturation > 0.7 -> alerte de surcharge",
    "Si resonance > 0.8 + coherence > 0.8 -> concept stable et resonant",
]


def load_tensor(path=None):
    """Charge le tenseur depuis _excel_data.json."""
    p = Path(path) if path else TENSOR_PATH
    with open(p, encoding='utf-8') as f:
        data = json.load(f)

    tensor = {}
    cat_map = {c['keyword']: c['category'] for c in data['tensor_categories']}

    for entry in data['tensor']:
        concept = entry['concept']
        tensor[concept] = {
            'concept': concept,
            'security': entry['security'],
            'coherence': entry['coherence'],
            'resonance': entry['resonance'],
            'saturation': entry['saturation'],
            'dimension_f': entry['dimension_f'],
            'category': cat_map.get(concept, 'INCONNU'),
        }
    return tensor


def is_pathological(entry):
    """Un concept est pathologique si dimension_f > 0."""
    return entry.get('dimension_f', 0) > 0


def is_hard_rule(entry):
    """Hard Rule = security 1.0 + coherence 1.0."""
    return entry.get('security', 0) >= 1.0 and entry.get('coherence', 0) >= 1.0


def is_forbidden(entry):
    """Interdiction absolue si security = 0."""
    return entry.get('security', 0) == 0.0


def query_tensor(tensor, min_security=None, min_coherence=None,
                 min_resonance=None, max_saturation=None, category=None):
    """Filtre les concepts selon des seuils."""
    results = []
    for concept, entry in tensor.items():
        if min_security is not None and entry['security'] < min_security:
            continue
        if min_coherence is not None and entry['coherence'] < min_coherence:
            continue
        if min_resonance is not None and entry['resonance'] < min_resonance:
            continue
        if max_saturation is not None and entry['saturation'] > max_saturation:
            continue
        if category is not None and entry['category'] != category.upper():
            continue
        results.append(entry)
    return results


def cmd_list(args, tensor):
    results = tensor.values()
    if args.category:
        results = [e for e in results if e['category'] == args.category.upper()]
    results = sorted(results, key=lambda e: (-e['security'], e['concept']))
    fmt = "{:<30s} {:>4s} {:>4s} {:>4s} {:>4s} {:>4s}  {:<12s}"
    print(fmt.format("CONCEPT", "SEC", "COH", "RES", "SAT", "DIM", "CATEGORY"))
    print("-" * 80)
    for e in results:
        print(fmt.format(
            e['concept'][:30],
            f"{e['security']:.1f}" if e['security'] else "0.0",
            f"{e['coherence']:.1f}" if e['coherence'] else "0.0",
            f"{e['resonance']:.1f}" if e['resonance'] else "0.0",
            f"{e['saturation']:.1f}" if e['saturation'] else "0.0",
            f"{e['dimension_f']:.1f}" if e['dimension_f'] else "0.0",
            e['category'],
        ))
    print(f"\n{len(results)} concepts")


def cmd_show(args, tensor):
    key = args.concept.lower().replace('-', '_')
    if key not in tensor:
        # Fuzzy search
        matches = [k for k in tensor if key in k]
        if matches:
            key = matches[0]
        else:
            print(f"Concept '{args.concept}' non trouve.")
            return

    e = tensor[key]
    print(f"Concept:    {e['concept']}")
    print(f"Categorie:  {e['category']}")
    print(f"---")
    print(f"Security:   {e['security']:.2f}")
    print(f"Coherence:  {e['coherence']:.2f}")
    print(f"Resonance:  {e['resonance']:.2f}")
    print(f"Saturation: {e['saturation']:.2f}")
    print(f"Dimension_F:{e['dimension_f']:.2f}")
    print(f"---")
    if is_pathological(e):
        print("!! PATHOLOGIQUE (dimension_f > 0)")
    if is_hard_rule(e):
        print("** HARD RULE (noyau du systeme)")
    if is_forbidden(e):
        print("XX INTERDIT (security = 0)")
    if e['resonance'] > 0.8 and e['coherence'] > 0.8:
        print("~~ STABLE & RESONANT")


def cmd_pathologies(args, tensor):
    patho = [e for e in tensor.values() if is_pathological(e)]
    patho.sort(key=lambda e: -e['dimension_f'])
    print("Concepts pathologiques (dimension_f > 0):")
    print("-" * 60)
    for e in patho:
        print(f"  {e['concept']:<30s}  dim_f={e['dimension_f']:.1f}  sat={e['saturation']:.1f}")
    print(f"\n{len(patho)} concepts pathologiques sur {len(tensor)}")


def cmd_query(args, tensor):
    results = query_tensor(
        tensor,
        min_security=args.min_security,
        min_coherence=args.min_coherence,
        min_resonance=args.min_resonance,
        max_saturation=args.max_saturation,
        category=args.category,
    )
    results.sort(key=lambda e: (-e['security'], e['concept']))
    for e in results:
        flags = []
        if is_hard_rule(e):
            flags.append("HARD")
        if is_pathological(e):
            flags.append("PATHO")
        flag_str = f" [{','.join(flags)}]" if flags else ""
        print(f"  {e['concept']:<30s}  S={e['security']:.1f} C={e['coherence']:.1f} R={e['resonance']:.1f}{flag_str}")
    print(f"\n{len(results)} resultats")


def cmd_rules(args, tensor):
    print("Regles AURERABIDE (n-dimension.xlsx):")
    print("=" * 50)
    for i, r in enumerate(RULES, 1):
        print(f"  {i}. {r}")

    # Show Hard Rules
    hard = [e for e in tensor.values() if is_hard_rule(e)]
    print(f"\nHard Rules ({len(hard)}):")
    for e in hard:
        print(f"  ** {e['concept']}")

    # Show forbidden
    forbidden = [e for e in tensor.values() if is_forbidden(e)]
    if forbidden:
        print(f"\nInterdictions absolues ({len(forbidden)}):")
        for e in forbidden:
            print(f"  XX {e['concept']}")


def cmd_stats(args, tensor):
    print(f"Tenseur AURERABIDE — {len(tensor)} concepts x 6 axes")
    print("=" * 50)

    # By category
    cats = {}
    for e in tensor.values():
        cats.setdefault(e['category'], []).append(e)
    print("\nPar categorie:")
    for cat in CATEGORIES:
        entries = cats.get(cat, [])
        if entries:
            avg_s = sum(e['security'] for e in entries) / len(entries)
            avg_c = sum(e['coherence'] for e in entries) / len(entries)
            print(f"  {cat:<15s}  {len(entries):2d} concepts  avg_sec={avg_s:.2f}  avg_coh={avg_c:.2f}")

    # Pathological
    patho = sum(1 for e in tensor.values() if is_pathological(e))
    hard = sum(1 for e in tensor.values() if is_hard_rule(e))
    stable = sum(1 for e in tensor.values() if e['resonance'] > 0.8 and e['coherence'] > 0.8)
    print(f"\nHard Rules: {hard}")
    print(f"Pathologiques: {patho}")
    print(f"Stables & resonants: {stable}")


def cmd_export(args, tensor):
    entries = sorted(tensor.values(), key=lambda e: e['concept'])
    if args.format == 'json':
        print(json.dumps(entries, ensure_ascii=False, indent=2))
    elif args.format == 'csv':
        out = io.StringIO()
        w = csv.DictWriter(out, fieldnames=['concept', 'security', 'coherence', 'resonance', 'saturation', 'dimension_f', 'category'])
        w.writeheader()
        w.writerows(entries)
        print(out.getvalue())


def main():
    parser = argparse.ArgumentParser(description='Tenseur AURERABIDE — n-dimension')
    sub = parser.add_subparsers(dest='command')

    p_list = sub.add_parser('list', help='Lister les concepts')
    p_list.add_argument('--category', help='Filtrer par categorie')

    p_show = sub.add_parser('show', help='Detail d\'un concept')
    p_show.add_argument('concept', help='Nom du concept')

    p_query = sub.add_parser('query', help='Recherche par seuils')
    p_query.add_argument('--min-security', type=float)
    p_query.add_argument('--min-coherence', type=float)
    p_query.add_argument('--min-resonance', type=float)
    p_query.add_argument('--max-saturation', type=float)
    p_query.add_argument('--category')

    sub.add_parser('pathologies', help='Concepts pathologiques')
    sub.add_parser('rules', help='Regles AURERABIDE')
    sub.add_parser('stats', help='Statistiques')

    p_export = sub.add_parser('export', help='Export')
    p_export.add_argument('--format', choices=['json', 'csv'], default='json')

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    tensor = load_tensor()
    cmds = {
        'list': cmd_list,
        'show': cmd_show,
        'query': cmd_query,
        'pathologies': cmd_pathologies,
        'rules': cmd_rules,
        'stats': cmd_stats,
        'export': cmd_export,
    }
    cmds[args.command](args, tensor)


if __name__ == '__main__':
    main()
