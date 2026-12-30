"""NTSC Genesis Plus GX performance comparison. Usage in PERFORMANCE.md."""

import ctypes as c
import os
import statistics
import struct
import sys
import tempfile
import zlib
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled")
if len(sys.argv) != 5:
    raise SystemExit("Usage: benchmark.py CORE PLUS12 PORT PERFORMANCE")
core, baseline, port, fast = map(Path, sys.argv[1:])
lib = c.CDLL(str(core.resolve()))
P, U, B, S, H = c.c_void_p, c.c_uint, c.c_bool, c.c_size_t, c.c_short


class Game(c.Structure):
    _fields_ = [("path", c.c_char_p), ("data", P), ("size", S), ("meta", c.c_char_p)]


tmp = tempfile.TemporaryDirectory()
directory = c.c_char_p(os.fsencode(tmp.name))
keys = ["", ""]


@c.CFUNCTYPE(H, U, U, U, U)
def inp(port, device, index, button):
    return int(port < 2 and button < 12 and "BAMSUDLRCYXZ"[button] in keys[port])


@c.CFUNCTYPE(B, U, P)
def env(k, v):
    if k in (9, 31, 30):
        c.cast(v, c.POINTER(c.c_char_p))[0] = directory
        return True
    return k == 10


callbacks = dict(
    environment=env,
    input_poll=c.CFUNCTYPE(None)(lambda: None),
    input_state=inp,
    video_refresh=c.CFUNCTYPE(None, P, U, U, S)(lambda *args: None),
    audio_sample=c.CFUNCTYPE(None, H, H)(lambda a, b: None),
    audio_sample_batch=c.CFUNCTYPE(S, P, S)(lambda a, n: n),
)
for k, v in callbacks.items():
    getattr(lib, "retro_set_" + k)(v)
lib.retro_get_memory_data.restype = P
lib.retro_serialize_size.restype = S
lib.retro_serialize.restype = lib.retro_unserialize.restype = lib.retro_load_game.restype = B


def meter(path):
    # Same two sampling points as satelliteoflove's frame meter. Never
    # put test code in the build or in the padding holding Plus sprites.
    buf = bytearray(path.read_bytes())
    assert len(buf) == 0x200000

    def putcode(a, old, new):
        b = bytes.fromhex(new)
        assert buf[a : a + len(b)] == bytes.fromhex(old)
        buf[a : a + len(b)] = b

    # Snapshot the V counter and count missed VBlanks in unused scratch RAM.
    code = "11f900c00008ff30 11fc0001f704 4e75 5278ff32 46fc2300 4ef900000c88"
    putcode(0x1FF000, "ff" * len(bytes.fromhex(code)), code)
    putcode(0xC2A, "11fc0001f704", "4eb9001ff000")
    putcode(0xBEA, "46fc230061000098", "4eb9001ff0104e71")
    struct.pack_into(">H", buf, 398, sum(struct.unpack_from(">1048320H", buf, 512)) & 65535)
    return bytes(buf)


def load_rom(image):
    global ram, data, info
    data = image
    path = Path(tmp.name) / "bench.md"
    path.write_bytes(data)
    info = Game(os.fsencode(path.resolve()), c.cast(data, P), len(data), None)
    assert lib.retro_load_game(c.byref(info))
    ram = (c.c_ubyte * 65536).from_address(lib.retro_get_memory_data(2))
    for p in (0, 1):
        lib.retro_set_controller_port_device(p, 513)


def start(path):
    load_rom(meter(path))
    play(460)
    for _ in range(3):
        play(5, "S")
        play(80)


def play(n=1, a="", b=""):
    keys[:] = a, b
    for _ in range(n):
        lib.retro_run()


def w(a):
    return ram[a] | ram[a + 1] << 8


def put(a, v):
    ram[a], ram[a + 1] = v & 255, v >> 8


def save():
    n = lib.retro_serialize_size()
    buf = c.create_string_buffer(n)
    assert lib.retro_serialize(buf, S(n))
    return buf


def load(buf):
    assert lib.retro_unserialize(buf, S(len(buf)))


def wait(predicate, limit):
    for _ in range(limit):
        if predicate():
            return
        play()
    raise AssertionError((w(0xA284), w(0xFF42), w(0xFF50)))


