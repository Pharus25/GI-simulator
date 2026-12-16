"""信使：10 秒冷却、触发帧锁面板与 1 帧延迟物理伤害。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import COOLDOWN_FRAMES, COOLDOWN_KEY, DAMAGE_DELAY_FRAMES
from .mechanics import messenger_proc_damage
from .models import MessengerInputs


def battle_adapter():
    # 每场战斗、每名装备者各建一次，pending 保存触发那一段命中前锁定的面板。
    pending = {}

    def roll_hit(ctx, execution, skill, hit):
        if skill.reaction_damage is not None or skill.damage_type != 'charged':
            return
        ready = ctx.ready(COOLDOWN_KEY)
        if ready:
            # gcsim 在 OnEnemyDamage 里立即锁面板（QueueAttack 延迟 0），早于本段攻击的回调（如安柏突破四的
            # 攻击力加成）；本项目的回调效果在本段命中后结算，所以在命中前锁定面板。
            pending['snapshot'] = capture_stat_snapshot(ctx.world, ctx.index)
        hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = MessengerInputs(ready=ready)

    def state_event(ctx, event):
        if event.key == COOLDOWN_KEY and event.operation in ('activate', 'refresh'):
            # gcsim AddStatus(10*60) 到期帧仍生效（Expiry() < f 才失效），冷却门控 +1 帧对齐。
            ctx.gate(event.key, COOLDOWN_FRAMES + 1)
            damage = messenger_proc_damage(ctx.member.weapon)
            snapshot = pending.pop('snapshot', None) or capture_stat_snapshot(ctx.world, ctx.index)
            ctx.schedule(ctx.frame + DAMAGE_DELAY_FRAMES, lambda: ctx.start_action(damage, snapshot=snapshot))
        return False

    def expire_state(ctx, key, target):
        return key == COOLDOWN_KEY

    return BattleAdapter(roll_hit=roll_hit, state_event=state_event, expire_state=expire_state)
