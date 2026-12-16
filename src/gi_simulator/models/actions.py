"""Stateless action requests, effect descriptions and calculation results."""
from functools import cache
from typing import Annotated, Literal

from pydantic import Field, model_validator

from enka.models.gi import Character

from .base import StrictModel
from .trace import TraceEntry, BuffOrigin, BuffUsage
from gi_simulator.catalog.references import CharacterId, CharacterMap
from gi_simulator.catalog.travelers import check_single_traveler
from .health import HealthState, HealthEvent
from .buffs import Buff
from gi_simulator.equipment.models import EquipmentState
from .events import CombatEvent, CombatStatus, StateEvent, EnergyEvent
from .damage import DamageResult
from .enemy import Enemy
from .enums import HitReaction, Reaction
from .reactions import ReactionDamageResult
from .skill import Skill
from .healing import Healing, TargetHealingResult
from .artifacts import ArtifactBuild, validate_artifact_target
from .weapons import WeaponBuild, validate_weapon_target
from .constellations import (
    ConstellationLevel, LevelMode,
    constellation_level,
)


from .registered import (CharacterStates, CharacterInputs, CharacterHitInputs,
                         CharacterReports, EquipmentInputs, EquipmentHitInputs, EquipmentStates)


@cache
def _adapter(schema):
    """A validator per schema, built once; registered payload models are still looked up when validating."""
    from pydantic import TypeAdapter
    return TypeAdapter(schema)


class HitContext(StrictModel):
    """Explicit confirmation of hit and timing gates, one entry per damage component."""
    hit: bool = True
    critical: bool = False
    character_inputs: CharacterHitInputs = Field(default_factory=dict)
    equipment_inputs: EquipmentHitInputs = Field(default_factory=dict)
    # Enemy elemental state when this hit lands, before it reacts, e.g. ['cryo', 'frozen']: read by damage
    # and crit conditions (gcsim ApplyAttackMods runs before React). None means unknown; timed battles fill it.
    enemy_auras: list[Literal['pyro', 'hydro', 'electro', 'cryo', 'dendro', 'frozen', 'quicken', 'burning']] | None = None
    # State after this hit reacted and applied its element: read by effects triggered by the landed hit
    # (gcsim OnEnemyDamage and attack callbacks). None falls back to ``enemy_auras``; see ``auras_after_hit``.
    enemy_auras_after: list[Literal['pyro', 'hydro', 'electro', 'cryo', 'dendro', 'frozen', 'quicken', 'burning']] | None = None

    @property
    def auras_after_hit(self):
        return self.enemy_auras if self.enemy_auras_after is None else self.enemy_auras_after



class SkillAction(StrictModel):
    level_mode: LevelMode = 'base'
    character_key: str
    character_id: CharacterId
    key: str
    level: int = Field(default=10, ge=1, le=15, strict=True)
    # 动作参数（gcsim 写法 ``key[name=value]``），只接受角色适配器声明的名称（``BattleAdapter.action_params``）。
    params: dict[str, int] = Field(default_factory=dict)


class AppliedEffect(StrictModel):
    """An active modifier; same source/effect/target replaces the previous instance."""
    effect_id: str
    exclusive_group: str | None = None
    strength: float = Field(default=0, ge=0, allow_inf_nan=False)
    source_id: CharacterId
    target: Literal['enemy', 'member']
    target_index: int | None = Field(default=None, ge=0, strict=True)
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    buff: Buff
    origin: 'BuffOrigin | None' = None

    @model_validator(mode='after')
    def validate_target(self):
        if (self.target == 'member') != (self.target_index is not None):
            raise ValueError('Member effects require target_index; enemy effects must omit it')
        if self.origin is None:
            from gi_simulator.engine.action_log import buff_source
            source, mechanism_id = buff_source(self.buff)
            if source != 'external':
                object.__setattr__(self, 'origin', BuffOrigin(
                    source=source, mechanism_id=mechanism_id, owner_id=self.source_id))
        return self

    @property
    def identity(self) -> tuple:
        return self.source_id, self.effect_id, self.target, self.target_index


