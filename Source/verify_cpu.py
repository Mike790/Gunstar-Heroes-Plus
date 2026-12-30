"""Regression checks using a little-endian Genesis Plus GX libretro core.

Usage: python verify_cpu.py path/to/genesis_plus_gx_libretro.dll patched.md
Run with Python assertions enabled. All states live in memory.
Append --trial 0 (Force), 1 (Lightning), 2 (Chaser) or 3 (Fire) for a
fresh, unattended Normal Boss Rush attempt instead of regression tests.
Use two digits to select separate weapons, e.g. --trial 13 for Lightning + Fire.
"""
import ctypes as c
import sys
import os
import tempfile
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled")
core, target = [Path(s).resolve() for s in sys.argv[1:3]]
trial = sys.argv[3:]
if trial and (len(trial)!=2 or trial[0]!='--trial' or len(trial[1]) not in (1,2) or any(k not in '0123' for k in trial[1])):
    raise SystemExit(__doc__)
tmp = tempfile.TemporaryDirectory()

L = c.CDLL(str(core))
P, U, B, S, H = c.c_void_p, c.c_uint, c.c_bool, c.c_size_t, c.c_short
class Info(c.Structure):
    _fields_ = [('path', c.c_char_p), ('data', P), ('size', S), ('meta', c.c_char_p)]
keys = ['', '']
@c.CFUNCTYPE(H,U,U,U,U)
def inp(port,device,index,button):
    return int(port<2 and button<12 and 'BAMSUDLRCYXZ'[button] in keys[port])
directory = c.c_char_p(os.fsencode(tmp.name))
@c.CFUNCTYPE(B,U,P)
def env(k,v):
    if k in (9,31,30):
        c.cast(v,c.POINTER(c.c_char_p))[0] = directory
        return True
    return k==10
def audio_batch(ptr,n):
    return n
callbacks = dict(environment=env, input_poll=c.CFUNCTYPE(None)(lambda:None),
    input_state=inp, video_refresh=c.CFUNCTYPE(None,P,U,U,S)(lambda *args:None),
    audio_sample=c.CFUNCTYPE(None,H,H)(lambda *args:None),
    audio_sample_batch=c.CFUNCTYPE(S,P,S)(audio_batch))
for k,v in callbacks.items():
    getattr(L,'retro_set_'+k)(v)
L.retro_get_memory_data.restype = P
L.retro_serialize_size.restype = S
L.retro_serialize.restype = L.retro_unserialize.restype = L.retro_load_game.restype = B
L.retro_init()
def pads(a=6,b=6):
    for p,n in enumerate([a,b]):
        L.retro_set_controller_port_device(p,513 if n==6 else 257)
def boot(path):
    global ram,info,data
    data = path.read_bytes()
    info = Info(os.fsencode(path),c.cast(data,P),len(data),None)
    assert L.retro_load_game(c.byref(info))
    ram = (c.c_ubyte*65536).from_address(L.retro_get_memory_data(2))
    pads()
    run(460 if len(data)>1048576 else 360)
    for _ in range(3):
        run(5,'S')
        run(80)
def read(a,n):
    return bytes(ram[(a+i)^1] for i in range(n))
def word(a):
    return int.from_bytes(read(a,2),'big')
def put(a,x):
    ram[a+1],ram[a] = x>>8,x&255
def save():
    n = L.retro_serialize_size()
    m = c.create_string_buffer(n)
    assert L.retro_serialize(m,S(n))
    return m
def load(m):
    assert L.retro_unserialize(m,S(len(m)))
def run(n=1,a='',b=''):
    keys[:] = a,b
    for i in range(n):
        L.retro_run()


def tap(a='',b='',wait=10):
    run(3,a,b)
    run(wait)

def start(coop=False,rush=False,onepad=False,classic=False):
    load(title)
    pads()
    if onepad:
        L.retro_set_controller_port_device(1,0)
    if classic:
        put(0xff5c,0x100)
    if coop:
        tap('D',wait=15)
    if rush:
        tap('R',wait=12)
    tap('S',wait=270)
    assert word(0xa284)==0x20
    if coop and onepad:
        tap('Z',wait=16)
        assert word(0xffb0)==1
    for delay in (70,90):
        tap('S','S' if coop and not onepad else '',delay)
    if rush:
        run(260)
    else:
        tap('S',wait=360)
    assert word(0xa284)==56 and not word(0xff50)
    assert read(0xa200,1)[0]==(3 if coop else 1)
    assert bool(word(0xff40))==rush
    assert bool(word(0xff5c))==classic

