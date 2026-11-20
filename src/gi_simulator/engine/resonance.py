"""元素共鸣：队伍满四人、同元素至少两名时全队生效，与 gcsim ``SetupResonance`` 一致。

已实现（均作用于全队）：

- 热诚之火（火）：攻击力 +25%。
- 愈疗之水（水）：生命值上限 +25%。
- 蔓生之草（草）：元素精通 +50。
- 坚定之岩（岩）：护盾强效 +15%。
- 粉碎之冰（冰）：攻击处于冰元素影响或冻结状态的敌人时，暴击率 +15%；按命中时的敌人元素状态判断，
  也作用于可暴击的月/星反应伤害。
- 迅捷之风（风）：按帧战斗中战技、爆发等动作冷却缩短 5%。

未实现（模拟器没有对应系统，不伪装成已生效）：强能之雷的反应产球、蔓生之草的反应后额外精通、
坚定之岩的护盾下增伤与减抗、迅捷之风的体力与移速、愈疗之水的火元素持续时间缩短、交织之护的抗性。
"""
from collections import Counter

from gi_simulator.models.buffs import Buff
from .action_log import emit_trace, register_buff_source

SOURCE = 'resonance'
SOURCE_LABEL = '元素共鸣'
PARTY_SIZE = 4
MIN_MEMBERS = 2
NAMES = {
    'pyro': '热诚之火', 'hydro': '愈疗之水', 'cryo': '粉碎之冰', 'electro': '强能之雷',
    'anemo': '迅捷之风', 'geo': '坚定之岩', 'dendro': '蔓生之草',
}
STATIC_BUFFS = {
    'pyro': {'attack_percent': 25},
    'hydro': {'hp_percent': 25},
    'dendro': {'elemental_mastery': 50},
    'geo': {'shield_strength': 15},
}
CRYO_CRIT_RATE = 15
CRYO_AURAS = frozenset(('cryo', 'frozen'))
ANEMO_COOLDOWN_REDUCTION = .05


def active_resonances(party, enabled=True):
    """元素名集合；不满四人或关闭时为空。"""
    if not enabled or len(party) < PARTY_SIZE:
        return frozenset()
    counts = Counter(member.character.element.name.lower() for member in party)
    return frozenset(element for element, count in counts.items() if element in NAMES and count >= MIN_MEMBERS)


def _enabled(request):
    return getattr(request, 'elemental_resonance', True)


def _collected(element, rule, **values):
    buff = Buff(name=NAMES[element], **values)
    mechanism = f'{SOURCE}:{element}.{rule}'
    register_buff_source(buff, SOURCE, mechanism)
    emit_trace('buff_collected', SOURCE, status='info', mechanism_id=mechanism, buff_name=buff.name)
    return buff


def party_buffs(request):
    """常驻共鸣属性，每名队员相同。"""
    active = active_resonances(request.party, _enabled(request))
    return [_collected(element, 'static', **STATIC_BUFFS[element]) for element in sorted(active)
            if element in STATIC_BUFFS]


def cryo_buffs(request, enemy_auras):
    """粉碎之冰：敌人处于冰元素影响或冻结时提供暴击率；敌人状态未知时不生效。"""
    if 'cryo' not in active_resonances(request.party, _enabled(request)):
        return []
    if enemy_auras is None or not CRYO_AURAS & set(enemy_auras):
        emit_trace('buff_collected', SOURCE, status='skipped', mechanism_id=f'{SOURCE}:cryo.crit_rate',
                   reason='enemy_auras_not_provided' if enemy_auras is None else 'enemy_not_affected_by_cryo')
        return []
    return [_collected('cryo', 'crit_rate', crit_rate=CRYO_CRIT_RATE)]


def cooldown_factor(party, enabled=True):
    """迅捷之风缩短冷却后的倍率。"""
    return 1 - ANEMO_COOLDOWN_REDUCTION if 'anemo' in active_resonances(party, enabled) else 1
