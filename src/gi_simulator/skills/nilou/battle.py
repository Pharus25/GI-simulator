"""妮露的时间相关特例：舞步动作映射、净天水环节奏、产球、永世流沔延迟、离场与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import AEON_DELAY_FRAMES, AURA_INTERVAL_FRAMES
from .mechanics import DANCE, EXPIRY_KEYS, WHIRL, expire_in_place, leave_field_in_place

TALENT_CATEGORIES = {**{k: 'skill' for k in DANCE}, **{k: 'skill' for k in WHIRL}}
STEP_KEYS = {*DANCE.values(), *WHIRL.values()}


def resolve_action(state, key):
    if state is None:
        return key
    if (state.pirouette or state.prayer) and key.startswith('normal_attack'):
        return f'dance_{state.step + 1}'
    if state.pirouette and key == 'skill':
        return f'whirl_{state.step + 1}'
    return key


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'nilou.aura':
        period.first, period.interval = 0, AURA_INTERVAL_FRAMES


def resolved(ctx, execution, skill):
    """产球：战技命中 1 或 2 个（各 50%）；翩转期间舞步命中 1 个（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'skill' and ctx.ready('skill_particles'):
        ctx.gate('skill_particles', 6, inclusive=True)
        ctx.particles(2 if ctx.random() < .5 else 1, 'hydro')
    elif (source.key in STEP_KEYS and (ctx.state.pirouette or source.key in ('luminous_illusion', 'water_wheel'))
          and ctx.ready('step_particles')):
        ctx.gate('step_particles', 6, inclusive=True)
        ctx.particles(1, 'hydro')


def before_switch(ctx):
    leave_field_in_place(ctx.world)
    ctx.invalidate_state('nilou.pirouette')
    ctx.invalidate_state('nilou.prayer')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return AEON_DELAY_FRAMES if key == 'lingering_aeon' else None


def expire_period(ctx, key):
    if key == 'nilou.aura':
        expire_in_place(ctx.world, 'aura')


def expire_state(ctx, key, target):
    name = key.removeprefix('nilou.')
    if not key.startswith('nilou.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, talent_categories=TALENT_CATEGORIES, resolve_action=resolve_action,
                         configure_period=configure_period, resolved=resolved, before_switch=before_switch,
                         followup_delay=followup_delay, expire_period=expire_period, expire_state=expire_state)
