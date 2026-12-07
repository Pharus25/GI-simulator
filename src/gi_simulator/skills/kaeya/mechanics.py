"""凯亚：动作效果、突破天赋与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/kaeya.json、constellations/kaeya.json；
命中帧、附着与产球参考 gcsim。
固有天赋「隐藏的实力」（冲刺体力消耗降低 20%）与二命「无尽的霜舞」（击败敌人延长爆发）在单目标战斗引擎中不模拟。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from gi_simulator.models.healing import Healing
from .actions import (
    icicle_tick,
    cast_icicle_tick,
    charged_attack_1,
    charged_attack_2,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5,
    plunge_collision,
    skill as skill_damage,
)
from .definition import (
    A1_HEAL_ATK_PERCENT,
    A1_NAME,
    BURST_NAME,
    C1_CRIT_RATE,
    C1_NAME,
    C4_HP_THRESHOLD,
    C4_ICD_SECONDS,
    C4_NAME,
    C4_SHIELD_DURATION,
    C4_SHIELD_HP_PERCENT,
    C6_ENERGY_REFUND,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
)
from .models import KaeyaState

ID = CHARACTER_ID
SOURCE = 'character:kaeya'
CRYO_AURAS = frozenset(('cryo', 'frozen'))
EXPIRY_KEYS = ('c4_icd',)

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'normal_attack_5': (normal_attack_5,),
    'charged_attack': (charged_attack_1, charged_attack_2),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, KaeyaState())


def cast_skill(request: ActionRequest) -> ActionEffects:
    """霜袭：造成冰元素战技伤害。"""
    level = DEFINITION.action_level(request, 'combat2')
    record_rule('skill', True, '施放霜袭', level=level)
    return ActionEffects(damages=[skill_damage(level=level, level_mode='final')])


def cast_burst(request: ActionRequest) -> ActionEffects:
    """凛冽轮舞：召唤围绕自身旋转的寒冰之棱（锁面板周期伤害）。"""
    level = DEFINITION.action_level(request, 'combat3')
    duration = DEFINITION.named_parameter('burst_duration', level)
    periodic = PeriodicEffect(
        effect_id='kaeya.burst',
        source_id=ID,
        name=BURST_NAME,
        target='enemy',
        duration=duration,
        action=cast_icicle_tick(level=level, level_mode='final'),
        interval=None,
        snapshot=True,
    )
    record_rule('burst', True, '施放凛冽轮舞', level=level, duration=duration)
    return ActionEffects(periodic_effects=[periodic])


def c6_energy_event() -> EnergyEvent:
    """六命：施放凛冽轮舞时返还 15 点元素能量（按帧战斗在消耗能量后第 52 帧触发）。"""
    return EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C6_ENERGY_REFUND, reason=C6_NAME)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key == 'skill':
        return cast_skill(request)
    if key == 'burst':
        return cast_burst(request)
    if key == 'icicle_tick':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[icicle_tick(level=level, level_mode='final')])
    raise ValueError(f'Unsupported kaeya action: {key}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """一命：对受到冰元素或冻结影响的敌人，普通攻击与重击暴击率提升 15%。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    if cons_of(member) < 1:
        return
    if resolution.skill.damage_type not in ('normal', 'charged'):
        return
    auras = context.enemy_auras
    if auras is None or not (CRYO_AURAS & set(auras)):
        record_rule('c1', False, f'{C1_NAME}：目标未处于冰元素影响下')
        return
    resolution.buffs.append(_buff('c1', name=C1_NAME, crit_rate=C1_CRIT_RATE))
    record_rule('c1', True, f'{C1_NAME}：普通攻击/重击暴击率提升 {C1_CRIT_RATE:.0f}%')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """突破一：霜袭每击中一个单位，为凯亚恢复等同于攻击力 15% 的生命值。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx or not context.hit:
        return
    if member.character.ascension < 1:
        return
    source = resolution.skill.source
    if source is not None and source.key == 'skill':
        effects.healings.append(
            HealingEffect(
                target='caster',
                healing=Healing(
                    name=A1_NAME,
                    scaling_stat=ScalingStat.ATTACK,
                    multiplier=A1_HEAL_ATK_PERCENT,
                ),
            )
        )
        record_rule('a1', True, f'{A1_NAME}：霜袭命中恢复攻击力 {A1_HEAL_ATK_PERCENT:.0f}% 生命值')


def on_health_events(request: ActionRequest, events, effects: ActionEffects) -> None:
    """四命：凯亚生命值低于 20% 时自动生成吸收量为生命值上限 30% 的冰元素护盾（60 秒冷却）。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or cons_of(member) < 4 or not state.c4_ready:
        return
    for event in events:
        if event.target_id == ID and event.after < event.before and event.after / event.maximum < C4_HP_THRESHOLD / 100:
            state.c4_ready = False
            absorption = event.maximum * C4_SHIELD_HP_PERCENT / 100
            effects.emitted_events.append(
                ShieldEvent(
                    source_id=ID,
                    target_id=ID,
                    protects='target',
                    element='cryo',
                    absorption=absorption,
                    duration=C4_SHIELD_DURATION,
                    key='kaeya.c4_shield',
                )
            )
            effects.state_events.append(
                StateEvent(source_id=ID, key='kaeya.c4_icd', operation='refresh', duration=C4_ICD_SECONDS)
            )
            record_rule('c4', True, f'{C4_NAME}：生命值低于 20% 生成护盾', absorption=absorption)
            return


def expire_in_place(request, key: str) -> None:
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'c4_icd':
        state.c4_ready = True
