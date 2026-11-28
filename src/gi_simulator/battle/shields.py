"""按帧战斗的护盾：登记、覆盖、到期、受击吸收与击破（对应 gcsim ``pkg/core/player/shield``）。

- ``ShieldEvent`` 登记一面护盾：同一 ``shield_key`` 且保护同一对象的新护盾覆盖旧护盾（不发出结束事件）。
- 保护对象：``protects='active'`` 保护当前场上角色（gcsim Target = -1），``'target'`` 只保护 ``target_id``。
- 受击（动作带 ``incoming_damage``）时，保护受击角色的每一面护盾都按全额伤害结算（gcsim Handler.OnDamage）：
  可抵挡量 = 剩余吸收量 × 元素倍率 × (1 + 护盾强效)，护盾按伤害占可抵挡量的比例减少，
  实际受到的伤害取各护盾中最少的溢出量。元素倍率：同元素 250%；岩元素护盾对所有伤害 150%
  （gcsim ShieldStrength 按护盾元素判断岩；其 OnDamage 误按伤害元素判断，这里按护盾元素）。
- 护盾强效取受保护角色当前的 ``shield_strength``（gcsim 为全队共用的加成，现有来源都作用于全队，结果相同），
  加上护盾自身的 ``strength_bonus``（结晶护盾的元素精通加成）。
- 护盾被击破或到期时发出 ``ShieldEndEvent``；``world.shielded`` 始终表示当前场上角色是否受护盾保护（坚定之岩）。
"""
import math
from dataclasses import dataclass

SAME_ELEMENT_ABSORPTION = 2.5
GEO_ABSORPTION = 1.5


@dataclass
class ActiveShield:
    key: str
    source_id: int
    target_id: int | None  # protects='target' 时为受保护角色；否则为获得护盾时的角色（信息用）
    protects: str
    element: str | None
    hp: float
    expires: int
    strength_bonus: float
    serial: int

    def guards(self, character_id, active_id):
        if self.protects == 'active':
            return character_id == active_id
        return character_id == self.target_id

    def same_slot(self, other):
        if self.key != other.key or self.protects != other.protects:
            return False
        return self.protects == 'active' or self.target_id == other.target_id


class ShieldSystem:
    def __init__(self, battle):
        self.battle = battle
        self.shields: list[ActiveShield] = []
        self.serial = 0

    # ---- 查询 ---------------------------------------------------------------------------------

    @property
    def active_id(self):
        b = self.battle
        return b.ids[b.world.active_index]

    def protecting(self, character_id):
        return [s for s in self.shields if s.guards(character_id, self.active_id)]

    def is_shielded(self, character_id):
        """gcsim CharacterIsShielded：``character_id`` 此刻受护盾保护。"""
        return bool(self.protecting(character_id))

    def get(self, key):
        return next((s for s in self.shields if s.key == key), None)

    def sync(self):
        object.__setattr__(self.battle.world, 'shielded', self.is_shielded(self.active_id))

    # ---- 登记与到期 -----------------------------------------------------------------------------

    def add(self, event):
        b = self.battle
        if not event.duration:
            b.assume('Shield events without a duration are dispatched to listeners but not tracked as shields.')
            return
        self.serial += 1
        shield = ActiveShield(key=event.shield_key, source_id=event.source_id, target_id=event.target_id,
                              protects=event.protects, element=event.element, hp=event.absorption,
                              expires=b.frame + math.ceil(event.duration * 60), strength_bonus=event.strength_bonus,
                              serial=self.serial)
        replaced = next((s for s in self.shields if s.same_slot(shield)), None)
        if replaced is not None:
            self.shields[self.shields.index(replaced)] = shield
        else:
            self.shields.append(shield)
        b.log('shield', event.source_id, key=shield.key, absorption=shield.hp, element=shield.element,
              protects=shield.protects, target_id=shield.target_id, expires=shield.expires,
              strength_bonus=shield.strength_bonus, overwrite=replaced is not None)
        b.schedule(shield.expires, lambda: self.expire(shield))
        self.sync()

    def expire(self, shield):
        if shield not in self.shields or self.battle.frame < shield.expires:
            return
        self.shields.remove(shield)
        self.battle.log('shield_end', shield.source_id, key=shield.key, reason='expired', hp=shield.hp)
        self.sync()
        self.ended(shield, 'expired')

    def ended(self, shield, reason):
        from gi_simulator.models.events import ShieldEndEvent
        self.battle.external(ShieldEndEvent(source_id=shield.source_id, key=shield.key, target_id=shield.target_id,
                                            reason=reason), assumed=False)

    # ---- 受击 --------------------------------------------------------------------------------

    def strength(self, character_id):
        """受保护角色当前的护盾强效（比例，0.15 即 15%）。"""
        from gi_simulator.engine.member_stats import resolve_member_stats
        b = self.battle
        return resolve_member_stats(b.world, b.ids.index(character_id)).get('shield_strength', 0)

    def absorb(self, character_id, amount, element=None):
        """``character_id`` 受到 ``amount`` 点 ``element``（None 为物理）伤害：返回护盾吸收后实际受到的伤害。"""
        guards = self.protecting(character_id)
        if not guards or amount <= 0:
            return amount
        b = self.battle
        strength = self.strength(character_id)
        taken, broken = amount, []
        for shield in guards:
            if shield.element == 'geo':
                multiplier = GEO_ABSORPTION
            elif element is not None and element == shield.element:
                multiplier = SAME_ELEMENT_ABSORPTION
            else:
                multiplier = 1
            total = strength + shield.strength_bonus / 100
            block = shield.hp * multiplier * (1 + total)
            before = shield.hp
            shield.hp = max(0.0, shield.hp - shield.hp * (amount / block)) if block > 0 else 0.0
            overflow = max(0.0, amount - block)
            taken = min(taken, overflow)
            b.log('shield_damage', shield.source_id, key=shield.key, damage=amount, element=element,
                  previous_hp=before, current_hp=shield.hp, damage_after_shield=overflow,
                  shield_strength=total)
            if shield.source_id in b.ids:
                b.bindings.call(shield.source_id, 'shield_damaged', shield.key, amount)
            if shield.hp <= 0:
                broken.append(shield)
        for shield in broken:
            self.shields.remove(shield)
            b.log('shield_end', shield.source_id, key=shield.key, reason='broken', hp=0)
        self.sync()
        for shield in broken:
            self.ended(shield, 'broken')
        return taken
