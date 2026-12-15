"""暗巷猎手被动参数与描述校验。"""
from ..validation import check_description

# r1 描述：装备该武器的角色处于队伍后台时，每1秒角色造成的伤害提升2%，最多通过这种方式获得20%的伤害提升；在场上超过4秒后，上述伤害提升效果每1秒会流失4%，直到降低至0%。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError('Weapon refinement parameters changed')
    check_description(
        entry,
        (
            f'装备该武器的角色处于队伍后台时，每1秒角色造成的伤害提升{values[0]}，'
            f'最多通过这种方式获得{values[1]}的伤害提升；'
            f'在场上超过4秒后，上述伤害提升效果每1秒会流失{values[2]}，直到降低至0%。'
        ),
    )
    return [_number(value) for value in values]
