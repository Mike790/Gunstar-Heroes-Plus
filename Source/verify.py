"""Regression checks using a little-endian Genesis Plus GX libretro core.

Usage: python verify.py path/to/genesis_plus_gx_libretro.dll original.md patched.md
Run with Python assertions enabled. All states live in memory.
"""
import ctypes as c
import sys
import os
import itertools
import tempfile
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled")
core, base, target = [Path(s).resolve() for s in sys.argv[1:]]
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
recording = None
def audio_batch(ptr,n):
    if recording is not None:
        recording.extend(c.string_at(ptr,4*n))
    return n
def audio_level(frames):
    global recording
    recording = bytearray()
    try:
        run(frames)
        samples = memoryview(recording).cast('h')
        assert len(samples)
        return sum(map(abs,samples))//len(samples)
    finally:
        recording = None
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
def select(fixed=False,coop=False):
    if coop:
        run(4,'D')
        run(15)
    run(4,'S')
    run(270)
    if fixed:
        run(4,'R')
        run(20)
    for wait in (70,90):
        run(3,'S','S' if coop else '')
        run(wait)
    return save()
def level(menu,k=0,checkpoint=False,frames=315):
    load(menu)
    for _ in range(k%4):
        run(4,'R')
        run(18)
    run(3,'S')
    for _ in range(45):
        run()
        if k==5:
            put(0xa204,20)
        elif checkpoint:
            put(0xa212+2*k,4)
    run(440 if checkpoint else frames)
    assert word(0xa204)==k*4
    return save()
def state(p=0):
    return word(0xa404+p*512)
def trace(s,pad,modifier=''):
    load(s)
    pads(pad,pad)
    t = []
    for n,button in [(12,'RB'),(8,'UB'),(5,'URBC'),(8,'LB'),(3,'DC'),(52,''),(25,'BC'),(22,''),(12,'DB'),(15,'U')]:
        for _ in range(n):
            run(1,button+modifier)
            t.append(read(0xa400,0xd4))
    return t
def punch_trace(s,button,jump=False,disable=False):
    load(s)
    if disable:
        put(0xa472,0)
    result=[]
    for tick in range(91):
        run(1,button+('C' if jump and tick==13 else ''))
        # State, animation, position, velocity, collision, recovery, aerial
        # action flag, pose, and hit counter. Exclude pad and inventory.
        result.append(tuple(read(0xa400+a,n) for a,n in (
            (4,2),(8,8),(0x10,16),(0x20,16),(0x90,4),(0xaa,1),(0xb8,2),(0xd2,2))))
    return result

boot(base)
punch_refs={}
title = save()
refs = []
initial_timers = []
for fixed in (False,True):
    load(title)
    s = level(select(fixed))
    initial_timers.append(word(0xa47e))
    refs.append(trace(s,3))
    for jump in (False,True):
        punch_refs[fixed,jump]=punch_trace(s,'B',jump,True)
L.retro_unload_game()
boot(target)
title = save()
def check_title_cursor():
    # Follow the actual sprite links, including transparent tiles. The
    # Genesis drops sprites past 20 entries or 320 pixels per scanline.
    for key, row, right in [('',0,False),('D',1,False),('D',2,False),
                            ('U',1,False),('R',1,True),('U',0,True)]:
        run(4,key)
        run(14)
        seen = set()
        for _ in range(60):
            run()
            assert word(0xa28a) == row*2
            counts = [0]*224
            widths = [0]*224
            index = 0
            for _ in range(80):
                addr = 0xe000 + 8*index
                y = (word(addr) & 511)-128
                flags = word(addr+2)
                w = 8*(1+((flags >> 10) & 3))
                h = 8*(1+((flags >> 8) & 3))
                for line in range(max(0,y),min(224,y+h)):
                    counts[line] += 1
                    widths[line] += w
                index = flags & 127
                if not index:
                    break
            assert index == 0 and max(counts) <= 20 and max(widths) <= 320, (key,row,max(counts),max(widths))
            # The animated cursor is the final sprite in the list.
            assert y == 156+16*row and word(addr+6)-128+w//2 == (188 if right else 52)
            seen.add(word(addr+4) & 0x7ff)
        assert seen == {0x400,0x406}, seen
    print('PASS both cursor frames on all five title choices within sprite limits')

