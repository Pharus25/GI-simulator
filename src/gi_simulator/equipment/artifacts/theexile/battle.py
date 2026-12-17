"""流放者：装备者在场施放元素爆发后，第 2、4、6 秒为其他角色回能；队伍中仍在回能时不再触发（gcsim 同）。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain, observe
from .definition import SOURCE, INTERVAL_FRAMES, TICKS
from .mechanics import NAME, tick_effects


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    if execution.actor != ctx.owner or execution.background or not key.startswith('burst'):
        return
    if ctx.active_id != ctx.owner:
        observe(SOURCE, 'party_energy', owner_id=ctx.owner, reason='holder_off_field')
        return
    if not ctx.party_ready('active'):
        explain(SOURCE, 'party_energy', owner_id=ctx.owner, triggered=False, reason='already_active')
        return
    ctx.party_gate('active', INTERVAL_FRAMES * TICKS, inclusive=True)
    explain(SOURCE, 'party_energy', owner_id=ctx.owner, ticks=TICKS)
    for n in range(1, TICKS + 1):
        ctx.schedule(execution.start + n * INTERVAL_FRAMES, lambda: ctx.run_effects(tick_effects(ctx.world, ctx.owner), NAME))


def battle_adapter():
    return BattleAdapter(sample_cast=sample_cast)