boot(target)
if trial:
    # Launch with controller input only. Never restore state or write RAM.
    weapons=[int(trial[1][i]) for i in (0,-1)]
    run(4,'D')
    run(15)
    run(4,'R')
    run(12)
    run(4,'S')
    run(270)
    run(3,'S','S')
    run(70)
    actions = [('','R','RR','L')[w] for w in weapons]
    for i in range(max(map(len,actions))):
        run(4,*(moves[i:i+1] for moves in actions))
        run(14)
    run(3,'S','S')
    for _ in range(800):
        run()
        if word(0xa284)==56 and not word(0xff50) and word(0xf704)&64:
            break
    assert word(0xa20a)==2 and word(0xff40)==0x4252 and word(0xa200)>>8==3
    assert [word(0xa46e),word(0xa66e)]==[4*(w+1) for w in weapons]
    run(3,'Z','Z')
    assert word(0xffb0)==257
    print(target.name,'Normal, two CPUs, weapons',weapons,flush=True)
    previous=None
    last=-1
    for t in range(0,250000,10):
        stage=word(0xff42)
        mode=word(0xa284)
        if stage!=last:
            last=stage
            entry=t
        active=word(0xa200)>>8
        if mode==56:
            key=stage,active,word(0xa424),word(0xa624),word(0xa950) if stage==5 else 0
            if key!=previous or (t-entry)%600==0:
                print(t,'encounter',stage,'active mask',active,'HP',
                      *(hp if active&bit and hp<32768 else 0 for bit,hp in zip((1,2),key[2:])),
                      'boss state',hex(word(0xc984)),'boss HP',word(0xc9a4),flush=True)
                previous=key
            if not active:
                print('Both defeated at',stage)
                break
            if stage==31 and word(0x80c2)==44:
                print('Boss Rush Clear')
                break
        if mode not in (52,56) or t-entry>18000:
            print('Stopped at',stage,'mode',mode,'after',t-entry,'frames in this encounter')
            break
        run(10)
    L.retro_unload_game()
    L.retro_deinit()
    tmp.cleanup()
    sys.exit()
title=save()


def check(mask):
    assert word(0xffb0)==mask
    for addr,bit in ((0xb202,256),(0xb22a,1)):
        assert (read(addr,6)==bytes.fromhex('87c187ce87d3'))==bool(mask&bit)

for rush in (False,True):
    for classic in (False,True):
        mode=('Boss Rush' if rush else 'Campaign')+(' Original' if classic else ' Enhanced')
        start(False,rush,True,classic)
        check(0)
        tap('S')
        assert word(0xf704)&0x80
        run(20,'Z')
        check(1)
        assert read(0xffb2,1)==b'\x01' and read(0xa200,1)==b'\x01'
        run(4)
        tap('Z')
        check(0)
        assert read(0xffb2,1)==b'\0'
        tap('Z')
        tap('S',wait=40)
        check(1)
        assert read(0xa200,1)==b'\x03' and word(0xa424)==word(0xa624)==50
        assert word(0xffc8)>0 and word(0xa672)
        print('PASS',mode,'pause, held Z, cancellation, solo to CPU partner with port 2 disconnected')
        start(True,rush,True,classic)
        check(1)
        assert word(0xa424)==word(0xa624)==100 and word(0xffc8)>0
        tap('Z')
        check(257)
        tap('S')
        assert word(0xf704)&0x80
        tap('Z')
        check(256)
        t=word(0xffbc)
        run(40)
        assert t==word(0xffbc)
        tap('Z')
        tap('S')
        check(257)
        tap('Z')
        check(1)
        print('PASS',mode,'full-health 2P start with port 2 disconnected, paused P1 Z controls P2 only')