check_title_cursor()
load(title)
menu = select()
free = level(menu)
load(title)
fixed = level(select(True))
load(title)
coop = level(select(coop=True))
def align_timer(snapshot,char):
    # Faster stage loading changes the seed for the idle timer by a few ticks.
    # Match the initial value, then compare every byte on all 162 updates.
    load(snapshot)
    assert abs(word(0xa47e)-initial_timers[char])<=3
    put(0xa47e,initial_timers[char])
    return save()

def control_schemes():
    def tap(a='',b=''):
        run(4,a,b)
        run(16)
    def config():
        tap('D')
        tap('D')
        tap('S')
        run(140)
        tap('D')
        tap('B')
        run(70)
        assert word(0xa286)==12 and word(0xa28a)==word(0xa296)==0
    def back():
        tap('S')
        run(70)
        tap('S')
        run(220)
        tap('S')
        run(80)
        assert word(0xa284)==8
    load(title)
    pads()
    assert word(0xff5c)==0
    config()
    default=save()
    mapping=read(0xff20,6)
    for row in (0,4,8):
        assert word(0xa28a)==word(0xa296)==row
        tap('R','L')
        assert read(0xff20,6)!=mapping
        for port in (0,1):
            assert sorted(read(0xff20,6)[port::2])==[4,5,6]
        load(default)
        for _ in range(row//4+1):
            tap('D','D')
    assert word(0xa28a)==word(0xa296)==12
    run(30,'L','R')
    assert word(0xff5c)==0x100 and read(0xff20,6)==mapping
    tap()
    tap('D','D')
    assert word(0xa28a)==word(0xa296)==0
    tap('','U')
    tap('','A')
    assert not word(0xff5c) and read(0xff20,6)==mapping
    tap('R')
    changed=read(0xff20,6)
    assert changed!=mapping
    tap('','L')
    assert word(0xff5c)==0x100 and read(0xff20,6)==changed
    load(default)
    tap('U')
    tap('R')
    back()
    assert word(0xff5c)==0x100
    classic=save()
    config()
    assert word(0xff5c)==0x100
    tap('U')
    tap('B')
    back()
    assert word(0xff5c)==0 and read(0xff20,6)==mapping
    enhanced=save()
    print('PASS Config wrap, both cursors, A/B/C mappings, simultaneous presses and re-entry')
    for rush in (False,True):
        for char in (0,1):
            load(classic)
            if rush:
                tap('R')
            selected=select(bool(char))
            if rush:
                # Exercise firing before the first soldier enters throw range.
                run(280)
                start=save()
            else:
                start=level(selected)
            assert word(0xff40)==(0x4252 if rush else 0)
            assert word(0xff5c)==0x100 and word(0xa4ca)==4*char
            # Z is a separate CPU command under either control scheme.
            extra='MXY' if data[0xf224:0xf228]==bytes.fromhex('00120200') else 'MXYZ'
            observed=trace(start,6,extra)
            assert observed==trace(start,3)
            if not rush:
                # Match the original reference's start time as well.
                # Time in Config changes the random timer at player +$7e.
                load(title)
                put(0xff5c,0x100)
                assert trace(align_timer(level(select(bool(char))),char),6,extra)==refs[char]
            load(start)
            pads()
            run(8,'RB'+(extra if not char else extra[1:]))
            assert state()==(8 if char else 0x60)
            assert word(0xa5fc)==4*char and not word(0xa5fe)
        for original in (True,False):
            load(classic if original else enhanced)
            if rush:
                tap('R')
            selected=select(coop=True)
            if rush:
                # Exercise firing before the first soldier enters throw range.
                run(280)
            else:
                level(selected)
            assert word(0xa284)==56 and word(0xff40)==(0x4252 if rush else 0)
            assert word(0xa4ca)==0 and word(0xa6ca)==4
            run(10,'R','L')
            start=save()
            run(8,'RBM','LB')
            assert (state(),state(1))==((0x60,8) if original else (8,0x60))
            load(start)
            run(1,'X','Y')
            assert (state()==0x78)==(not original)
            assert (state(1)==0x9c)==(not original)
        print('PASS Original and Enhanced in', 'Boss Rush' if rush else 'campaign', 'solo and co-op')
    load(title)
    pads()

control_schemes()


# Walk the complete player animation table. A pose can reuse neutral
# equipment and limbs, but never the other character's head or frame.
def number(addr,n=2):
    return int.from_bytes(data[addr:addr+n],'big')
def pointer(pose,char):
    return number(0x16c72+8*pose+4*char,4)
def records(frame):
    for p in range(frame,frame+8*16,8):
        yield p
        if data[p]&128:
            return
    raise ValueError('Unterminated player sprite')
def scan(char):
    frames=set()
    total=0
    heads=({0xc6370,0xc65b6,0xc67fc,0xc7038,0xc6caa,0xc616c},
           {0xcd96a,0xcdb4e,0xcdd32,0xcddf4,0xcd8a8,0xce038})
    for pose in range(1,0xb0):
        p=pointer(pose,char)
        if pose==0x2c:
            assert p==0
            continue
        assert p
        for step in range(64):
            duration=number(p+2)
            if duration==0:
                break
            frame=p+int.from_bytes(data[p:p+2],'big',signed=True)
            frames.add(frame)
            total+=1
            assets={number(q+3,3) for q in records(frame)}
            assert not assets.intersection(heads[1-char]),(char,hex(pose),step)
            if pose in (0x65,0x74,0x75,0x76,0x77,0x78,0x79):
                assert assets.intersection(heads[char]) and duration==8
            if duration&255==255:
                break
            p+=4
        else:
            raise ValueError('Unterminated animation')
    return frames,total
# The headband has to draw in front of the arm during the air draw.
air_parts=list(records(pointer(0x77,1)+8))
assert number(air_parts[1]+3,3)==0xcdd32
banks=[scan(c) for c in (0,1)]
assert not banks[0][0].intersection(banks[1][0])
assert [b[1] for b in banks]==[361,360]
def silhouette(parts):
    # Decode nontransparent 4bpp pixels in the player's coordinate space.
    rows = {}
    for q in parts:
        w,h = ((data[q+2]>>2)+1)*8, ((data[q+2]&3)+1)*8
        flags,addr = number(q),number(q+3,3)
        y,x = (v if v<128 else v-256 for v in data[q+6:q+8])
        assert number(addr)==w*h//2
        for u in range(w):
            for v in range(h):
                k = ((u//8)*h+v)*8+u%8
                if data[addr+2+k//2] & (15 if k%2 else 240):
                    px=x+(w-1-u if flags&0x800 else u)
                    py=y+(h-1-v if flags&0x1000 else v)
                    rows.setdefault(py,set()).add(px)
    return rows

def check_join(pieces,step):
    rows=silhouette(pieces)
    belt=1+(0,1,-1)[step%3]
    def edge(y):
        # Ignore the separate raised heel behind the belt in steps 2 and 5.
        x=0
        while x-1 in rows[y]:
            x-=1
        return x
    for y in range(belt-1,belt+2):
        # The back of the pants should follow the torso without a shelf.
        assert abs(edge(y)-edge(y-1))<=2,(step,y,'waist edge')
        assert set(range(-3,4))<=rows[y],(step,y,'waist gap')
    if step in (0,3):
        # Check both boots across the tile boundary in the extended poses.
        overlap=rows[7]&rows[8]
        assert len([x for x in overlap if x<0])>=2
        assert len([x for x in overlap if x>=0])>=2
    assert max(rows)==15

for pose in (0x8f,0x90):
    for step,dx in enumerate((-3,-3,-1,-3,-3,-5)):
        def strip(slot,char):
            p=pointer(slot,char)+4*step
            f=p+int.from_bytes(data[p:p+2],'big',signed=True)
            return number(p+2),list(records(f))
        duration,pieces=strip(pose,1)
        assert duration==strip(pose,0)[0]==8
        originals={number(q+3,3):q for q in strip(7,1)[1]}
        assert data[pieces[0]+6]==((0xee if pose==0x8f else 0xec)+(0,1,-1)[step%3])
        check_join(pieces,step)
        hip=pieces[2]
        assert 0x635a0<=number(hip+3,3)<0x63800
        assert data[hip+6]==(0,1,1,0,0,0)[step]
        for p in pieces[3:]:
            source=originals[number(p+3,3)]
            assert data[p+6]==data[source+6]
            assert data[p+7]==(data[source+7]+dx)%256
print('PASS waist silhouettes, boot registration and timing in all twelve running-fire frames')
print('PASS 174 used animation slots per character, 721 frame entries')

def check_live(char,offset=0):
    base_addr=0xa400+offset
    pose=word(base_addr+0xb8)
    active=int.from_bytes(read(base_addr+8,4),'big')
    assert active==pointer(pose,char),(char,hex(pose),hex(active))
    if 0x74<=pose<=0x79:
        head=(0x6370,0xd96a) if pose in (0x75,0x78,0x79) else (0x67fc,0xdd32)
        fixed_frame=pointer(pose,char)+8
        entries=list(records(fixed_frame))
        index=next(i for i,q in enumerate(entries) if number(q+4)==head[char])
        assert word(base_addr+0xe2+4*index)==head[char]
    return pose

for char,s in enumerate((free,fixed)):
    seen=set()
    for lead,fire,release in [((), 'B',''), (('D',)*6,'DB','D'), (('C',)*4,'B',''),
                              (('C',)*4,'UB',''), (('C',)*4,'DB',''), ((), 'RB','R')]:
        for switch in range(7):
            load(s)
            for button in lead:
                run(1,button)
                check_live(char)
            for i in range(26):
                button=fire if i<13 else release
                if switch and (switch<=i<switch+4 or 13+switch<=i<17+switch):
                    button+='M'
                run(1,button)
                seen.add(check_live(char))
    assert {0x74,0x75,0x77}.issubset(seen)
load(coop)
for btn in ('B','B','BM','B','B','B','B','','','','M','M',''):
    run(1,btn,btn)
    check_live(0)
    check_live(1,512)
print('PASS draw, holster, crouch, jump, MODE changes during transitions and co-op')

# Running fire used to alias the Free Shot art for both characters.
# Compare the whole loop including frame timing, and inspect the actual
# pattern address queued by the game for each Fixed Shot frame.
def run_cycle(s,buttons,character):
    load(s)
    if 'L' in buttons:
        put(0xa410,280)
    stream=[]
    for i in range(54):
        run(1,buttons)
        if i<6:
            continue
        diagonal='U' in buttons
        assert state()==0x60 and word(0xa4b8)==0x8f+diagonal
        addr=int.from_bytes(read(0xa408,4),'big')
        if character:
            assert addr==(0x7fedc if diagonal else 0x7fde0),hex(addr)
            assert word(0xa4e2)==(0xe868 if diagonal else 0xe9ea)
            # The timer advances at the end of a tick. At countdown 8,
            # the just-queued art still belongs to the preceding step.
            offset,ticks=read(0xa40c,2)
            entry=addr+(offset-4 if ticks==8 else offset)%24
            frame=entry+number(entry)
            assert int.from_bytes(read(0xa4dc,4),'big')==frame
            for k,q in enumerate(records(frame)):
                assert read(0xa4e0+4*k,4)==data[q+2:q+6],(buttons,i,k)
        else:
            assert addr==(0xd8334 if diagonal else 0xd8240)
        stream.append((word(0xa40c),read(0xa410,16),word(0xa494),word(0xa498)))
    assert {r[0]>>8 for r in stream}==set(range(0,24,4))
    return stream
for buttons in ('RB','RUB','LB','LUB'):
    assert run_cycle(free,buttons,0)==run_cycle(fixed,buttons,1)
load(coop)
run(12,'RB','LUB')
assert word(0xa4e2) in (0x94b2,0x9574,0x95d6,0x96d8,0x97da,0x989c)
assert word(0xa6e2)==0xe868
run(10,'RUB','LB')
assert word(0xa6e2)==0xe9ea
print('PASS distinct run-and-fire art, mirrored directions, aim, timing and co-op')
for char,s in enumerate((free,fixed)):
    load(s)
    assert state()==4 and word(0xa4ca)==4*char
    for pad,mode in [(3,'MXYZ'),(6,'M' if char else '')]:
        result = trace(align_timer(s,char),pad,mode)
        for i,(a,b) in enumerate(zip(refs[char],result)):
            assert a==b, (char,pad,i,[(hex(j),x,y) for j,(x,y) in enumerate(zip(a,b)) if x!=y][:12])
    print('PASS original player data, 162 updates, three and six buttons, character',char)
    for m in ('','M'):
        load(s)
        run(4,'C'+m)
        run(6,m)
        run(3,'DC'+m)
        assert state()==0x34 and read(0xa42c,4).hex()==('f808e820','0018f81c')[char]
        load(s)
        run(4,'C'+m)
        run(3,'X'+m)
        assert state()==0x7c
        load(s)
        run(5,'BC'+m)
        assert state()==0x9c
    load(s)
    run(10,'RB')
    assert state()==0x60
    for i in range(24):
        before = word(0xa498)
        run(1,('UBM' if i%2==0 else 'RB'))
        assert state()==(8 if i%2==0 else 0x60)
        assert word(0xa494)==8 and word(0xa498)==(before-1)%3
        assert word(0xa49a)==(0xc000 if i%2==0 else 0)
    run(1,'RBCM')
    assert state()==0x20
    for i in range(12):
        run(1,'UB' if i%2==0 else 'RBM')
        assert word(0xa494)==8 and word(0xa49a)==(0xc000 if i%2==0 else 0)
    print('PASS continuous fire, angle, jumps, aerial melee, B+C, character',char)
    for jump in (False,True):
        for modifier in ('','M'):
            assert punch_trace(s,'X'+modifier,jump)==punch_refs[char,jump],(char,jump,modifier)
    for held_ticks in (1,6,12,13,14,25,26,27,39,52):
        load(s)
        for i in range(((held_ticks+12)//13)*13):
            run(1,'X' if i<held_ticks else '')
            assert state()==0x78 and word(0xa492)==12-i%13
        run()
        assert state()==4
    for chord in ('XY','XBC'):
        load(s)
        run(13,'X')
        run(1,chord)
        assert state()==0x9c
    print('PASS held X vs original unarmed B, jump, landing, release and guard, character',char)
    for w1,w2 in itertools.product((4,8,12,16),(0,4,8,12,16)):
        load(s)
        put(0xa46e,w1)
        put(0xa470,w2)
        armed=save()
        timelines=[]
        for switching in (False,True):
            load(armed)
            run(10,'B')
            phases=[]
            for j in range(45):
                run(1,'BM' if switching and j%2 else 'B')
                phases.append((word(0xa494),word(0xa498)))
            timelines.append(phases)
        assert timelines[0]==timelines[1],(char,w1,w2)
        load(armed)
        inventory=read(0xa46e,5)
        run(12,'B')
        for i in range(39):
            run(1,'BX' if i%2==0 else 'BXM')
            assert state()==0x78 and word(0xa4b8)==0xae
            assert word(0xa492)==12-i%13 and word(0xa494)==0
            assert inventory==read(0xa46e,5)
        run(1,'B')
        assert state()==8
        run(7,'B')
        assert word(0xa494)!=0 and inventory==read(0xa46e,5)
    print('PASS 20 inventory pairs, firing cadence, punch and resume, character',char)
load(coop)
assert word(0xa4ca)==0 and word(0xa6ca)==4
for pair in [(3,3),(6,3),(3,6),(6,6)]:
    load(coop)
    pads(*pair)
    run(8,'RBM','LB')
    assert state()==(8 if pair[0]==6 else 0x60)
    assert state(1)==(0x60 if pair[1]==6 else 8)
    run(1,'X','Y')
    if pair[0]==6:
        assert state()==0x78
    if pair[1]==6:
        assert state(1)==0x9c
    load(coop)
    pads(*pair)
    for i in range(52):
        run(1,'X','XM')
        for player,pad in enumerate(pair):
            if pad==6:
                assert state(player)==0x78 and word(0xa492+512*player)==12-i%13
            else:
                assert state(player)==4
    run(14,'','XM')
    assert state()==4 and state(1)==(0x78 if pair[1]==6 else 4)
print('PASS independent repeat and release with 3/3, 3/6, 6/3, 6/6 pads')
load(coop)
pads()
run(1,'XYBCM','X')
assert state()==0x9c and state(1)==0x78 and read(0xff38,6).hex()=='8e840e040000'
run(1,'Y','')
assert read(0xff38,6).hex()=='828000000c04'
run(33,'Y')
assert state()==0x9c and word(0xa494)==0 and word(0xa41c)==0
run(24)
assert state()==4
print('PASS cooperative controls, mixed pad types, edges and guard priority')
# Recreate the original no-arms flag as a control against a regular enemy.
level(menu,3,frames=190)
street=save()
def contact(button):
    load(street)
    if button=='B':
        put(0xa472,0)
    run(1,'R')
    history=[]
    for i in range(14):
        run(1,button if i<10 else '')
        history.append((state(),read(0xa408,6),read(0xa424,12),word(0xa4d2),word(0xcd64)))
    return history
# Find the encounter by contact rather than assuming a fixed enemy spawn frame.
for delay in range(260):
    punch=contact('X')
    if any(x[3]>0 for x in punch):
        break
    load(street)
    run()
    street=save()
assert punch==contact('B') and any(x[3]>0 for x in punch)
assert contact('Y')==contact('BC') and contact('Y')[0][0]==0x9c
print('PASS punch contact and guard comparison')
for k in (0,1,3,5):
    level(menu,k,True)
    if k==3:
        run(400)
        # Advance the board token. Roll the die normally into the no-guns room.
        put(0x8040,22)
        put(0xdec8,22)
        run(50,'R')
        run(8,'RB')
        run(640)
        assert word(0x8040)==26 and word(0xa472)==0
        noarms=save()
        assert punch_trace(noarms,'X')==punch_trace(noarms,'B')
        assert punch_trace(noarms,'XM')==punch_trace(noarms,'BM')
        print('PASS 91 updates of held punch vs native B in the No Arms room')
        for btn in ('X','B','BM','BX','Y'):
            load(noarms)
            run(4,btn)
            assert state()==(0x9c if btn=='Y' else 0x78)
            assert word(0xa494)==word(0xa472)==0
        guard=[]
        for btn in ('Y','BC'):
            load(noarms)
            run(170)
            run(96,'R')
            damage=[]
            for i in range(50):
                run(1,btn)
                damage.append((state(),word(0xa424)))
            guard.append(damage)
        assert guard[0]==guard[1] and guard[0][-1][1]<100
        print('PASS Dice Palace firearm ban and guard damage')
        continue
    run(430)
    run(10,'RB')
    if k==1:
        assert word(0xa418)==3
        run(1,'RBM')
        assert word(0xa418)==0
        run(1,'RB')
        assert word(0xa418)==3
    for i in range(24):
        run(10,['UBM','RB','LBM','B'][i%4])
        assert word(0xa204)==4*k and word(0xa400) in (8,0x3ec,0x3fc)
    print('PASS encounter smoke test, stage index',k)
import rush_tests
rush_tests.check(ram,run,save,load,put,title,audio_level)
L.retro_unload_game()
L.retro_deinit()

tmp.cleanup()
print('Done')
