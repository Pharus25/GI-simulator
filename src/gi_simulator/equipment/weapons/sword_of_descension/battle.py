"""降临之剑：概率判定、10 秒冷却与 1 帧延迟物理伤害。"""
from gi_simulator.battle.hooks import BattleAdapter
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN_KEY, DAMAGE_DELAY_FRAMES
from .mechanics import descension_proc_damage
from .models import SwordOfDescensionInputs


def roll_hit(ctx, execution, skill, hit):
    if skill.damage_type not in ('normal', 'charged'):
        return
    probability = resolve_weapon_properties(ctx.member.weapon)[3][0] / 100
    ready = ctx.ready(COOLDOWN_KEY)
    on_field = ctx.world.caster_index == ctx.world.active_index
    if ctx.member.weapon.always_proc:
        proc = ready and on_field
    else:
        proc = ctx.random() < probability if ready and on_field else False
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = SwordOfDescensionInputs(
        ready=ready, proc=proc,
    )


def state_event(ctx, event):
    if event.key == COOLDOWN_KEY and event.operation in ('activate', 'refresh'):
        ctx.gate(event.key, event.duration * 60, inclusive=True)
        damage = descension_proc_damage(ctx.member.weapon)
        ctx.schedule(ctx.frame + DAMAGE_DELAY_FRAMES, lambda: ctx.start_action(damage))
    return False


def expire_state(ctx, key, target):
    return key == COOLDOWN_KEY


def battle_adapter():
    return BattleAdapter(roll_hit=roll_hit, state_event=state_event, expire_state=expire_state)
