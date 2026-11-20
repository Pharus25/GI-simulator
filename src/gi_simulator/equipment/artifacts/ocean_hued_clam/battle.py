"""海染泡沫的按帧爆炸与产生间隔。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import SOURCE, BUBBLE_KEY, ICD_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (BUBBLE_KEY, ICD_KEY):
        return False
    damage = expire_in_place(ctx.equipment_state(), key)
    if damage is not None:
        explain(SOURCE, 'burst', owner_id=ctx.owner, damage=damage.fixed_damage)
        # gcsim：泡沫结束后 1 帧命中。
        ctx.schedule(ctx.frame + 1, lambda: ctx.start_action(damage))
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
