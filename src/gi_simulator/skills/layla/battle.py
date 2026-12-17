"""莱依拉的时间相关特例：安眠帷幕护盾刷新、晚星与飞星调度、双产球限频、爆发星光弹与四命启明。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import ActionEffects, AppliedEffect, SkillAction
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEndEvent
from .definition import (
    BURST_DEFAULT_TRAVEL_FRAMES,
    BURST_FIRST_SEARCH_FRAME,
    BURST_PARAMS,
    BURST_SEARCH_INTERVAL_FRAMES,
    BURST_TICK_RELEASE_FRAMES,
    C4_BUFF_NAME,
    C4_EFFECT_ID,
    C4_REMOVE_DELAY_FRAMES,
    C6_STAR_INTERVAL_FRAMES,
    CHARACTER_ID,
    DEFINITION,
    ENERGY_MAX,
    PARTICLE_BONUS_CHANCE,
    PARTICLE_ICD_FRAMES,
    SHIELD_KEY,
    SHIELD_NAME,
    SKILL_EFFECT_FRAME,
    SKILL_SELF_AURA_FRAMES,
    STAR_ACQUIRE_DELAY_FRAMES,
    STAR_BURST_ICD_FRAMES,
    STAR_INTERVAL_FRAMES,
    STAR_MAX,
    STAR_SHOOT_DELAY_FRAMES,
    STAR_SHOOT_INTERVAL_FRAMES,
    STAR_SKILL_ICD_FRAMES,
    STAR_TRAVEL_FRAMES,
)
from .mechanics import add_night_stars_to_state, c4_applied_effects, record_rule, shield_event
from .models import LaylaInputs, LaylaState

STAR_SKILL_GATE = 'layla.star_skill_icd'
STAR_BURST_GATE = 'layla.star_burst_icd'
PARTICLE_GATE_1 = 'layla.particle_icd_1'
PARTICLE_GATE_2 = 'layla.particle_icd_2'

ACTION_PARAMS = {
    'burst': BURST_PARAMS,
    'shooting_star': frozenset(('travel',)),
    'starlight_slug': frozenset(('travel',)),
}
TALENT_CATEGORIES = {
    'shooting_star': 'skill',
    'starlight_slug': 'burst',
}


def _party_index(world, character_id: int) -> int | None:
    return next((idx for idx, member in enumerate(world.party) if member.character.id == character_id), None)


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _skill_level(ctx) -> int:
    from gi_simulator.skills import team_skill_bonus
    base = ctx.member.talents.skill if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(
        'combat2',
        base,
        _cons(ctx),
        'base',
        team_bonus=team_skill_bonus(ctx.world),
    )


def _burst_level(ctx) -> int:
    base = ctx.member.talents.burst if ctx.member.talents is not None else 10
    return DEFINITION.talent_level('combat3', base, _cons(ctx), 'base')


def _is_skill_cast(actor, action) -> bool:
    key = getattr(action, 'key', '')
    if key in ('skill', 'skill_hold'):
        return True
    reg = character_registration(actor)
    return key in getattr(reg, 'skill_casts', ())


def adjust_timing(ctx, key, previous, timing, origins):
    del previous
    if key == 'shooting_star':
        travel = ctx.action_params.get('travel', STAR_TRAVEL_FRAMES[0])
        if origins.get('hit_frames') == 'builtin':
            timing.hit_frames = [float(travel)]
        return
    if key == 'starlight_slug':
        travel = ctx.action_params.get('travel', BURST_DEFAULT_TRAVEL_FRAMES)
        if origins.get('hit_frames') == 'builtin':
            timing.hit_frames = [float(travel)]


def battle_adapter() -> BattleAdapter:
    tracker = {
        'star_tick_src': 0,
        'shoot_star_src': 0,
        'particle_cb_switch': False,
        'burst_cast_hp': None,
    }
    seen_casts: dict[int, object] = {}
    round_particle_keys: dict[int, str] = {}
    c4_tokens: dict[int, int] = {}
    c4_removal_scheduled: set[int] = set()

    def initialize(ctx, supplied):
        if not supplied or ctx.state is None:
            ctx.world.character_states[CHARACTER_ID] = LaylaState(battle_managed=True)
        else:
            ctx.state.battle_managed = True

    def _add_night_stars(ctx, count: int, icd_kind: str) -> None:
        state = ctx.state
        if state is None or state.shooting_stars:
            return
        if icd_kind == 'skill':
            if not ctx.ready(STAR_SKILL_GATE):
                return
            ctx.gate(STAR_SKILL_GATE, STAR_SKILL_ICD_FRAMES, inclusive=True)
        elif icd_kind == 'burst':
            if not ctx.ready(STAR_BURST_GATE):
                return
            ctx.gate(STAR_BURST_GATE, STAR_BURST_ICD_FRAMES, inclusive=True)

        gained = add_night_stars_to_state(state, count, ascension=ctx.member.character.ascension)
        if gained > 0:
            ctx.log('layla_add_stars', stars=state.night_stars, a1_stacks=state.a1_stacks)

        if state.night_stars == STAR_MAX and not state.shooting_stars:
            state.shooting_stars = True
            tracker['shoot_star_src'] += 1
            src = tracker['shoot_star_src']
            particle_key = PARTICLE_GATE_2 if tracker['particle_cb_switch'] else PARTICLE_GATE_1
            tracker['particle_cb_switch'] = not tracker['particle_cb_switch']
            round_particle_keys[src] = particle_key
            ctx.schedule(
                ctx.frame + STAR_ACQUIRE_DELAY_FRAMES,
                lambda: _shoot_stars(ctx, src, found_target=False),
            )

    def _tick_night_star(ctx, src: int, add_star: bool) -> None:
        if tracker['star_tick_src'] != src:
            return
        if ctx.shield(SHIELD_KEY) is None:
            return
        if add_star:
            _add_night_stars(ctx, 1, 'skill')
        interval = C6_STAR_INTERVAL_FRAMES if _cons(ctx) >= 6 else STAR_INTERVAL_FRAMES
        ctx.schedule(ctx.frame + interval, lambda: _tick_night_star(ctx, src, True))

    def _apply_c4(ctx) -> None:
        effects = ActionEffects(applied_effects=c4_applied_effects(ctx.world))
        for member in ctx.world.party:
            mid = member.character.id
            c4_tokens[mid] = c4_tokens.get(mid, 0) + 1
            c4_removal_scheduled.discard(mid)
        ctx.run_effects(effects, C4_BUFF_NAME)

    def _remove_c4(ctx, target_id: int, token: int) -> None:
        if c4_tokens.get(target_id) != token:
            return
        for member in ctx.world.party:
            if member.character.id == target_id:
                member.buffs[:] = [
                    entry
                    for entry in member.buffs
                    if not (
                        isinstance(entry, AppliedEffect)
                        and entry.source_id == CHARACTER_ID
                        and entry.effect_id == C4_EFFECT_ID
                    )
                ]
                break

    def _shoot_stars(ctx, src: int, *, found_target: bool) -> None:
        state = ctx.state
        if tracker['shoot_star_src'] != src or state is None or not state.shooting_stars:
            return
        if not found_target:
            # 单目标模型中敌人始终在索敌范围内，第 +6 帧索敌后再过 30 帧开始发射
            ctx.schedule(
                ctx.frame + STAR_SHOOT_DELAY_FRAMES,
                lambda: _shoot_stars(ctx, src, found_target=True),
            )
            return

        stars = state.night_stars
        if stars <= 0:
            state.shooting_stars = False
            return

        if stars == STAR_MAX and _cons(ctx) >= 4:
            _apply_c4(ctx)

        travel = STAR_TRAVEL_FRAMES[len(STAR_TRAVEL_FRAMES) - stars]
        idx = _party_index(ctx.world, ctx.owner)
        hp = resolve_member_stats(ctx.world, idx)['hp'] if idx is not None else 0.0
        skill_level = _skill_level(ctx)
        action = DEFINITION.action('shooting_star', skill_level, 'final').model_copy(
            update={'params': {'travel': travel}}
        )
        exec_obj = ctx.start_action(
            action,
            inputs={CHARACTER_ID: LaylaInputs(shooting_star_hp=hp)},
        )
        round_particle_keys[id(exec_obj)] = round_particle_keys.get(src, PARTICLE_GATE_1)

        stars -= 1
        state.night_stars = stars
        if stars > 0:
            ctx.schedule(
                ctx.frame + STAR_SHOOT_INTERVAL_FRAMES,
                lambda: _shoot_stars(ctx, src, found_target=True),
            )
            return

        state.shooting_stars = False
        tracker['star_tick_src'] += 1
        _tick_night_star(ctx, tracker['star_tick_src'], False)

    def _spawn_or_refresh_shield(ctx) -> None:
        state = ctx.state
        if state is None:
            return
        skill_level = _skill_level(ctx)
        existing = ctx.shield(SHIELD_KEY)
        # 护盾仍存在时仅刷新到期时间到 12 秒后，不恢复剩余吸收量（gcsim skill.go）
        existing_hp = existing.hp if existing is not None else None
        ev = shield_event(ctx.world, skill_level, existing_hp=existing_hp)
        state.shield_active = True
        ctx.run_effects(ActionEffects(emitted_events=[ev]), SHIELD_NAME)
        ctx.apply_self_aura('cryo', SKILL_SELF_AURA_FRAMES)
        tracker['star_tick_src'] += 1
        _tick_night_star(ctx, tracker['star_tick_src'], False)

    def prepare_inputs(ctx, execution):
        if execution.actor == CHARACTER_ID and getattr(execution.action, 'key', '') == 'skill':
            ctx.world.character_inputs[CHARACTER_ID] = LaylaInputs(defer_shield=True)
        exec_id = id(execution)
        if exec_id not in seen_casts:
            seen_casts[exec_id] = execution
            if (
                not execution.background
                and ctx.world.followup is None
                and _is_skill_cast(execution.actor, execution.action)
            ):
                if ctx.shield(SHIELD_KEY) is not None:
                    _add_night_stars(ctx, 2, 'skill')

    def sample_cast(ctx, execution):
        if execution.actor != CHARACTER_ID:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            # sample_cast 在 effect_frame（第 19 帧）执行，安排到本帧 begin() 之后展开/刷新护盾，避免 run_effects 覆盖当前动作上下文
            ctx.schedule(ctx.frame, lambda: _spawn_or_refresh_shield(ctx))
        elif key == 'burst':
            idx = _party_index(ctx.world, ctx.owner)
            cast_hp = resolve_member_stats(ctx.world, idx)['hp'] if idx is not None else 0.0
            tracker['burst_cast_hp'] = cast_hp
            params = getattr(execution.action, 'params', {}) or {}
            travel = max(0, int(params.get('travel', BURST_DEFAULT_TRAVEL_FRAMES)))
            burst_level = _burst_level(ctx)
            duration_frames = int(round(DEFINITION.named_parameter('burst_duration', burst_level) * 60))

            def _launch_slug():
                action = DEFINITION.action('starlight_slug', burst_level, 'final').model_copy(
                    update={'params': {'travel': travel}}
                )
                ctx.start_action(
                    action,
                    inputs={CHARACTER_ID: LaylaInputs(burst_cast_hp=cast_hp)},
                )

            for delay in range(
                BURST_FIRST_SEARCH_FRAME,
                duration_frames + BURST_FIRST_SEARCH_FRAME,
                BURST_SEARCH_INTERVAL_FRAMES,
            ):
                ctx.schedule(
                    ctx.frame + delay + BURST_TICK_RELEASE_FRAMES,
                    _launch_slug,
                )

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != CHARACTER_ID:
            return
        if source.key == 'shooting_star':
            particle_key = round_particle_keys.pop(id(execution), None)
            if particle_key is not None and ctx.ready(particle_key):
                ctx.gate(particle_key, PARTICLE_ICD_FRAMES, inclusive=True)
                count = 2.0 if ctx.random() < PARTICLE_BONUS_CHANCE else 1.0
                ctx.particles(count, 'cryo')
        elif source.key == 'starlight_slug':
            if ctx.shield(SHIELD_KEY) is not None:
                _add_night_stars(ctx, 1, 'burst')

    def observe_hit(ctx, execution, skill):
        if _cons(ctx) < 4 or skill.damage_type not in ('normal', 'charged'):
            return
        actor_id = execution.actor
        actor_idx = _party_index(ctx.world, actor_id)
        if actor_idx is None:
            return
        has_c4 = any(
            isinstance(e, AppliedEffect) and e.source_id == CHARACTER_ID and e.effect_id == C4_EFFECT_ID
            for e in ctx.world.party[actor_idx].buffs
        )
        if not has_c4 or actor_id in c4_removal_scheduled:
            return
        c4_removal_scheduled.add(actor_id)
        token = c4_tokens.get(actor_id, 0)
        # 命中后 0.05 秒（3 帧）移除启明，同一 3 帧窗口内的多段命中可共享加成；用 token 防止旧任务误删新一轮启明
        ctx.schedule(
            ctx.frame + C4_REMOVE_DELAY_FRAMES,
            lambda: _remove_c4(ctx, actor_id, token),
            priority=0,
        )

    def on_event(ctx, event):
        if isinstance(event, ShieldEndEvent) and event.source_id == CHARACTER_ID and event.key == SHIELD_KEY:
            state = ctx.state
            if state is not None:
                state.shield_active = False
                state.a1_stacks = 0
                if not state.shooting_stars:
                    state.night_stars = 0
                record_rule('skill_shield', True, f'{SHIELD_NAME}结束', end_reason=event.reason)

    return BattleAdapter(
        normal_count=3,
        energy_max=ENERGY_MAX,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        adjust_timing=adjust_timing,
        initialize=initialize,
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        on_event=on_event,
    )
