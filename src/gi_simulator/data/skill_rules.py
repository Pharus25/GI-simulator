"""Simulation semantics and stable Python names, not duplicate game data.

Each entry identifies a damage component by its native genshin-db parameter.
Names, labels and numerical values always come from the upstream JSON files.
"""

import re

from gi_simulator.data.upstream import read_json


SKILL_RULES = {
    'escoffier': {
        'normal_attack_1': ('combat1', 'param1', 'none', 'attack'),
        'normal_attack_2': ('combat1', 'param2', 'none', 'attack'),
        'normal_attack_3_hit_1': ('combat1', 'param3', 'none', 'attack'),
        'normal_attack_3_hit_2': ('combat1', 'param4', 'none', 'attack'),
        'charged_attack': ('combat1', 'param5', 'none', 'attack'),
        'plunge_collision': ('combat1', 'param7', 'none', 'attack'),
        'low_plunge': ('combat1', 'param8', 'none', 'attack'),
        'high_plunge': ('combat1', 'param9', 'none', 'attack'),
        'skill_initial': ('combat2', 'param1', 'ice', 'attack'),
        'skill_tick': ('combat2', 'param2', 'ice', 'attack'),
        'arkhe': ('combat2', 'param4', 'ice', 'attack'),
        'burst': ('combat3', 'param1', 'ice', 'attack'),
    },
}


def skill_definition(root, character, name, rules=SKILL_RULES):
    """Resolve upstream skill text and the exact numeric parameter array."""
    combat, param, element, scaling = rules[character][name]
    text = read_json(f'ChineseSimplified/talents/{character}.json', root)[combat]
    matches = [label for label in text['attributes']['labels']
               if param in re.findall(r'\{(param\d+):', label)]
    if len(matches) != 1:
        raise ValueError(f'Expected one upstream label for {character}.{combat}.{param}')
    label = matches[0].split('|', 1)[0]
    parameters = re.findall(r'\{(param\d+):', matches[0])
    suffix = f' [{param}]' if len(parameters) > 1 else ''
    values = read_json('stats/talents.json', root)[character][combat][param]
    return dict(name=f"{text['name']} · {label}{suffix}", values=values,
                element=element, scaling_stat=scaling)
