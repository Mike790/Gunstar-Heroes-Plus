"""Link the upstream performance routines beside Plus without modifying the checkout."""

import hashlib
import importlib.util
import struct
import subprocess
import tempfile
from pathlib import Path

REV = "7488544f52234890603fa8d262e1657a9daba937"
DIGEST = "980ddd36b7d57794be7f4210b7ccee8014750666828671951915fc2e53791f64"
BANK = 0x104000
RAM = 0xFFFFFF80  # Plus occupies $FFFF38..65. VDP caches use $FFFF80..A4.


def install(rom, original, rush_size, args):
    root = args.performance.resolve()
    patch = root / "patch"
    files = [root / "tools/asm.py", patch / "defs.inc", *sorted(patch.glob("*.s"))]
    # Check both build helper and assembly before importing anything from the checkout.
    source = {f.name: f.read_bytes().replace(b"\r\n", b"\n") for f in files}
    digest = hashlib.sha256(b"".join(k.encode() + b"\0" + v for k, v in source.items()))
    if digest.hexdigest() != DIGEST:
        raise ValueError(f"Use satelliteoflove/gunstar-genesis-improvement at {REV}")
    if 0x100000 + rush_size > BANK:
        raise ValueError("Boss Rush overlaps performance code")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        # The upstream title banner replaces the same instruction as the Plus logo.
        del source["version.s"]
        source["defs.inc"] = source["defs.inc"].replace(b"0xffffff40", hex(RAM).encode())
        if not args.port_only:
            accelerate(source, original)
        for name, data in source.items():
            (tmp / name).write_bytes(data)
        spec = importlib.util.spec_from_file_location("perfasm", tmp / "asm.py")
        asm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(asm)
        asm.PATCH = asm.OUT = str(tmp)
        asm.NEW_CODE = BANK

        def tool(name, *params):
            binary = {"as": args.assembler, "ld": args.linker}[name]
            subprocess.run([binary, *params], check=True)

        asm.tool = tool
        pieces, _ = asm.assemble([str(p) for p in sorted(tmp.glob("*.s"))])
    end = 0
    for start, data, room in sorted(pieces):
        stop = start + len(data)
        if start < end or stop > len(rom) or (room and stop > len(original)):
            raise ValueError(f"Invalid performance section at {start:06x}")
        expected = original[start:stop] if room else b"\xff" * len(data)
        if rom[start:stop] != expected:
            raise ValueError(f"Performance section overlaps Plus at {start:06x}")
        rom[start:stop] = data
        end = stop
    if end <= BANK:
        raise ValueError("Missing linked performance code")
    return end


def accelerate(source, original):
    """Specialize hot paths without changing the game's update order."""

    def replace(name, old, new):
        old = old.encode()
        if source[name].count(old) != 1:
            raise ValueError(f"Unexpected instruction sequence in {name}")
        source[name] = source[name].replace(old, new.encode())

    # The chain uses even byte offsets 0..510. The cosine data is the same
    # table with a 64-word offset. Generate exact signed products, including
    # the two-bit shift, from the input cartridge. No floating point.
    trig = struct.unpack_from(">320h", original, 0x2977C)
    rows = []
    for radius in range(32):
        row = ",".join(str(v * radius * 4) for v in trig)
        rows.append(f"radius_{radius}: .long {row}")
    pointers = ",".join(f"radius_{i}" for i in range(len(rows)))
    # A0 is overwritten with the parent address at the join. Leave D4
    # and the original table pointers intact. Fall back outside the cache.
    replace(
        "chain.s",
        "move.w\t(a2,d0.w),d0",
        """cmpi.w #31,d4
    bhi.s multiply
    add.w d4,d4
    add.w d4,d4
    movea.l products(pc,d4.w),a0
    lsr.w #2,d4
    add.w d0,d0
    addi.w #128,d1
    add.w d1,d1
    move.l (a0,d0.w),d0
    move.l (a0,d1.w),d1
    bra.s positioned
multiply:
    move.w (a2,d0.w),d0""",
    )
    replace("chain.s", "movea.w\t0x4a(a5),a0", "positioned: movea.w 0x4a(a5),a0")
    source["chain.s"] += (
        f'\nproducts: .long {pointers}\n.section .rodata,"a"\n' + "\n".join(rows) + "\n"
    ).encode()

    # Pure shot roles fill just the second box and only list A0. Avoid
    # two masks and the indirect jump for each active flame segment.
    replace(
        "collide.s",
        "move.w\t0x14(a5),d3",
        """move.w 0x14(a5),d3
    cmpi.b #0x40,d0
    bne.s other_roles
    move.w a5,(a0)+
    bra.w second_edges
other_roles:""",
    )
    # Test all three enemy exclusion bits together. D7's low word must
    # survive excluded enemies, so save it before the combined test.
    replace(
        "pairs.s",
        """btst\t#5,0x22(a4)
\tbne.s\t8f
\tbtst\t#1,0x22(a4)
\tbne.s\t8f
\tbtst\t#2,0x23(a4)
\tbne.s\t8f""",
        """move.w d7,-(sp)
    move.w 0x22(a4),d7
    andi.w #0x2204,d7
    beq.s eligible
    move.w (sp)+,d7
    bra.s 8f
eligible:
    addq.l #2,sp""",
    )

    add_bounds_check(source, replace)


def add_bounds_check(source, replace):
    # On crowded screens, reject enemies outside the combined horizontal
    # extent of every shot. Keep the original ordered loop for all others.
    # Both counters have already been decremented. Use the bounds only
    # with at least six entries on each list. The hit path never changes
    # shot edges. Strict signed comparisons preserve edge contact.
    original_loop = source["pairs.s"].split(b"| For each enemy", 1)[1]
    original_loop = original_loop[original_loop.index(b"1:") :]
    replace(
        "pairs.s",
        "| For each enemy",
        """cmpi.w #5,d6
    blo.s direct_pairs
    cmpi.w #5,d7
    bhs.w wide_pairs
direct_pairs:
| For each enemy""",
    )
    bounds = b"""
wide_pairs:
    movem.l d0-d1/a1/a5,-(sp)
    movea.l a2,a1
    movea.w (a1)+,a5
    movem.w 0x3c(a5),d0-d1
    subq.w #1,d7
bounds:
    movea.w (a1)+,a5
    cmp.w 0x3c(a5),d0
    ble.s keep_min
    move.w 0x3c(a5),d0
keep_min:
    cmp.w 0x3e(a5),d1
    bge.s keep_max
    move.w 0x3e(a5),d1
keep_max:
    dbra d7,bounds
    move.w d5,d7
    | Keep the bounds and the end pointers a complete miss would leave.
    | Restore the incoming registers for the all-enemies-excluded case.
    lea -12(sp),sp
    movem.w d0-d1,(sp)
    movem.l a1/a5,4(sp)
    movem.l 12(sp),d0-d1/a1/a5
"""
    # Reuse the pinned hit logic verbatim with local labels renamed.
    loop = original_loop.replace(b"eligible", b"check_span").replace(b"hit", b"wide_hit")
    loop = loop.replace(
        b"| each shot:",
        b"""cmp.w 2(sp),d2
    bgt.s outside
    cmp.w (sp),d3
    blt.s outside
| each shot:""",
    )
    loop = loop.replace(
        b"9:\trts",
        b"""9:  lea 28(sp),sp
    rts
outside:
    movem.l 4(sp),a1/a5
    move.w #-1,d7
    bra.s 8b""",
    )
    source["pairs.s"] += bounds + loop