def scenario(title, n, k):
    load(title)
    if n == 2:
        play(4, "D")
        play(15)
    if k >= 0:
        play(4, "R")
        play(12)
    play(4, "S")
    play(270)
    for pause in (70, 20):
        play(3, "S", "S" if n == 2 else "")
        play(pause)
    if k < 0:
        play(70)
        for _ in range((-1 - k) % 4 if k >= -4 else 0):
            play(4, "R")
            play(18)
        play(3, "S")
    wait(lambda: w(0xA284) == 52, 400)
    if k >= 0:
        put(0xFF42, k)
    elif k < -4:
        put(0xA204, 4 * (-1 - k))
        put(0xA208, 15)
    wait(lambda: w(0xA284) == 56 and not w(0xFF50), 900)
    if k < 0:
        assert w(0xA204) == 4 * (-1 - k)
    else:
        assert w(0xFF40) == 0x4252 and w(0xFF42) == k
    # Snapshot between updates with no background decompression in flight.
    play(12)
    wait(lambda: ram[0xF705] == 1 and not w(0xF720), 500)
    assert ram[0xA201] == (1 << n) - 1
    for a in (0xA400, 0xA600)[:n]:
        put(a + 36, 999)
        put(a + 110, 16)
        put(a + 112, 16)
        put(a + 114, 0x300)
    if k == 30:
        # Firing starts Timeron's entrance. Synchronize after its graphics
        # job so the faster loader does not offset the boss by one update.
        for _ in range(140):
            play(1, "B", "B")
            if w(0xC9E4) == 8 and ram[0xF705] == 1:
                break
        assert w(0xC9E4) == 8 and not w(0xF720)
    return save()


def with_driver(state, boot):
    # A GX state includes Z80 RAM. Restore just the sample-end fix that
    # this build installed at boot, keeping the same live song and SFX.
    z80 = 16 + 65536
    assert state[:10] == boot[:10] == b"GENPLUS-GX"
    assert state[z80 + 0x156 : z80 + 0x15E] == bytes.fromhex("210040362b233600")
    assert boot[z80 + 0x156 : z80 + 0x159] == bytes.fromhex("c3281f")
    patched = c.create_string_buffer(state.raw, len(state))
    for offset, size in ((0x156, 3), (0x1F28, 20)):
        area = slice(z80 + offset, z80 + offset + size)
        patched[area] = boot[area]
    return patched


def bench(state, n, k, limit):
    load(state)
    first = w(0xA280)
    prev = before = w(0xFF32)
    frame = 0
    rest = {}
    cost = []
    for tick in range(3 * limit):
        btn = "RB" if k < 0 else "B"
        play(1, btn, btn if n == 2 else "")
        if w(0xFF44) or w(0xA284) != 56:
            break
        current = (w(0xA280) - first) & 65535
        if ram[0xF705] != 1 or current == frame:
            continue
        v = ram[0xFF31]
        late = w(0xFF32)
        if current == frame + 1:
            cost.append(((late - prev) & 65535) * 262 + ((v + (6 if v > 234 else 0)) - 224) % 262)
        frame, prev = current, late
        mem = bytes(ram)
        rest[frame] = tuple(
            zlib.crc32(mem[a:b])
            for a, b in ((0xA400, 0xA800), (0xBFC0, 0xE000), (0xE000, 0xE280), (0xE400, 0xE780))
        )
        if frame >= limit:
            break
    assert frame == limit, (n, k, frame)
    missed = (late - before) & 65535
    assert missed == tick + 1 - frame, (n, k, missed, tick, frame)
    return missed, round(statistics.mean(cost), 2), rest


def compare(a, b):
    frames = a.keys() & b.keys()
    assert len(frames) >= 0.95 * max(max(a), max(b))
    for i in sorted(frames):
        assert a[i] == b[i], ("state mismatch", i, a[i], b[i])
    return len(frames)


def validate_tables():
    # Verify both sine and cosine lookups in the final linked image.
    rom = fast.read_bytes()
    values = struct.unpack_from(">320h", baseline.read_bytes(), 0x2977C)
    table = b"".join(struct.pack(">320i", *(v * r * 4 for v in values)) for r in range(32))
    pos = rom.index(table, 0x104000)
    pointers = struct.pack(">32I", *(pos + r * 1280 for r in range(32)))
    assert pointers in rom[0x104000:pos]
    print("PASS 10240 signed offsets and 32 row pointers")


