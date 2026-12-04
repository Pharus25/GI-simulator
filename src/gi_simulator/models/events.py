"""External combat inputs, engine-produced notifications and shared outputs."""
from typing import Annotated, Literal, get_args
from enka.enums.gi import Element
from pydantic import BeforeValidator, ConfigDict, Field, SerializeAsAny, field_validator, model_validator
from .base import StrictModel, parse_element
from gi_simulator.catalog.references import CharacterId
from .enums import Reaction
from .artifacts import DamageType
from .damage import DamageResult
from .reactions import ReactionDamageResult
from .healing import TargetHealingResult
from .health import HealthEvent
from .skill import Skill


class ReactionEvent(StrictModel):
    kind: Literal['reaction'] = 'reaction'
    source_id: CharacterId
    reaction: Reaction
    elements: list[Element] = Field(min_length=1, max_length=3)
    nightsoul_blessing: bool = False
    # 燃烧已在进行中时的再次附着（含燃烧自身的火元素附着）也会产生燃烧反应；gcsim 只在燃烧开始时发出 OnBurning，
    # 需要「触发燃烧」语义的效果据此忽略这类事件。
    ongoing: bool = False
    # 触发本次反应的攻击伤害类型（如提纳里四命只监听元素爆发触发的反应）；剧变/绽放等非命中来源为 None。
    damage_type: DamageType | None = None
    # 触发本次反应的技能段来源键（``SkillSource.key``，如布伦妮据此区分战技与诱巫饵铃触发的扩散）；非命中来源为 None。
    skill_key: str | None = None

    @field_validator('elements', mode='before')
    @classmethod
    def parse_elements(cls, values):
        return [parse_element(v) for v in values]

    @model_validator(mode='after')
    def check_elements(self):
        from gi_simulator.data.reaction_rules import valid_elements
        if not valid_elements(self.reaction, [e.name.lower() for e in self.elements]):
            raise ValueError('Elements do not match the reaction')
        return self


class NightsoulBurstEvent(StrictModel):
    kind: Literal['nightsoul_burst'] = 'nightsoul_burst'
    source_id: CharacterId


ShieldElement = Literal['pyro', 'hydro', 'electro', 'cryo', 'anemo', 'geo', 'dendro']


class ShieldEvent(StrictModel):
    """A character created a shield.

    按帧战斗把它登记为一面护盾（``battle/shields.py``）：带 ``incoming_damage`` 的动作受击时按 gcsim 的公式吸收伤害，
    被击破或到期时发出 ``ShieldEndEvent``。显式接口不跟踪护盾，只把事件分发给监听者。
    """
    kind: Literal['shield'] = 'shield'
    source_id: CharacterId
    # 获得护盾时的角色（信息用；结晶护盾为拾取者）。保护对象由 ``protects`` 决定。
    target_id: CharacterId | None = None
    # 基础吸收量（未计护盾强效）。
    absorption: float = Field(default=0, ge=0, allow_inf_nan=False)
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    # 'crystallize'：拾取结晶晶片获得的护盾，source_id 为触发结晶反应的角色（gcsim ShieldOwner），
    # target_id 为拾取时的场上角色，element 为晶片元素。
    shield_type: Literal['character', 'crystallize'] = 'character'
    # 护盾元素：同元素伤害按 250% 吸收，岩元素护盾对所有伤害按 150% 吸收（gcsim ShieldStrength）。
    element: ShieldElement | None = None
    # 'active'：保护当前场上角色（gcsim Target = -1，绝大多数护盾）；'target'：只保护 target_id。
    protects: Literal['active', 'target'] = 'active'
    # 同一 key 且保护同一对象的新护盾覆盖旧护盾（gcsim 按护盾类型覆盖）；默认按来源角色，结晶护盾共用一个 key。
    key: str | None = None
    # 只作用于这面护盾的护盾强效（百分数，如结晶护盾的元素精通加成），与受保护角色的护盾强效相加。
    strength_bonus: float = Field(default=0, ge=0, allow_inf_nan=False)

    @model_validator(mode='after')
    def check_target(self):
        if self.protects == 'target' and self.target_id is None:
            raise ValueError("A shield that protects its target needs target_id")
        return self

    @property
    def shield_key(self):
        if self.key is not None:
            return self.key
        return 'crystallize' if self.shield_type == 'crystallize' else f'character:{self.source_id}'


class ShieldEndEvent(StrictModel):
    """Engine-produced: a shield registered from a ``ShieldEvent`` was broken or expired (gcsim OnShieldBreak).

    被同 key 的新护盾覆盖时不发出（gcsim OnOverwrite）。"""
    kind: Literal['shield_end'] = 'shield_end'
    source_id: CharacterId
    key: str
    target_id: CharacterId | None = None
    reason: Literal['broken', 'expired']


class NightsoulConsumeEvent(StrictModel):
    """A character consumed Nightsoul points (gcsim OnNightsoulConsume); listeners such as Mavuika convert it.

    ``amount`` 是实际消耗量，可以为 0：gcsim ``ConsumePoints`` 在夜魂值已空时仍发出事件（伊安珊突破一按事件本身计数）。"""
    kind: Literal['nightsoul_consume'] = 'nightsoul_consume'
    source_id: CharacterId
    amount: float = Field(ge=0, allow_inf_nan=False)


