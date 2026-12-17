"""学士：装备者在场时队伍拾取能量，3 秒一次为弓和法器角色回能（gcsim OnParticleReceived 同）。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain, observe
from .definition import SOURCE, COOLDOWN_FRAMES
from .mechanics import NAME, energy_effects


def on_particles(ctx, count, element):
    if ctx.world.active_index != ctx.index:
        observe(SOURCE, 'party_energy', owner_id=ctx.owner, reason='holder_off_field')
        return
    if not ctx.ready('cooldown'):
        observe(SOURCE, 'party_energy', owner_id=ctx.owner, reason='cooldown')
        return
    ctx.gate('cooldown', COOLDOWN_FRAMES, inclusive=True)
    effects = energy_effects(ctx.world, ctx.owner)
    explain(SOURCE, 'party_energy', owner_id=ctx.owner, targets=[e.target_id for e in effects.energy_events])
    if effects.energy_events:
        ctx.run_effects(effects, NAME)


def battle_adapter():
    return BattleAdapter(on_particles=on_particles)
