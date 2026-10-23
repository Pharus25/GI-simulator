"""Offline source snapshot readers and strict import helpers (no Go execution)."""

import json
import math
import re
from importlib.resources import files


def read_snapshot():
    return json.loads(files('gi_simulator').joinpath('data', 'upstream.json').read_text(encoding='utf-8'))


def parse_go_arrays(source):
    """Read only numeric Go float64 array literals, including nested hit arrays."""
    clean = re.sub(r'//[^\n]*', '', source)
    result = {}
    for match in re.finditer(r'\b(\w+)\s*=\s*(?:\[\])+float64\s*\{', clean):
        start = match.end() - 1
        depth = 0
        for end in range(start, len(clean)):
            depth += (clean[end] == '{') - (clean[end] == '}')
            if depth == 0:
                break
        else:
            raise ValueError('Unclosed Go array')
        literal = clean[start:end + 1]
        if re.search(r'[^\s\d.eE+{},\-]', literal):
            raise ValueError('Non-numeric Go array')
        literal = re.sub(r',\s*}', '}', literal).replace('{', '[').replace('}', ']')
        result[match[1]] = json.loads(literal)
    if not result:
        raise ValueError('No skill arrays found')
    return result


def parse_curves(source):
    curves = {}
    for name, body in re.findall(r'model.GrowCurveType_(\w+):\s*\{([^}]+)\}', source):
        values = [float(x) for x in body.split(',') if x.strip()]
        if not values or not all(math.isfinite(v) and v > 0 for v in values):
            raise ValueError(f'Invalid curve {name}')
        curves[name] = values
    if not curves:
        raise ValueError('No growth curves found')
    return curves


def validate_skill_arrays(parameters):
    """Reject changed/partial upstream array formats before updating data."""
    def check(values):
        if not isinstance(values, list) or not values:
            raise ValueError('Expected a non-empty skill array')
        if isinstance(values[0], list):
            for value in values:
                check(value)
        elif len(values) != 15 or not all(
            type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values
        ):
            raise ValueError('Expected 15 finite non-negative talent level values')
    for values in parameters.values():
        check(values)


def parse_character_curves(source):
    result = {}
    for block in re.split(r'\n\tkeys\.\w+:\s*\{', source)[1:]:
        avatar_id = re.search(r'\bId:\s*(\d+)', block)
        names = [re.search(r'\b' + field + r':\s*model.GrowCurveType_(\w+)', block)
                 for field in ('HpCurve', 'AtkCurve', 'DefCruve')]
        if avatar_id and all(names):
            mapping = dict(zip(('1', '4', '7'), (n[1] for n in names)))
            key = avatar_id[1]
            if key in result and result[key] != mapping:
                raise ValueError(f'Conflicting curves for {key}')
            result[key] = mapping
    if not result:
        raise ValueError('No character curve mappings found')
    return result


def character_properties(snapshot, key, level, ascension):
    """Return Enka ratio-valued properties for a naked character."""
    if type(level) is not int or type(ascension) is not int:
        raise ValueError('level and ascension must be integers')
    minimum = (1, 20, 40, 50, 60, 70, 80)
    maximum = (20, 40, 50, 60, 70, 80, 100)
    if not 0 <= ascension <= 6 or not minimum[ascension] <= level <= maximum[ascension]:
        raise ValueError('Invalid level/ascension combination')
    record = snapshot['characters'][str(key)]
    props = {'20': 0.05, '22': 0.5, '23': 1.0}
    props.update(record['BaseProps'])
    growth = {prop: snapshot['curve_types'][str(code)]
              for prop, code in record['PropGrowCurves'].items()}
    for prop, curve in growth.items():
        values = snapshot['curves'][curve]
        if level > len(values):
            raise ValueError(f'Level {level} not available for {curve}')
        props[prop] *= values[level - 1]
    for prop, value in record['PromoteProps'][ascension].items():
        props[prop] = props.get(prop, 0) + value
    return record, props
