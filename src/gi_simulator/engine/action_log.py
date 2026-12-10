"""Action logs, ordered execution traces, and readable character labels."""
from contextlib import contextmanager
from contextvars import ContextVar
from enum import Enum
from functools import wraps
from inspect import Parameter, signature
import json
from typing import Any, Literal

from gi_simulator.models.trace import TraceEntry, BuffUsage


class TraceCollector:
    def __init__(self, mode: Literal['triggered', 'full'] = 'triggered', *, context=None, keep_entries=True):
        if mode not in ('triggered', 'full'):
            raise ValueError("Trace mode must be 'triggered' or 'full'")
        self.mode = mode
        self.entries: list[TraceEntry] = []
        # ``keep_entries=False`` only tracks buff provenance and counts triggered mechanism entries
        # (``mechanism_triggers``); battles use it when no log mode shows the trace.
        self.keep_entries = keep_entries
        self.mechanism_triggers = 0
        self.buff_sources: dict[int, tuple[Any, str, str | None, int | None]] = {}
        # Buffs read from a stat snapshot (锁面板); keyed by id with the object kept alive.
        self.snapshot_buffs: dict[int, Any] = {}
        members = getattr(context, 'party', None)
        characters = [member.character for member in members] if members is not None else []
        self.party = [character.name for character in characters] if members is not None else None
        characters.extend(character for key in ('character', 'caster', 'target')
                          if (character := getattr(context, key, None)) is not None)
        self.names = {str(character.id): character.name for character in characters}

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

    def name(self, identity):
        return self.names.get(str(identity), f'未知角色({identity})')

    def member(self, index):
        if self.party is not None and type(index) is int and 0 <= index < len(self.party):
            return self.party[index]
        return f'队员{index + 1}' if type(index) is int else '未知队员'

    def display(self, value):
        """Build readable event data without changing IDs or numerical inputs."""
        if hasattr(value, 'model_dump'):
            value = value.model_dump(mode='json')
        if isinstance(value, (list, tuple)):
            return [self.display(item) for item in value]
        if not isinstance(value, dict):
            return value
        identities = {'source_id': '来源', 'target_id': '目标', 'owner_id': '持有者',
                      'active_id': '前台角色', 'character_id': '角色'}
        groups = {'character_ids': '角色状态', 'equipment_ids': '装备状态',
                  'health_ids': '生命状态', 'crossing_sources': '触发角色'}
        indices = {'target_index': '目标', 'active_index': '前台角色',
                   'previous_index': '原前台角色', 'caster_index': '施法者'}
        result = {}
        for key, item in value.items():
            if key in identities:
                result[identities[key]] = self.name(item) if item is not None else None
            elif key in groups:
                result[groups[key]] = [self.name(identity) for identity in item]
            elif key == 'target' and item in ('member', 'enemy'):
                result['目标'] = self.member(value.get('target_index')) if item == 'member' else '敌人'
            elif key == 'target_index' and value.get('target') in ('member', 'enemy'):
                continue
            elif key in indices:
                result[indices[key]] = self.member(item) if item is not None else None
            else:
                result[self.names.get(str(key), key)] = self.display(item)
        return result

    def format_value(self, value):
        """Format event objects with the same character labels as the timeline."""
        return json.dumps(self.display(value), ensure_ascii=False, default=str)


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


def trace_recording():
    """Whether the active collector keeps trace entries; callers skip building costly details otherwise."""
    collector = _context.get()[0]
    return collector is not None and collector.keep_entries


def count_trace(status='triggered', mechanism_id=None):
    """What ``emit_trace`` records in a collector that keeps no entries."""
    collector = _context.get()[0]
    if collector is not None and mechanism_id and status == 'triggered':
        collector.mechanism_triggers += 1


ATOMIC_TYPES = (str, int, float, bool, type(None), Enum)


def emit_trace(kind, source='', message='', *, status='triggered', **details):
    _emit(kind, source, message, status, details, owned=False)


def emit_owned_trace(kind, source='', message='', *, status='triggered', **details):
    """``emit_trace`` for details built for this entry alone and never changed afterwards: kept without copying."""
    _emit(kind, source, message, status, details, owned=True)


