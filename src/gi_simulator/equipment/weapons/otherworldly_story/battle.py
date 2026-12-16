"""异世界行记：在场拾取元素微粒或元素晶球时触发治疗。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from ...explanation import explain, observe
from .definition import SOURCE
from .mechanics import heal_effect


def on_particles(ctx, count, element):
    if ctx.world.active_index != ctx.index:
        observe(SOURCE, 'heal', owner_id=ctx.owner, reason='holder_off_field')
        return
    effects = heal_effect(ctx.member.weapon)
    healing_pct = effects.healings[0].healing.multiplier
    explain(SOURCE, 'heal', owner_id=ctx.owner, count=count, element=element, healing_from_max_hp=healing_pct)
    snapshot = capture_stat_snapshot(ctx.world, ctx.index)
    ctx.run_effects(effects, effects.healings[0].healing.name, snapshot=snapshot)


def battle_adapter():
    return BattleAdapter(on_particles=on_particles)