start(True)
check(0)
tap('','Z')
check(1)
tap('Z')
check(257)
assert word(0xffbc)>0 and word(0xffc8)>0
tap('Z','Z')
check(0)
run(8,'R','L')
assert read(0xa469,1)==b'\x08' and read(0xa669,1)==b'\x04'
pads(3,3)
run(10,'Z','Z')
check(0)
print('PASS independent and simultaneous handoff, live directional control, three-button fallback')

# Observe real movement and firing with no inputs after the handoff.
start(True,True)
tap('Z','Z')
moving=[0,0]
aiming=[0,0]
last_x=[word(a+0x10) for a in (0xa400,0xa600)]
for _ in range(8500):
    if word(0xff42)>=5 or min(moving+aiming)>=12:
        break
    if word(0xa284)!=56 or word(0xff44) or word(0xff50):
        run()
        last_x=[word(a+0x10) for a in (0xa400,0xa600)]
        continue
    before=[word(a+0x10) for a in (0xa400,0xa600)]
    for player,a in enumerate((0xa400,0xa600)):
        buttons=read(a+0x69,1)[0]
        if not (buttons&16 and word(a+0x72) and word(a+4) in (8,12,16,20,96)):
            continue
        cfg=word(a+0x1fc)
        held=read(a+0x1fe,1)[0]
        assert (cfg,held) in ((0,128),(4,136))
        if cfg==0 and word(a+4)==0x60 and buttons&12 and before[player]!=last_x[player]:
            moving[player]+=1
        if cfg==4 and buttons&15 and before[player]==last_x[player]:
            aiming[player]+=1
    last_x=before
    run()
print('Enhanced firing frames, moving',moving,'stationary',aiming)
assert min(moving+aiming)>0
print('PASS both CPUs run and fire and hold position to aim')

start(True,True)
tap('Z','Z')
for _ in range(2200):
    run()
    if word(0xff44):
        break
assert word(0xff44)
tap('Z','Z')
check(257)
for _ in range(800):
    run()
    if word(0xff42)==1 and word(0xa284)==56 and not word(0xff50):
        break
assert word(0xff42)==1 and word(0xa284)==56 and not word(0xff50)
run(45)
check(257)
assert word(0xffbc)>0 and word(0xffc8)>0
print('PASS CPU pair beat first boss unassisted and retained control through locked transition')

# Separate fault-injection test. Leave P1 idle and lower P2 to one
# vitality twice so the soldier can knock the CPU out on a real hit.
start(True,True)
tap('','Z')
for attempt in range(2):
    put(0xa624,1)
    for _ in range(1800):
        run()
        if read(0xa200,1)==b'\x01':
            break
    run(9)
    assert read(0xa200,1)==b'\x01' and read(0xffb4,1)==b'\x01'
    check(0)
    run(100)
    tap('','Z')
    tap('','S')
    assert read(0xa200,1)==b'\x01' and read(0xffb2,1)==b'\0'
    check(0)
    health=word(0xa424)
    if attempt==0:
        tap('SZ')
    else:
        tap('S')
        tap('Z')
    assert word(0xf704)&128 and read(0xffb2,1)==b'\x01'
    assert word(0xa424)==health
    tap('S')
    check(1)
    assert read(0xa200,1)==b'\x03' and word(0xa624)==health//2
    assert read(0xffb2,1)==read(0xffb4,1)==b'\0'
print('PASS two CPU knockouts, no automatic return, P1 authorization and one split per revival')
# Repeat in Campaign with the second controller disconnected.
start(True,False,True)
for _ in range(2):
    put(0xa624,1)
    for i in range(2500):
        run(1,'R')  # Keep advancing until the partner actually takes a hit.
        if read(0xa200,1)==b'\x01':
            break
    run(90)
    assert read(0xa200,1)==b'\x01' and read(0xffb4,1)==b'\x01'
    check(0)
    tap('S')
    health=word(0xa424)
    tap('Z')
    assert word(0xf704)&128 and read(0xffb2,1)==b'\x01'
    tap('S')
    check(1)
    assert read(0xa200,1)==b'\x03' and word(0xa624)==health//2
    assert read(0xffb2,1)==read(0xffb4,1)==b'\0'
print('PASS two campaign CPU knockouts and requested revivals with port 2 disconnected')
L.retro_unload_game()
L.retro_deinit()
tmp.cleanup()
print('Done')
