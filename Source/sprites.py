"""Build character-specific transitions and firing loops from the USA cartridge.

The original $8f/$90 entries alias Free Shot. Keep each six-step timeline
but combine the Fixed Shot firing torso with that character's running legs.
Pieces are eight-byte Genesis sprite records. Tile words for dynamic loads
are stored in column order, prefixed by their length in bytes.
"""
from struct import pack, unpack

def install(src, rom):
    def place(addr, data, limit):
        end = addr + len(data)
        if end > limit or rom[addr:end] != b'\xff' * len(data):
            raise ValueError(f"Sprite allocation failed at {addr:x}")
        rom[addr:end] = data
        return end

    def piece(addr):
        flags, shape, bank, low, y, x = unpack('>HBBHbb', src[addr:addr+8])
        return (flags & 0x7800, shape, (bank << 16) | low, y, x)

    # These seven single-pose animations are complete Free Shot aliases.
    # Give Fixed Shot independent records. Keep the original frame duration,
    # loop, offsets, weapon and body parts. Match the 3x2-tile head to the
    # corresponding Fixed Shot pose. Only the cart uses the vehicle palette.
    addr = 0x654c8
    for pose in (0x65,0x74,0x75,0x76,0x77,0x78,0x79):
        slot = 0x16c72 + 8*pose + 4
        old = int.from_bytes(src[slot:slot+4],'big')
        if src[slot-4:slot] != src[slot:slot+4] or src[old:old+8].hex() != '00080008fffc0000':
            raise ValueError(f'Unexpected shared pose {pose:x}')
        end = old+8
        while end < old+80:
            end += 8
            if src[end-8]&128:
                break
        stream = bytearray(src[old:end])
        heads = 0
        for p in range(8,len(stream),8):
            ptr = int.from_bytes(stream[p+3:p+6],'big')
            fixed = {0xc6370:0xcd96a, 0xc67fc:0xcdd32}.get(ptr)
            if fixed:
                if stream[p+2]!=9 or src[ptr:ptr+2]!=src[fixed:fixed+2]:
                    raise ValueError('Mismatched head shape')
                stream[p+3:p+6] = fixed.to_bytes(3,'big')
                heads += 1
            if pose == 0x65:
                stream[p] |= 0x20
        if pose==0x77:
            # The airborne arm covers the headband if drawn first.
            arm, head = stream[16:24], stream[24:32]
            head[1], arm[1] = 2, 8
            stream[16:24], stream[24:32] = head, arm
        if heads!=1:
            raise ValueError(f'Unexpected head count in pose {pose:x}')
        rom[slot:slot+4] = pack('>I',addr)
        addr = place(addr,stream,0x65600)

    # Each entry is a running tile strip, the remaining boot/leg pieces,
    # and corrections in screen coordinates (right-facing, before mirroring).
    # The firing torso extends to y=1 plus its bob. Shape the pants under
    # the belt and carry the original stride into the unchanged boot pixels.
    # 1 = black, e/c/d/f = outline through highlight. Dots are transparent.
    # All six strips are shared by both firing angles.
    offsets = (-3,-3,-1,-3,-3,-5)
    hips = 0x635a0
    legs = []
    for step,(torso, feet, edits) in enumerate([
        (0xdb52c, (0xdb53c, 0xdb544), [
            (0,-4,'1eecccccee'),
            (1,-5,'eccccccceece'),
            (2,-6,'ecddffdcceecdcce'),
            (3,-8,'eccdfffdce1eeccdde'),
            (4,-9,'ecdffdcce..11eecce'),
            (5,-10,'ecdffdc...11111e'),
            (6,-11,'1ecdce.....1115'),
            (7,-13,'1111ee........1155'),
        ]),
        (0xdb55c, (0xdb56c, 0xdb574), [
            (1,-4,'1eecccccee'),
            (2,-5,'ecccccccece'),
        ]),
        (0xdb58c, (0xdb59c,), [
            (1,-4,'eecddffddce'),
        ]),
        (0xdb5b4, (0xdb5bc, 0xdb5c4), [
            (0,-4,'1eecccccee'),
            (1,-5,'ecccccccece'),
            (2,-6,'eecccccccddcce'),
            (3,-8,'eeccceeccdffddce'),
            (4,-8,'eccdcee11eccdce'),
            (5,-9,'eccddcce11551e'),
            (6,-10,'1ecdcce...1155'),
            (7,-12,'1111ece......115'),
        ]),
        (0xdb5dc, (0xdb5e4, 0xdb5ec), [
            (0,0,''),
            (1,-4,'1eecccccee'),
            (2,-5,'ecccccccece'),
        ]),
        (0xdb614, (0xdb61c,), [
            (0,-4,'ecccccccece'),
            (1,-4,'eecdfddecee'),
        ]),
    ]):
        flags, shape, ptr, y, x = piece(torso)
        w, h = (shape >> 2) + 1, (shape & 3) + 1
        y += (h-1)*8
        pixels = bytearray()
        for column in range(w):
            start = ptr + 2 + (column*h+h-1)*32
            pixels.extend(src[start:start+32])
        if step == 3:
            # The original strip only supplied two rows above the shin.
            # Let it cover the whole hip, leaving the shin visible below.
            y = 0
            x -= 1  # Make room for the back edge of the boot at x=-12.
        if flags & 0x1800 != 0x0800:
            raise ValueError('Unexpected leg orientation')
        left = x + offsets[step]
        for scan, first, ink in edits:
            if not (y <= scan < y+8 and left <= first <= first+len(ink) <= left+w*8):
                raise ValueError('Hip pixels outside strip')
            line = ('.'*(first-left)+ink).ljust(w*8,'.')
            # VDP flips this piece horizontally. Each tile holds eight
            # four-byte rows, high nibble first.
            line = bytes.fromhex(line[::-1].replace('.','0'))
            for col in range(w):
                pos = col*32+(scan-y)*4
                pixels[pos:pos+4] = line[4*col:4*col+4]
        row = [(flags, shape & 12, hips, y, x)]
        hips = place(hips, pack('>H',len(pixels))+pixels, 0x63800)
        row.extend(piece(addr) for addr in feet)
        legs.append(row)

    dest = 0x7fde0
    for slot, old, upper in [(0x170ee,0xd8240,0xd9fac),(0x170f6,0xd8334,0xd9f88)]:
        if src[slot:slot+4] != pack('>I',old):
            raise ValueError('Unexpected run-and-fire animation')
        # Preserve all dwell values and the original loop command.
        stream = bytearray(src[old:old+28])
        for step, lower in enumerate(legs):
            stream[step*4:step*4+2] = pack('>h',len(stream)-step*4)
            parts = []
            for addr in (upper,upper+16):
                flags, shape, ptr, y, x = piece(addr)
                parts.append((flags,shape,ptr,y+(0,1,-1,0,1,-1)[step],x))
            # Register the runner's hips with the firing torso at the belt.
            # Each boot moves with its thigh. The planted foot keeps its
            # native ground height. The final passing step has the largest
            # difference between the two poses.
            dx = offsets[step]
            parts.extend((f,s,p,y,x+dx) for f,s,p,y,x in lower)
            tile = 0
            for i,(flags,shape,ptr,y,x) in enumerate(parts):
                attr = flags | tile | (0x8000 if i+1==len(parts) else 0)
                stream.extend(pack('>HBBHbb',attr,shape,ptr>>16,ptr&65535,y,x))
                tile += (1+(shape>>2))*(1+(shape&3))
            if tile > 32:
                raise ValueError('Frame exceeds player pattern budget')
        rom[slot:slot+4] = pack('>I',dest)
        dest = place(dest,stream,0x80000)
