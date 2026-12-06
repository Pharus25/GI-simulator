"""Read upstream damage parameters for handwritten character skills."""
import re

from gi_simulator.models.skill import Skill
from .upstream import read_json, validate_skill_arrays

_PARAM = re.compile(r'\{(param\d+):[^}]*\}')
# 「A/B」标签里两个选项共用的结尾，按从长到短匹配（「低空/高空坠地冲击伤害」→ 低空 / 高空）。
_SHARED_TAILS = ('坠地冲击伤害', '一段伤害', '二段伤害', '伤害')
# 一格里带不同属性的多个倍率（如「攻击力+防御力」）是同一次伤害的两部分，不是两次命中。
_STATS = ('攻击力', '防御力', '生命值上限', '元素精通', '生命之契')


def read_damage_skill(character, rule, *, level=None, directory=None, name=None) -> Skill:
    """Resolve a (combat, parameter, element, scaling stat) rule from native JSON; ``name`` overrides the upstream label."""
    selected = 10 if level is None else level
    if type(selected) is not int or not 1 <= selected <= 15:
        raise ValueError('Skill level must be an integer from 1 to 15')
    combat, param, element, scaling = rule
    text = read_json(f'ChineseSimplified/talents/{character}.json', directory, keys=(combat,))
    matches = [label for label in text['attributes']['labels']
               if param in re.findall(r'\{(param\d+):', label)]
    if len(matches) != 1:
        raise ValueError(f'Expected one upstream label for {character}.{combat}.{param}')
    label, template = matches[0].split('|', 1)
    values = read_json('stats/talents.json', directory, keys=(character, combat, param))
    validate_skill_arrays({param: values})
    return Skill(name=name or f"{text['name']} · {variant_name(label, template, param)}",
                 multiplier=values[selected - 1] * 100, element=element, scaling_stat=scaling)


def variant_name(label: str, template: str, param: str) -> str:
    """一格标签里有多个倍率时，``param`` 对应那一项的名字。

    - ``三段伤害 | a+b``：同一段的多次命中 → ``三段伤害 · 第 1 击``（带 ``*2`` 的为 ``第 1 部分``）；
    - ``低空/高空坠地冲击伤害 | a/b``、``水月/水轮伤害 | a/b``：二选一 → ``低空坠地冲击伤害``、``水轮伤害``；
    - ``袖伤害 | a攻击力+b防御力``：同一次伤害按两种属性计算 → 不加后缀。
    标签没写清楚各项区别的（如 ``闲云冲击波伤害 | a/b/c``）报错，由角色定义里的 ``name`` 指定。
    """
    params = _PARAM.findall(template)
    if len(params) < 2:
        return label
    index = params.index(param)
    terms = _PARAM.split(template)[2::2]  # 每个倍率后面的文字
    gaps = ''.join(terms[:-1])
    if '/' in gaps:
        names = _alternatives(label, len(params))
        if names is None:
            raise ValueError(f'Cannot tell the options of {label!r} apart; give the damage component a name')
        return names[index]
    if len({stat for term in terms for stat in _STATS if stat in term}) > 1:
        return label
    unit = '部分' if '*' in template else '击'
    return f'{label} · 第 {index + 1} {unit}'


def _alternatives(label: str, count: int) -> list[str] | None:
    """``前缀A/B结尾`` → ``[前缀A结尾, 前缀B结尾]``；各选项等长。"""
    parts = label.split('/')
    if len(parts) != count:
        return None
    first, *middle, last = parts
    if all(part.endswith('伤害') for part in parts):
        return parts
    for tail in _SHARED_TAILS:
        if last.endswith(tail) and len(last) > len(tail):
            size = len(last) - len(tail)
            if len(first) < size or any(len(part) != size for part in middle):
                continue
            prefix = first[:-size] if size < len(first) else ''
            options = [first[len(prefix):], *middle, last[:size]]
            return [f'{prefix}{option}{tail}' for option in options]
    return None
