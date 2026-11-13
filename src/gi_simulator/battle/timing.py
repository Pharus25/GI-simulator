"""Frame data and field-wise precedence; never mutates registered defaults."""
from .models import ActionTiming

FPS = 60
DEFAULT_SWAP_FRAMES = 12

SOURCE = 'gcsim 5dacbb4f0e27944a1409743342a7ad17998eae53 internal/characters; 60 fps, no hitlag'
PROVISIONAL = 'gi-simulator provisional v1: unmeasured animation; replace with timing_profile'

def timing(duration, hits, **kwargs):
    return ActionTiming(duration_frames=duration, hit_frames=hits, effect_frame=0,
                        persist_hits=True, source=SOURCE, provisional=False, **kwargs)

BUILTINS = {}
def put(char, key, duration, hits, **kwargs):
    BUILTINS[f'{char}.{key}'] = timing(duration, hits, **kwargs)

for char, hits, durations, normals in (
    ('escoffier', [[7],[16],[27,40]], [22,30,62], [17,29,62]),
    ('furina', [[15],[12],[21],[27]], [34,28,48,58], [31,23,36,53]),
    ('skirk', [[11],[5],[6,20],[9],[33]], [27,25,43,23,72], [19,18,37,19,67]),
):
    for n, (hit, duration, normal) in enumerate(zip(hits,durations,normals),1):
        put(char, f'normal_attack_{n}', duration, hit,
            transition_frames={'normal':normal, 'dash':hit[-1], 'jump':hit[-1], 'swap':hit[-1]})
for n,(hits,duration,normal,charged) in enumerate(zip(
        [[12],[11],[11,23],[11,27],[25]], [30,43,42,60,72], [12,21,31,33,51], [13,12,34,40,42]),1):
    put('skirk',f'flash_normal_attack_{n}',duration,hits,
        transition_frames={'normal':normal,'charged':charged,'dash':hits[-1],'jump':hits[-1],'swap':hits[-1],'burst':hits[-1]})
put('skirk','charged_attack',53,[27,34],transition_frames={'normal':43,'charged':43,'skill':43,'burst':43,'dash':27,'jump':28,'swap':42})
put('skirk','flash_charged_attack',54,[28,37,46],transition_frames={'charged':53,'burst':43,'dash':27,'jump':28,'swap':42})
put('skirk','skill',43,[],transition_frames={'normal':21,'charged':21,'burst':31,'dash':29,'jump':30,'swap':29})
BUILTINS['skirk.skill'].effect_frame=19
put('skirk','skill_hold',18,[])
BUILTINS['skirk.skill_hold'].effect_frame=18
put('skirk','burst_ruin',151,[109,111,114,125,135,158],cooldown_frames=900,
    transition_frames={'normal':100,'charged':102,'skill':102,'dash':102,'jump':102,'swap':101})
BUILTINS['skirk.burst_ruin'].effect_frame=7
put('skirk','burst_extinction',41,[],cooldown_frames=900,
    transition_frames={'normal':39,'charged':39,'swap':39,'dash':40,'jump':40})
put('escoffier','skill',35,[23],cooldown_frames=900,cooldown_start_frame=22,
    particle_frame=23,particle_count=4,transition_frames={'normal':32,'burst':32,'swap':31})
put('escoffier','burst',110,[92],healing_frame=97,cooldown_frames=900,energy_frame=5,energy_cost=60,
    transition_frames={'skill':109,'swap':108})
put('furina','skill',54,[18],cooldown_frames=1200,
    transition_frames={'normal':53,'charged':53,'dash':18,'jump':18,'swap':53})
put('furina','burst',121,[98],cooldown_frames=900,energy_cost=60,energy_frame=7,
    transition_frames={'normal':113,'charged':113,'skill':114,'dash':115,'jump':115,'swap':111})
# Explicit provisional records are runnable but always appear in result assumptions.
for char, keys in {
    'escoffier':['charged_attack','plunge_collision','low_plunge','high_plunge'],
    'furina':['charged_attack','plunge_collision','low_plunge','high_plunge'],
    'skirk':['plunge_collision','low_plunge','high_plunge','flash_plunge_collision','flash_low_plunge','flash_high_plunge'],
    'vodyanitsa':['normal_attack_1','normal_attack_2','normal_attack_3','normal_attack_4','charged_attack','plunge_collision','low_plunge','high_plunge','skill','burst'],
}.items():
    for key in keys:
        BUILTINS[f'{char}.{key}']=ActionTiming(duration_frames=60,hit_frames=[30],effect_frame=0,
            persist_hits=True,source=PROVISIONAL,provisional=True,
            cooldown_frames=900 if key=='skill' else 1200 if key=='burst' else 0,
            energy_cost=60 if key=='burst' else 0)
