"""烈阳之嗣：重击命中触发 15 帧延迟阳炎矢（15 帧快照）与命中施加灼心、10 秒冷却。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from ...explanation import explain
from .definition import ARROW_DELAY_FRAMES, ARROW_NAME, DEBUFF_DURATION, ICD_DURATION, ICD_KEY, SOURCE
from .mechanics import heartsearer_effect, sunfire_arrow_damage


def resolved(ctx, execution, skill):
    """装备者在场重击命中时调度阳炎矢；阳炎矢命中时施加灼心。"""
    if skill.name.endswith(f'·{ARROW_NAME}') and skill.damage_type != 'charged':
        explain(SOURCE, 'heartsearer', owner_id=ctx.owner, duration=DEBUFF_DURATION)
        ctx.run_effects(
            ActionEffects(applied_effects=[heartsearer_effect(ctx.member.weapon, ctx.owner)]),
            ARROW_NAME,
        )
        return
    if skill.damage_type != 'charged':
        return
    if ctx.active_id != ctx.owner:
        return
    if not ctx.ready(ICD_KEY):
        return
    # gcsim AddStatus 在到期帧仍生效（Expiry() < f 才失效），冷却门槛 +1 帧对齐
    ctx.gate(ICD_KEY, ICD_DURATION * 60 + 1)
    damage = sunfire_arrow_damage(ctx.member.weapon)
    explain(SOURCE, 'sunfire_arrow', owner_id=ctx.owner, multiplier=damage.multiplier, cooldown=ICD_DURATION)
    ctx.schedule(ctx.frame + ARROW_DELAY_FRAMES, lambda dmg=damage: ctx.start_action(dmg))


def battle_adapter():
    return BattleAdapter(resolved=resolved)
