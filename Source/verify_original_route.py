"""Regression checks using a little-endian Genesis Plus GX libretro core.

Usage: python verify_original_route.py path/to/genesis_plus_gx_libretro.dll original.md patched.md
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
callbacks = dict(environment=env, input_poll=c.CFUNCTYPE(None)(lambda:None),
    input_state=inp, video_refresh=c.CFUNCTYPE(None,P,U,U,S)(lambda *args:None),
    audio_sample=c.CFUNCTYPE(None,H,H)(lambda *args:None),
    audio_sample_batch=c.CFUNCTYPE(S,P,S)(lambda a,n:n))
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

boot(target)
title=save()
"""Assisted progression and menu tests on Genesis Plus GX. Run via verify.py."""
ORDER = (*range(8),*range(9,30),32,30,*range(33,41),31)

def check(ram,run,save,load,put,title):
    def w(a):
        return ram[a] | ram[a+1]<<8
    def hp(count):
        return tuple(w(a) for a in (0xa424,0xa624)[:count])
    def tap(key):
        run(4,key)
        run(16)
    def choose(count,option=None,fixed=False):
        load(title)
        if option is not None:
            tap('D')
            tap('D')
            tap('S')
            run(140)
            for _ in range(abs(option-1)):
                tap('L' if option==0 else 'R')
            assert w(0xff0e)==2*option
            tap('S')
            run(220)
            tap('S')
            run(80)
        if count==2:
            run(4,'D')
            run(15)
        run(4,'R')
        run(12)
        run(4,'S')
        run(270)
        if fixed:
            run(4,'R')
            run(20)
        for n in (70,20):
            run(3,'S','S' if count==2 else '')
            run(n)
        for _ in range(380):
            if w(0xa284)==52:
                break
            run()
        assert w(0xa284)==52 and w(0xff40)==0x4252 and w(0xff42)==0
        return save()
    def wait(k,count):
        blank=0
        for _ in range(500):
            if w(0xa284)!=52:
                break
            if w(0xff54)==0x4252:
                assert not (ram[0xf7d2]&64)
                blank+=1
            run()
        assert blank>50 and not w(0xff54), ('blank load',k,blank)
        assert w(0xa284)==56 and w(0xff42)==k and not w(0xff44), (k,w(0xa284),w(0xff42))
        assert ram[0xa201]==(1<<count)-1
        if not 9<=k<=25:
            assert w(0xff50)==65535
            ticks=set()
            for _ in range(240):
                if not w(0xff50):
                    break
                ticks.add(w(0xff50))
                if w(0xff50)==105:
                    assert ram[0xf7e6]==3 and w(0xe460)!=w(0xe464)
                run()
            assert not w(0xff50) and len(ticks)>=159, ('arrival',k,len(ticks))
        else:
            assert not w(0xff50)
    def setup(start,k,count):
        # Only for isolated checks. The continuous run never writes the index.
        load(start)
        put(0xff42,k)
        wait(k,count)
    def turret_to_palace(count):
        # Set up the reported loadout before the turret. No RAM edits
        # from the start of that battle through the following item room.
        choose(count,fixed=True)
        put(0xff42,7)
        for a in (0xa400,0xa600)[:count]:
            put(a+0x6e,12)
            put(a+0x70,16)
            put(a+0x72,0x300)
        wait(7,count)
        assert w(0xa4ca)==4
        run(50,'R','R')
        for _ in range(2200):
            run(1,'B','B')
            if w(0xff44):
                break
        assert w(0xff44)
        turret_hp=hp(count)
        assert min(turret_hp)<100
        for _ in range(210):
            run()
            if w(0xff42)==9:
                break
        wait(9,count)
        ticks=set()
        for _ in range(300):
            run()
            if w(0xff50):
                ticks.add(w(0xff50))
                assert w(0x80c2)==8 and w(0xc980)==0x260
            if w(0xc980)==0x14 and w(0xa404)!=0x70:
                break
        assert len(ticks)==159 and w(0xc980)==0x14
        assert hp(count)==turret_hp and w(0xa46e)==12 and w(0xa470)==16
        for _ in range(3200):
            run(1,'B','B')
            if w(0xff42)==10:
                break
        palace_hp=hp(count)
        wait(10,count)
        run(250)
        assert hp(count)==palace_hp
        print('PASS',count,'player vitality from turret and Valvalion',turret_hp,palace_hp,flush=True)
        assert w(0xc980)==0x2d0 and ram[0xa201]==(1<<count)-1
        print('PASS',count,'player Fixed Shot turret to Valvalion to item room',flush=True)
    def arenas(count,start):
        setup(start,1,count)
        assert ram[0xf7e6]==3
        run(45,'R','R')
        xs=set()
        for _ in range(330):
            run(1,'UB','UB')
            if w(0xc980) and 0<w(0xc9a4)<1024:
                xs.add(w(0xc990))
        assert len(xs)>4, ('Papaya',count,len(xs))
        setup(start,2,count)
        assert w(0xa928)==0x100 and w(0xa908)==0x3c0
        setup(start,7,count)
        for y in range(6):
            a=0x940+y*128
            assert w(a)==w(a+2)==w(a+4)
        for k,sky,ground in ((26,0x1233,0xc22),(27,0x1b72,0x124c),
                             (28,0x2355,0x178e),(29,0x408c,0x2b08)):
            setup(start,k,count)
            assert w(0xa908)==sky and w(0xa990)==ground
            if k!=26:
                continue
            run(34)
            state=save()
            for height,landing in ((66,72),(100,120),(158,208)):
                load(state)
                for a in (0xa400,0xa600)[:count]:
                    put(a+16,228+(a-0xa400)//8)
                run(1,'C','C')
                for a in (0xa400,0xa600)[:count]:
                    put(a+20,128+height)
                    put(a+28,0)
                run(30)
                for a in (0xa400,0xa600)[:count]:
                    assert w(a+20)-112==landing, ('platform',a,height,w(a+20)-112)
        setup(start,32,count)
        assert w(0xdfb0)==0x12a
        cues={}
        for i in range(1150):
            if w(0xf80a)>>8 in (0xa3,0xea,0x91):
                cues[w(0xf80a)>>8]=i
            run()
        assert set(cues)=={0xa3,0xea,0x91}, cues
        assert cues[0xea]-cues[0xa3]==2 and cues[0x91]-cues[0xa3]==100
        for k in (37,38,39,40):
            setup(start,k,count)
            run(550)
            assert not w(0xcb00) and not w(0xcb02)
            if k>=39:
                assert not w(0xa800) and not w(0xa802)
                assert not w(0xcaa0) and not w(0xcaa2)
            if k==40:
                assert not w(0xca40) and not w(0xca42) and w(0xcb60)==0x564
        setup(start,31,count)
        for n in (0,100,320,350):
            run(n)
            # Fixed upper wall and animated floor of the campaign checkpoint.
            assert all(w(a)==0 and w(a+2)==0xf800 for a in range(0xe400,0xe400+159*4,4))
            assert len({w(a) for a in range(0xe400+159*4,0xe780,4)})>20
        print('PASS',count,'player Green spectator and Golden Silver scanlines',flush=True)
        print('PASS',count,'player Papaya, forest, rail, city platforms, rooftop cues and audience',flush=True)
    def focused(count,start):
        arenas(count,start)
        load(start)
        wait(0,count)
        run(970,'B','B')
        assert w(0xff42)==1
        for button in ('','RB','LB'):
            setup(start,4,count)
            actors=(0xa400,0xa600)[:count]
            hp=[w(a+36) for a in actors]
            for _ in range(1400):
                run(1,button,button)
                assert hp==[w(a+36) for a in actors]
                if w(0xc984)==0x20:
                    break
            assert w(0xc984)==0x20 and w(0xa950)==0x58
            assert all(w(a+20)==0x140 for a in actors)
        print('PASS',count,'player Pinky Roader entrance and floor',flush=True)
        setup(start,30,count)
        run(1300,'B','B')
        assert w(0xff42)==33
        for k in (10,18,24):
            setup(start,k,count)
            run(375)
            run(340,'R' if count==1 else '','R')
            assert w(0xff42)==k+1
        for k,x,y in ((12,0x190,0xb8),(17,0x168,0x110)):
            setup(start,k,count)
            run(375)
            a=0xa600 if count==2 else 0xa400
            put(a+16,x)
            put(a+20,y)
            run(2)
            assert w(0x80d8)==a and w(0x80c2)==0x40
            run(570)
            assert w(0xff42)==k+1 and w(a+0x72)==0x300
        setup(start,21,count)
        run(320)
        run(30,'X','X')
        for a in (0xa400,0xa600)[:count]:
            assert w(a+4)==0x78 and not w(a+0x72)
        if count==2:
            setup(start,21,count)
            run(375)
            put(0xa424,1)
            run(450,'R')
            assert ram[0xa201]==2 and w(0x80d8)==0xa600 and w(0xa672)==0
        k=21 if count==1 else 3
        setup(start,k,count)
        run(345)
        for a in (0xa400,0xa600)[:count]:
            put(a+36,1)
        for _ in range(100):
            run(50,'R','R')
            if w(0xa284)==60:
                break
        assert w(0xa284)==60
        run(310)
        run(4,'S','S')
        run(420)
        assert w(0xff42)==k and w(0xa284)==56 and ram[0xa201]==(1<<count)-1
        assert all(0<v<=100 for v in hp(count)), hp(count)
        print('PASS',count,'player focused checks',flush=True)
    # Campaign room table at $41a58 in board order, before Black's intro.
    room_tracks=bytes.fromhex('81 85 81 98 9a 98 9a 81 9a 85 81 98 9a 85 98 85')
    def progress(k,count):
        music_started=False
        defeat_ticks=0
        wave=False
        clear_ticks=0
        clear_music=False
        if k in (30,33,34):
            assert w(0xa400)==0x3fc
            if k==30:
                assert w(0xa404)==0x38 and w(0xa98c)==12
            else:
                assert w(0xa404)==8 and not w(0xa98c)
                x=w(0xa410)
        exit_ticks=set()
        palace_ticks=set()
        spawned=False
        for i in range(18000):
            if w(0xa284)!=56 or w(0xff42)!=k:
                break
            if k==39:
                assert not (w(0xcaa0) or w(0xcaa2)), ('Black spectator',i)
            if 9<=k<=25 and i<175:
                assert all(ram[a^1]!=0xbb for a in range(0xf80a,0xf80e)), ('wave replay',k,i)
            if 9<=k<=24 and i<175:
                queue=[ram[a^1] for a in range(0xf80a,0xf80e)]
                if room_tracks[k-9] in queue:
                    music_started=True
                if music_started:
                    assert 0x8a not in queue and ram[0xf765]!=0x8a, ('track override',k,i)
            if k==25 and i==0:
                assert ram[0xf765]==0x8a
            if k==32 and w(0x9c00)==0xb8:
                defeat_ticks+=1
            if k==40:
                assert w(0xa284)==56 and not w(0xff50)
                if w(0xa950)==0x30:
                    assert w(0xa920)==0x1450 and not w(0xca40)
            if w(0xff44):
                if not wave:
                    if k==4: assert w(0xc984)==0x40
                    if k==6: assert w(0xa804)==0x38
                    if k==7: assert w(0xa920)==0x380 and w(0xff48)==37
                    if k==25: assert w(0xc984)==0x14c
                    if k==30: assert w(0xc9e4)==0x24 and not w(0x80c2) and not w(0x80d0)
                wave=True
                exit_ticks.add(w(0xff44))
                if w(0xff44)==12:
                    assert ram[0xf7e6]==3 and w(0xe460)!=w(0xe464)
                run()
                continue
            if 9<=k<=25 and w(0xc980)==0x260 and w(0xc984)==0x44:
                palace_ticks.add(w(0xff50))
                if w(0xff50):
                    assert w(0x80c2) in (8,0x4c) and ram[0xf7e6]==3
                    assert w(0x801c)==0x508, (k,i,w(0x801c))
            if k in (33,34) and i==4:
                assert w(0xa410)>x, ('ship control',k,x,w(0xa410))
            if w(0x80c2) in (0x2c,0x30):
                assert k==31, ('stage clear',k,i)
                if w(0x80c2)==0x30:
                    assert ram[0xf704]&128
                    clear_ticks+=1
                    clear_music |= any(ram[a^1]==0x8e for a in range(0xf80a,0xf80e))
            if 9<=k<=25 and i>=140 and w(0xc980)!=0x260:
                spawned=True
                for a in (0xa400,0xa600)[:count]:
                    assert w(a) in (8,12), (k,i,hex(w(a)))
                    if k in (12,21):
                        assert not w(a+0x72)
            b='RB' if i%160<80 else 'LB'
            if k in (10,18,24,6): b='RB'
            if k==21: b='RB'
            if k in (5,25): b='B'
            if k in (12,17) and 350<=i<375:
                put(0xa410,0x190 if k==12 else 0x168)
                put(0xa414,0xb8 if k==12 else 0x110)
            # Test-only assistance. Preserve object logic, phases, locks and exits.
            for a in (0xa400,0xa600)[:count]:
                # Distinct totals exercise both sides of 100 across every load.
                put(a+36,67+k%20 if a==0xa400 else 123+k%20)
                if i%50==0 and k not in (12,21):
                    put(a+0x6e,12)
                    put(a+0x70,16)
            if i%4==0:
                for a in (0xa800,*range(0xc980,0xd400,96)):
                    if k==6 and w(a) not in (0x284,0x2c0,0x2a8):
                        continue
                    if 0<w(a+36)<13000 and w(a) and (ram[a+32]&32 or w(0x80d6)==a):
                        put(a+36,65535)
            second='R' if k in (6,10,18,24) else b
            run(1,b+'MXY',second+'MXY')
            assert w(0xff5c)==0x100
        if 9<=k<=24:
            assert music_started, ('no room track',k)
        if k==32:
            assert defeat_ticks>=200, defeat_ticks
        if k==39:
            assert not wave and w(0xa284)==56 and w(0xff42)==40
            assert w(0xcb60)==0x564 and not w(0xca40) and not w(0xcaa0)
            assert not w(0xff50) and w(0xa950)==0x2c
            print('PASS',count,'player continuous Black to Green handoff',flush=True)
        elif k==31:
            assert not wave and w(0xa284)==64, (k,i,w(0xa284),wave)
            assert clear_music and 361<=clear_ticks<400, (clear_music,clear_ticks)
            run()
            assert w(0xa284)==68
            print('PASS',count,'player Boss Rush Clear music and pause',clear_ticks,flush=True)
        else:
            assert wave and w(0xa284)==52, (k,i,w(0xa284),wave)
            assert len(exit_ticks)==159, ('exit wave',k,len(exit_ticks))
        if 9<=k<=25:
            assert spawned and len(palace_ticks)>=159, ('room',k,len(palace_ticks))
        print('PASS',count,'player round',k,'frames',i,flush=True)
    cold=title
    for count in (1,2):
        load(cold)
        tap('D')
        tap('D')
        tap('S')
        run(140)
        tap('D')
        tap('B')
        run(70)
        tap('U')
        tap('R')
        tap('S')
        run(70)
        tap('S')
        run(220)
        tap('S')
        run(80)
        assert w(0xff5c)==0x100
        title=save()
        start=choose(count)
        expected=(100,)*count
        for k in ORDER:
            if k!=40:
                wait(k,count)
            else:
                assert not w(0xff44) and not w(0xff50) and w(0xff42)==40
            assert hp(count)==expected, ('vitality',k,hp(count),expected)
            assert w(0xa20a)==2
            assert w(0xff5c)==0x100
            progress(k,count)
            expected=hp(count)
        print('PASS',count,'player vitality at all 39 transitions',flush=True)
        lines=set()
        for _ in range(5400):
            run()
            if w(0xa284)==8:
                break
            assert w(0xa284)==68 and w(0xa286)<24
            if w(0xd5ca) in range(0x94,0xb0,4):
                assert w(0xd5d4)==0x10
                lines.add(w(0xd5ca))
        assert lines==set(range(0x94,0xb0,4)),lines
        assert w(0xa284)==8 and not w(0xff40)
        run(230)
        assert w(0xa284)==8 and w(0xa286)==4
        assert any(w(a)==0xe300 for a in range(0xe004,0xe280,8))
        print('PASS',count,'player seven mod credits, no staff roll and Plus title',flush=True)
        print('PASS',count,'player 16 Palace tracks and Black intro',flush=True)
        print('PASS',count,'player continuous route to ending',flush=True)

check(ram,run,save,load,put,title)
print("Done")
