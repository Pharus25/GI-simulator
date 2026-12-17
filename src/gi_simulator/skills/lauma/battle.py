"""菈乌玛的时间相关特例：长按消耗草露、霜林圣域节奏与产球、六命延迟、一命治疗与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from .definition import (MAX_DEW, HOLD_DEW_FRAME, SANCTUARY_FIRST, SANCTUARY_TICKS, PARTICLE_GATE_FRAMES,
                         PARTICLE_DOUBLE_CHANCE, C6_DELAY_FRAMES, C1_INTERVAL)
from .mechanics import EXPIRY_KEYS, expire_in_place
from .models import LaumaInputs

C1_HEAL_DELAY_FRAMES = 5


def sample_cast(ctx, execution):
    """长按：消耗至多三枚草露（第 29 帧），把数量交给动作规则。"""
    if getattr(execution.action, 'key', '') != 'skill_hold':
        return
    dew = min(MAX_DEW, ctx.reaction_context.dew)
    if dew < 1:
        raise ValueError('lauma.skill_hold requires at least one Verdant Dew')
    ctx.consume_verdant_dew(dew)
    execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = LaumaInputs(dew=dew)


def configure_period(ctx, execution, effect, period):
    """首跳在施放后第 62 帧；长按的周期锚点是其生效帧（第 29 帧）。"""
    if effect.effect_id != 'lauma.sanctuary':
        return
    hold = getattr(execution.action, 'key', '') == 'skill_hold'
    period.first = SANCTUARY_FIRST - (HOLD_DEW_FRAME if hold else 0)
    period.count = SANCTUARY_TICKS


def resolved(ctx, execution, skill):
    """霜林圣域命中：3.3 秒内一次，1 个草元素微粒（30% 为 2 个；gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'sanctuary' or not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    ctx.particles(2 if ctx.random() < PARTICLE_DOUBLE_CHANCE else 1, 'dendro')


def on_event(ctx, event):
    """一命：生之纺线期间队伍触发月绽放，1.9 秒一次为当前场上角色治疗。"""
    if not isinstance(event, ReactionEvent) or event.reaction != Reaction.LUNAR_BLOOM:
        return
    state = ctx.state
    if state is None or not state.c1_active or not ctx.ready('c1'):
        return
    ctx.gate('c1', round(C1_INTERVAL * 60), inclusive=True)
    ctx.schedule(ctx.frame + C1_HEAL_DELAY_FRAMES, lambda: ctx.start_action('c1_heal') if ctx.state.c1_active else None)


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return C6_DELAY_FRAMES if key == 'c6_sanctuary_bloom' else None


def expire_period(ctx, key):
    if key == 'lauma.sanctuary':
        expire_in_place(ctx.world, 'sanctuary')


def expire_state(ctx, key, target):
    name = key.removeprefix('lauma.')
    if not key.startswith('lauma.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, sample_cast=sample_cast, configure_period=configure_period, resolved=resolved,
                         on_event=on_event, followup_delay=followup_delay, expire_period=expire_period,
                         expire_state=expire_state)