TalentLevel = Annotated[int, Field(ge=1, le=15, strict=True)]
TALENT_OF_COMBAT = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}


class Talents(StrictModel):
    """普通攻击 / 元素战技 / 元素爆发的基础天赋等级（不含命座与队伍加成）。"""
    normal: TalentLevel = 10
    skill: TalentLevel = 10
    burst: TalentLevel = 10


class PartyMember(StrictModel):
    """``talents`` 给出时，按基础等级（``level_mode='base'``）结算的招式一律按伤害所属天赋取等级，
    不再看动作自带的 ``level``：普攻键位打出的战技倍率（如七相一闪、鲨鲨撕咬）与后台追加动作都依此取等级。

    ``revelation``：使用该角色的「启示」强化版技能（gcsim ``revelation=1``，如八重神子、七七、莱欧斯利的星超导强化）；
    只有注册时声明 ``revelation=True`` 的角色可以开启，默认使用本地数据对应的原版技能。

    ``variant``：天赋相同、动作不同的版本（旅行者的 ``'lumine'`` / ``'aether'``），None 为注册时的第一个版本。"""
    constellation: ConstellationLevel | None = None
    character: Character
    artifacts: ArtifactBuild | None = None
    weapon: WeaponBuild | None = None
    buffs: list[Buff | AppliedEffect] = Field(default_factory=list)
    talents: Talents | None = None
    revelation: bool = False
    variant: str | None = None

    @model_validator(mode='after')
    def check_equipment(self):
        constellation_level(self.character, self.constellation)
        validate_artifact_target(self.character, self.artifacts)
        validate_weapon_target(self.character, self.weapon)
        if self.revelation:
            from gi_simulator.extensions.registry import character_registration
            try:
                supported = character_registration(self.character.id).revelation
            except ValueError:
                supported = False
            if not supported:
                raise ValueError(f'Character {self.character.id} has no implemented Revelation variant')
        if self.variant is not None:
            from gi_simulator.extensions.registry import character_registration
            try:
                variants = character_registration(self.character.id).variants
            except ValueError:
                variants = ()
            if self.variant not in variants:
                raise ValueError(f'Character {self.character.id} has no variant {self.variant!r}; '
                                 f'available: {", ".join(variants) or "none"}')
        return self


class SnapshotBuff(StrictModel):
    """One caster-side modifier frozen by a stat snapshot, with the provider it had when captured."""
    buff: Buff
    origin: BuffOrigin = Field(default_factory=lambda: BuffOrigin(source='external'))


class StatSnapshot(StrictModel):
    """锁面板：技能开始时冻结的施法者进攻属性输入（角色、队伍、装备增益与装备状态）。

    使用时，该角色自身的属性读取（伤害、直接月/星反应、按其面板计算的附加伤害与治疗）都改用这份记录；
    敌人减抗、减防仍按实时状态，命中级条件增益（如冰风迷途的勇士、粉碎之冰）仍在命中时判断。
    """
    source_id: CharacterId
    buffs: list[SnapshotBuff] = Field(default_factory=list)
    equipment_state: EquipmentState = Field(default_factory=EquipmentState)
    off_field: bool = False
    # Mechanism ids that are never frozen; they are read live at each hit (for example a field buff).
    dynamic_mechanisms: list[str] = Field(default_factory=list)


class FollowupAction(StrictModel):
    source_id: CharacterId
    skill: Skill
    reason: str
    phase: Literal['before_new_effects', 'after_cast', 'after_hit']
    # Only the triggering action's new C2 window is excluded. This is not a stat snapshot.
    character_inputs: CharacterInputs = Field(default_factory=dict)


