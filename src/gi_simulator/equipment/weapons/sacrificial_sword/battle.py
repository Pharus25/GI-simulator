"""概率判定、限频与战技冷却重置；规则判断留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN_KEY, RESET_KEY
from .models import SacrificialInputs


def roll_hit(ctx, execution, skill, hit):
    if execution.actor != ctx.owner or skill.damage_type != 'skill':
        return
    probability = resolve_weapon_properties(ctx.member.weapon)[3][0] / 100
    ready = ctx.ready(COOLDOWN_KEY) and ctx.on_cooldown('skill')
    on_field = ctx.world.caster_index == ctx.world.active_index
    proc = (ctx.member.weapon.always_proc or ctx.random() < probability) if ready and hit.hit and on_field else False
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = SacrificialInputs(ready=ready, proc=proc)


def state_event(ctx, event):
    if event.key == RESET_KEY:
        ctx.reset_cooldown('skill')
        return True
    if event.key == COOLDOWN_KEY and event.operation in ('activate', 'refresh'):
        ctx.gate(COOLDOWN_KEY, event.duration * 60, inclusive=True)
    return False


def expire_state(ctx, key, target):
    return key == COOLDOWN_KEY


def battle_adapter():
    return BattleAdapter(roll_hit=roll_hit, state_event=state_event, expire_state=expire_state)
