"""遗祀玉珑：校验上游精炼描述与参数。"""
import re

from ..validation import check_description


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Expected 2 refinement values for sacrificialjade')
    if not isinstance(values[0], str) or not re.fullmatch(r'\d+(?:\.\d+)?%', values[0]):
        raise ValueError('Expected percentage for sacrificialjade values[0]')
    if not isinstance(values[1], str) or not re.fullmatch(r'\d+(?:\.\d+)?', values[1]):
        raise ValueError('Expected numeric string for sacrificialjade values[1]')
    check_description(
        entry,
        (
            '处于队伍后台超过5秒后，生命值上限提升{values[0]}，元素精通提升{values[1]}点。'
            '装备者登场并留在场上10秒后，该效果将失效。'
        ).format(values=values),
    )
    return [float(values[0][:-1]), float(values[1])]
