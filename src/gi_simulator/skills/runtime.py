"""Optional party hooks from the existing character registry.

Handlers receive only engine-owned requests. Health notifications stay batched
after settlement and before equipment notifications; external events stay ordered.
"""


def party_handlers(request):
    from . import character_skills
    identities = {member.character.id for member in request.party}
    for module in character_skills().values():
        if module.CHARACTER_ID in identities:
            factory = getattr(module, 'combat_hooks', None)
            if factory is not None:
                yield factory()


def dispatch_party_hook(request, hook, *args):
    for handler in party_handlers(request):
        callback = getattr(handler, hook, None)
        if callback is not None:
            callback(request, *args)


def initialize_party(request):
    dispatch_party_hook(request, 'initialize')


def collect_party_values(request, hook, *args):
    return [value for handler in party_handlers(request)
            if (callback := getattr(handler, hook, None)) is not None
            for value in callback(request, *args)]
