"""Typed optional role callbacks; implementations need no inheritance."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, TYPE_CHECKING
if TYPE_CHECKING:
    from gi_simulator.models.actions import ActionRequest, ActionEffects, HitContext
    from gi_simulator.models.buffs import Buff
    from gi_simulator.models.health import HealthEvent
    from gi_simulator.models.healing import HealingResult
    from gi_simulator.models.events import CombatStatus, CombatEvent, DamageResolvedEvent, HealingResolvedEvent
    from .runtime import HitResolution, HealingPhase


@dataclass(frozen=True)
class CharacterHooks:
    order: dict[str, int] = field(default_factory=dict)
    reaction_capabilities: Callable | None = None
    prepare_reaction_damage: Callable | None = None
    on_reaction_damage: Callable | None = None
    on_reaction_state: Callable | None = None
    # 返回给定月曜反应（雷暴云雷击、月笼谐奏）的额外一次攻击概率（0~1），取全队最大值。
    reaction_extra_hit: Callable | None = None
    # 返回 (request, owner) 触发绽放时生成丰穰之核的寿命（帧）；None 表示普通草原核。全队取最短。
    bloom_core_lifetime: Callable | None = None
    # 返回 (request) 草露获取速度提升（0.25 表示 +25%，生成间隔除以 1.25），None 或 0 表示无；全队取最大。
    verdant_dew_speed: Callable | None = None
    initialize: Callable[[ActionRequest], None] | None = None
    prepare_action: Callable[[ActionRequest, ActionEffects], None] | None = None
    validate_action: Callable[[ActionRequest, list[HitContext]], None] | None = None
    validate_request: Callable[[ActionRequest], None] | None = None
    before_hit: Callable[[ActionRequest, HitResolution, HitContext, ActionEffects], None] | None = None
    after_hit: Callable[[ActionRequest, HitResolution, HitContext, ActionEffects, list[HealthEvent]], None] | None = None
    # 直接月/星伤害（Skill.reaction_damage）不调用 after_hit；需要在这类命中后结算的角色（如启示版莱欧斯利的星超导
    # 斥逐拳仍会扣血）实现此钩子，参数同 after_hit（gcsim 的攻击回调对直接反应伤害照常触发）。
    after_direct_hit: Callable[[ActionRequest, HitResolution, HitContext, ActionEffects, list[HealthEvent]], None] | None = None
    after_damage_phase: Callable[[ActionRequest, ActionEffects], None] | None = None
    prepare_healing: Callable[[ActionRequest, HealingPhase, ActionEffects], None] | None = None
    modify_healing: Callable[[ActionRequest, HealingPhase, HealingResult, int, ActionEffects], None] | None = None
    after_healing: Callable[[ActionRequest, HealingPhase, ActionEffects], None] | None = None
    after_action: Callable[[ActionRequest, ActionEffects], None] | None = None
    finalize_action: Callable[[ActionRequest, ActionEffects], None] | None = None
    validate_switch: Callable[[ActionRequest, int], None] | None = None
    buffs: Callable[[ActionRequest, int], list[Buff]] | None = None
    statuses: Callable[[ActionRequest], list[CombatStatus]] | None = None
    skill_level_bonuses: Callable[[ActionRequest], list[int]] | None = None
    # Party-wide Normal Attack level bonuses (combat1), e.g. 达达利亚「诸武精通」.
    normal_level_bonuses: Callable[[ActionRequest], list[int]] | None = None
    on_event: Callable[[ActionRequest, CombatEvent, ActionEffects], None] | None = None
    on_health_events: Callable[[ActionRequest, list[HealthEvent], ActionEffects], None] | None = None
    on_party_damage: Callable[[ActionRequest, DamageResolvedEvent, ActionEffects], None] | None = None
    on_party_healing: Callable[[ActionRequest, HealingResolvedEvent, ActionEffects], None] | None = None
