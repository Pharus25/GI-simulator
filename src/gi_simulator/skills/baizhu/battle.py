"""白术的时间相关特例：护盾刷新节奏、产球、二命延迟与治疗、到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import LAST_SHIELD_FRAMES, REFRESH_FIRST, REFRESH_INTERVAL, C2_HIT_DELAY, C2_HEAL_DELAY

# 灵气脉在护盾刷新后 21 帧释放、8 帧飞行后命中（gcsim）；刷新时的治疗不等待它。
SPIRITVEIN_DELAY = 29
from .mechanics import EXPIRY_KEYS, REFRESHES, expire_in_place


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'baizhu.shield':
        period.first, period.interval, period.count = REFRESH_FIRST, REFRESH_INTERVAL, REFRESHES


def next_tick(ctx, effect, n):
    """最后一次结算是第 5 次刷新的护盾到期，而不是再过一个刷新间隔。"""
    return LAST_SHIELD_FRAMES if effect.effect_id == 'baizhu.shield' and n == REFRESHES - 2 else None


def resolved(ctx, execution, skill):
    """游丝徵灵第一次命中：3 或 4 个草元素微粒（各 50%）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'sprite' or not ctx.ready('particles'):
        return
    ctx.gate('particles', 120, inclusive=False)
    ctx.particles(4 if ctx.random() < .5 else 3, 'dendro')

def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    if key == 'spiritvein':
        return SPIRITVEIN_DELAY
    if key != 'c2_splice':
        return None
    ctx.schedule(ctx.frame + C2_HEAL_DELAY, lambda: ctx.start_action('c2_heal'))
    return C2_HIT_DELAY


def expire_period(ctx, key):
    if key == 'baizhu.shield':
        expire_in_place(ctx.world, 'pulse')


def expire_state(ctx, key, target):
    name = key.removeprefix('baizhu.')
    if not key.startswith('baizhu.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def charges(ctx, key):
    """一命：太素诊要可使用次数增加 1 次。"""
    from gi_simulator.models.constellations import constellation_level
    return 2 if key == 'skill' and constellation_level(ctx.member.character, ctx.member.constellation) >= 1 else 1


def on_event(ctx, event):
    """无郁稠密的护盾被击破：立即治疗并释放灵气脉（gcsim removeShield），下一次刷新不再重复。"""
    from gi_simulator.models.actions import ActionEffects
    from gi_simulator.models.events import ShieldEndEvent
    from .definition import SHIELD_NAME
    from .mechanics import shield_refresh
    state = ctx.state
    if (not isinstance(event, ShieldEndEvent) or event.reason != 'broken' or event.key != f'character:{ctx.owner}'
            or state is None or not state.pulse):
        return
    effects = ActionEffects()
    shield_refresh(ctx.world, effects, state, ctx.member)
    state.shield_broken = True
    ctx.run_effects(effects, SHIELD_NAME)


def battle_adapter():
    return BattleAdapter(on_event=on_event, normal_count=4, charges=charges, configure_period=configure_period, next_tick=next_tick,
                         resolved=resolved, followup_delay=followup_delay, expire_period=expire_period, expire_state=expire_state)
