"""Fetch pinned source files and atomically replace the offline data snapshot."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from gi_simulator.data.upstream import (
    parse_go_arrays, parse_curves, parse_character_curves, validate_skill_arrays,
)

ENKA_REF = 'f2dd88afda8aea32858b9f2a648628d61d099dfb'
GCSIM_REF = '4eda9fc5f818d7a742f2a967f38fbbde6db84303'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--enka-ref', default=ENKA_REF)
    parser.add_argument('--gcsim-ref', default=GCSIM_REF)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parents[1] / 'src/gi_simulator/data/upstream.json')
    args = parser.parse_args()
    for ref in (args.enka_ref, args.gcsim_ref):
        if not re.fullmatch(r'[0-9a-f]{40}', ref):
            parser.error('Use a full commit SHA for reproducible imports')
    sources = []

    def fetch(repo, ref, path):
        url = f'https://raw.githubusercontent.com/{repo}/{ref}/{path}'
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read()
        sources.append(dict(url=url, sha256=hashlib.sha256(data).hexdigest()))
        return data.decode('utf-8')

    enka = 'seriaati/enka-py-assets'
    gcsim = 'genshinsim/gcsim'
    characters = json.loads(fetch(enka, args.enka_ref, 'data/characters.json'))
    text = json.loads(fetch(enka, args.enka_ref, 'data/text_map_zh-cn.json'))
    for value in characters.values():
        value['name'] = text[str(value['NameTextMapHash'])]
    curves = parse_curves(fetch(gcsim, args.gcsim_ref, 'pkg/catalog/curve.dm.go'))
    char_curves = parse_character_curves(fetch(gcsim, args.gcsim_ref, 'pkg/catalog/character.dm.go'))
    # Infer Enka numeric curve IDs from overlapping characters, requiring all
    # observed mappings to agree. Do not confuse them with gcsim enum numbers.
    curve_types = {}
    for key, record in characters.items():
        growth = char_curves.get(key.split('-')[0])
        if growth:
            for prop, code in record['PropGrowCurves'].items():
                code = str(code)
                name = growth[prop]
                if code in curve_types and curve_types[code] != name:
                    raise ValueError(f'Conflicting growth curve mapping for {code}')
                curve_types[code] = name
    skills = parse_go_arrays(fetch(gcsim, args.gcsim_ref, 'internal/characters/escoffier/zz_escoffier.dm.go'))
    if not {'attack', 'charge', 'collision', 'lowPlunge', 'highPlunge', 'arkhe',
            'skillInital', 'skillDot', 'burst', 'burstHealPer', 'burstHealFlat'} <= skills.keys():
        raise ValueError('Required Escoffier parameters missing; snapshot was not replaced')
    validate_skill_arrays(skills)
    if [len(hits) for hits in skills['attack']] != [1, 1, 2]:
        raise ValueError('Escoffier normal attack structure changed')
    snapshot = dict(schema_version=1, sources=sources, characters=characters,
                    curves=curves, character_curves=char_curves, curve_types=curve_types,
                    skill_parameters={'escoffier': skills})
    # Check the integrated data before touching the existing snapshot.
    from gi_simulator.data.upstream import character_properties
    for key in characters:
        character_properties(snapshot, key, 90, 6)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(args.output)
    print(f'Imported {len(characters)} character records and Escoffier skill parameters to {args.output}')


if __name__ == '__main__':
    main()
