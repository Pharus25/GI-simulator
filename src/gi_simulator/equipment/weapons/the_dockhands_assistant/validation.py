"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：受到治疗或进行治疗时，将赋予一枚坚忍标记，持续30秒，至多拥有三枚坚忍标记。施放元素战技或元素爆发时，将消耗所有的坚忍标记，产生持续10秒的「奋起」效果：每枚消耗的坚忍标记提高40点元素精通，并在效果产生2秒后，每枚消耗的坚忍标记为装备者恢复2点元素能量。每15秒至多触发一次奋起效果；角色处于队伍后台时也能获得坚忍标记。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        "受到治疗或进行治疗时，将赋予一枚坚忍标记，持续30秒，至多拥有三枚坚忍标记。"
        "施放元素战技或元素爆发时，将消耗所有的坚忍标记，产生持续10秒的「奋起」效果："
        "每枚消耗的坚忍标记提高{values[0]}点元素精通，并在效果产生2秒后，"
        "每枚消耗的坚忍标记为装备者恢复{values[1]}点元素能量。"
        "每15秒至多触发一次奋起效果；角色处于队伍后台时也能获得坚忍标记。".format(values=values),
    )
    return [_number(value) for value in values]
