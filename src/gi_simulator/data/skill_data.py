"""Read upstream damage parameters for handwritten character skills."""
import re

from gi_simulator.models.skill import Skill
from .upstream import read_json, validate_skill_arrays


def read_damage_skill(character, rule, *, level=None, directory=None) -> Skill:
    """Resolve a (combat, parameter, element, scaling stat) rule from native JSON."""
    selected = 10 if level is None else level
    if type(selected) is not int or not 1 <= selected <= 15:
        raise ValueError('Skill level must be an integer from 1 to 15')
    combat, param, element, scaling = rule
    text = read_json(f'ChineseSimplified/talents/{character}.json', directory, keys=(combat,))
    matches = [label for label in text['attributes']['labels']
               if param in re.findall(r'\{(param\d+):', label)]
    if len(matches) != 1:
        raise ValueError(f'Expected one upstream label for {character}.{combat}.{param}')
    label = matches[0].split('|', 1)[0]
    parameters = re.findall(r'\{(param\d+):', matches[0])
    suffix = f' [{param}]' if len(parameters) > 1 else ''
    values = read_json('stats/talents.json', directory, keys=(character, combat, param))
    validate_skill_arrays({param: values})
    return Skill(name=f"{text['name']} · {label}{suffix}",
                 multiplier=values[selected - 1] * 100, element=element, scaling_stat=scaling)
