"""叶洛亚的时间相关特例：战技产球、一命回能、二命阿咚延迟与状态到期；伤害规则留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent
from .definition import C1_ENERGY, C1_INTERVAL, C1_NAME, C2_DELAY_FRAMES, PARTICLE_GATE_FRAMES
from .mechanics import EXPIRY_KEYS, SKILL_KEYS, add_construct_stacks, cons_of, expire_in_place, record_rule

GEO_REACTIONS = frozenset({Reaction.CRYSTALLIZE, Reaction.LUNAR_CRYSTALLIZE})


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return C2_DELAY_FRAMES if key == 'c2_hit' else None


def resolved(ctx, execution, skill):
    """衔莺破晓命中：产生 4 或 5 个岩元素微粒（各 50%，gcsim），0.5 秒一次。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in SKILL_KEYS:
        return
    if not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    ctx.particles(5 if ctx.random() < .5 else 4, 'geo')


def on_event(ctx, event):
    """一命：叶洛亚在场上时自身触发结晶或月结晶，恢复 12 点元素能量，15 秒一次。"""
    if (not isinstance(event, ReactionEvent) or event.reaction not in GEO_REACTIONS or event.source_id != ctx.owner
            or ctx.active_id != ctx.owner or cons_of(ctx.member) < 1 or not ctx.ready('c1')):
        return
    ctx.gate('c1', C1_INTERVAL * 60, inclusive=True)
    record_rule('c1', True, '叶洛亚触发岩元素相关反应，恢复元素能量', energy=C1_ENERGY)
    ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
        kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner, amount=C1_ENERGY, reason=C1_NAME)]), C1_NAME)


def on_construct(ctx, owner, key):
    """魇夜的莺歌期间创造岩元素创造物：额外获得夜莺之歌；月笼由 ``reaction_state`` 处理。"""
    if key != 'moondrift' and ctx.state is not None:
        add_construct_stacks(ctx.state, 1, '创造岩元素创造物')


def expire_state(ctx, key, target):
    name = key.removeprefix('illuga.')
    if not key.startswith('illuga.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, followup_delay=followup_delay, resolved=resolved, on_event=on_event, on_construct=on_construct,
                         expire_state=expire_state)
