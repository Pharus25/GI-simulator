"""阿蕾奇诺的时间相关特例：重击起手、勒令跳伤、产球、红死之宴冷却缩短、爆发清除战技冷却、二命 / 四命与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from .definition import (DEFINITION, DIRECTIVE_TICKS, MASQUE_CD_REDUCTION, C2_INTERVAL, C4_CD_REDUCTION, C4_ENERGY,
                         C4_INTERVAL, C4_NAME, CHARGED_WINDUP, BURST_SKILL_RESET, C2_DELAY, PARTICLE_COUNT,
                         PARTICLE_GATE_FRAMES, MASQUE_GATE_FRAMES)
from .mechanics import EXPIRY_KEYS, expire_in_place, masque_active, record_rule
from .models import ArlecchinoHitInputs

TALENT_CATEGORIES = {'directive_tick': 'skill', 'c2_bloodfire': 'skill'}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    """紧接普攻的重击提前 12 帧回收勒令与命中（gcsim 的起手缩短）。"""
    if key != 'charged_attack' or previous != 'normal':
        return
    for field in ('duration_frames', 'effect_frame'):
        if origins.get(field) == 'builtin':
            setattr(timing, field, max(0, getattr(timing, field) - CHARGED_WINDUP))
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [frame - CHARGED_WINDUP for frame in timing.hit_frames]
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = value - CHARGED_WINDUP


def prepare_hit(ctx, execution, hit):
    """红死之宴消耗生命之契与缩短战技冷却共用 0.03 秒间隔（gcsim 取 2 帧），由命中前的间隔状态决定。"""
    hit.character_inputs[ctx.owner] = ArlecchinoHitInputs(consume_ready=ctx.ready('masque'))


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'skill_cleave' and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(PARTICLE_COUNT, 'pyro')
    elif skill.damage_type == 'normal' and masque_active(ctx.world) and ctx.ready('masque'):
        # 红死之宴普攻命中消耗生命之契（在命中后结算，见 prepare_hit）时缩短战技冷却，0.03 秒一次。
        ctx.gate('masque', MASQUE_GATE_FRAMES)
        ctx.reduce_cooldown('skill', round(MASQUE_CD_REDUCTION * 60))


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') == 'burst':
        ctx.schedule(execution.start + BURST_SKILL_RESET, lambda: ctx.reset_cooldown('skill'))


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'arlecchino.directive':
        # 周期以战技开始为锚点；勒令在切斩命中时施加，首跳在施加 5 秒后。
        interval = round(DEFINITION.named_parameter('directive_interval', 10) * 60)
        period.first, period.interval, period.count = ctx.frame - execution.start + interval, interval, DIRECTIVE_TICKS


def allow_tick(ctx, effect):
    return effect.effect_id != 'arlecchino.directive' or bool(ctx.state and ctx.state.directive)


def state_event(ctx, event):
    """回收血偿勒令：四命缩短爆发冷却并回能，二命回收结时唤出厄月血火（各 10 秒一次）。"""
    if event.key != 'arlecchino.absorb':
        return False
    cons, level = _cons(ctx), int(event.amount or 0)
    if cons >= 4 and ctx.ready('c4'):
        ctx.gate('c4', C4_INTERVAL * 60)
        ctx.reduce_cooldown('burst', C4_CD_REDUCTION * 60)
        ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
            kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner, amount=C4_ENERGY, reason=C4_NAME)]), C4_NAME)
        record_rule('c4', True, '回收血偿勒令：爆发冷却缩短并恢复能量')
    if cons >= 2 and level >= 2 and ctx.member.character.ascension >= 1 and ctx.ready('c2'):
        ctx.gate('c2', C2_INTERVAL * 60)
        record_rule('c2', True, '回收血偿勒令·结：唤出厄月血火')
        ctx.schedule(ctx.frame + C2_DELAY, lambda: ctx.start_action('c2_bloodfire'))
    return True


def expire_state(ctx, key, target):
    name = key.removeprefix('arlecchino.')
    if not key.startswith('arlecchino.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=6, adjust_timing=adjust_timing, prepare_hit=prepare_hit, resolved=resolved,
                         sample_cast=sample_cast,
                         configure_period=configure_period, allow_tick=allow_tick, state_event=state_event,
                         expire_state=expire_state, talent_categories=TALENT_CATEGORIES)
