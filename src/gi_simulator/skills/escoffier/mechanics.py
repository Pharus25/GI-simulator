"""Escoffier's explicit constellation triggers; no clock or random sampling.

Rules: genshin-db ChineseSimplified/constellations/escoffier.json.
C2 uses current source ATK and adds damage before the recipient's multipliers.
"""
from gi_simulator.models.trace import BuffOrigin
from .definition import parameter as semantic_parameter
from .buffs import cryo_critical_bonus, inspiration_shred
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import AppliedEffect, SkillAction
from gi_simulator.models.events import EnergyEvent
from gi_simulator.models.constellations import ConstellationResult, constellation_level
from .models import EscoffierState
from .actions import (
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    charged_attack,
    plunge_collision,
    low_plunge,
    high_plunge,
    c6_followup,
    skill_initial,
    skill_tick,
    arkhe,
    burst,
    recovery_tick,
    cast_skill_tick,
)
from .definition import CHARACTER_ID, DEFINITION
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect, PeriodicEffect
from gi_simulator.models.healing import Healing
from .definition import (
    SKILL_NAME,
    BURST_NAME,
    RECOVERY_NAME,
    RECOVERY_PERCENT,
    RECOVERY_DURATION,
    RECOVERY_INTERVAL,
    RESISTANCE_SHRED,
    SHRED_DURATION,
    COLD_COOK_NAME,
    C1_DURATION,
    C2_STACKS,
    C2_DURATION,
    C2_ATTACK_RATIO,
    C4_RECOVERY_EXTENSION,
    C4_USES,
    C4_HEALING_MULTIPLIER,
    C4_ENERGY,
    C6_USES,
)


def prepare_constellation_triggers(request, effects):
    """Return a fresh report and initialize/consume cast and healing triggers."""
    source_index = next((i for i, m in enumerate(request.party)
                         if m.character.id == CHARACTER_ID), None)
    if source_index is None:
        return
    member = request.party[source_index]
    cons = constellation_level(member.character, member.constellation)
    ctx = request.character_states[CHARACTER_ID]
    is_source_action = request.caster_index == source_index and isinstance(request.action, SkillAction)
    key = request.action.key if is_source_action else None
    if key == 'recovery_tick' and ctx.c4_mode == 'triggered' and cons < 4:
        raise ValueError('C4 trigger requires constellation 4')
    if cons == 0 and key != 'c6_followup':
        return
    report = ConstellationResult()
    effects.character_reports[CHARACTER_ID] = report
    if key in ('skill', 'burst'):
        c1_on_cast(request, effects, member, cons)
    if key == 'skill':
        c2_on_skill(ctx, report, cons)
        c6_on_skill(ctx, effects, report, cons)
    if key == 'burst':
        c4_on_burst(ctx, report, member, cons)
    if key == 'recovery_tick':
        c4_on_recovery(request, effects, report, source_index, cons)
    if key == 'c6_followup':
        c6_on_followup(ctx, report, cons)


# C1: party buff on Skill or Burst cast.
def c1_on_cast(request, effects, member, cons):
    reason = (
        '未解锁一命' if cons < 1 else
        '未解锁突破四天赋' if member.character.ascension < 4 else
        '队伍人数不足四人' if len(request.party) != 4 else
        '队伍包含水冰以外元素' if not all(
            m.character.element in (Element.CRYO, Element.HYDRO) for m in request.party) else None
    )
    if reason:
        record_rule('c1_cast', False, reason)
        return
    record_rule('c1_cast', True, '全队为水冰且满足突破条件，施放战技或爆发赋予冰元素暴伤')
    for index in range(4):
        effect = AppliedEffect(effect_id='escoffier.c1', source_id=CHARACTER_ID,
            target='member', target_index=index, duration=C1_DURATION,
            buff=cryo_critical_bonus(),
            origin=BuffOrigin(
                source='character:escoffier',
                mechanism_id='character:escoffier.c1_cast',
                owner_id=CHARACTER_ID
            ))
        effects.immediate_effects.append(effect)
        effects.applied_effects.append(effect)

# C2: Skill grants stacks; qualifying ally hits consume them.
def c2_on_skill(ctx, report, cons):
    ctx.c2_stacks = C2_STACKS if cons >= 2 else 0
    record_rule('c2_grant', cons >= 2, '施放战技获得五次冷煮增伤', stacks=ctx.c2_stacks)
    if cons >= 2:
        report.activated_durations['c2'] = C2_DURATION


