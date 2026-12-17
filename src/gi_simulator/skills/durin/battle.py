"""杜林的时间相关特例：精质转变窗口与二次施放、能量与产球 ICD、黑蚀之龙弹道与周期次数、四命随机不消耗。"""
from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (
    BURST_BLACK_TICKS,
    BURST_PARAMS,
    BURST_WHITE_TICKS,
    C4_NO_CONSUME_CHANCE,
    CHARACTER_ID,
    DEFAULT_BURST_TRAVEL,
    SKILL_PARTICLE_COUNT,
    SKILL_PARTICLE_ICD_FRAMES,
)
from .mechanics import EXPIRY_KEYS, apply_burning_damage_effects, expire_in_place, will_c1_trigger
from .models import DurinHitInputs, DurinInputs

ACTION_PARAMS = {'burst': BURST_PARAMS}
TALENT_CATEGORIES = {
    'skill_white': 'skill',
    'skill_black': 'skill',
    'burst_white_dot': 'burst',
    'burst_black_dot': 'burst',
}


def resolve_action(state, key: str) -> str:
    if state is not None and getattr(state, 'essential_transformation', False):
        if key == 'skill':
            return 'skill_white'
        if key == 'normal' or key.startswith('normal_attack_'):
            return 'skill_black'
    return key


def battle_adapter():
    def prepare_inputs(ctx, execution):
        if execution.actor != CHARACTER_ID:
            return
        key = getattr(execution.action, 'key', '')
        if key in ('skill_white', 'skill_black'):
            ctx.world.character_inputs[CHARACTER_ID] = DurinInputs(
                grant_skill_energy=ctx.ready('skill_energy_icd')
            )
        elif key == 'burst' and ctx.frame == execution.start:
            # 爆发重新施放时立即终止旧的周期龙（白->黑/黑->白/同形态重放均同 gcsim burstSrc 更新）
            ctx.cancel_period('durin.burst_white')
            ctx.cancel_period('durin.burst_black')
            if ctx.state is not None:
                ctx.state.burst_mode = None
                ctx.version('burst_mode')

    def prepare_hit(ctx, execution, hit_context):
        cons = constellation_level(ctx.member.character, ctx.member.constellation)
        if cons < 4:
            return
        effects = execution.effects
        if effects is None:
            return
        skill = next((d for d in effects.damages if d is not None), None)
        if skill is None:
            return
        triggered, _, _, _ = will_c1_trigger(ctx.world, skill, hit_context.hit)
        if not triggered:
            return
        hit_context.character_inputs[CHARACTER_ID] = DurinHitInputs(
            c4_free_c1=ctx.random() < C4_NO_CONSUME_CHANCE
        )

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'burst_black_dot' and ctx.state is not None:
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [ctx.state.burst_travel]

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key == 'burst' and ctx.state is not None:
            travel = getattr(execution.action, 'params', {}).get('travel', DEFAULT_BURST_TRAVEL)
            ctx.state.burst_travel = travel

    def resolved(ctx, execution, skill):
        if execution.actor != CHARACTER_ID or not execution.command.hit:
            return
        source = skill.source
        if source is None or source.character_id != CHARACTER_ID:
            return
        if source.key in ('skill_white', 'skill_black_1', 'skill_black_2', 'skill_black_3'):
            if ctx.ready('particle_icd'):
                ctx.gate('particle_icd', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
                ctx.particles(SKILL_PARTICLE_COUNT, 'pyro')

    def observe_hit(ctx, execution, skill):
        if not execution.command.hit or skill.element not in (Element.PYRO, Element.DENDRO):
            return
        if 'burning' not in ctx.absorbable_elements:
            return
        effects = ActionEffects()
        apply_burning_damage_effects(ctx.world, effects, skill.element)
        if effects.applied_effects:
            ctx.run_effects(effects, 'durin.burning')

    def state_event(ctx, event):
        if (
            event.source_id == CHARACTER_ID
            and event.key == 'durin.skill_energy_icd'
            and event.operation == 'refresh'
            and event.duration is not None
        ):
            ctx.gate('skill_energy_icd', int(round(event.duration * 60)), inclusive=True)
        return False

    def expire_state(ctx, key, target):
        if not key.startswith('durin.'):
            return False
        name = key.removeprefix('durin.')
        if name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == 'durin.burst_white':
            period.count = BURST_WHITE_TICKS
        elif effect.effect_id == 'durin.burst_black':
            period.count = BURST_BLACK_TICKS

    return BattleAdapter(
        normal_count=4,
        resolve_action=resolve_action,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        uncounted_keys=frozenset(('skill_black',)),
        prepare_inputs=prepare_inputs,
        prepare_hit=prepare_hit,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        state_event=state_event,
        expire_state=expire_state,
        configure_period=configure_period,
    )
