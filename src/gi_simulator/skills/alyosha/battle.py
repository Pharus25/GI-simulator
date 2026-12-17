"""阿罗夏的时间相关特例：弋猎印记的延后结算、战技产球、轰霆猎场与图加林的时序、辉映同步、一命回能与状态到期；
伤害与治疗规则留在 mechanics，由这里启动的后台动作结算。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent
from gi_simulator.skills.stellar import current_radiance
from .definition import (DEFINITION, C1_ENERGY, C1_INTERVAL, C1_NAME, FIELD_FIRST_FRAMES, FIELD_INTERVAL_FRAMES,
                         MARK_DELAY_FRAMES, MARK_NAME, PARTICLE_GATE_FRAMES, SKILL_PARTICLES, TUGARIN_DELAY_FRAMES)
from .mechanics import (EXPIRY_KEYS, SKILL_COMPONENTS, burst_duration, cons_of, expire_in_place, mark_hit,
                        mark_source, record_rule)
from .models import AlyoshaInputs

# 「雷元素相关反应」（gcsim 的一命监听）：超载、感电、月感电、超导、星超导、超绽放、原激化、超激化，以及雷元素的扩散与结晶。
ELECTRO_REACTIONS = frozenset({Reaction.OVERLOADED, Reaction.ELECTRO_CHARGED, Reaction.LUNAR_CHARGED,
                               Reaction.SUPERCONDUCT, Reaction.STELLAR_CONDUCT, Reaction.HYPERBLOOM, Reaction.QUICKEN,
                               Reaction.AGGRAVATE})
ELEMENTAL_REACTIONS = frozenset({Reaction.SWIRL, Reaction.CRYSTALLIZE})


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def electro_related(event):
    if event.reaction in ELECTRO_REACTIONS:
        return True
    return event.reaction in ELEMENTAL_REACTIONS and any(e.name == 'ELECTRO' for e in event.elements)


def battle_adapter():
    # 每场战斗独立：爆发版本（新的施放使旧的轰霆猎场停止）。
    timers = {'burst': 0}

    def settle_mark(ctx, can_apply):
        effects = ActionEffects()
        if mark_hit(ctx.state, ctx.member, can_apply, effects) is not None:
            ctx.run_effects(effects, MARK_NAME)

    def field_tick(ctx, token, end):
        """持续时间内每 118 帧一次猎场伤害；图加林在 39 帧后攻击（gcsim 不再检查持续时间）。"""
        if token != timers['burst'] or ctx.frame >= end:
            return
        ctx.start_action('field_tick')
        ctx.schedule(ctx.frame + TUGARIN_DELAY_FRAMES, lambda: ctx.start_action('tugarin'))
        ctx.schedule(ctx.frame + FIELD_INTERVAL_FRAMES, lambda: field_tick(ctx, token, end))

    def prepare_inputs(ctx, execution):
        sync_radiance(ctx)
        if execution.actor == ctx.owner:
            ctx.world.character_inputs[ctx.owner] = AlyoshaInputs(defer=True)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or execution.background or getattr(execution.action, 'key', '') != 'burst':
            return
        timers['burst'] += 1
        token = timers['burst']
        level = DEFINITION.action_level(ctx.world, 'combat3')
        end = ctx.frame + round(burst_duration(ctx.member, level) * 60)
        ctx.schedule(ctx.frame + FIELD_FIRST_FRAMES, lambda: field_tick(ctx, token, end))

    def resolved(ctx, execution, skill):
        """战技命中产生 5 个雷元素微粒（0.5 秒一次）；普攻第四段、战技与图加林命中后 6 帧结算弋猎印记。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in SKILL_COMPONENTS.values() and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, 'electro')
        can_apply = mark_source(ctx.world, skill)
        if can_apply is not None:
            ctx.schedule(ctx.frame + MARK_DELAY_FRAMES, lambda: settle_mark(ctx, can_apply))

    def on_event(ctx, event):
        """一命：队伍中的角色触发雷元素相关反应，恢复 15 点元素能量，18 秒一次。"""
        if (not isinstance(event, ReactionEvent) or not electro_related(event) or cons_of(ctx.member) < 1
                or not ctx.ready('c1')):
            return
        ctx.gate('c1', C1_INTERVAL * 60, inclusive=True)
        record_rule('c1', True, '队伍触发雷元素相关反应，恢复元素能量', reaction=event.reaction.value, energy=C1_ENERGY)
        ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
            kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner, amount=C1_ENERGY, reason=C1_NAME)]),
            C1_NAME)

    def expire_state(ctx, key, target):
        name = key.removeprefix('alyosha.')
        if not key.startswith('alyosha.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=4, prepare_inputs=prepare_inputs, sample_cast=sample_cast, resolved=resolved,
                         on_event=on_event, expire_state=expire_state)
