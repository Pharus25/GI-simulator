"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：身边至少有2个敌人时，获得16%攻击力提升与16%防御力提升；身边的敌人少于2个时，获得24%攻击力提升。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "身边至少有2个敌人时，获得{values[0]}攻击力提升与{values[1]}防御力提升；身边的敌人少于2个时，获得{values[2]}攻击力提升。".format(values=values))
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