def c2_additive_damage(request, skill, report):
    ctx = request.character_states.get(CHARACTER_ID)
    if report is None or ctx is None or not ctx.c2_stacks:
        record_rule('c2_consume', False, '没有冷煮剩余次数或本次无命座报告')
        return 0
    caster = request.party[request.caster_index]
    if (not request.hit or caster.character.id == CHARACTER_ID
        or request.caster_index != request.active_index or skill.element != Element.CRYO
        or skill.damage_type not in ('normal', 'charged', 'plunge', 'skill', 'burst')):
        record_rule('c2_consume', False, '本段不是其他前台角色适用的冰元素命中')
        return 0
    source_index = next(i for i, m in enumerate(request.party) if m.character.id == CHARACTER_ID)
    record_rule('c2_consume', True, '前台其他角色冰伤命中消耗甜品并追加爱可菲攻击力倍率')
    ctx.c2_stacks -= 1
    report.c2_consumed += 1
    return C2_ATTACK_RATIO * resolve_member_stats(request, source_index)['attack']


# C4: Burst grants recovery uses, then each recovery tick resolves its mode.
def c4_on_burst(ctx, report, member, cons):
    ctx.c4_remaining = C4_USES if cons >= 4 and member.character.ascension >= 1 else 0
    record_rule('c4_grant', bool(ctx.c4_remaining), '施放爆发获得七次康复食疗治疗强化', uses=ctx.c4_remaining)
    if ctx.c4_remaining:
        report.activated_durations['c4'] = RECOVERY_DURATION + C4_RECOVERY_EXTENSION


def c4_on_recovery(request, effects, report, source_index, cons):
    ctx = request.character_states[CHARACTER_ID]
    if cons >= 4:
        probability = min(1, max(0, resolve_member_stats(request, source_index)['crit_rate']))
        report.c4_mode = ctx.c4_mode
        report.c4_probability = probability if ctx.c4_remaining else 0
        if ctx.c4_mode == 'triggered':
            if not ctx.c4_remaining:
                raise ValueError('C4 trigger requires remaining recovery uses')
            record_rule('c4_recovery', True, '康复食疗治疗翻倍并恢复两点元素能量')
            effects.healing_multiplier = C4_HEALING_MULTIPLIER
            ctx.c4_remaining -= 1
            report.c4_consumed = 1
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=CHARACTER_ID,
                target_id=CHARACTER_ID, amount=C4_ENERGY, reason='爱可菲四命'))
        elif ctx.c4_mode == 'expected' and ctx.c4_remaining:
            record_rule('c4_recovery', probability > 0, '按暴击率计算康复食疗治疗与回能期望', probability=probability)
            effects.healing_multiplier = 1 + (C4_HEALING_MULTIPLIER - 1) * probability
            if probability > 0:
                effects.energy_events.append(EnergyEvent(kind='expected_energy', source_id=CHARACTER_ID,
                    target_id=CHARACTER_ID, amount=C4_ENERGY * probability, probability=probability,
                    reason='爱可菲四命·期望回能'))


# C6: Skill resets uses; launching a follow-up consumes one even on a miss.
def c6_on_skill(ctx, effects, report, cons):
    ctx.c6_remaining = C6_USES if cons >= 6 else 0
    ctx.c6_ready = False
    record_rule('c6_grant', cons >= 6, '施放战技刷新六次特级冻霜芭菲', uses=ctx.c6_remaining)
    if cons >= 6:
        report.activated_durations['c6'] = next(
            e.duration for e in effects.periodic_effects if e.effect_id == 'escoffier.cold_storage')


def c6_on_followup(ctx, report, cons):
    if cons < 6 or not ctx.c6_remaining or not ctx.c6_ready:
        raise ValueError('C6 follow-up requires C6, remaining uses and c6_ready confirmation')
    # A launched follow-up spends a use even if that projectile misses.
    record_rule('c6_followup', True, '发射特级冻霜芭菲消耗一次，即使未命中')
    ctx.c6_remaining -= 1
    ctx.c6_ready = False
    report.c6_consumed = 1


def initialize_state(request):
    member = next((m for m in request.party if m.character.id == CHARACTER_ID), None)
    if member is None:
        return
    ctx = request.character_states.setdefault(CHARACTER_ID, EscoffierState())
    if not isinstance(ctx, EscoffierState):
        raise ValueError("Invalid Escoffier state")
    cons = constellation_level(member.character, member.constellation)
    if (ctx.c2_stacks and cons < 2) or (ctx.c4_remaining and (cons < 4 or member.character.ascension < 1)) or (
        (ctx.c6_remaining or ctx.c6_ready) and cons < 6
    ):
        raise ValueError('Escoffier state requires its source constellation and ascension')


