"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：队伍中每有一位璃月角色，装备该武器的角色便获得7%攻击力提升与3%暴击率提升。至多获得4层提升效果。


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError('Weapon refinement parameters changed')
    # 千岩古剑用「装备该武器的角色」，千岩长枪用「装备此武器的角色」
    for pronoun in ('该', '此'):
        expected = f'队伍中每有一位璃月角色，装备{pronoun}武器的角色便获得{values[0]}攻击力提升与{values[1]}暴击率提升。至多获得4层提升效果。'
        if entry.get('description') == expected:
            check_description(entry, expected)
            return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
    check_description(
        entry,
        f'队伍中每有一位璃月角色，装备该武器的角色便获得{values[0]}攻击力提升与{values[1]}暴击率提升。至多获得4层提升效果。',
    )
