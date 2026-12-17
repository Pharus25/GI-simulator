"""卡齐娜的时间相关特例：搭乘/脱离战技替换、搭乘普攻、独立转转周期、产球、一命拾取晶片、六命护盾替换/摧毁。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEndEvent, ShieldEvent
from .definition import PARTICLE_CHANCE, PARTICLE_GATE_FRAMES
from .mechanics import (
    EXPIRY_KEYS, TWIRLY_PERIOD, expire_in_place, independent_period, trigger_c6,
)

TALENT_CATEGORIES = {
    'skill_ride': 'skill',
    'skill_dismount': 'skill',
    'ride_slam': 'skill',
    'twirly_tick': 'skill',
}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """冲天转转存在时战技替换为搭乘/脱离；搭乘时普攻改为冲击地面。"""
    if state is None or not state.twirly_active:
        return key
    if key in ('skill', 'skill_hold'):
        return 'skill_dismount' if state.mounted else 'skill_ride'
    if state.mounted and key.startswith('normal_attack_'):
        return 'ride_slam'
    return key


def _pickup_shards(ctx):
    """一命：搭乘或脱离冲天转转时拾取附近可拾取的结晶晶片。"""
    if _cons(ctx) < 1:
        return
    for shard in ctx.crystallize_shards():
        if shard.pickup <= ctx.frame < shard.expires:
            ctx.pick_up_crystallize(shard.identity)


def battle_adapter():
    # 记录已登记护盾的 protects 属性（'active' / 'target'），以便在 ShieldEndEvent 时准确判断是否保护当前前台。
    shield_protects: dict[str, str] = {}

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if execution.actor != ctx.owner:
            return
        if key == 'skill_hold':
            ctx.schedule(ctx.frame, lambda: _pickup_shards(ctx))
        elif key == 'skill_ride':
            ctx.cancel_period(TWIRLY_PERIOD)
            ctx.schedule(ctx.frame, lambda: _pickup_shards(ctx))
        elif key == 'skill_dismount':
            ctx.schedule(ctx.frame, lambda: _pickup_shards(ctx))

    def allow_tick(ctx, effect):
        if effect.effect_id != TWIRLY_PERIOD:
            return True
        state = ctx.state
        return state is not None and state.twirly_active and not state.mounted and state.nightsoul >= 0.001

    def state_event(ctx, event):
        if event.key == 'kachina.blessing' and event.operation == 'clear':
            ctx.cancel_period(TWIRLY_PERIOD)
            return True
        return False

    def party_switch(ctx, previous, current):
        """卡齐娜搭乘冲天转转时退场，自动转为独立存在并启动周期攻击。"""
        state = ctx.state
        if previous != ctx.owner or state is None or not state.twirly_active or not state.mounted:
            return
        state.mounted = False
        ctx.start_period(independent_period(state.skill_level))
        _pickup_shards(ctx)

    def resolved(ctx, execution, skill):
        """冲天转转（独立/搭乘）命中时按 1:2 概率产 0~1 个岩元素微粒（0.2 秒冷却）。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in ('twirly_independent', 'twirly_ride') and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=False)
            if ctx.random() >= (1 - PARTICLE_CHANCE):
                ctx.particles(1, 'geo')

    def on_event(ctx, event):
        state = ctx.state
        if state is None:
            return
        if isinstance(event, ShieldEvent) and event.duration:
            # BattleRuntime 在 shields.add(event) 之前分发 on_event，此时 ctx.shield 返回将被替换的旧护盾。
            existing = ctx.shield(event.shield_key)
            same_slot = (
                existing is not None
                and existing.protects == event.protects
                and (existing.protects == 'active' or existing.target_id == event.target_id)
            )
            protects_active = existing is not None and (
                existing.protects == 'active' or existing.target_id == ctx.active_id
            )
            shield_protects[event.shield_key] = event.protects
            if same_slot and protects_active and _cons(ctx) >= 6 and state.c6_ready:
                effects = ActionEffects()
                trigger_c6(state, effects)
                ctx.run_effects(effects, '这一次，我一定要赢')
        elif isinstance(event, ShieldEndEvent) and event.reason in ('broken', 'replaced'):
            protects = shield_protects.pop(event.key, None)
            protects_active = protects == 'active' or (event.target_id is None or event.target_id == ctx.active_id)
            if protects_active and _cons(ctx) >= 6 and state.c6_ready:
                effects = ActionEffects()
                trigger_c6(state, effects)
                ctx.run_effects(effects, '这一次，我一定要赢')

    def followup_delay(ctx, followup, ordinal):
        source = followup.skill.source
        if source is not None and source.character_id == ctx.owner and source.key == 'c6_blast':
            return 0
        return None

    def expire_state(ctx, key, target):
        name = key.removeprefix('kachina.')
        if not key.startswith('kachina.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        talent_categories=TALENT_CATEGORIES,
        uncounted_keys={'ride_slam'},
        resolve_action=resolve_action,
        sample_cast=sample_cast,
        allow_tick=allow_tick,
        state_event=state_event,
        party_switch=party_switch,
        resolved=resolved,
        on_event=on_event,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )
