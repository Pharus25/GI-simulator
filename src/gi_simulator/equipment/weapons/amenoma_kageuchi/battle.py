"""天目影打刀：3 个独立计时的胤种与爆发后延迟回能。"""
import math
from gi_simulator.battle.hooks import BattleAdapter
from .definition import MAX_SEEDS, ENERGY_DELAY_FRAMES
from .mechanics import SEED_KEY, ICD_KEY, REFUND_KEY, refund_effects, expire_in_place


def state_event(ctx, event):
    if event.key == SEED_KEY and event.operation == 'activate':
        stacks = ctx.stacks(SEED_KEY)
        if len(stacks) >= MAX_SEEDS:
            oldest = min(range(len(stacks)), key=lambda idx: stacks[idx][0])
            stacks.pop(oldest)
        expiry_frame = ctx.frame + math.ceil(event.duration * 60)
        token = ctx.version(SEED_KEY)
        stacks.append((expiry_frame, token))
        ctx.equipment_state().seeds = len(stacks)

        def expire_one(t=token):
            current = ctx.stacks(SEED_KEY)
            for idx, (_, entry_token) in enumerate(current):
                if entry_token == t:
                    current.pop(idx)
                    ctx.equipment_state().seeds = len(current)
                    break

        ctx.schedule(expiry_frame, expire_one)
        return True

    if event.key == SEED_KEY and event.operation == 'clear':
        stacks = ctx.stacks(SEED_KEY)
        consumed = len(stacks)
        stacks.clear()
        ctx.equipment_state().seeds = 0
        if consumed > 0:
            ctx.schedule(
                ctx.frame + ENERGY_DELAY_FRAMES,
                lambda c=consumed: ctx.run_effects(refund_effects(ctx.world, ctx.owner, c), '天目影打刀'),
            )
        return True

    if event.key == REFUND_KEY:
        return True

    return False


def expire_state(ctx, key, target):
    if key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