class ActionRequest(StrictModel):
    health_states: CharacterMap[HealthState] = Field(default_factory=dict)
    character_inputs: CharacterInputs = Field(default_factory=dict)
    equipment_inputs: EquipmentInputs = Field(default_factory=dict)
    character_states: CharacterStates = Field(default_factory=dict)
    combat_events: list[CombatEvent] = Field(default_factory=list)
    equipment_states: CharacterMap[EquipmentState] = Field(default_factory=dict)
    hit_contexts: list[HitContext] | None = None
    cast_type: Literal['skill', 'burst'] | None = None
    followup: FollowupAction | None = None
    incoming_damage: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # 受到的伤害的元素（None 为物理）；装备的抗性提升（守护之心、奇迹等）按它换算。
    incoming_element: Literal['physical', 'pyro', 'hydro', 'electro', 'cryo', 'anemo', 'geo', 'dendro'] | None = None

    action: SkillAction | Skill
    party: list[PartyMember] = Field(min_length=1, max_length=4)
    caster_index: int = Field(default=0, ge=0, strict=True)
    active_index: int = Field(default=0, ge=0, strict=True)
    enemy: Enemy = Field(default_factory=Enemy)
    enemy_buffs: list[Buff | AppliedEffect] = Field(default_factory=list)
    hit: bool = True
    reaction: HitReaction | None = None
    # Elemental resonance for a full party of four (see engine/resonance.py); False disables it.
    elemental_resonance: bool = True
    # Moonsign from upstream 「月兆祝赐」 passives of party members (see skills/lunar.py); False disables it.
    auto_moonsign: bool = True
    # Bursts may be used without enough of their resource (gcsim ``ignore_burst_energy``); read by characters
    # whose burst checks a resource other than energy (Skirk, Mavuika). Timed battles check energy themselves.
    ignore_burst_energy: bool = False
    # The active character is protected by a shield (Geo resonance). Timed battles derive it from the shield
    # system (battle/shields.py); explicit callers set it themselves.
    shielded: bool = False
    # Moondrifts formed by Lunar-Crystallize are nearby (single target: whenever one exists); Geo resonance and
    # effects that count Geo constructs read it. Timed battles derive it from the reaction system; explicit callers
    # set it themselves.
    moondrift: bool = False
    # Geo constructs on the field, Moondrifts excluded. Timed battles derive it from battle/constructs.py; explicit
    # callers set it themselves.
    geo_constructs: int = Field(default=0, ge=0, strict=True)
    # Members under a Radiance (辉映·星烁) and the reaction it comes from (Stellar-Conduct / Stellar Swirl). Timed
    # battles derive it from the reaction system; explicit callers set it themselves.
    radiance: CharacterMap[Reaction] = Field(default_factory=dict)
    # Snapshotted caster stats for this action (for example a PeriodicEffect's stat_snapshot);
    # cleared by apply_action_result.
    stat_snapshot: StatSnapshot | None = None

    @model_validator(mode='after')
    def validate_context(self):
        # Also called by execution helpers because list mutations bypass assignment validation.
        owners = [self.character_states, self.character_inputs, self.equipment_inputs,
                  self.health_states, self.equipment_states]
        for context in self.hit_contexts or []:
            owners.extend((context.character_inputs, context.equipment_inputs))
        if self.followup is not None:
            owners.append(self.followup.character_inputs)
        if any(type(key) is not int for entries in owners for key in entries):
            # model_copy(update=...) and nested dict writes bypass field validators.
            # Validate a canonical copy without changing the caller's snapshot.
            from .registered import normalize_extensions
            checked = self.model_copy(deep=True)
            normalize_extensions(checked)
            checked.validate_context()
            return self
        if isinstance(self.action, SkillAction):
            SkillAction.model_validate(self.action.model_dump())
        if not 1 <= len(self.party) <= 4:
            raise ValueError('Party must contain 1 to 4 members')
        if not 0 <= self.caster_index < len(self.party) or not 0 <= self.active_index < len(self.party):
            raise ValueError('Caster and active indices must refer to party members')
        ids = [member.character.id for member in self.party]
        if self.stat_snapshot is not None and self.stat_snapshot.source_id not in ids:
            raise ValueError('Stat snapshot source must belong to the party')
        if len(set(ids)) != len(ids):
            raise ValueError('Party cannot contain duplicate characters')
        check_single_traveler(ids)
        for event in self.combat_events:
            type(event).model_validate(event.model_dump())
            if event.source_id not in ids:
                raise ValueError('Combat event source must belong to the party')
        for field, schema in (('character_states', CharacterStates), ('character_inputs', CharacterInputs),
                              ('equipment_inputs', EquipmentInputs)):
            checked = _adapter(schema).validate_python(getattr(self, field))
            if set(checked) - set(ids):
                raise ValueError('Payload source must belong to the party')
        def check_equipment(owners):
            for owner, entries in owners.items():
                if owner not in ids:
                    raise ValueError('Equipment input source must belong to the party')
                member = self.party[ids.index(owner)]
                for key in entries:
                    kind, name = key.split(':', 1)
                    if (kind == 'weapon' and (member.weapon is None or member.weapon.key != name)) or (
                            kind == 'artifact' and (member.artifacts is None or name not in member.artifacts.sets)):
                        raise ValueError('Equipment payload does not match equipped item')
        check_equipment(self.equipment_inputs)
        check_equipment({owner: state.effects for owner, state in self.equipment_states.items()})
        for context in self.hit_contexts or []:
            _adapter(CharacterHitInputs).validate_python(context.character_inputs)
            _adapter(EquipmentHitInputs).validate_python(context.equipment_inputs)
            if set(context.character_inputs) - set(ids):
                raise ValueError('Hit input source must belong to the party')
            check_equipment(context.equipment_inputs)
        if self.followup is not None:
            _adapter(CharacterInputs).validate_python(self.followup.character_inputs)
            if set(self.followup.character_inputs) - {self.followup.source_id}:
                raise ValueError('Follow-up input must match its source')
        for identity, state in self.character_states.items():
            type(state).model_validate(state.model_dump())
            if identity != getattr(state, 'source_id', identity) or identity not in ids:
                raise ValueError('Character state source must belong to the party')
        for identity, state in self.health_states.items():
            if identity not in ids:
                raise ValueError('Health source must belong to party')
            HealthState.model_validate(state.model_dump())
        for identity, state in self.equipment_states.items():
            _adapter(EquipmentStates).validate_python(state.effects)
            EquipmentState.model_validate(state.model_dump())
            if identity not in ids:
                raise ValueError('Equipment state source must belong to the party')
            from gi_simulator.extensions.registry import character_registration
            try:
                maximum = character_registration(identity).energy_max
            except ValueError:
                maximum = None
            if maximum is not None and state.energy is not None and state.energy > maximum:
                raise ValueError(f'Character energy exceeds maximum {maximum:g}')
        if self.hit_contexts is not None:
            for context in self.hit_contexts:
                HitContext.model_validate(context.model_dump())
        if self.followup is not None:
            if not isinstance(self.action, Skill) or self.followup.skill != self.action or self.followup.source_id != ids[self.caster_index]:
                raise ValueError('Follow-up must match its source and skill')
        if isinstance(self.action, SkillAction):
            from gi_simulator.extensions.registry import character_registration
            registration = character_registration(self.action.character_key)
            if registration.character_id != self.action.character_id:
                raise ValueError('Action character does not match its registration')
        if isinstance(self.action, SkillAction) and ids[self.caster_index] != self.action.character_id:
            raise ValueError('Action does not belong to the selected caster')
        for index, member in enumerate(self.party):
            member.check_equipment()
            for buff in member.buffs:
                if isinstance(buff, AppliedEffect):
                    if buff.target != 'member' or buff.target_index != index:
                        raise ValueError('Effect is attached to the wrong party member')
        for buff in self.enemy_buffs:
            if isinstance(buff, AppliedEffect) and buff.target != 'enemy':
                raise ValueError('Only enemy effects belong in enemy_buffs')
        from gi_simulator.skills.runtime import dispatch_party_hook
        dispatch_party_hook(self, 'validate_request')
        return self


