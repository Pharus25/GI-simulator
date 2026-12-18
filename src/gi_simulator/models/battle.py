"""Serializable user-authored rotations and optional final-frame overrides."""
from __future__ import annotations
from typing import Annotated, Any, Literal
from pydantic import Field, model_validator, model_serializer
from gi_simulator.models.base import StrictModel
from gi_simulator.models.actions import PartyMember, SkillAction
from gi_simulator.models.skill import Skill
from gi_simulator.models.enemy import Enemy
from gi_simulator.models.events import CombatEvent
from gi_simulator.models.health import HealthState
from gi_simulator.models.reactions import ReactionContext
from gi_simulator.models.registered import CharacterStates
from gi_simulator.catalog.references import CharacterId
from gi_simulator.catalog.travelers import check_single_traveler
from gi_simulator.equipment.models import EquipmentState

Frame = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def _default_swap_frames():
    # Resolve data lazily after all models have been defined.
    from gi_simulator.battle.timing import load_battle_timings
    return load_battle_timings().default_swap_frames

class AttachmentConfig(StrictModel):
    """Per-hit elemental input; None inherits, zero explicitly disables application."""
    aura_units: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = None
    icd_frames: Frame | None = None
    icd_hits: Annotated[int, Field(gt=0, strict=True)] | None = None
    icd_group: str | None = None
    blunt: bool | None = None
    icd_sequence: list[Annotated[float, Field(ge=0, allow_inf_nan=False)]] | None = Field(default=None, min_length=1)
    # Explicit targeting for attacks which cannot hit Dendro Cores.
    hits_cores: bool | None = None


class ActionTiming(AttachmentConfig):
    # None means inherit, not zero. Explicit overrides are final simulation frames.
    duration_frames: Frame | None = None
    transition_frames: dict[str, Frame] = Field(default_factory=dict)
    hit_frames: list[Frame] | None = None
    effect_frame: Frame | None = None
    healing_frame: Frame | None = None
    cooldown_frames: Frame | None = None
    cooldown_start_frame: Frame | None = None
    energy_frame: Frame | None = None
    energy_cost: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    particle_frame: Frame | None = None
    particle_count: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    particle_delay_frames: Frame | None = None
    periodic_duration_frames: Frame | None = None
    periodic_count: int | None = Field(default=None, ge=1, strict=True)
    periodic_first_frame: Frame | None = None
    periodic_interval_frames: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    # 锁面板的持续效果在动作开始后第几帧冻结属性；None 表示在持续效果开始时（动作生效帧）冻结。
    periodic_snapshot_frame: Frame | None = None
    persist_hits: bool | None = None
    # 锁面板帧（相对动作开始，gcsim QueueAttack 的快照延迟）：在该帧冻结施放者面板，各段按冻结面板结算；
    # 敌方减抗减防、命中级加成与声明 snapshot: live 的机制仍在命中时读取。None 或不早于该段命中帧时，该段在命中时读取；
    # 早于 effect_frame 时在 effect_frame 冻结。
    snapshot_frame: Frame | None = None
    # 按伤害段零基索引覆盖 snapshot_frame。
    hit_snapshot_frames: dict[Annotated[int, Field(ge=0)], Frame] = Field(default_factory=dict)
    hit_applications: dict[Annotated[int, Field(ge=0)], AttachmentConfig] = Field(default_factory=dict)
    provisional: bool | None = None

    @model_validator(mode='after')
    def ordered_hits(self):
        if self.hit_frames is not None and self.hit_frames != sorted(self.hit_frames):
            raise ValueError('hit_frames must be nondecreasing')
        return self

# 后台周期效果的（首次延迟帧, 间隔帧）。
PeriodTiming = tuple[Frame, Annotated[float, Field(gt=0, allow_inf_nan=False)]]


class BattleTimingGlobals(StrictModel):
    """``data/battle_timings.json``：与角色无关的全局帧参数。"""
    fps: Literal[60]
    default_swap_frames: Frame


class TimingVariant(StrictModel):
    """角色某个版本（``CharacterRegistration.variants``，如旅行者的空）与默认版本不同的动作；整条替换，不逐字段合并。"""
    actions: dict[str, ActionTiming] = Field(default_factory=dict)
    coordinated_delays: dict[str, Frame] = Field(default_factory=dict)


