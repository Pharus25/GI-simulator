"""Timed expiry delegates to the same state operations as explicit expiry; horn hits generate particles."""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import expire_effect_in_place

# 唤春角笛每次命中产 1 个水元素微粒，无产球冷却；战技释放本身不产球（ellen.wiki，gcsim 未实现沃雅妮莎）。
HORN_PARTICLES = 1


def expire_state(ctx, key, target):
    if not key.startswith('vodyanitsa.'): return False
    name = key.split('.', 1)[1]
    if name == 'radiance_extension':
        pass  # Automatic Radiance is owned by the shared reaction lifecycle.
    elif name.startswith('c4.') and name[3:].isdigit():
        expire_effect_in_place(ctx.world, 'c4', layer_id=int(name[3:]))
    else:
        expire_effect_in_place(ctx.world, name)
    return True


def resolved(ctx, execution, skill):
    """唤春角笛命中：产 1 个水元素微粒。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'horn_tick':
        return
    ctx.particles(HORN_PARTICLES, 'hydro')


def battle_adapter():
    return BattleAdapter(normal_count=4, expire_state=expire_state, resolved=resolved)