class HealingEffect(StrictModel):
    scaling_owner: Literal['caster', 'target'] = 'caster'
    healing: Healing
    # 'member' heals ``target_index`` (e.g. 雅珂达协调器对生命值最低角色的额外治疗).
    target: Literal['party', 'active', 'caster', 'member']
    target_index: int | None = Field(default=None, ge=0)

    @model_validator(mode='after')
    def check_target(self):
        if (self.target == 'member') != (self.target_index is not None):
            raise ValueError("target_index is required for, and only allowed with, target='member'")
        return self


class PeriodicEffect(StrictModel):
    """Describes a follow-up; callers decide when to evaluate its action."""
    effect_id: str
    source_id: CharacterId
    name: str
    target: Literal['enemy', 'active', 'party', 'caster']
    duration: float = Field(gt=0, allow_inf_nan=False)
    interval_multiplier: float = Field(default=1, gt=0, allow_inf_nan=False)
    interval: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    action: SkillAction
    # True: ticks use the caster's stats frozen when the effect starts (锁面板). The engine fills
    # stat_snapshot; explicit callers pass it as ActionRequest.stat_snapshot when running a tick.
    snapshot: bool = False
    stat_snapshot: StatSnapshot | None = None
    # With snapshot=True: mechanism ids that stay live instead of being frozen.
    dynamic_mechanisms: list[str] = Field(default_factory=list)


