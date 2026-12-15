"""筑云：装备者元素能量减少时叠层，18 秒窗口到期清零。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import StateEvent
from .definition import BUFF_DURATION, STACKS_KEY
from .mechanics import expire_in_place, gain_stack_in_place


def on_energy_decrease(ctx, member_id, amount, reason):
    if member_id != ctx.owner:
        return
    gain_stack_in_place(ctx.equipment_state(), owner_id=ctx.owner, amount=amount, reason=reason)
    ctx.log('weapon_effect', effect='cloudforged.gain_stack', stacks=ctx.equipment_state().stacks)
    ctx.state_event(StateEvent(source_id=ctx.owner, key=STACKS_KEY, operation='refresh', duration=BUFF_DURATION))


def expire_state(ctx, key, target):
    if key != STACKS_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(on_energy_decrease=on_energy_decrease, expire_state=expire_state)