def _emit(kind, source, message, status, details, *, owned):
    collector, phase, hit_index = _context.get()
    if collector is not None and not collector.keep_entries:
        if status == 'triggered' and details.get('mechanism_id'):
            collector.mechanism_triggers += 1
        return
    if collector is not None and (status != 'skipped' or collector.mode == 'full'):
        mechanism_id = details.pop('mechanism_id', None)
        if owned or all(isinstance(value, ATOMIC_TYPES) for value in details.values()):
            # Nothing else refers to these details, so the deep copy in ``record`` would change nothing.
            collector.entries.append(TraceEntry(sequence=len(collector.entries), kind=kind, source=str(source),
                message=message, mechanism_id=mechanism_id, status=status, phase=phase, hit_index=hit_index,
                details=details))
            return
        collector.record(TraceEntry(kind=kind, source=str(source), message=message, mechanism_id=mechanism_id,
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
                if collector is None or collector.keep_entries:
                    names = TraceCollector(context=args[0] if args else kwargs.get('request'))
                    emit_trace('operation', phase, status='info',
                               display_names={'names': names.names, 'party': names.party})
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
    if is_snapshot_buff(original):
        mark_snapshot_buff(copied)
    return copied


def mark_snapshot_buff(buff):
    """Record that this exact object comes from a stat snapshot, so its usage is shown as locked."""
    collector = _context.get()[0]
    if collector is not None:
        collector.snapshot_buffs[id(buff)] = buff
    return buff


def is_snapshot_buff(buff):
    collector = _context.get()[0]
    return collector is not None and collector.snapshot_buffs.get(id(buff)) is buff


FLAT_FIELDS = {'flat_attack', 'flat_hp', 'flat_defense', 'elemental_mastery'}
SOURCE_LABELS = {'resonance': '元素共鸣', 'moonsign': '月兆', 'reaction': '元素反应'}

VALUE_LABELS = {
    'attack_percent': '攻击力', 'flat_attack': '固定攻击力', 'hp_percent': '生命值', 'flat_hp': '固定生命值',
    'defense_percent': '防御力', 'flat_defense': '固定防御力', 'elemental_mastery': '元素精通',
    'crit_rate': '暴击率', 'crit_damage': '暴击伤害', 'elemental_crit_damage': '元素暴击伤害',
    'damage_bonus': '伤害加成', 'elemental_damage_bonus': '元素伤害加成',
    'all_elemental_damage_bonus': '全元素伤害加成', 'resistance_shred': '敌人全抗降低',
    'elemental_resistance_shred': '敌人元素抗性降低', 'defense_shred': '敌人防御降低', 'defense_ignore': '无视防御',
    'reaction_bonus': '增幅反应加成', 'talent_multiplier': '天赋倍率修正',
    'additive_base_damage': '附加基础伤害', 'resource_multiplier': '资源附加倍率',
    'reaction.damage_bonus': '反应伤害加成', 'reaction.base_damage_bonus': '反应基础提升',
    'reaction.additive_base_damage': '反应附加基础伤害', 'reaction.crit_rate': '反应暴击率',
    'reaction.crit_damage': '反应暴击伤害', 'reaction.elevation': '擢升',
    'reaction.fixed_crit_rate': '固定反应暴击率', 'reaction.fixed_crit_damage': '固定反应暴击伤害',
    'reaction.allow_crit': '允许反应暴击',
}
ELEMENT_LABELS = dict(pyro='火', hydro='水', cryo='冰', electro='雷', dendro='草', anemo='风', geo='岩', none='物理')
REACTION_LABELS = dict(vaporize='蒸发', melt='融化', aggravate='超激化', spread='蔓激化',
    overloaded='超载', electro_charged='感电', superconduct='超导', swirl='扩散', burning='燃烧',
    bloom='绽放', hyperbloom='超绽放', burgeon='烈绽放', shatter='碎冰',
    lunar_charged='月感电', lunar_bloom='月绽放', lunar_crystallize='月结晶',
    stellar_conduct='星超导', stellar_swirl='星扩散')


def format_buff_usage(usage, names=None):
    """Shared atomic-action and battle rendering of detached numeric inputs."""
    usage = usage if isinstance(usage, BuffUsage) else BuffUsage.model_validate(usage)
    names = names if names is not None else getattr(_context.get()[0], 'names', {})
    owner = usage.origin.owner_id
    provider = names.get(owner, names.get(str(owner))) if owner is not None else None
    if usage.origin.source == 'external':
        provider = '外部输入' + (f'（{provider}）' if provider else '')
    elif usage.origin.source in SOURCE_LABELS:
        # Team-wide sources (resonance, moonsign, reactions) keep their own label even when the applied effect
        # records the member whose hit or cast created it (e.g. Geo resonance's shred from the attacker).
        provider = SOURCE_LABELS[usage.origin.source]
    else:
        provider = provider or usage.origin.source
    values = []
    for key, value in usage.values.items():
        label = VALUE_LABELS.get(key, key)
        if key.startswith('elemental_') and key != 'elemental_mastery' and usage.element:
            label = label.replace('元素', ELEMENT_LABELS.get(usage.element, usage.element))
        if key == 'talent_multiplier':
            amount = f'×{value:g}'
        elif key == 'reaction.allow_crit':
            amount = '是' if value else '否'
        elif key in FLAT_FIELDS or key in ('additive_base_damage', 'reaction.additive_base_damage'):
            amount = f'{value:+g}'
        else:
            amount = f'{value * 100:+g}%'
        values.append(f'{label} {amount}')
    timing = ' [锁定快照]' if usage.timing == 'snapshot' else ''
    category = ' [本击修正]' if usage.category == 'modifier' else ''
    return f'{provider} / {usage.name}{timing}{category}：' + '；'.join(values)


def format_attacks(entries, names=None):
    """One header per booked damage, including ranked reaction contributions."""
    names = names or {}
    def name(owner):
        return names.get(owner, names.get(str(owner), f'角色({owner})'))
    lines = []
    for entry in entries:
        if entry.kind != 'damage':
            continue
        details = entry.details
        element = ELEMENT_LABELS.get(details.get('element'), details.get('element', '元素未记录'))
        hit = f" · 第{details['hit'] + 1}段" if 'hit' in details else ''
        critical = '期望值' if details.get('damage_mode') == 'expected' else '暴击' if details.get('critical') else '未暴击'
        reaction = details.get('reaction')
        skill = details.get('skill', '未知攻击')
        skill_label = REACTION_LABELS.get(skill, skill)
        suffix = f' · {REACTION_LABELS.get(reaction, reaction)}' if reaction and reaction != skill else ''
        lines.append(f'[{entry.frame / 60:.3f}s / {entry.frame}帧] {name(entry.actor)} · '
                     f"{skill_label}{hit} · {element}伤 · {critical}{suffix} · "
                     f"伤害 {details.get('amount', 0):.6f}")
        usages = details.get('buff_usages')
        shares = details.get('attribution', {})
        if len(shares) > 1:
            # Preserve realized rank, with stable IDs for equal contributions.
            for owner, amount in sorted(shares.items(), key=lambda item: (-item[1], int(item[0]))):
                lines.append(f'  贡献者 {name(int(owner))}：{amount:.6f}')
                selected = [u for u in usages or () if u['recipient_id'] == int(owner)]
                lines.extend('    ' + format_buff_usage(u, names) for u in selected)
                if not selected:
                    lines.append('    Buff 明细未记录' if usages is None else '    本击 Buff：无')
        elif usages is None:
            lines.append('  Buff 明细未记录')
        elif not usages:
            lines.append('  本击 Buff：无')
        else:
            lines.append('  本击 Buff：')
            lines.extend('    ' + format_buff_usage(u, names) for u in usages)
    return '\n'.join(lines)


def _stat_fields(stat):
    """缩放属性对应的 Buff 字段；元素精通只有固定值字段。"""
    return ['elemental_mastery'] if stat == 'elemental_mastery' else [f'{stat}_percent', f'flat_{stat}']


def describe(buffs, fields, *, damage_type=None, element=None):
    entries = []
    for buff in buffs:
        if buff.damage_types and damage_type not in buff.damage_types:
            continue
        values = []
        for field in fields:
            value = getattr(buff, field)
            label = field
            if isinstance(value, dict):
                value = value.get(element, 0)
                label = f'{field}[{element.value}]' if element is not None else field
            if value:
                amount = f'{value:g}' if field in FLAT_FIELDS else f'{value * 100:g}%'
                values.append(f'{label}={amount}')
        if values:
            entries.append(f'{buff.name}（{", ".join(values)}）')
    return '；'.join(entries) or '无'


def damage_buff_line(skill, result, index, reaction, buff_trace):
    from gi_simulator.models.reactions import ReactionDamageResult
    if isinstance(result, ReactionDamageResult):
        usages = [u for c in result.contributions for u in c.buff_usages or ()]
        details = '；'.join(format_buff_usage(u) for u in usages) or '无'
        return f'伤害段 {index + 1}「{skill.name}」：{result.breakdown.reaction.value} 直接反应伤害；期望 {result.expected:g}；本击 Buff：{details}'
    if result.buff_usages is not None:
        details = '；'.join(format_buff_usage(u) for u in result.buff_usages) or '无'
        if result.breakdown.additive_reaction_damage:
            details += f'；反应加算基础伤害 {result.breakdown.additive_reaction_damage:g}'
        if result.breakdown.effective_talent_level is not None:
            details += f'；天赋等级 {result.breakdown.effective_talent_level}'
        return f'伤害段 {index + 1}「{skill.name}」：{details}；实际倍率 {result.breakdown.skill_multiplier:.4%}'
    fields = [*_stat_fields(skill.scaling_stat.value),
              'crit_rate', 'crit_damage', 'elemental_crit_damage', 'damage_bonus',
              'elemental_damage_bonus', 'resistance_shred', 'elemental_resistance_shred', 'defense_shred', 'defense_ignore']
    if skill.element.name != 'NONE':
        fields.append('all_elemental_damage_bonus')
    if reaction is not None:
        fields.extend(['elemental_mastery', 'reaction_bonus'])
    details = describe(buff_trace, fields, damage_type=skill.damage_type, element=skill.element)
    breakdown = result.breakdown
    if breakdown.talent_multiplier != 1:
        details += f'；角色倍率修正 ×{breakdown.talent_multiplier:g}'
    if breakdown.additive_base_damage:
        details += f'；外部附加基础伤害 {breakdown.additive_base_damage:g}'
    if breakdown.resource_multiplier:
        details += f'；资源附加倍率 {breakdown.resource_multiplier:.4%}'
    if breakdown.effective_talent_level is not None:
        details += f'；天赋等级 {breakdown.effective_talent_level}'
    details += f'；实际倍率 {breakdown.skill_multiplier:.4%}'
    return f'伤害段 {index + 1}「{skill.name}」：{details}'


def action_buff_log(request, effects, healings, *, damage_logs, healing_traces):
    lines = list(damage_logs)
    healing_effects = [
        effect for effect in effects.healings
        for _ in (request.party if effect.target == 'party' else [None])
    ]
    for item, effect, trace in zip(healings, healing_effects, healing_traces, strict=True):
        caster_buffs, target_buffs = trace.caster.buffs, trace.target.buffs
        # Healing effects expand to targets in the same order as calculation.
        target = request.party[item.target_index]
        stat = effect.healing.scaling_stat.value
        details = describe(caster_buffs, [*_stat_fields(stat), 'healing_bonus'])
        if effect.scaling_owner == 'target':
            details = describe(caster_buffs, ['healing_bonus'])
            details += '；目标属性 ' + describe(target_buffs, _stat_fields(stat))
        incoming = describe(target_buffs, ['incoming_healing_bonus'])
        baseline = (item.healing.scaling_stat_value * item.healing.multiplier + item.healing.flat) * max(0, 1 + item.healing.healing_bonus + item.healing.incoming_healing_bonus)
        if baseline and abs(item.healing.amount / baseline - 1) > 1e-12:
            details += f'；额外治疗倍率 ×{item.healing.amount / baseline:g}'
        lines.append(f'治疗「{item.healing.name}」→ {target.character.name}：'
                     f'施法者 {details}；受治疗者 {incoming}')
    return lines


def event_log(effects, request=None):
    """Format every source uniformly; transition logs are distinct from used buffs."""
    names = TraceCollector(context=request)
    lines = [f'状态[{names.name(e.source_id)}] {e.key}: {e.operation}'
             + (f' amount={e.amount:g}' if e.amount is not None else '')
             + (f' duration={e.duration:g}s' if e.duration is not None else '')
             + (f' target={names.name(e.target_id)}' if e.target_id is not None else '')
             for e in effects.state_events]
    lines.extend(f'新增效果[{names.name(e.source_id)}] {e.buff.name} → '
                 + ('敌人' if e.target == 'enemy' else names.member(e.target_index))
                 + (f'，持续{e.duration:g}秒' if e.duration is not None else '')
                 for e in effects.applied_effects)
    lines.extend(f'能量事件[{names.name(e.source_id)}] {e.reason}: {e.kind}={e.amount:g}'
                 + (f' → {names.name(e.target_id)}' if e.target_id is not None else '')
                 + ('（已应用到能量状态）' if e.applied else '（尚未应用到能量状态）')
                 for e in effects.energy_events)
    lines.extend(effects.report_log)
    return lines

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
    status_labels = {'triggered': '执行', 'skipped': '未触发', 'info': '信息'}
    lines = []
    names = TraceCollector()
    for entry in entries:
        snapshot = entry.details.get('display_names', {})
        names.names.update(snapshot.get('names', {}))
        if snapshot.get('party') is not None:
            names.party = snapshot['party']
        location = PHASE_LABELS.get(entry.phase, entry.phase or '准备')
        if entry.hit_index is not None:
            location += f'·第{entry.hit_index + 1}段'
        kind = KIND_LABELS.get(entry.kind, entry.kind)
        title = entry.message or kind
        buff_name = entry.details.get('buff_name') or entry.details.get('buff', {}).get('name')
        if buff_name:
            title = f'{kind}：{buff_name}'
        source = entry.source
        if source.isdecimal():
            source = names.name(source)
        elif source.startswith('character:') and str(entry.details.get('owner_id')) in names.names:
            source = names.name(entry.details['owner_id'])
        origin = f' {source}' if source else ''
        rule = f' ({entry.mechanism_id})' if entry.mechanism_id else ''
        lines.append(f'[{location}] {status_labels[entry.status]}{origin}：{title}{rule}')
        details = {key: value for key, value in entry.details.items() if key != 'display_names'}
        if not include_details:
            details = {key: value for key, value in details.items()
                       if key not in {'buff', 'buff_name'} and value not in (None, [], {})}
            if entry.kind == 'buff_used':
                buff = entry.details.get('buff', {})
                details['used_values'] = {field: buff[field]
                                          for field in entry.details.get('used_fields', [])
                                          if field in buff}
        if details:
            lines.append('  ' + json.dumps(names.display(details), ensure_ascii=False, default=str))
    return '\n'.join(lines)


_PANEL_FLAT = (('hp', '生命'), ('attack', '攻击'), ('defense', '防御'), ('elemental_mastery', '精通'))
_PANEL_PERCENT = (('energy_recharge', '充能'), ('crit_rate', '暴击'), ('crit_damage', '暴伤'))


def format_panels(panels, names=None):
    """开场面板：每名角色一行，固定值取整，百分比保留一位小数。"""
    names = names or {}
    lines = ['开场面板（含元素共鸣与开场时生效的被动）：']
    for owner, panel in panels.items():
        parts = [f'{label} {panel[key]:.0f}' for key, label in _PANEL_FLAT]
        parts += [f'{label} {panel[key] * 100:.1f}%' for key, label in _PANEL_PERCENT]
        for key, value in panel.items():
            if key.endswith('_damage_bonus'):
                element = key.removesuffix('_damage_bonus')
                label = '物理伤' if element == 'physical' else f'{ELEMENT_LABELS.get(element, element)}伤'
                parts.append(f'{label} {value * 100:.1f}%')
        if 'healing_bonus' in panel:
            parts.append(f'治疗加成 {panel["healing_bonus"] * 100:.1f}%')
        lines.append(f'  {names.get(owner, owner)}：' + '  '.join(parts))
    return '\n'.join(lines)
