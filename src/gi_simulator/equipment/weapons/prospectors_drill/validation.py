"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        (
            "受到治疗或进行治疗时，将赋予一枚团结标记，持续30秒，至多拥有三枚团结标记。"
            "施放元素战技或元素爆发时，将消耗所有的团结标记，产生持续10秒的「抗争」效果："
            "每枚消耗的团结标记提高{values[0]}攻击力与{values[1]}所有元素伤害加成。"
            "每15秒至多触发一次抗争效果；角色处于队伍后台时也能获得团结标记。"
        ).format(values=values),
    )
    return [_number(value) for value in values]
