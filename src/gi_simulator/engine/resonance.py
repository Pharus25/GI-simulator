"""元素共鸣：队伍满四人、同元素至少两名时全队生效，与 gcsim ``SetupResonance`` 一致。

已实现（均作用于全队）：

- 热诚之火（火）：攻击力 +25%。
- 愈疗之水（水）：生命值上限 +25%。
- 蔓生之草（草）：元素精通 +50。
- 坚定之岩（岩）：护盾强效 +15%；受护盾保护时（``ActionRequest.shielded``，按帧战斗由护盾系统按当前场上角色判定），
  或附近存在月结晶反应形成的月笼时（``ActionRequest.moondrift``，按帧战斗由反应系统维护；gcsim 同），
  当前场上角色伤害 +15%，其命中使敌人岩元素抗性降低 20%（15 秒，按帧战斗）。
  增伤与减抗都在命中时判定（gcsim 的攻击修正与 OnEnemyDamage），不进入锁面板。
- 粉碎之冰（冰）：攻击处于冰元素影响或冻结状态的敌人时，暴击率 +15%；按命中时的敌人元素状态判断，
  也作用于可暴击的月/星反应伤害。
- 迅捷之风（风）：按帧战斗中战技、爆发等动作冷却缩短 5%。
- 蔓生之草（草）的反应后精通：燃烧、绽放、月绽放、原激化后全队精通 +30（6 秒）；超激化、蔓激化、超绽放、
  烈绽放后全队精通 +20（6 秒）。两类各自刷新、可同时存在。
- 强能之雷（雷）：按帧战斗中超载、超导、感电、月感电、原激化、超激化、超绽放反应后掉落 1 个雷元素微粒，
  每 5 秒至多一次（gcsim 同：立即拾取，不计飞行时间）。

未实现（模拟器没有对应系统，不伪装成已生效）：迅捷之风的体力与移速、愈疗之水的火元素持续时间缩短、
交织之护的抗性。
"""
from collections import Counter

from gi_simulator.models.buffs import Buff
from gi_simulator.models.enums import Reaction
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
GEO_SHIELD_BONUS = 15
GEO_SHRED = 20
GEO_SHRED_DURATION = 15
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


def party_buffs(request, index=None):
    """常驻共鸣属性（每名队员相同）。"""
    active = active_resonances(request.party, _enabled(request))
    return [_collected(element, 'static', **STATIC_BUFFS[element]) for element in sorted(active)
            if element in STATIC_BUFFS]


def geo_resonance_condition(request):
    """坚定之岩的特殊效果条件：当前场上角色受护盾保护，或附近存在月笼。"""
    return getattr(request, 'shielded', False) or getattr(request, 'moondrift', False)


def _geo_shielded_actor(request, actor_id):
    """坚定之岩此刻对 ``actor_id`` 生效：满足护盾或月笼条件，且其为当前场上角色。"""
    return ('geo' in active_resonances(request.party, _enabled(request)) and geo_resonance_condition(request)
            and request.party[request.active_index].character.id == actor_id)


def shielded_buffs(request):
    """坚定之岩受护盾保护时的增伤，命中时判定：施法者此刻须为当前场上角色。

    gcsim 中这是攻击修正（AttackMod，伤害结算时读取），不进入锁面板：娜维娅普攻三段在第 29 帧锁面板，
    若最后一枚晶弹命中前已切人则不享受。
    """
    if not _geo_shielded_actor(request, request.party[request.caster_index].character.id):
        return []
    return [_collected('geo', 'shielded', damage_bonus=GEO_SHIELD_BONUS)]


def geo_shred(request, actor_id):
    """坚定之岩：受护盾保护时当前场上角色造成伤害，敌人岩元素抗性降低 20%（15 秒）。"""
    from enka.enums.gi import Element
    from gi_simulator.models.actions import AppliedEffect
    if not _geo_shielded_actor(request, actor_id):
        return None
    return AppliedEffect(effect_id=f'{SOURCE}.geo_shred', exclusive_group=f'{SOURCE}.geo_shred', strength=GEO_SHRED,
                         source_id=actor_id, target='enemy', duration=GEO_SHRED_DURATION,
                         buff=_collected('geo', 'shred', elemental_resistance_shred={Element.GEO: GEO_SHRED}))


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


DENDRO_REACTION_BUFFS = (
    ('dendro_30', 30, frozenset({Reaction.BURNING, Reaction.BLOOM, Reaction.LUNAR_BLOOM, Reaction.QUICKEN})),
    ('dendro_20', 20, frozenset({Reaction.AGGRAVATE, Reaction.SPREAD, Reaction.HYPERBLOOM, Reaction.BURGEON})),
)
DENDRO_REACTION_DURATION = 6
ELECTRO_REACTIONS = frozenset({Reaction.OVERLOADED, Reaction.SUPERCONDUCT, Reaction.STELLAR_CONDUCT,
                               Reaction.ELECTRO_CHARGED, Reaction.LUNAR_CHARGED, Reaction.QUICKEN,
                               Reaction.AGGRAVATE, Reaction.HYPERBLOOM})
ELECTRO_PARTICLE_INTERVAL = 300


def reaction_effects(request, event):
    """蔓生之草：反应后全队获得的限时精通（AppliedEffect，按种类分组、多个来源不叠加）。"""
    from gi_simulator.models.actions import AppliedEffect
    from gi_simulator.models.events import ReactionEvent
    # gcsim 只在燃烧开始时发出 OnBurning：燃烧进行中的再次附着不刷新精通。
    if (not isinstance(event, ReactionEvent) or event.ongoing
            or 'dendro' not in active_resonances(request.party, _enabled(request))):
        return []
    effects = []
    for rule, mastery, reactions in DENDRO_REACTION_BUFFS:
        if event.reaction not in reactions:
            continue
        for index in range(len(request.party)):
            effects.append(AppliedEffect(effect_id=f'{SOURCE}.{rule}', exclusive_group=f'{SOURCE}.{rule}',
                strength=mastery, source_id=event.source_id, target='member', target_index=index,
                duration=DENDRO_REACTION_DURATION, buff=_collected('dendro', rule, elemental_mastery=mastery)))
    return effects


def electro_particle(party, enabled, reaction):
    """强能之雷：该反应是否掉落雷元素微粒（限频由调用方按帧处理）。"""
    return reaction in ELECTRO_REACTIONS and 'electro' in active_resonances(party, enabled)