class SharedTimingData(StrictModel):
    """多个角色共用的帧表（``data/`` 下，如旅行者各元素相同的普攻、重击、下落），由 ``include`` 引入。"""
    actions: dict[str, ActionTiming] = Field(default_factory=dict)
    coordinated_delays: dict[str, Frame] = Field(default_factory=dict)
    variants: dict[str, TimingVariant] = Field(default_factory=dict)


class CharacterTimingData(StrictModel):
    """一个角色的 ``skills/<目录>/timings.json``；动作键与协同延迟不带角色前缀，加载时补上 ``character``。"""
    character: str = Field(min_length=1, pattern=r'^[a-z0-9]+$')
    actions: dict[str, ActionTiming] = Field(default_factory=dict)
    # 键为完整的周期效果 ID（``PeriodicEffect.effect_id``，如 ``kazuha.field``），不补前缀。
    periods: dict[str, PeriodTiming] = Field(default_factory=dict)
    # 本角色在场普攻时协同攻击的触发延迟：{触发者键: 帧数}（gcsim AnimationStartDelay）。
    coordinated_delays: dict[str, Frame] = Field(default_factory=dict)
    # 随形态变化的触发延迟：{形态名: {触发者键: 帧数}}，形态名由适配器的 ``coordinated_variant(state)`` 返回。
    coordinated_variants: dict[str, dict[str, Frame]] = Field(default_factory=dict)
    # 各版本与默认版本不同的动作，键为版本名。
    variants: dict[str, TimingVariant] = Field(default_factory=dict)
    # ``data/`` 下共用帧表的文件名；本文件里的同名动作优先。
    include: str | None = None


class BattleTimingData(StrictModel):
    """全局参数与全部角色帧表合并后的视图；键为 ``角色键.动作键``，某个版本专属的为 ``角色键.动作键@版本``。"""
    fps: Literal[60]
    default_swap_frames: Frame
    actions: dict[str, ActionTiming]
    periods: dict[str, PeriodTiming]
    # 普攻协同攻击（行秋、夜兰等）的触发延迟：{场上角色键[.形态 或 @版本]: {触发者键: 帧数}}，对应 gcsim 的 AnimationStartDelay。
    coordinated_delays: dict[str, dict[str, Frame]] = Field(default_factory=dict)
    # 角色键 → 其帧表文件（包内相对路径），用于报错提示。
    sources: dict[str, str] = Field(default_factory=dict)


class ActionCommand(StrictModel):
    kind: Literal['action'] = 'action'
    actor: CharacterId | None = None
    action: str | SkillAction | Skill
    level: int = Field(default=10, ge=1, le=15, strict=True)
    timing: ActionTiming = Field(default_factory=ActionTiming)
    start_frame: Frame | None = None
    hit: bool = True
    incoming_damage: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # 受到伤害的元素（影响护盾吸收倍率）；None 为物理伤害。
    incoming_element: Literal['physical', 'pyro', 'hydro', 'electro', 'cryo', 'anemo', 'geo', 'dendro'] | None = None

class Swap(StrictModel):
    kind: Literal['swap'] = 'swap'
    actor: CharacterId
    frames: Frame = Field(default_factory=_default_swap_frames)
    start_frame: Frame | None = None

class Wait(StrictModel):
    kind: Literal['wait'] = 'wait'
    frames: Frame
    start_frame: Frame | None = None

class PickUpCrystallize(StrictModel):
    """The active character picks up the oldest available Crystallize shard (gcsim ``pick_up_crystallize``).

    Takes no time; nothing happens when no shard of ``element`` can be picked up yet."""
    kind: Literal['pick_up_crystallize'] = 'pick_up_crystallize'
    element: Literal['any', 'pyro', 'hydro', 'electro', 'cryo'] = 'any'
    start_frame: Frame | None = None

class Combo(StrictModel):
    kind: Literal['combo'] = 'combo'
    name: str
    # Empty steps means a reference to BattleRequest.combos[name].
    steps: list[Command] = Field(default_factory=list)
    total_frames: Frame | None = None
    overrides: dict[int, ActionTiming] = Field(default_factory=dict)
    start_frame: Frame | None = None

class Repeat(StrictModel):
    kind: Literal['repeat'] = 'repeat'
    count: int = Field(ge=1, le=10000, strict=True)
    steps: list[Command]
    start_frame: Frame | None = None

