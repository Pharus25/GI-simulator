"""「金璋皇极」系列被动（斫峰之刃、无工之剑、贯虹之槊、尘世之锁共用）：状态、规则、校验与按帧到期。

- 护盾强效常驻提升（作用于装备者面板）。
- 装备者在场时自己的攻击命中敌人：每 0.3 秒至多一次叠一层攻击力，至多 5 层，各层共用 8 秒持续时间并刷新，
  到期后清零（gcsim ``common/goldenmajesty.go``，OnEnemyDamage）。
- 处于护盾庇护下时攻击力提升翻倍：gcsim 在读取面板时检查 ``CharacterIsShielded(装备者, 场上角色)``，护盾只保护当前
  场上角色，因此等价于装备者在场且 ``ActionRequest.shielded``（按帧战斗由护盾系统同步）；翻倍部分作为命中时增益读取。

具体武器包只声明身份并注册这里的类型；状态、事件键与日志来源都按装备者的武器键区分，多把同系列武器互不影响。
"""
from pydantic import Field
from gi_simulator.models import Buff
from gi_simulator.models.base import StrictModel
from gi_simulator.models.events import StateEvent
from ..types import EquipmentEffect, EquipmentEffects, StateChange
from ..explanation import explain, collected, observe
from .builds import resolve_weapon_properties
from .validation import check_description
from .windows import update_holder_state

PASSIVE_NAME = '金璋皇极'
MAX_STACKS = 5
STACK_DURATION = 8
STACK_INTERVAL = 0.3
SHIELDED_MULTIPLIER = 2  # 「攻击力提升效果提高 100%」
PARAMETER_SEMANTICS = ('shield_strength', 'attack_per_stack')


class GoldenMajestyState(StrictModel):
    """``stacks`` 为攻击力层数，``ready`` 为 0.3 秒叠层间隔是否已结束。"""
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)
    ready: bool = Field(default=True, strict=True)


def source_of(key):
    return f'weapon:{key}'


def stacks_key(key):
    return f'{key}.stacks'


def icd_key(key):
    return f'{key}.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != 2 or not all(v.endswith('%') for v in values):
        raise ValueError('Weapon refinement parameters changed')
    shield, attack = values
    check_description(entry, f'护盾强效提升{shield}。攻击命中后的{STACK_DURATION}秒内，攻击力提升{attack}。'
                             f'该效果至多可叠加{MAX_STACKS}层，每{STACK_INTERVAL}秒只能触发一次。'
                             '此外，处于护盾庇护下时，该效果的攻击力提升效果提高100%。')
    return [float(v[:-1]) for v in values]


def mechanisms(key):
    module = 'gi_simulator.equipment.weapons.golden_majesty'
    source = source_of(key)
    return (
        {'id': f'{source}.shield_strength', 'name': f'{PASSIVE_NAME}·护盾强效', 'phase': 'buffs',
         'condition': '常驻', 'effect': '装备者的护盾强效按精炼提升',
         'implementation': f'{module}:collect_passive_buffs'},
        {'id': f'{source}.stacks', 'name': PASSIVE_NAME, 'phase': 'hit',
         'condition': '装备者在场时自己的攻击命中敌人（每 0.3 秒至多一次）',
         'effect': '攻击力每层按精炼提升，至多 5 层，共用 8 秒持续时间并刷新',
         'implementation': f'{module}:gain_stack'},
        {'id': f'{source}.shielded', 'name': f'{PASSIVE_NAME}·护盾庇护', 'phase': 'hit',
         'condition': '装备者在场且处于护盾庇护下（ActionRequest.shielded；按帧战斗由护盾系统判定）',
         'effect': '层数提供的攻击力提升翻倍',
         'implementation': f'{module}:shielded_buffs'},
        {'id': f'{source}.expiry', 'name': '叠层结束', 'phase': 'expiry',
         'condition': '8 秒持续时间或 0.3 秒叠层间隔结束', 'effect': '清除层数或恢复可叠层',
         'implementation': f'{module}:expire_golden_majesty'},
    )


def _attack(context):
    meta, _, _, (_, per_stack) = resolve_weapon_properties(context.weapon)
    return meta, per_stack * context.state.effect(source_of(context.weapon.key)).stacks


def collect_passive_buffs(context):
    meta, _, _, (shield, _) = resolve_weapon_properties(context.weapon)
    source, identity = source_of(context.weapon.key), context.character.id
    buffs = [collected(Buff(name=meta['name'], shield_strength=shield), source, 'shield_strength',
                       owner_id=identity)]
    _, attack = _attack(context)
    if attack:
        stacks = context.state.effect(source).stacks
        buffs.append(collected(Buff(name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}', attack_percent=attack), source,
                               'stacks', owner_id=identity))
    return buffs


def shielded_buffs(context, request, skill, hit_context):
    """装备者在场且受护盾庇护：本次命中额外获得与层数相同的攻击力提升（翻倍部分）。"""
    meta, attack = _attack(context)
    source, identity = source_of(context.weapon.key), context.character.id
    if not attack:
        return []
    if not (request.shielded and request.party[request.active_index].character.id == identity):
        observe(source, 'shielded', owner_id=identity, reason='holder_not_shielded')
        return []
    return [collected(Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·护盾庇护',
                           attack_percent=attack * (SHIELDED_MULTIPLIER - 1)), source, 'shielded', owner_id=identity)]


def gain_stack(context, request, skill, result, hit_context):
    key = context.weapon.key
    source, identity = source_of(key), context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    if context.off_field:
        explain(source, 'stacks', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(source)
    if not state.ready:
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(source, 'stacks', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new)],
        state_events=[StateEvent(source_id=identity, key=stacks_key(key), operation='refresh', duration=STACK_DURATION),
                      StateEvent(source_id=identity, key=icd_key(key), operation='refresh', duration=STACK_INTERVAL)])


def expire_in_place(state, key, window_key):
    if window_key == stacks_key(key):
        state.stacks = 0
    elif window_key == icd_key(key):
        state.ready = True
    else:
        raise ValueError(f'Unknown Golden Majesty window: {window_key}')


def expire_golden_majesty(request, source_id, key, window, *, explanation=None):
    """显式接口：``key`` 为武器键，``window`` 为 'stacks'（层数结束）或 'icd'（叠层间隔结束）；返回新请求。"""
    window_key = {'stacks': stacks_key(key), 'icd': icd_key(key)}.get(window, window)
    return update_holder_state(request, source_id, source_of(key), key,
                               lambda s: expire_in_place(s, key, window_key), label='Golden Majesty',
                               explanation=explanation, window=window)


class GoldenMajesty(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def hit_buffs(self, context, request, skill, hit_context):
        return shielded_buffs(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)


def battle_adapter():
    from gi_simulator.battle.hooks import BattleAdapter

    def expire_state(ctx, window_key, target):
        key = ctx.member.weapon.key
        if window_key not in (stacks_key(key), icd_key(key)):
            return False
        expire_in_place(ctx.equipment_state(), key, window_key)
        return True
    return BattleAdapter(expire_state=expire_state)
