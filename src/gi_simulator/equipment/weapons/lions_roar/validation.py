"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description
from .definition import WEAPON_SPECS


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive_for(key):
    template = WEAPON_SPECS[key]['description_template']

    def validate_passive(entry, rank):
        values = entry['values']
        if not isinstance(values, list) or len(values) != 1:
            raise ValueError('Weapon refinement parameters changed')
        check_description(entry, template.format(values=values))
        return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0

    return validate_passive


validate_passive = validate_passive_for('lionsroar')
validate_rainslasher_passive = validate_passive_for('rainslasher')
validate_coolsteel_passive = validate_passive_for('coolsteel')
validate_bloodtainted_passive = validate_passive_for('bloodtaintedgreatsword')
validate_ravenbow_passive = validate_passive_for('ravenbow')
validate_magicguide_passive = validate_passive_for('magicguide')