Command = Annotated[ActionCommand | Swap | Wait | PickUpCrystallize | Combo | Repeat, Field(discriminator='kind')]
Combo.model_rebuild()
Repeat.model_rebuild()

class Rotation(StrictModel):
    name: str = ''
    steps: list[Command] = Field(min_length=1)
    repeat: int = Field(default=1, ge=1, le=10000, strict=True)

class ScheduledEvent(StrictModel):
    frame: Frame
    event: CombatEvent

class CharacterConfig(StrictModel):
    id: CharacterId
    level: int = Field(default=90, ge=1, le=100, strict=True)
    ascension: int = Field(default=6, ge=0, le=6, strict=True)
    stats: dict[int, Annotated[float, Field(allow_inf_nan=False)]] = Field(default_factory=dict)

    def load(self):
        from gi_simulator.data import load_character
        from enka.models.gi import FightProp
        from enka.enums.gi import FightPropType
        character=load_character(self.id,level=self.level,ascension=self.ascension)
        if self.stats:
            character.stats={FightPropType(k):FightProp(type=FightPropType(k),value=v) for k,v in self.stats.items()}
        return character


class BattleRequest(StrictModel):
    schema_version: Literal[1] = 1
    party: list[PartyMember] = Field(min_length=1, max_length=4)
    rotations: list[Rotation] = Field(min_length=1)
    combos: dict[str, Combo] = Field(default_factory=dict)
    # Keys are character_key.action_key (for example skirk.flash_normal_attack_1).
    timing_profile: dict[str, ActionTiming] = Field(default_factory=dict)
    timing_profiles: dict[str, dict[str, ActionTiming]] = Field(default_factory=dict)
    profile: str | None = None
    attack_speed: dict[CharacterId, Annotated[float, Field(ge=0, le=.6, allow_inf_nan=False)]] = Field(default_factory=dict)
    active_index: int = Field(default=0, ge=0, strict=True)
    enemy: Enemy = Field(default_factory=Enemy)
    # 额外敌人。普通攻击仍打在 ``enemy`` 上；扩散会把元素传到这些目标。空列表保持单目标。
    extra_enemies: list[Enemy] = Field(default_factory=list)
    freeze_immune: bool = False
    # Emit NightsoulBurstEvent when party members deal elemental damage, if the party has Natlan
    # members (cooldown 18/12/9 s for 1/2/3+). False keeps only user-scheduled events.
    auto_nightsoul_burst: bool = True
    # The active character picks up each Crystallize shard as soon as it can be picked up (31 frames after it
    # spawns). gcsim never picks shards up on its own; False (default) leaves pickup to PickUpCrystallize commands
    # and character pulls (Navia's hold skill).
    auto_crystallize_pickup: bool = False
    # Derive Moonsign members and enabled Lunar reactions from upstream 「月兆祝赐」 passives of party
    # members (see skills/lunar.py), even when their mechanics are not implemented. False uses only
    # implemented characters' declarations and an explicit reaction_context.
    auto_moonsign: bool = True
    # Elemental resonance for a full party of four (see engine/resonance.py); False disables it.
    elemental_resonance: bool = True
    # Normal/charged attack hits restore 1 energy by weapon-type chance (battle/attack_energy.py).
    normal_attack_energy: bool = True
    reaction_context: ReactionContext = Field(default_factory=ReactionContext)
    seed: int = Field(default=0, strict=True)
    # sampled: book each hit as its rolled crit/non-crit damage.
    # expected: book each hit's expected damage; crit flags are still rolled (same RNG draws)
    # so crit-triggered effects follow the same state path as a sampled run with this seed.
    damage_mode: Literal['sampled', 'expected'] = 'sampled'
    # Bursts only check their cooldown (gcsim option of the same name): a burst short of energy spends what is left.
    # ``BattleResult.burst_energy`` then lists how much each burst had and how much it was short.
    ignore_burst_energy: bool = False
    # Comparison-only. Off by default, so existing results stay the same.
    # Reactions commit immediately; an application that does not react (empty aura or a same-element refresh)
    # is written after the other events already queued on that frame.
    gcsim_frame_order: bool = False
    # ``wait`` counts from the previous action's earliest cancel frame (gcsim ``CanQueueAfter``),
    # not from the end of its full animation.
    gcsim_wait: bool = False
    health_states: dict[CharacterId, HealthState] = Field(default_factory=dict)
    character_states: CharacterStates = Field(default_factory=dict)
    equipment_states: dict[CharacterId, EquipmentState] = Field(default_factory=dict)
    external_events: list[ScheduledEvent] = Field(default_factory=list)
    detailed_log: bool = True
    log_mode: Literal['full', 'attacks', 'none'] | None = None
    max_frames: int = Field(default=216000, gt=0, strict=True)
    max_events: int = Field(default=200000, gt=0, strict=True)
    source_paths: dict[str, str] = Field(default_factory=dict)

    @model_serializer(mode='wrap')
    def serialize_input_units(self, handler):
        from gi_simulator.battle.serialization import input_units
        return input_units(self, handler(self), root=True)

    @model_validator(mode='before')
    @classmethod
    def load_named_members(cls, data):
        if not isinstance(data, dict):
            return data
        data = dict(data)
        members = []
        for raw in data.get('party', []):
            if isinstance(raw, dict):
                raw = dict(raw)
                if isinstance(raw.get('character'), str):
                    from gi_simulator.data import load_character
                    raw['character'] = load_character(raw['character'])
                elif isinstance(raw.get('character'), dict) and 'id' in raw['character']:
                    raw['character']=CharacterConfig.model_validate(raw['character']).load()
                if isinstance(raw.get('weapon'), str):
                    from gi_simulator import load_weapon
                    raw['weapon'] = load_weapon(raw['weapon'])
            members.append(raw)
        if 'party' in data:
            data['party'] = members
        return data

    @model_validator(mode='after')
    def unique_party(self):
        if self.profile is not None and self.profile not in self.timing_profiles:
            raise ValueError(f'Unknown timing profile: {self.profile}')
        ids = [m.character.id for m in self.party]
        if len(ids) != len(set(ids)) or self.active_index >= len(ids):
            raise ValueError('Party must be unique and active_index must be in range')
        check_single_traveler(ids)
        for values in (self.health_states, self.character_states, self.equipment_states, self.attack_speed):
            if set(values) - set(ids):
                raise ValueError('Initial state owner must belong to party')
        if (set(self.reaction_context.radiance) | self.reaction_context.moonsign_members) - set(ids):
            raise ValueError('Reaction capability owner must belong to party')
        return self

