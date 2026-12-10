"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：队伍中每个其他角色，都会依据元素类型与装备者相同与否，为装备者提供提升效果。相同：元素精通提升32点；不同：装备者元素类型的元素伤害加成提升10%。上述提升效果每种至多叠加3层。此外，队伍中装备者以外的附近角色的元素精通提升40点，多件同名武器产生的此效果可以叠加。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, "队伍中每个其他角色，都会依据元素类型与装备者相同与否，为装备者提供提升效果。相同：元素精通提升{values[0]}点；不同：装备者元素类型的元素伤害加成提升{values[1]}。上述提升效果每种至多叠加3层。此外，队伍中装备者以外的附近角色的元素精通提升{values[2]}点，多件同名武器产生的此效果可以叠加。".format(values=values))
    return [_number(value) for value in values]
