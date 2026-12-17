"""旅行者（水）的时间相关特例：
- 点按 / 长按战技（hold_ticks=0..22, travel 默认 6）、露滴每 15 帧发射、充盈每 0.9 秒扣血加伤、突破四收尾喷发激流增伤；
- 灵息之刺 9 秒限频，喷发激流产 3 球（33% 概率 4 球）；
- 突破一源水之滴（1 秒 1 枚、每次施放至多 4 枚）与冲刺拾取（pickup_droplets）、一命回能、六命最低血量治疗；
- 四命水纹护盾（施放时生成、动作结束后 1 帧移除、露滴命中每 2 秒补满/重新生成）；
- 爆发 8 段（二命 14 段）、空与荧首段命中帧与耗能帧差异。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.sourcewater import available_droplets, take_droplets
from gi_simulator.skills.traveler import NORMAL_COUNT, by_variant
from .definition import (
    A1_DROPLET_ICD_FRAMES,
    A1_DROPLET_MAX_PER_SKILL,
    A1_NAME,
    BURST_FIRST_HITMARK_AETHER,
    BURST_FIRST_HITMARK_LUMINE,
    BURST_PARAMS,
    BURST_TICK_INTERVAL,
    C4_NAME,
    C4_SHIELD_KEY,
    C4_SHIELD_NAME,
    C4_SHIELD_REFRESH_ICD_FRAMES,
    DASH_PARAMS,
    DEFINITION,
    SKILL_DEWDROP_INTERVAL,
    SKILL_FIRST_DEWDROP_FRAME,
    SKILL_HOLD_0_CD_START,
    SKILL_HOLD_0_THORN_HITMARK,
    SKILL_HOLD_0_TORRENT_HITMARK,
    SKILL_HOLD_CD_START,
    SKILL_HOLD_THORN_HITMARK,
    SKILL_HOLD_TORRENT_HITMARK,
    SKILL_NAME,
    SKILL_PARAMS,
    SKILL_PARTICLES_BASE,
    SKILL_PARTICLES_EXTRA,
    SKILL_PARTICLES_EXTRA_CHANCE,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PRESS_THORN_HITMARK,
    SUFFUSION_ICD_FRAMES,
    THORN_ICD_FRAMES,
)
from .mechanics import (
    EXPIRY_KEYS,
    apply_single_droplet_effects,
    apply_suffusion_drain,
    burst_hits,
    cons_of,
    expire_in_place,
    make_c4_shield_event,
    parse_pickup_droplets,
    parse_skill_params,
    record_rule,
    spawn_droplet,
)
from .models import TravelerHydroInputs

ACTION_PARAMS = {
    'skill': SKILL_PARAMS,
    'skill_hold': SKILL_PARAMS,
    'dash': DASH_PARAMS,
    'burst': BURST_PARAMS,
}
TALENT_CATEGORIES = {
    'dewdrop': 'skill',
    'torrent_surge': 'skill',
    'spiritbreath_thorn': 'skill',
}
SUB_ACTIONS = frozenset({'dewdrop', 'torrent_surge', 'spiritbreath_thorn'})

HOLD_0_TRANSITIONS = {
    'lumine': {
        'normal': 36.0, 'charged': 43.0, 'skill': 37.0, 'burst': 35.0,
        'dash': 29.0, 'jump': 30.0, 'walk': 36.0, 'swap': 43.0,
    },
    'aether': {
        'normal': 36.0, 'charged': 44.0, 'skill': 36.0, 'burst': 36.0,
        'dash': 29.0, 'jump': 29.0, 'walk': 35.0, 'swap': 44.0,
    },
}


def expire_state(ctx, key, target):
    name = key.removeprefix('travelerhydro.')
    if not key.startswith('travelerhydro.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter() -> BattleAdapter:
    skill_state = {
        'droplets_spawned': 0,
        'shield_end_frame': 0,
        'dewdrop_bonus': 0.0,
        'last_dash_start': -1,
        'last_c4_dismiss_start': -1,
    }

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key in ('skill', 'skill_hold'):
            is_hold, ticks, _ = parse_skill_params(key, ctx.action_params)
            if not is_hold:
                return
            if ticks == 0:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = by_variant(ctx.member, lumine=43.0, aether=44.0)
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(SKILL_HOLD_0_TORRENT_HITMARK)]
                if origins.get('cooldown_start_frame') in (None, 'builtin'):
                    timing.cooldown_start_frame = float(SKILL_HOLD_0_CD_START)
                trans = by_variant(ctx.member, lumine=HOLD_0_TRANSITIONS['lumine'], aether=HOLD_0_TRANSITIONS['aether'])
                for target, val in trans.items():
                    if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                        timing.transition_frames[target] = val
                return

            extend = float(SKILL_DEWDROP_INTERVAL * (ticks - 1))
            base_dur = by_variant(ctx.member, lumine=89.0, aether=90.0)
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = base_dur + extend
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = []
            if origins.get('cooldown_start_frame') in (None, 'builtin'):
                timing.cooldown_start_frame = float(SKILL_HOLD_CD_START) + extend
            base_trans = by_variant(
                ctx.member,
                lumine={
                    'normal': 81.0, 'charged': 89.0, 'skill': 81.0, 'burst': 81.0,
                    'dash': 74.0, 'jump': 73.0, 'walk': 80.0, 'swap': 89.0,
                },
                aether={
                    'normal': 81.0, 'charged': 90.0, 'skill': 81.0, 'burst': 81.0,
                    'dash': 74.0, 'jump': 74.0, 'walk': 81.0, 'swap': 90.0,
                },
            )
            for target, val in base_trans.items():
                if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                    timing.transition_frames[target] = val + extend
            return

        if key == 'burst':
            if origins.get('hit_frames') == 'builtin':
                ticks = burst_hits(ctx.action_params, cons_of(ctx.member))
                first = by_variant(ctx.member, lumine=BURST_FIRST_HITMARK_LUMINE, aether=BURST_FIRST_HITMARK_AETHER)
                timing.hit_frames = [float(first + BURST_TICK_INTERVAL * i) for i in range(ticks)]

    def _dismiss_c4_shield(ctx) -> None:
        existing = ctx.shield(C4_SHIELD_KEY)
        if existing is None:
            return
        # 动作结束或切人时在下一帧移除水纹护盾（对应 gcsim shd.Expires = F + 1）
        ctx.run_effects(
            ActionEffects(
                emitted_events=[
                    ShieldEvent(
                        source_id=ctx.owner,
                        target_id=ctx.owner,
                        protects='target',
                        element='hydro',
                        absorption=existing.hp,
                        duration=1 / 60.0,
                        key=C4_SHIELD_KEY,
                    )
                ]
            ),
            C4_NAME,
        )

    def prepare_inputs(ctx, execution):
        if execution.actor != ctx.owner or execution.background:
            return
        if execution.start == ctx.frame:
            key = getattr(execution.action, 'key', '')
            if key not in ('skill', 'skill_hold', *SUB_ACTIONS) and ctx.shield(C4_SHIELD_KEY) is not None:
                if skill_state['last_c4_dismiss_start'] != execution.start:
                    skill_state['last_c4_dismiss_start'] = execution.start
                    ctx.schedule(ctx.frame, lambda: _dismiss_c4_shield(ctx))
            if key == 'dash' and skill_state['last_dash_start'] != execution.start:
                skill_state['last_dash_start'] = execution.start
                count = parse_pickup_droplets(getattr(execution.action, 'params', {}))
                if count > 0 and ctx.member.character.ascension >= 1:
                    def do_pickup(c=count):
                        if available_droplets(ctx.world.character_states, ctx.owner) <= 0:
                            return
                        picked = take_droplets(ctx.world.character_states, ctx.owner, c)
                        for _ in range(picked):
                            eff = ActionEffects()
                            apply_single_droplet_effects(ctx.world, eff)
                            ctx.run_effects(eff, A1_NAME)
                        record_rule('a1', True, f'{A1_NAME}：冲刺拾取 {picked} 枚源水之滴', picked=picked)

                    ctx.schedule(ctx.frame, do_pickup)

    def before_switch(ctx):
        _dismiss_c4_shield(ctx)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if state is None:
            return

        if key == 'dewdrop':
            bonus = skill_state['dewdrop_bonus']
            skill_state['dewdrop_bonus'] = 0.0
            execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = TravelerHydroInputs(
                dewdrop_flat_bonus=bonus
            )
            return

        if execution.background:
            return

        if key in ('skill', 'skill_hold'):
            is_hold, ticks, travel = parse_skill_params(key, getattr(execution.action, 'params', {}))
            version = ctx.version('skill')
            skill_state['droplets_spawned'] = 0
            skill_state['shield_end_frame'] = execution.start + round(execution.timing.duration_frames) + 1

            if cons_of(ctx.member) >= 4:
                duration = (execution.timing.duration_frames + 1) / 60.0
                shield = make_c4_shield_event(ctx.world, duration)
                if shield is not None:
                    def emit_shield(s=shield):
                        ctx.run_effects(ActionEffects(emitted_events=[s]), C4_NAME)
                        record_rule('c4', True, f'{C4_NAME}：生成{C4_SHIELD_NAME}', absorption=s.absorption)

                    ctx.schedule(ctx.frame, emit_shield)

            if not is_hold:
                thorn_hitmark = SKILL_PRESS_THORN_HITMARK
            elif ticks == 0:
                thorn_hitmark = SKILL_HOLD_0_THORN_HITMARK
            else:
                extend = SKILL_DEWDROP_INTERVAL * (ticks - 1)
                thorn_hitmark = SKILL_HOLD_THORN_HITMARK + extend
                req = ctx.world.model_copy(update={'action': execution.action, 'caster_index': ctx.index})
                skill_level = DEFINITION.action_level(req, 'combat2')

                for k in range(ticks):
                    release_frame = execution.start + SKILL_FIRST_DEWDROP_FRAME + SKILL_DEWDROP_INTERVAL * k + travel

                    def fire_dewdrop():
                        if not ctx.current('skill', version):
                            return
                        flat_bonus = 0.0
                        if ctx.ready('suffusion'):
                            drain_effects = ActionEffects()
                            flat_bonus, events = apply_suffusion_drain(ctx.world, drain_effects, skill_level)
                            if flat_bonus > 0 or events:
                                ctx.gate('suffusion', SUFFUSION_ICD_FRAMES, inclusive=True)
                                for he in events:
                                    ctx.log('health', **he.model_dump(exclude={'source_id'}))
                                if drain_effects.state_events or drain_effects.energy_events or drain_effects.applied_effects:
                                    ctx.run_effects(drain_effects, SKILL_NAME)
                        skill_state['dewdrop_bonus'] = flat_bonus
                        ctx.start_action('dewdrop')

                    ctx.schedule(release_frame, fire_dewdrop)

                def fire_torrent():
                    if not ctx.current('skill', version):
                        return
                    ctx.start_action('torrent_surge')

                ctx.schedule(execution.start + SKILL_HOLD_TORRENT_HITMARK + extend, fire_torrent)

            if ctx.ready('thorn'):
                ctx.gate('thorn', THORN_ICD_FRAMES, inclusive=True)

                def fire_thorn():
                    ctx.start_action('spiritbreath_thorn')

                ctx.schedule(execution.start + thorn_hitmark, fire_thorn)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or not execution.command.hit:
            return
        key = source.key
        if key == 'skill_torrent':
            if ctx.ready('particle'):
                ctx.gate('particle', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
                count = SKILL_PARTICLES_EXTRA if ctx.random() < SKILL_PARTICLES_EXTRA_CHANCE else SKILL_PARTICLES_BASE
                ctx.particles(count, 'hydro')
            return

        if key == 'skill_dewdrop':
            if ctx.member.character.ascension >= 1 and skill_state['droplets_spawned'] < A1_DROPLET_MAX_PER_SKILL:
                if ctx.ready('a1_droplet'):
                    ctx.gate('a1_droplet', A1_DROPLET_ICD_FRAMES, inclusive=True)
                    skill_state['droplets_spawned'] += 1
                    eff = ActionEffects()
                    if spawn_droplet(ctx.world, eff):
                        ctx.run_effects(eff, A1_NAME)
            if cons_of(ctx.member) >= 4 and ctx.ready('c4_refresh'):
                ctx.gate('c4_refresh', C4_SHIELD_REFRESH_ICD_FRAMES, inclusive=True)
                existing = ctx.shield(C4_SHIELD_KEY)
                if existing is not None:
                    rem_frames = max(1, existing.expires - ctx.frame)
                else:
                    rem_frames = max(1, skill_state['shield_end_frame'] - ctx.frame)
                shield = make_c4_shield_event(ctx.world, rem_frames / 60.0)
                if shield is not None:
                    ctx.run_effects(ActionEffects(emitted_events=[shield]), C4_NAME)
                    record_rule('c4', True, f'{C4_NAME}：露滴命中补满/重新生成{C4_SHIELD_NAME}',
                                absorption=shield.absorption)

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        talent_categories=TALENT_CATEGORIES,
        action_params=ACTION_PARAMS,
        adjust_timing=adjust_timing,
        initialize=initialize,
        prepare_inputs=prepare_inputs,
        before_switch=before_switch,
        sample_cast=sample_cast,
        resolved=resolved,
        expire_state=expire_state,
    )