class BattleLog(StrictModel):
    frame: int
    sequence: int
    kind: str
    actor: int | None = None
    # Retain source locations for in-memory diagnostics, not exported results.
    path: str = Field(default='', exclude=True)
    rotation: int = 0
    details: dict[str, Any] = Field(default_factory=dict)

class BurstEnergy(StrictModel):
    """What one burst needed and had when it was cast; recorded with ``ignore_burst_energy``."""
    frame: int
    actor: int
    action: str
    # 元素能量，或代替能量的特殊资源名（蛇之狡谋、战意）。
    resource: str = '元素能量'
    required: float
    available: float
    missing: float

class BattleResult(StrictModel):
    schema_version: Literal[1] = 1
    completed: bool = False
    seed: int = 0
    damage_mode: Literal['sampled', 'expected'] = 'sampled'
    duration_frames: int = 0
    total_damage: float = 0
    dps: float = 0
    character_shares: dict[int, float] = Field(default_factory=dict)
    skill_shares: dict[str, float] = Field(default_factory=dict)
    damage_by_character: dict[int, float] = Field(default_factory=dict)
    damage_by_skill: dict[str, float] = Field(default_factory=dict)
    rotations: list[dict[str, Any]] = Field(default_factory=list)
    burst_energy: list[BurstEnergy] = Field(default_factory=list)
    logs: list[BattleLog] = Field(default_factory=list)
    character_names: dict[int, str] = Field(default_factory=dict)
    # 开场面板：首个动作前的属性（含元素共鸣与此时生效的被动），百分比以小数表示。
    panels: dict[int, dict[str, float]] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    reaction_outputs: list[dict[str, Any]] = Field(default_factory=list)
    final_state: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    error_path: str | None = Field(default=None, exclude=True)

    def format_attacks(self) -> str:
        """Render stored hit snapshots only; never re-evaluate combat state."""
        from gi_simulator.engine.action_log import format_attacks
        return format_attacks(self.logs, self.character_names)

    def format_panels(self) -> str:
        """每名角色一行的开场面板文本。"""
        from gi_simulator.engine.action_log import format_panels
        return format_panels(self.panels, self.character_names)