for char, keys in {
    'escoffier':['skill_tick','c6_followup','recovery_tick'],
    'furina':['usher','chevalmarin','crabaletta','arkhe','singer_tick','passive_tick','c6_healing_tick'],
    'skirk':['record_rift','absorb_rifts','end_stance','receive_hit'],
    'vodyanitsa':['horn_tick','healing_tick'],
}.items():
    for key in keys:
        nondamage=key in ('recovery_tick','singer_tick','passive_tick','c6_healing_tick','record_rift','absorb_rifts','end_stance','receive_hit','healing_tick')
        put(char,key,0,[] if nondamage else [0])

put('escoffier','charged_attack',65,[20],transition_frames={'normal':53,'skill':52,'burst':52,'dash':20,'jump':20,'swap':52})
put('furina','charged_attack',253,[33],transition_frames={'normal':37,'skill':47,'burst':33,'dash':33,'jump':33,'swap':33})
BUILTINS['furina.arkhe'].aura_units=0
# Pinned gi-simulator talent parameters combat2.param10 / combat3.param3.
BUILTINS['vodyanitsa.skill'].cooldown_frames=960
BUILTINS['vodyanitsa.skill'].particle_count=0
BUILTINS['vodyanitsa.skill'].source += '; particle generation unmeasured, provisionally zero (override particle_count/particle_frame)'
BUILTINS['vodyanitsa.burst'].cooldown_frames=900
for key,value in BUILTINS.items():
    if 'normal_attack' in key or 'charged_attack' in key:
        value.persist_hits=False
    if 'normal_attack' in key:
        value.transition_frames.setdefault('skill',value.hit_frames[-1])
        value.transition_frames.setdefault('burst',value.hit_frames[-1])
    if key.endswith(('.skill','.burst','.charged_attack')):
        value.icd_frames=0

PERIODS = {
    'escoffier.cold_storage': (148,58.5),
    'furina.chevalmarin': (92.3333,97.5858),
    'furina.usher': (114.5,202.138),
    'furina.crabaletta': (112.5926,313.859),
    'furina.singer_tick': (73,120),
}

def merge_timings(*layers):
    values, origins = {}, {}
    for name, layer in layers:
        if layer is None: continue
        for field,value in layer.model_dump(exclude_none=True).items():
            if field=='transition_frames':
                values.setdefault(field,{}).update(value)
                for key in value: origins[f'transition_frames.{key}']=name
            else:
                values[field]=value; origins[field]=name
    return ActionTiming(**values),origins

def category(action):
    if 'normal' in action: return 'normal'
    if 'charged' in action: return 'charged'
    if action.startswith('burst'): return 'burst'
    if action.startswith('skill'): return 'skill'
    return action

def resolve_timing(char, key, profile, template=None, instance=None, *, state=None, background=False):
    builtin=BUILTINS.get(f'{char}.{key}')
    if key in ('dash','jump'):
        builtin=timing(11 if char=='skirk' and key=='dash' else 30,[])
    if state is not None and char=='furina' and key=='skill' and state.alignment=='pneuma':
        builtin=timing(57,[],cooldown_frames=1200,cooldown_start_frame=10)
    result,origins=merge_timings(('builtin',builtin),('profile',profile.get(f'{char}.{key}')),
                               ('template',template),('instance',instance))
    if result.duration_frames is None or result.hit_frames is None:
        raise ValueError(f'Missing timing for {char}.{key}: maintain duration_frames and hit_frames in gi_simulator/battle/timing.py, or supply an advanced timing override')
    if result.effect_frame is None: result.effect_frame=0
    if result.effect_frame>result.duration_frames and not background:
        raise ValueError(f'{char}.{key}: effect_frame exceeds duration_frames')
    if result.snapshot:
        raise ValueError('Snapshot timings require an explicit registered snapshot adapter; current actions use dynamic attributes')
    return result,origins
