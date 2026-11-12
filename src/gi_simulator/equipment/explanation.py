"""Equipment explanation helpers; observational and never alter combat results."""
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.engine.action_log import emit_trace, register_buff_source


def explain(source, mechanism, *, owner_id=None, triggered=True, message='', **details):
    emit_trace('equipment_trigger', source, message, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{source}.{mechanism}', owner_id=owner_id, **details)


def collected(buff, source, mechanism, *, owner_id=None):
    """Associate the exact returned instance with its rule; collection is not acquisition."""
    register_buff_source(buff, source, f'{source}.{mechanism}', owner_id=owner_id)
    emit_trace('buff_collected', source, status='info', mechanism_id=f'{source}.{mechanism}',
               buff_name=buff.name, owner_id=owner_id)
    return buff


def observe(source, mechanism, *, owner_id=None, reason='', **details):
    """记录只读查询首个不满足的条件，不伪造机制触发。"""
    emit_trace('buff_collected', source, status='skipped',
               mechanism_id=f'{source}.{mechanism}', owner_id=owner_id,
               reason=reason, **details)


def effect_origin(source, mechanism, owner_id):
    """来源随持久效果保存，即使创建效果时没有启用追踪。"""
    return BuffOrigin(source=source, mechanism_id=f'{source}.{mechanism}', owner_id=owner_id)