class NightsoulGenerateEvent(StrictModel):
    """A character generated Nightsoul points (gcsim OnNightsoulGenerate).

    进入夜魂加持时直接设定的夜魂值不算产生（gcsim ``EnterBlessing`` 不发事件）。``amount`` 是实际增加量，
    已达上限时为 0，事件照常发出。"""
    kind: Literal['nightsoul_generate'] = 'nightsoul_generate'
    source_id: CharacterId
    amount: float = Field(ge=0, allow_inf_nan=False)


class SelfAuraEvent(StrictModel):
    """An element was applied to a character (gcsim ApplySelfInfusion; 「承受元素附着」).

    按帧战斗在 ``ctx.apply_self_aura`` 时发出（如鼓舞领域每次判定的火元素），``source_id`` 为施加元素的角色，
    ``target_id`` 为被附着的场上角色。重复附着（补充已有附着）同样发出。敌人攻击附着元素未模拟；显式接口可把它当作外部事件传入。"""
    kind: Literal['self_aura'] = 'self_aura'
    source_id: CharacterId
    target_id: CharacterId
    element: Literal['pyro', 'hydro', 'electro', 'cryo', 'dendro']


CORE_EVENT_MODELS = (ReactionEvent, NightsoulBurstEvent, ShieldEvent, ShieldEndEvent, NightsoulConsumeEvent,
                     NightsoulGenerateEvent, SelfAuraEvent)


def _event_kinds(model):
    field = model.model_fields.get('kind')
    kinds = get_args(field.annotation) if field is not None else ()
    if not kinds or not all(isinstance(kind, str) for kind in kinds):
        raise ValueError(f'{model.__name__} must declare a Literal kind field')
    return kinds


def combat_event_models():
    """Map event kinds to core and character-registered models; read lazily on validation."""
    from gi_simulator.extensions.registry import characters, resolve
    models = list(CORE_EVENT_MODELS)
    for registration in characters().values():
        models.extend(resolve(model) for model in registration.event_models)
    result = {}
    for model in models:
        if not isinstance(model, type) or not issubclass(model, StrictModel):
            raise ValueError('Combat event models must inherit StrictModel')
        for kind in _event_kinds(model):
            if result.setdefault(kind, model) is not model:
                raise ValueError(f'Duplicate combat event kind: {kind}')
    return result


def validate_combat_event(value):
    models = combat_event_models()
    if isinstance(value, StrictModel):
        if type(value) not in models.values():
            raise ValueError(f'Unregistered combat event model: {type(value).__name__}')
        return value
    if not isinstance(value, dict):
        raise ValueError('Combat events must be mappings or registered event models')
    model = models.get(value.get('kind'))
    if model is None:
        raise ValueError(f"Unknown combat event kind: {value.get('kind')!r}; expected one of {sorted(models)}")
    return model.model_validate(value)


# Core events plus each registration's event_models, selected by their Literal ``kind``.
CombatEvent = Annotated[SerializeAsAny[StrictModel], BeforeValidator(validate_combat_event)]


class DamageResolvedEvent(StrictModel):
    """Engine-produced hit snapshot; not accepted as an external CombatEvent."""
    model_config = ConfigDict(frozen=True)
    source_id: CharacterId
    active_id: CharacterId
    hit_index: int  # Original zero-based primary component index, including misses.
    critical: bool
    skill: Skill
    result: DamageResult | ReactionDamageResult


class HealingResolvedEvent(StrictModel):
    """Engine-produced healing batch; not accepted as an external CombatEvent."""
    model_config = ConfigDict(frozen=True)
    source_id: CharacterId
    active_id: CharacterId
    healings: list[TargetHealingResult]
    health_events: list[HealthEvent] | None = None  # None means actual health is unknown.


class StateEvent(StrictModel):
    """Describes an activation, refresh, consumption or expiry; never advances time.

    ``extend`` adds ``duration`` to a pending expiry (timed battles only); it is ignored when none is pending.
    """
    source_id: CharacterId
    key: str
    operation: Literal['activate', 'refresh', 'consume', 'clear', 'extend']
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    amount: float | None = None
    target_id: CharacterId | None = None


class EnergyEvent(StrictModel):
    """Energy output; particle pickup and expected values do not mutate energy.

    ``energy_drain`` removes ``amount`` energy from ``target_id`` (clamped at 0) in a timed battle, e.g. Shimenawa's
    Reminiscence; like direct energy, the explicit action interface only describes it.
    """
    kind: Literal['particles', 'direct_energy', 'expected_energy', 'energy_drain']
    source_id: CharacterId
    target_id: CharacterId | None = None
    amount: float = Field(gt=0, allow_inf_nan=False)
    element: Literal['neutral'] | None = None
    reason: str
    cooldown: float | None = Field(default=None, gt=0)
    probability: float | None = Field(default=None, ge=0, le=1)
    applied: bool = False

    @model_validator(mode='after')
    def check_kind(self):
        if self.kind == 'particles':
            if self.target_id is not None or self.element != 'neutral':
                raise ValueError('Particles have an element and no assigned pickup target')
        elif self.target_id is None or self.element is not None:
            raise ValueError('Energy restoration requires a target and no particle element')
        if self.applied and self.kind != 'direct_energy':
            raise ValueError('Only actual direct energy can already be applied')
        return self


class CombatStatus(StrictModel):
    source_id: CharacterId
    target_id: CharacterId
    key: Literal['interruption_resistance', 'nightsoul_blessing']
    active: bool = True
