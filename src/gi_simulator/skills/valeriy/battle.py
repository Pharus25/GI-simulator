"""瓦列里的时间相关特例：特殊重击动作映射、极星辉域辉映同步、突破一产势能、二命护盾溢出转化、战技产球与到期。"""
from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.stellar import current_radiance
from .definition import SHIELD_NAME, SKILL_PARTICLES, SPECIAL_CA_THRESHOLD
from .mechanics import EXPIRY_KEYS, SHIELD_KEY, expire_in_place, trigger_a1

TALENT_CATEGORIES = {'mortar_shot': 'normal'}


def resolve_action(state, key):
    if state is not None and state.impact_momentum >= SPECIAL_CA_THRESHOLD:
        if key == 'charged_attack':
            return 'mortar_shot'
        if key.startswith('normal_attack_') and state.na_to_mortar_active:
            return 'mortar_shot'
    return key


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def battle_adapter():
    def prepare_inputs(ctx, execution):
        sync_radiance(ctx)

    def prepare_hit(ctx, execution, skill):
        sync_radiance(ctx)

    def observe_hit(ctx, execution, skill):
        sync_radiance(ctx)
        state = ctx.state
        # 突破一：按本地天赋描述仅统计「当前场上其他角色」（术语词条写「当前场上角色」，以本地为准）
        if (state is None or not state.burst_active or execution.actor == ctx.owner
                or execution.actor != ctx.active_id or skill.element != Element.ELECTRO):
            return
        _, shield_bonus = trigger_a1(ctx.world, state, ctx.member)
        if shield_bonus > 0:
            shield = ctx.shield(SHIELD_KEY)
            if shield is not None and shield.expires > ctx.frame:
                remaining = shield.expires - ctx.frame
                effects = ActionEffects(emitted_events=[ShieldEvent(
                    source_id=ctx.owner,
                    element='electro',
                    target_id=ctx.active_id,
                    absorption=shield.hp + shield_bonus,
                    duration=(remaining - 1e-6) / 60,
                )])
                ctx.run_effects(effects, SHIELD_NAME)

    def resolved(ctx, execution, skill):
        source = skill.source
        if (source is None or source.character_id != ctx.owner or source.key != 'skill_damage'
                or not ctx.ready('particles')):
            return
        ctx.gate('particles', 30, inclusive=False)
        ctx.particles(SKILL_PARTICLES, 'electro')

    def expire_state(ctx, key, target):
        name = key.removeprefix('valeriy.')
        if not key.startswith('valeriy.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=3,
        talent_categories=TALENT_CATEGORIES,
        resolve_action=resolve_action,
        prepare_inputs=prepare_inputs,
        prepare_hit=prepare_hit,
        observe_hit=observe_hit,
        resolved=resolved,
        expire_state=expire_state,
    )