def apply_hit_modifiers(request, resolution, context, effects):
    addition = c2_additive_damage(
        request,
        resolution.skill,
        effects.character_reports.get(CHARACTER_ID)
    )
    resolution.additive_base_damage += addition
    if addition:
        from gi_simulator.models.trace import BuffUsage, BuffOrigin
        resolution.modifier_usages.append(BuffUsage(name=COLD_COOK_NAME + '·附加伤害',
            origin=BuffOrigin(source='character:escoffier', mechanism_id='character:escoffier.c2_consume', owner_id=CHARACTER_ID),
            recipient_id=request.party[request.caster_index].character.id,
            values={'additive_base_damage': addition}, category='modifier'))


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != CHARACTER_ID or request.action.character_id != CHARACTER_ID:
        raise ValueError('Escoffier actions require Escoffier as caster')
    key, level = request.action.key, request.action.level
    base_level = level
    cons = constellation_level(caster, request.party[request.caster_index].constellation)
    combat = 'combat2' if key in ('skill', 'skill_tick', 'arkhe') else 'combat3' if key == 'burst' else 'combat1'
    level = DEFINITION.action_level(request, combat)
    if not 1 <= level <= 15:
        raise ValueError('Skill level must be between 1 and 15')
    basic_attacks = {
        'normal_attack_1': (normal_attack_1,),
        'normal_attack_2': (normal_attack_2,),
        'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
        'charged_attack': (charged_attack,),
        'plunge_collision': (plunge_collision,),
        'low_plunge': (low_plunge,),
        'high_plunge': (high_plunge,),
    }
    if key in basic_attacks:
        # These attacks do not trigger Escoffier's skill/burst-only resistance debuff.
        return ActionEffects(damages=[factory(level=level) for factory in basic_attacks[key]])
    if key not in ('skill', 'burst', 'skill_tick', 'arkhe', 'recovery_tick', 'c6_followup'):
        raise ValueError(f'Unsupported Escoffier action: {key}')
    ascension = caster.ascension

    effects = ActionEffects()
    if key == 'recovery_tick':
        if ascension < 1:
            raise ValueError('Recovery healing requires ascension 1')
        record_rule('recovery_heal', True, '康复食疗周期治疗当前前台角色')
        effects.healings.append(HealingEffect(
            healing=Healing(name=RECOVERY_NAME, multiplier=RECOVERY_PERCENT),
            target='active',
        ))
        return effects

    damage_factory = {'c6_followup': c6_followup, 'skill': skill_initial,
                      'skill_tick': skill_tick, 'arkhe': arkhe, 'burst': burst}
    effects.damages.append(damage_factory[key](level=level, level_mode='final'))
    if key == 'burst':
        prepare_burst_recovery(effects, caster, cons, ascension, level)
    elif key == 'skill':
        record_rule('cold_storage', True, '施放战技启动低温冷藏模式厨艺机关持续攻击效果')
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='escoffier.cold_storage', source_id=caster.id,
            name=SKILL_NAME, target='enemy',
            duration=semantic_parameter('cold_storage_duration', level), action=cast_skill_tick(level=base_level, level_mode=request.action.level_mode),
            # Upstream does not specify the tick interval as a numeric parameter.
            interval=None,
        ))

    apply_inspiration_shred(request, effects, caster, ascension)
    return effects


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', 'character:escoffier', message,
               mechanism_id='character:escoffier.' + key,
               status='triggered' if applied else 'skipped', owner_id=CHARACTER_ID, **details)


def prepare_burst_recovery(effects, caster, cons, ascension, level):
    """元素爆发的全队治疗与康复食疗周期。"""
    record_rule('burst_recovery', True, '元素爆发治疗全队，并按突破与命座设置康复食疗治疗周期')
    effects.healings.append(HealingEffect(
        healing=Healing(name=BURST_NAME,
                        multiplier=DEFINITION.named_parameter('burst_heal_percent', level) * 100,
                        flat=DEFINITION.named_parameter('burst_heal_flat', level)),
        target='party',
    ))
    if ascension >= 1:
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='escoffier.recovery', source_id=caster.id,
            name=RECOVERY_NAME, target='active', duration=RECOVERY_DURATION + (C4_RECOVERY_EXTENSION if cons >= 4 else 0),
            interval=RECOVERY_INTERVAL, action=recovery_tick(),
        ))


def apply_inspiration_shred(request, effects, caster, ascension):
    """灵感浸入调味：水冰角色人数决定抗性降低。"""
    if ascension < 4:
        record_rule('inspiration', False, '未解锁突破四天赋')
        return
    if not request.hit:
        record_rule('inspiration', False, '本次攻击未命中')
        return
    if ascension >= 4:
        count = sum(member.character.element in (Element.HYDRO, Element.CRYO)
                    for member in request.party)
        if count:
            amount = RESISTANCE_SHRED[count - 1]
            record_rule(
                'inspiration',
                True,
                '战技或爆发命中按水冰队友人数降低水冰抗性',
                members=count,
                resistance_shred=amount
            )
            effects.applied_effects.append(AppliedEffect(
                effect_id='escoffier.inspiration', source_id=caster.id, target='enemy',
                duration=SHRED_DURATION, buff=inspiration_shred(amount),
                origin=BuffOrigin(
                    source='character:escoffier',
                    mechanism_id='character:escoffier.inspiration',
                    owner_id=CHARACTER_ID
                ),
            ))