class ActionEffects(StrictModel):
    """Resolved role rules, consumed by the generic action calculator."""
    followups: list[FollowupAction] = Field(default_factory=list)
    energy_events: list[EnergyEvent] = Field(default_factory=list)
    character_reports: CharacterReports = Field(default_factory=dict)
    combat_statuses: list[CombatStatus] = Field(default_factory=list)
    state_events: list[StateEvent] = Field(default_factory=list)
    report_log: list[str] = Field(default_factory=list)
    incoming_damage_multiplier: float = 1
    resource_multiplier: float = 0
    damage_modifier_usages: list[BuffUsage] = Field(default_factory=list)
    damages: list[Skill] = Field(default_factory=list)
    healings: list[HealingEffect] = Field(default_factory=list)
    applied_effects: list[AppliedEffect] = Field(default_factory=list)
    periodic_effects: list[PeriodicEffect] = Field(default_factory=list)
    immediate_effects: list[AppliedEffect] = Field(default_factory=list)
    # Engine-dispatched notifications produced by role rules (e.g. ShieldEvent); not user input.
    emitted_events: list[CombatEvent] = Field(default_factory=list)
    healing_multiplier: float = 1


class ActionResult(StrictModel):
    trace: list[TraceEntry] = Field(default_factory=list)
    energy_events: list[EnergyEvent] = Field(default_factory=list)
    character_reports: CharacterReports = Field(default_factory=dict)
    combat_statuses: list[CombatStatus] = Field(default_factory=list)
    health_states: CharacterMap[HealthState] = Field(default_factory=dict)
    health_events: list[HealthEvent] = Field(default_factory=list)
    character_states: CharacterStates = Field(default_factory=dict)
    equipment_states: CharacterMap[EquipmentState] = Field(default_factory=dict)
    followups: list[FollowupAction] = Field(default_factory=list)
    state_events: list[StateEvent] = Field(default_factory=list)
    incoming_damage_multiplier: float = 1
    incoming_damage_after_reduction: float | None = None

    buff_log: list[str] = Field(default_factory=list)
    damages: list[DamageResult | ReactionDamageResult] = Field(default_factory=list)
    healings: list[TargetHealingResult] = Field(default_factory=list)
    applied_effects: list[AppliedEffect] = Field(default_factory=list)
    periodic_effects: list[PeriodicEffect] = Field(default_factory=list)


    def validate_sources(self, request):
        from .registered import require_equipped
        identities = {m.character.id for m in request.party}
        for entries in (self.character_states, self.equipment_states, self.character_reports, self.health_states):
            if set(entries) - identities:
                raise ValueError('Result source must belong to the party')
        for owner, state in self.equipment_states.items():
            for key in state.effects:
                require_equipped(request, owner, key)
