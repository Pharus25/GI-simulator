"""悬黎千钧：校验上游精炼描述与参数。"""
from ..validation import check_description


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        '除装备者外，队伍中每有一名角色：元素类型与装备者相同：装备者的元素精通提升{values[0]}点；'
        '元素类型与装备者不同：装备者的攻击力提升{values[1]}。'
        '上述两种效果总共至多叠加3层，元素类型相同的效果优先生效。'.format(values=values),
    )
    return [_number(value) for value in values]
