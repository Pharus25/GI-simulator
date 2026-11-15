"""Pure expansion retaining group boundaries, provenance, and override layers."""
from dataclasses import dataclass
from gi_simulator.models.battle import ActionCommand, Combo, Repeat, ActionTiming
from .timing import merge_timings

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
    for instruction in output:
        instruction.path = request.source_paths.get(instruction.path, instruction.path)
    return output
