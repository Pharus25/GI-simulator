"""四件套：装备者在场触发雷元素相关反应时缩短元素战技冷却（0.8 秒一次）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import ReactionEvent
from gi_simulator.equipment.explanation import explain
from .definition import SOURCE, KEY, COOLDOWN_REACTIONS, COOLDOWN_REDUCTION, INTERVAL


def on_event(ctx, event):
    member = ctx.member
    if (member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4 or not isinstance(event, ReactionEvent)
            or event.source_id != ctx.owner or ctx.active_id != ctx.owner
            or event.reaction.value not in COOLDOWN_REACTIONS or not ctx.ready('cooldown')):
        return
    ctx.gate('cooldown', round(INTERVAL * 60), inclusive=True)
    ctx.reduce_cooldown('skill', COOLDOWN_REDUCTION * 60)
    explain(SOURCE, 'cooldown', owner_id=ctx.owner, reaction=event.reaction.value, reduction=COOLDOWN_REDUCTION)


def battle_adapter():
    return BattleAdapter(on_event=on_event)
