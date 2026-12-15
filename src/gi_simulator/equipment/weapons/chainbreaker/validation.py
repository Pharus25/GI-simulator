"""核对碎链的上游被动描述与精炼数值。"""
import re
from ..validation import check_description


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Expected 2 refinement values')
    if not isinstance(values[0], str) or not re.fullmatch(r'\d+(?:\.\d+)?%', values[0]):
        raise ValueError('Expected percentage for attack bonus')
    if not isinstance(values[1], str) or not re.fullmatch(r'\d+(?:\.\d+)?', values[1]):
        raise ValueError('Expected numeric value for elemental mastery')
    check_description(
        entry,
        (
            f"队伍中每有一名纳塔角色或与装备者元素类型不同的角色，装备者获得{values[0]}攻击力提升；"
            f"上述角色不少于3名时，装备者的元素精通提升{values[1]}点。"
        ),
    )
    return [float(values[0][:-1]), float(values[1])]
