"""Pure expansion retaining group boundaries, provenance, and override layers."""
from dataclasses import dataclass
from gi_simulator.models.battle import ActionCommand, Combo, Repeat, ActionTiming
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.plunge import COLLISION, PARAM, collision_key
from .timing import merge_timings, split_action

@dataclass
class Instruction:
    command: object
    path: str
    operation: str = 'command'
    template: ActionTiming | None = None
    group: str = ''


class InstructionError(ValueError):
    """Keep the source location separate from the exported error message."""

    def __init__(self, message, path):
        super().__init__(message)
        self.path = path


def expand(request):
    output=[]
    def walk(steps,path,stack=(),overrides=None,instance=None):
        for index,original in enumerate(steps):
            command=original.model_copy(deep=True)
            location=f'{path}/{index}'
            if isinstance(command,Combo):
                if command.name in stack:
                    raise InstructionError(f'cyclic combo reference: {command.name}',
                                           request.source_paths.get(location, location))
                template=request.combos.get(command.name)
                if not command.steps and template is None:
                    raise InstructionError(f'unknown combo {command.name}',
                                           request.source_paths.get(location, location))
                base=template if not command.steps else command
                group=command.model_copy(deep=True)
                if group.total_frames is None: group.total_frames=base.total_frames
                output.append(Instruction(group,location,'begin',group=location))
                walk(base.steps,location+':'+command.name,(*stack,command.name),base.overrides,
                     command.overrides if base is not command else {})
                output.append(Instruction(group,location,'end',group=location))
            elif isinstance(command,Repeat):
                output.append(Instruction(command,location,'begin',group=location))
                for repetition in range(command.count):
                    walk(command.steps,f'{location}:repeat[{repetition}]',stack)
                output.append(Instruction(command,location,'end',group=location))
            else:
                overlay=(overrides or {}).get(index)
                if isinstance(command,ActionCommand) and (instance or {}).get(index) is not None:
                    command.timing=merge_timings(('action',command.timing),('instance',instance[index]))[0]
                output.append(Instruction(command,location,template=overlay))
            if len(output)>request.max_events:
                raise ValueError('Expanded rotation exceeds max_events')
    # Validate unused templates too, without executing them.
    def check(name,stack):
        if name in stack: raise ValueError(f'Cyclic combo reference: {name}')
        if name not in request.combos: raise ValueError(f'Unknown combo {name}')
        def visit(steps):
            for cmd in steps:
                if isinstance(cmd,Combo):
                    if cmd.steps: visit(cmd.steps)
                    else: check(cmd.name,(*stack,name))
                elif isinstance(cmd,Repeat): visit(cmd.steps)
        visit(request.combos[name].steps)
    for name in request.combos: check(name,())
    for r,rotation in enumerate(request.rotations):
        for iteration in range(rotation.repeat):
            prefix=f'rotations/{r}[{iteration}]'
            output.append(Instruction(rotation,prefix,'round_begin',group=prefix))
            walk(rotation.steps,prefix)
            output.append(Instruction(rotation,prefix,'round_end',group=prefix))
    output=_merge_collisions(output,request.source_paths)
    for instruction in output:
        instruction.path = request.source_paths.get(instruction.path, instruction.path)
    return output


def _action_parts(command):
    """(动作键, 参数) ；不是字符串动作或 SkillAction 的命令返回 (None, None)。"""
    if not isinstance(command,ActionCommand): return None,None
    if isinstance(command.action,str): return split_action(command.action)
    if isinstance(command.action,SkillAction): return command.action.key,dict(command.action.params)
    return None,None


def _merge_collisions(output,paths):
    """旧写法 ``plunge_collision`` 紧跟同一角色的 ``low_plunge`` / ``high_plunge``：合并为 ``…[collision=1]``。"""
    merged=[]
    for index,instruction in enumerate(output):
        key,params=_action_parts(instruction.command)
        if key is None or instruction.operation!='command' or not key.endswith(COLLISION):
            merged.append(instruction)
            continue
        command=instruction.command
        follower=output[index+1] if index+1<len(output) else None
        next_key,next_params=_action_parts(follower.command) if follower and follower.operation=='command' else (None,None)
        plunge=collision_key(next_key) if next_key else None
        hint=f'write low_plunge[{PARAM}=1] or high_plunge[{PARAM}=1] instead'
        if (params or plunge is None or plunge!=key or follower.command.actor!=command.actor
                or PARAM in next_params or command.timing!=ActionTiming() or instruction.template is not None):
            raise InstructionError(f'{key} is not an action of its own; {hint}',paths.get(instruction.path,instruction.path))
        target=follower.command
        if isinstance(target.action,str):
            target.action=f'{next_key}[{",".join(f"{n}={v}" for n,v in {**next_params,PARAM:1}.items())}]'
        else:
            target.action=target.action.model_copy(update={'params':{**next_params,PARAM:1}})
    return merged
