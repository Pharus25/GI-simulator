"""Optional ordered explanations; instrumentation never evaluates a rule again."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from inspect import Parameter, signature
from typing import Any, Literal

from pydantic import Field
from .base import StrictModel


class TraceEntry(StrictModel):
    sequence: int = 0
    kind: str
    source: str = ''
    mechanism_id: str | None = None
    message: str = ''
    status: Literal['triggered', 'skipped', 'info'] = 'triggered'
    phase: str | None = None
    hit_index: int | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class BuffOrigin(StrictModel):
    """持久效果的来源；随效果复制和序列化，不参与数值计算。"""
    source: str
    mechanism_id: str | None = None
    owner_id: int | None = None


class TraceCollector:
    def __init__(self, mode: Literal['triggered', 'full'] = 'triggered'):
        if mode not in ('triggered', 'full'):
            raise ValueError("Trace mode must be 'triggered' or 'full'")
        self.mode = mode
        self.entries: list[TraceEntry] = []
        self.buff_sources: dict[int, tuple[Any, str, str | None, int | None]] = {}

    def record(self, entry: TraceEntry):
        if entry.status != 'skipped' or self.mode == 'full':
            self.entries.append(entry.model_copy(update={'sequence': len(self.entries)}, deep=True))

    def select(self, *, kind=None, source=None, mechanism_id=None):
        """按来源或记录类别查询，返回独立快照。"""
        return [e.model_copy(deep=True) for e in self.entries
                if (kind is None or e.kind == kind)
                and (source is None or e.source == source)
                and (mechanism_id is None or e.mechanism_id == mechanism_id)]

    def format(self, *, include_details: bool = False) -> str:
        return format_trace(self.entries, include_details=include_details)


_context: ContextVar[tuple] = ContextVar('explanation', default=(None, None, None))


_INHERIT = object()


@contextmanager
def trace_scope(explanation=None, *, phase=_INHERIT, hit_index=_INHERIT):
    collector, previous_phase, previous_hit = _context.get()
    token = _context.set((explanation if explanation is not None else collector,
                          previous_phase if phase is _INHERIT else phase,
                          previous_hit if hit_index is _INHERIT else hit_index))
    try:
        yield _context.get()[0]
    finally:
        _context.reset(token)


def emit_trace(kind, source='', message='', *, status='triggered', **details):
    collector, phase, hit_index = _context.get()
    if collector is not None and (status != 'skipped' or collector.mode == 'full'):
        collector.record(TraceEntry(kind=kind, source=str(source), message=message,
            mechanism_id=details.pop('mechanism_id', None),
            status=status, phase=phase, hit_index=hit_index, details=details))


def explained(phase):
    """Add a discoverable explanation keyword while preserving nested collector scope."""
    def decorate(function):
        @wraps(function)
        def wrapped(*args, explanation=None, **kwargs):
            effective = explanation if explanation is not None else _context.get()[0]
            if effective is None:
                effective = TraceCollector()
            with trace_scope(effective, phase=phase) as collector:
                start = len(collector.entries) if collector is not None else 0
                emit_trace('operation', phase, status='info')
                result = function(*args, **kwargs)
                if hasattr(result, 'trace') and collector is not None:
                    result.trace = [e.model_copy(deep=True) for e in collector.entries[start:]]
                return result
        original_signature = signature(function)
        parameters = list(original_signature.parameters.values())
        explanation_parameter = Parameter('explanation', Parameter.KEYWORD_ONLY,
                                          default=None, annotation=TraceCollector | None)
        insert_at = next((index for index, parameter in enumerate(parameters)
                          if parameter.kind == Parameter.VAR_KEYWORD), len(parameters))
        parameters.insert(insert_at, explanation_parameter)
        wrapped.__signature__ = original_signature.replace(parameters=parameters)
        return wrapped
    return decorate


def register_buff_source(buff, source: str, mechanism_id: str | None = None, *, owner_id: int | None = None):
    """Associate the actual collected object with its declared provider, without names."""
    collector = _context.get()[0]
    if collector is not None:
        collector.buff_sources[id(buff)] = (buff, source, mechanism_id, owner_id)
    return buff


def buff_source(buff):
    collector = _context.get()[0]
    entry = collector.buff_sources.get(id(buff)) if collector is not None else None
    return (entry[1], entry[2]) if entry is not None else ('external', None)


def buff_owner(buff):
    collector = _context.get()[0]
    entry = collector.buff_sources.get(id(buff)) if collector is not None else None
    return entry[3] if entry is not None else None


def copy_buff_source(original, copied):
    source, mechanism_id = buff_source(original)
    if source != 'external':
        register_buff_source(copied, source, mechanism_id, owner_id=buff_owner(original))
    return copied


PHASE_LABELS = {
    'calculate_action': '动作', 'initialize_party': '初始化', 'talent_bonus': '天赋等级',
    'resolve_action': '施放', 'on_cast': '施放后', 'before_hit': '命中前',
    'calculate_damage': '伤害结算', 'damage': '伤害阶段', 'after_hit': '命中后',
    'after_damage': '伤害后', 'after_damage_phase': '伤害阶段结束',
    'on_party_damage': '队伍伤害通知', 'prepare_healing': '治疗准备',
    'calculate_healing': '基础治疗计算', 'modify_healing': '治疗修正',
    'healing': '治疗阶段', 'after_healing': '治疗后', 'on_party_healing': '队伍治疗通知',
    'after_action': '动作结束', 'finalize_action': '结果汇总', 'on_health_events': '生命变化',
    'apply_action_result': '传递动作结果', 'apply_effects': '应用效果',
    'switch_active_member': '切换角色', 'on_switch': '切换角色', 'expiry': '显式到期',
}

KIND_LABELS = {
    'operation': '开始处理', 'state_available': '读取当前状态',
    'buff_collected': '收集已有增益', 'buff_read': '读取属性快照',
    'buff_used': '使用增益', 'buff_filtered': '排除增益',
    'effect_applied': '应用持续效果', 'equipment_trigger': '装备机制',
    'character_mechanism': '角色机制', 'talent_bonus_read': '读取天赋等级加成',
    'character_trigger': '角色机制', 'damage_resolved': '伤害结算完成',
    'healing_calculated': '基础治疗计算完成', 'healing_resolved': '治疗修正完成',
    'health_changed': '生命值变化', 'followup_pending': '追加动作待执行',
    'followup_executed': '执行追加动作', 'state_carried': '状态已传递',
    'active_member_switched': '已切换角色', 'active_member_unchanged': '角色未变',
    'hit_skipped': '本段未命中',
}


def format_trace(entries, *, include_details: bool = False) -> str:
    """Readable Chinese timeline; opt into complete structured details when needed.

    The collector always retains full snapshots. Compact display only changes
    presentation, keeping repeated stat reads distinguishable from new effects.
    """
    import json

    status_labels = {'triggered': '执行', 'skipped': '未触发', 'info': '信息'}
    lines = []
    for entry in entries:
        location = PHASE_LABELS.get(entry.phase, entry.phase or '准备')
        if entry.hit_index is not None:
            location += f'·第{entry.hit_index + 1}段'
        kind = KIND_LABELS.get(entry.kind, entry.kind)
        title = entry.message or kind
        buff_name = entry.details.get('buff_name') or entry.details.get('buff', {}).get('name')
        if buff_name:
            title = f'{kind}：{buff_name}'
        origin = f' {entry.source}' if entry.source else ''
        rule = f' ({entry.mechanism_id})' if entry.mechanism_id else ''
        lines.append(f'[{location}] {status_labels[entry.status]}{origin}：{title}{rule}')
        details = entry.details
        if not include_details:
            details = {key: value for key, value in details.items()
                       if key not in {'buff', 'buff_name'} and value not in (None, [], {})}
            if entry.kind == 'buff_used':
                buff = entry.details.get('buff', {})
                details['used_values'] = {field: buff[field]
                                          for field in entry.details.get('used_fields', [])
                                          if field in buff}
        if details:
            lines.append('  ' + json.dumps(details, ensure_ascii=False, default=str))
    return '\n'.join(lines)
