"""User-facing party, action sequence and run configuration models."""
from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, model_validator

from gi_simulator.catalog.references import CharacterId
from gi_simulator.equipment.models import EquipmentState
from .actions import PartyMember, Talents
from .base import StrictModel
from .battle import BattleRequest
from .enemy import Enemy
from .health import HealthState
from .registered import CharacterStates
from .reactions import ReactionContext


class TeamMember(PartyMember):
    talents: Talents = Field(default_factory=Talents)

    @model_validator(mode='before')
    @classmethod
    def load_member(cls, data):
        return BattleRequest.load_named_members({'party': [data]})['party'][0]


class TeamConfig(StrictModel):
    party: list[TeamMember] = Field(min_length=1, max_length=4)
    active_index: int = Field(default=0, ge=0, strict=True)
    enemy: Enemy = Field(default_factory=Enemy)
    extra_enemies: list[Enemy] = Field(default_factory=list)
    freeze_immune: bool = False
    auto_crystallize_pickup: bool = False
    elemental_resonance: bool = True
    auto_moonsign: bool = True
    normal_attack_energy: bool = True
    reaction_context: ReactionContext = Field(default_factory=ReactionContext)
    attack_speed: dict[CharacterId, Annotated[float, Field(ge=0, le=.6, allow_inf_nan=False)]] = Field(default_factory=dict)
    health_states: dict[CharacterId, HealthState] = Field(default_factory=dict)
    character_states: CharacterStates = Field(default_factory=dict)
    equipment_states: dict[CharacterId, EquipmentState] = Field(default_factory=dict)


class ActionGroup(StrictModel):
    actor: CharacterId
    actions: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)


class SequenceWait(StrictModel):
    wait_seconds: float = Field(ge=0, allow_inf_nan=False)


class SequencePickUp(StrictModel):
    """当前场上角色拾取最早一枚可拾取的结晶晶片（gcsim ``pick_up_crystallize``），不耗时。"""
    pick_up_crystallize: Literal['any', 'pyro', 'hydro', 'electro', 'cryo']


class SequenceRepeat(StrictModel):
    repeat: int = Field(ge=1, le=10000, strict=True)
    steps: list[SequenceStep] = Field(min_length=1)


SequenceStep = ActionGroup | SequenceWait | SequencePickUp | SequenceRepeat
SequenceRepeat.model_rebuild()


class SequenceRotation(StrictModel):
    name: str = ''
    repeat: int = Field(default=1, ge=1, le=10000, strict=True)
    steps: list[SequenceStep] = Field(min_length=1)


class SequenceConfig(StrictModel):
    rotations: list[SequenceRotation] = Field(min_length=1)


class RunConfig(StrictModel):
    team: Path
    sequence: Path
    output: Path | None = None
    text: Path | None = None
    seed: int = Field(default=0, strict=True)
    damage_mode: Literal['sampled', 'expected'] = 'sampled'
    ignore_burst_energy: bool = False
    # 对照用，默认关闭。同帧反应立即结算，未反应的附着延到该帧其余事件之后；wait 从最早可取消帧起算。
    gcsim_frame_order: bool = False
    gcsim_wait: bool = False
    detailed_log: bool = True
    log_mode: Literal['full', 'attacks', 'none'] | None = None
    validate_only: bool = False
    max_frames: int = Field(default=216000, gt=0, strict=True)
    max_events: int = Field(default=200000, gt=0, strict=True)
