"""洛恩的按帧战斗适配器：形态动作映射、冷却门控、产球与到期。"""
from enka.enums.gi import Element

from gi_simulator.battle.hooks import BattleAdapter
from .definition import (
    A3_COOLDOWN,
    BLADE_TERM,
    C2_BLADE_COOLDOWN,
    C6_EXTEND_COOLDOWN,
    JOY_GAIN_CD_FRAMES,
    JOY_MAX,
    PARTICLE_COUNT,
    PARTICLE_GATE_FRAMES,
)
from .mechanics import QIMOU_KEY_MAP, clear_qimou_in_place, expire_in_place, max_etched_casts
from .models import LohenHitInputs, LohenInputs

TALENT_CATEGORIES = {
    'qimou_normal_attack_1': 'normal',
    'qimou_normal_attack_2': 'normal',
    'qimou_normal_attack_3': 'normal',
    'qimou_normal_attack_4': 'normal',
    'qimou_normal_attack_5': 'normal',
    'qimou_charged_attack': 'normal',
    'qimou_plunge_collision': 'normal',
    'qimou_low_plunge': 'normal',
    'qimou_high_plunge': 'normal',
    'skill_etched': 'skill',
}

COOLDOWN_KEYS = {
    'skill_etched': 'skill_etched',
}

C2_BLADE_DELAY_FRAMES = 3  # 未查到，使用默认值


def _cons(ctx) -> int:
    return ctx.member.constellation or 0


def resolve_action(state, key):
    if state.stance == 'qimou':
        if key == 'skill' and state.joy >= JOY_MAX and state.etched_casts < max_etched_casts(0):
            # 注意：若 6 命，前 3 次外还需允许第 4/5 次；实际由 prepare_inputs / adapter 在有 ctx 时精确判断，
            # 显式或通用 resolve_action 在 etched_casts < 5 且 joy >= 100 时交由 mechanics 校验上限。
            return 'skill_etched'
        if key == 'skill' and state.joy >= JOY_MAX and state.etched_casts < 5:
            return 'skill_etched'
        if key in QIMOU_KEY_MAP:
            return QIMOU_KEY_MAP[key]
    return key


def prepare_inputs(ctx, execution):
    execution.inputs[ctx.owner] = LohenInputs(
        a3_ready=ctx.ready('a3'),
        c2_ready=ctx.ready('c2_blade'),
        c6_extend_ready=ctx.ready('c6_extend'),
    )


def prepare_hit(ctx, execution, hit):
    hit.character_inputs[ctx.owner] = LohenHitInputs(joy_ready=ctx.ready('joy'))


def resolved(ctx, execution, skill):
    if skill.damage_type in ('normal', 'charged') and skill.element == Element.CRYO and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=False)
        ctx.particles(PARTICLE_COUNT, 'cryo')


def state_event(ctx, event):
    key = event.key
    if key == 'joy_cd':
        ctx.gate('joy', JOY_GAIN_CD_FRAMES, inclusive=False)
        return True
    if key == 'a3_cd':
        ctx.gate('a3', round(A3_COOLDOWN * 60), inclusive=False)
        return True
    if key == 'c2_blade_cd':
        ctx.gate('c2_blade', round(C2_BLADE_COOLDOWN * 60), inclusive=False)
        return True
    if key == 'c6_extend_cd':
        ctx.gate('c6_extend', round(C6_EXTEND_COOLDOWN * 60), inclusive=False)
        return True
    return False


def expire_state(ctx, key, target):
    return expire_in_place(ctx.state, key, target)


def followup_delay(ctx, followup, execution):
    if followup.reason == BLADE_TERM:
        return C2_BLADE_DELAY_FRAMES
    return 0


def before_switch(ctx):
    if ctx.state.stance == 'qimou':
        clear_qimou_in_place(ctx.state)
        ctx.invalidate_state('stance')
        ctx.log('stance_end')


def battle_adapter():
    return BattleAdapter(
        normal_count=5,
        talent_categories=TALENT_CATEGORIES,
        cooldown_keys=COOLDOWN_KEYS,
        resolve_action=resolve_action,
        prepare_inputs=prepare_inputs,
        prepare_hit=prepare_hit,
        resolved=resolved,
        state_event=state_event,
        expire_state=expire_state,
        followup_delay=followup_delay,
        before_switch=before_switch,
    )
