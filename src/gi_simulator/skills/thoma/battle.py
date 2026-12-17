"""托马的时间相关特例：炽火崩破协调触发、战技自附着与产球、护盾叠加与受击减冷却。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import watch_normal_attacks
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A1_DURATION_FRAMES, A1_ICD_FRAMES, C1_CD_REDUCTION_SECONDS, C1_COOLDOWN_FRAMES, C4_ENERGY_RESTORE,
    C4_NAME, CHARACTER_ID, COLLAPSE_GATE_FRAMES, PARTICLE_CHANCE_4, PARTICLE_ICD_FRAMES, SHIELD_NAME,
    SKILL_SELF_AURA_FRAMES,
)
from .mechanics import ID, grant_shield, record_rule

SHIELD_KEY = f'character:{CHARACTER_ID}'
SKILL_SELF_AURA_FRAME = 9
SKILL_SHIELD_FRAME = 10  # gcsim: frame 9 genShield -> Tasks.Add(..., 1)
C4_ENERGY_FRAME = 8  # gcsim: burst.go Tasks.Add(AddEnergy(15), 8)


def initialize(ctx, supplied):
    if ctx.state is not None:
        ctx.state.defer_shield = True


def prepare_inputs(ctx, execution):
    """炽火大铠期间，当前场上角色开始普通攻击时触发炽火崩破，每 1 秒至多一次。"""
    watch_normal_attacks(
        ctx,
        execution,
        'fiery_collapse',
        COLLAPSE_GATE_FRAMES,
        lambda: bool(ctx.state and ctx.state.burst_active),
        lambda: ctx.schedule(ctx.frame, lambda: ctx.state.burst_active and ctx.start_action('fiery_collapse')),
        delay_key='xingqiu',
        inclusive=True,
    )


def _grant_battle_shield(ctx, kind):
    if ctx.state is None:
        return
    existing = ctx.shield(SHIELD_KEY)
    existing_hp = existing.hp if existing is not None else 0.0
    a1_ready = ctx.ready('a1')
    prev_stacks = ctx.state.a1_stacks
    effects = ActionEffects()
    grant_shield(ctx.world, effects, ctx.state, ctx.member, kind=kind, existing_hp=existing_hp, a1_ready=a1_ready)
    if ctx.state.a1_stacks > prev_stacks:
        ctx.gate('a1', A1_ICD_FRAMES, inclusive=True)
        version = ctx.version('a1')

        def expire_a1():
            if ctx.current('a1', version) and ctx.state is not None:
                ctx.state.a1_stacks = 0

        ctx.schedule(ctx.frame + A1_DURATION_FRAMES, expire_a1)
    ctx.run_effects(effects, SHIELD_NAME)


def sample_cast(ctx, execution):
    if execution.actor != ctx.owner or execution.background:
        return
    key = getattr(execution.action, 'key', '')
    if key == 'skill':
        ctx.schedule(execution.start + SKILL_SELF_AURA_FRAME,
                     lambda: ctx.apply_self_aura('pyro', SKILL_SELF_AURA_FRAMES))
        ctx.schedule(execution.start + SKILL_SHIELD_FRAME,
                     lambda: _grant_battle_shield(ctx, 'skill'))
    elif key == 'burst' and constellation_level(ctx.member.character, ctx.member.constellation) >= 4:
        from gi_simulator.models.events import EnergyEvent

        def restore_c4():
            record_rule('c4', True, f'{C4_NAME}恢复元素能量', amount=C4_ENERGY_RESTORE)
            ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY_RESTORE, reason=C4_NAME,
            )]), C4_NAME)

        ctx.schedule(execution.start + C4_ENERGY_FRAME, restore_c4)


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'skill_damage':
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_ICD_FRAMES, inclusive=True)
            ctx.particles(4 if ctx.random() < PARTICLE_CHANCE_4 else 3, 'pyro')
    elif source.key == 'fiery_collapse':
        ctx.schedule(ctx.frame + 1, lambda: _grant_battle_shield(ctx, 'burst'))


def party_switch(ctx, previous, current):
    """甲衣交叠：切人时清除已叠加层数（同 gcsim OnCharacterSwap）。"""
    if previous != current and ctx.state is not None and ctx.state.a1_stacks:
        ctx.state.a1_stacks = 0
        ctx.version('a1')


def shield_damaged(ctx, key, damage):
    """一命：处于托马烈烧佑命护盾庇护下的其他角色受到攻击时，E/Q 冷却各减少 3 秒（20 秒冷却）。"""
    if key != SHIELD_KEY or ctx.state is None:
        return
    if (constellation_level(ctx.member.character, ctx.member.constellation) >= 1
            and ctx.active_id != ctx.owner and ctx.ready('c1')):
        ctx.gate('c1', C1_COOLDOWN_FRAMES, inclusive=False)
        ctx.reduce_cooldown('skill', C1_CD_REDUCTION_SECONDS * 60)
        ctx.reduce_cooldown('burst', C1_CD_REDUCTION_SECONDS * 60)
        record_rule('c1', True, '一命受击减少战技与爆发冷却', reduction=C1_CD_REDUCTION_SECONDS)


def expire_state(ctx, key, target):
    if key == 'thoma.burst':
        if ctx.state is not None:
            ctx.state.burst_active = False
        return True
    return False


def battle_adapter():
    return BattleAdapter(
        normal_count=4,
        initialize=initialize,
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        resolved=resolved,
        party_switch=party_switch,
        shield_damaged=shield_damaged,
        expire_state=expire_state,
    )