def collision_cases(path, count):
    """Run the actual 68000 shot routine with deterministic synthetic lists."""
    import random

    rng = random.Random(1203)
    rom = bytearray(path.read_bytes())
    # Disable interrupts, use a private stack and poll $FF0000. Load
    # D0-D7/A0-A6 from $FF0040, call $B532, dump D0-A7 to $FF0080
    # and clear the handshake. Only the temporary test ROM boots here.
    loop = bytes.fromhex(
        "46fc2700 4ff88000 4279ffff0000 4a79ffff0000 67f8 "
        "4cf97fffffff0040 4eb90000b532 48f9ffffffff0080 4279ffff0000 60da"
    )
    struct.pack_into(">I", rom, 4, 0x1FF000)
    assert rom[0x1FF000 : 0x1FF000 + len(loop)] == b"\xff" * len(loop)
    rom[0x1FF000 : 0x1FF000 + len(loop)] = loop
    load_rom(bytes(rom))
    play(2)
    for i in range(count):
        # Exercise both sides of each threshold, strict boundary contact,
        # pre-hit and disabled entities, and signed coordinate wrap.
        shots = (0, 1, 5, 6, 7, 10, 12, 22)[i % 8]
        enemies = (0, 1, 5, 6, 7, 10, 14, 24)[i // 8 % 8]
        put(0xF736, shots)
        put(0xF738, enemies)
        ram[64:124] = rng.randbytes(60)
        ram[0xBFC0:0xE000] = rng.randbytes(0x2040)
        center = rng.choice([0, 240, 32767, -32768])
        for n, base, table, edges in (
            (shots, 0xBFC0, 0xB8C0, 0x38),
            (enemies, 0xC800, 0xB980, 0x30),
        ):
            for j in range(n):
                a = base + j * 96
                put(table + 2 * j, a)
                put(a + 0x22, rng.choice([0, 0, 0, 0x4000, 0x2000, 0x0200, 4, 0x20, 0xC0]))
                put(a + 0x24, rng.choice([1, 5, 100, 65535]))
                put(a + 0x26, rng.randint(1, 10))
                x = center + rng.randint(-48, 48)
                y = rng.randint(-16, 16)
                if i // 64 % 4 == 1:
                    x, y = (16 if edges == 0x30 else 0), 0
                for off, v in enumerate((y, y + 16, x, x + 16)):
                    put(a + edges + off * 2, v & 65535)
        put(0, 1)
        play()
        assert w(0) == 0 and w(0xBE) == 0x8000, (path, i)
        yield bytes(ram[128:192]) + bytes(ram[0xBFC0:0xE000])
    lib.retro_unload_game()


def compare_collisions():
    count = 1024
    expected = list(collision_cases(baseline, count))
    for i, actual in enumerate(collision_cases(fast, count)):
        assert actual == expected[i], ("collision mismatch", i)
    print("PASS", count, "collision cases against Plus 1.2, including output registers")


# Player count, Boss Rush ID or negative campaign number, game updates
cases = {
    "Seven Force rematch": (2, 34, 1800),
    "Core Guard System": (2, 35, 1200),
    "Golden Silver": (2, 31, 1500),
    "Airship": (2, 6, 1200),
    "Timeron": (2, 30, 550),
    "Campaign stage 1": (2, -1, 900),
    "Campaign stage 3": (2, -3, 1200),
    "Campaign stage 5": (2, -5, 1000),
    "Campaign stage 6": (2, -6, 1200),
    "Solo Seven Force": (1, 34, 1800),
}
lib.retro_init()
results = {}
totals = []
weapon_totals = []
for idx, path in enumerate((baseline, port, fast)):
    print(path.name, flush=True)
    start(path)
    title = save()
    if not idx:
        states = {case: scenario(title, *case[:2]) for case in cases.values()}
    total = 0
    print("Scene                  Pads  Updates  Misses  Mean lines  Compared to baseline / port")
    for label, case in cases.items():
        state = with_driver(states[case], title) if idx else states[case]
        missed, mean, records = bench(state, *case)
        matches = [compare(results[i, case], records) for i in range(idx)]
        print(
            f"{label:22} {case[0]:4} {case[2]:8} {missed:7} {mean:11.2f}  ",
            " / ".join(map(str, matches)),
            flush=True,
        )
        results[idx, case] = records
        total += missed
    totals.append(total)
    # A separate sweep over both weapon slots, excluded from the main
    # total because the double-flame case overlaps the rematch test.
    rematch = states[cases["Seven Force rematch"]]
    if idx:
        rematch = with_driver(rematch, title)
    misses = 0
    for x in range(4, 17, 4):
        for y in range(0, 17, 4):
            load(rematch)
            for a in (0xA400, 0xA600):
                put(a + 110, x)
                put(a + 112, y)
                put(a + 114, 0x300 if y else 0x100)
            late, _, records = bench(save(), 2, 34, 420)
            misses += late
            for i in range(idx):
                compare(results[i, x, y], records)
            results[idx, x, y] = records
    weapon_totals.append(misses)
    lib.retro_unload_game()
validate_tables()
compare_collisions()
lib.retro_deinit()
tmp.cleanup()
print("Total updates per build", sum(v[2] for v in cases.values()))
print("Missed VBlanks in baseline, port and performance", *totals)
print("Separate weapon sweep, 20 loadouts x 420 updates", *weapon_totals)
print("PASS matching player, object, sprite and scroll CRCs at shared updates")
