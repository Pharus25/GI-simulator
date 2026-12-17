"""旅行者（雷）的时间相关特例：
- 雷影剑支持 hits=1~3、max_amulets、amulet_delay，施放时锁面板；每道命中产 1 颗雷元素微粒并生成 1 枚丰穰勾玉；
- 施放后 max(amulet_delay, 107) 帧由当时场上角色一次全部拾取；突破一：其他角色拾取时每枚缩短战技冷却 1.5 秒；
- 雷轰电转施放第 0 帧锁定威光落雷面板，雷霆绕身 12 秒从施放起算（不随顿帧延长）；
- 场上角色普攻/重击命中后 1 帧召唤威光落雷（30 帧限频，不触发自身）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.skills.traveler import NORMAL_COUNT
from .definition import (
    A1_CD_REDUCTION_FRAMES,
    A1_NAME,
    BURST_LIGHTNING_DELAY_FRAMES,
    BURST_TRIGGER_ICD_FRAMES,
    CHARACTER_ID,
    SKILL_HIT_FRAME,
    SKILL_NAME,
    SKILL_PARAMS,
    SKILL_PARTICLES_PER_HIT,
)
from .mechanics import (
    EXPIRY_KEYS,
    collect_amulets_effects,
    expire_in_place,
    parse_skill_params,
    record_rule,
)

ACTION_PARAMS = {'skill': SKILL_PARAMS}
TALENT_CATEGORIES = {'falling_thunder': 'burst'}


def battle_adapter() -> BattleAdapter:
    burst_snapshot = {'snap': None}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'skill':
            hits, _, _ = parse_skill_params(ctx.action_params)
            timing.hit_frames = [SKILL_HIT_FRAME] * hits

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            _, _, delay = parse_skill_params(getattr(execution.action, 'params', None))
            version = ctx.version('travelerelectro.amulets')

            def pickup():
                if not ctx.current('travelerelectro.amulets', version):
                    return
                state = ctx.state
                if state is None or state.amulets <= 0:
                    return
                count = state.amulets
                collector_index = ctx.world.active_index
                effects = collect_amulets_effects(ctx.world, collector_index)
                if effects.applied_effects or effects.energy_events:
                    ctx.run_effects(effects, SKILL_NAME)
                if ctx.member.character.ascension >= 1 and collector_index != ctx.index:
                    ctx.reduce_cooldown('skill', A1_CD_REDUCTION_FRAMES * count)
                    record_rule('a1', True, f'{A1_NAME}：缩短雷影剑冷却 {count * 1.5} 秒', amulets=count)

            ctx.schedule(execution.start + delay, pickup)
        elif key == 'burst':
            frozen = capture_stat_snapshot(ctx.world, ctx.index)
            burst_snapshot['snap'] = frozen
            ctx.log('stat_snapshot', action='falling_thunder', buffs=[entry.buff.name for entry in frozen.buffs])

    def resolved(ctx, execution, skill):
        source = getattr(skill, 'source', None)
        if source is None or source.character_id != CHARACTER_ID or source.key != 'skill_blade':
            return
        ctx.particles(SKILL_PARTICLES_PER_HIT, 'electro')
        state = ctx.state
        if state is not None and state.amulets < state.max_amulets:
            state.amulets += 1

    def observe_hit(ctx, execution, skill):
        state = ctx.state
        if state is None or not state.burst_active:
            return
        if execution.actor != ctx.active_id:
            return
        if skill.damage_type not in ('normal', 'charged'):
            return
        if not ctx.ready('travelerelectro.burst_icd'):
            return
        ctx.gate('travelerelectro.burst_icd', BURST_TRIGGER_ICD_FRAMES, inclusive=False)
        snap = burst_snapshot['snap']
        ctx.schedule(
            ctx.frame + BURST_LIGHTNING_DELAY_FRAMES,
            lambda s=snap: ctx.start_action('falling_thunder', snapshot=s),
        )
        record_rule('burst', True, '雷霆绕身触发威光落雷', actor=execution.actor, damage_type=skill.damage_type)

    def expire_state(ctx, key, target):
        name = key.removeprefix('travelerelectro.')
        if not key.startswith('travelerelectro.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        expire_state=expire_state,
    )
