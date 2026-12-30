"""Build from the unmodified USA cartridge dump. Python 3.9+ and GNU m68k binutils."""
from pathlib import Path
import argparse, hashlib, subprocess, tempfile, struct
BASE = "f177810ce614be21c1a9214c0ca4d8f8d357b04a497c02fae185e4b2f97b6b87"
here = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('rom', type=Path)
p.add_argument('--assembler', default='m68k-elf-as')
p.add_argument('--objcopy', default='m68k-elf-objcopy')
p.add_argument('--out', type=Path, default=here.parent)
p.add_argument('--performance', type=Path, default=here.parent/'upstream', help='Pinned Genesis Improvement source checkout')
p.add_argument('--port-only', action='store_true', help='Omit additional Plus speedups for comparison')
p.add_argument('--linker', default='m68k-elf-ld')
p.add_argument('--cpu', action='store_true', help=argparse.SUPPRESS)  # Old build commands still work.
args = p.parse_args()
label = '1.4 Port' if args.port_only else '1.4'
import performance
if not args.performance.is_dir():
    p.error('Missing upstream checkout. Follow README.md or specify --performance PATH.')
rush_flags = ['--defsym', f'perf_scroll_ptr={performance.RAM + 32}']
src = args.rom.read_bytes()
if hashlib.sha256(src).hexdigest() != BASE:
    raise SystemExit("Wrong ROM. Use the headerless USA dump matching the SHA-256 in README.")
with tempfile.TemporaryDirectory() as tmp:
    obj, raw = Path(tmp)/'controls.o', Path(tmp)/'controls.bin'
    subprocess.run([args.assembler, '-m68000', '--register-prefix-optional', '-o', obj, here/'controls.s'], check=True)
    subprocess.run([args.objcopy, '-O', 'binary', obj, raw], check=True)
    code = raw.read_bytes()
    rushobj = Path(tmp)/'rush.o'
    subprocess.run([args.assembler,'-m68000','--register-prefix-optional',*rush_flags,'-o',rushobj,here/'rush.s'],check=True)
    subprocess.run([args.objcopy,'-O','binary',rushobj,raw],check=True)
    rush = raw.read_bytes()
    subprocess.run([args.assembler,'-m68000','--register-prefix-optional','-o',obj,here/'cpu.s'],check=True)
    subprocess.run([args.objcopy,'-O','binary',obj,raw],check=True)
    cpu = raw.read_bytes()
rom = bytearray(src)
def patch(a,old,new):
    before,after = bytes.fromhex(old),bytes.fromhex(new)
    if len(before)!=len(after) or rom[a:a+len(before)]!=before:
        raise ValueError(f"Bad hook at {a:06x}")
    rom[a:a+len(before)] = after
start = 0x7fb10
if not start < len(code) <= 0x80000 or any(x != 255 for x in src[start:len(code)]):
    raise ValueError("Code must fit in the original padding")
rom[start:len(code)] = code[start:]
patch(0x191,'20','36')  # J6
patch(0x3102,'460061000018','4eb90007fb10')
patch(0x30d4,'421142290002','4ef90007fbb0')
patch(0xf212,'302d007a66000046','4ef90007fbe04e71')
patch(0xf71e,'302d0004e240','4ef90007fc60')
# Same-tick input checks reached internally from recovery and jump start.
patch(0xfa30,'082d00040069','4ef90007fd5a')
patch(0x10510,'082d00040069','4ef90007fd7e')
# Standard, mine cart and space controls. Leave identity reads alone.
for a in (0xfabc,0xfdcc,0x12ec0,0x1308e,0x13494,0x13662,0x16514,0x165c8):
    patch(a,'4a6d00ca','4a6d01fc')
for a,disp in [(0x1481e,'0af8'),(0x14ae6,'0830'),(0x14d92,'05ba'),(0x1506e,'02de')]:
    fn='7fda0' if a<0x14d92 else '7fdc0'
    patch(a,'4a6d00ca660000066100'+disp,'4eb9000'+fn+'60044e714e71')
import sprites
sprites.install(src, rom)
# Boss Rush starts at the beginning of the second megabyte.
patch(0x1a4,'000fffff','001fffff')
if not 0<len(rush)<0x100000:
    raise ValueError('Boss Rush exceeds bank')
rom.extend(rush.ljust(0x100000,b'\xff'))
def hook(addr,old,offset,jump=False):
    op = '4ef9' if jump else '4eb9'
    patch(addr,old,op+f'{0x100000+offset:08x}'+'4e71'*((len(old)-12)//4))
hook(0xc62,'4a006b000012',0x3400,True)
hook(0x4b83e,'31fc002880c2',0x3480,True)
hook(0x40ed2,'103c00bb4ef900003196',0x34c0,True)
hook(0x15854,'3b7c00200092',0x2400)
hook(0x1b8f0,'41f8a100303c0140',0x2500,True)
hook(0x38fde,'4eba05ae4e71',0x2900)
hook(0xc4bc,'2b7000000054',0x2b00)
hook(0x23666,'31fc0018f74a',0x2c00,True)
hook(0x1b5ea,'31fc0004f74a',0)
hook(0x1b710,'6100021061000112',0x100)
hook(0x1b748,'0c780004a28a',0x200)
hook(0x1e41e,'31fc0028a284',0x300,True)
hook(0x1f508,'4eb900003900',0x400)
hook(0x1f5fa,'4eb90000391c',0x800)
hook(0x200ac,'103c00f94eb900003196',0xc00,True)
for addr in (0x39b0,0x3aaa,0x6bb4,0x6fd0,0x70cc,0x5850,0x78c4,0x85ca):
    hook(addr,'4eb90000a692',0xd00)
hook(0x40b2e,'610005146100051e',0x1100,True)
hook(0x41038,'3b7c00000004',0x1200,True)
patch(0xd1a,'0001f566','00101400')
for addr in (0x26eb6,0x3e840,0x5f89a):
    hook(addr,'31fc002c80c2',0x1800)
hook(0xa692,'4ebaf2184ebaf0d4',0x1c00,True)
hook(0x4111a,'610002d86100000a',0x1d00,True)
# Config uses independent cursors for the two controllers. Add a
# shared fourth row and keep the existing three remapping handlers.
patch(0x1c5fe,'0008','000c')
hook(0x1c63a,'59426700006c',0x2200,True)
hook(0x1c34e,'6100027a61000648',0x2240)
hook(0x1ca6c,'6100000a6100003a',0x22a0,True)
end=performance.install(rom,src,len(rush),args)
cpu_start = 0x120000
if end > cpu_start or cpu_start + len(cpu) > len(rom):
    raise ValueError("CPU code overlaps other modules or exceeds cartridge")
end = cpu_start + len(cpu)
rom[cpu_start:end] = cpu
patch(0xc0c,'6100002861000076','4eb9001200004e71')
patch(0xf224,'0000f24c','00120200')
patch(0x1f616,'4eb90000a82a','4eb900120300')
patch(0x1b5ea,'4eb900100000','4eb900120400')
for cursor in (0x1b856,0x1b8ac):
    patch(cursor,'0c780d0dff06','4eb9001204a0')
patch(0xa840,'1b78f70700691b78f709006a1b78f70b006b','4ef900120440'+'4e71'*6)
def checksum(data):
    return sum(t[0] for t in struct.iter_unpack('>H',data[512:])) & 65535
rom[398:400]=checksum(rom).to_bytes(2,'big')
ips=bytearray(b'PATCH')
i=0
while i<len(src):
    if src[i]==rom[i]:
        i+=1
        continue
    start=i
    while i<len(src) and src[i]!=rom[i] and i-start<65535:
        i+=1
    ips+=start.to_bytes(3,'big')+(i-start).to_bytes(2,'big')+rom[start:i]
while i<end:
    n=min(end-i,65535)
    ips+=i.to_bytes(3,'big')+n.to_bytes(2,'big')+rom[i:i+n]
    i+=n
while i<len(rom):
    n=min(len(rom)-i,65535)
    ips+=struct.pack('>IHHB',i,0, n,255)[1:]
    i+=n
ips+=b'EOF'
args.out.mkdir(exist_ok=True,parents=True)
for ext,buf in [('md',rom),('ips',ips)]:
    path=args.out/('Gunstar Heroes Plus '+label+'.'+ext)
    if path.resolve()==args.rom.resolve():
        raise ValueError('Choose a different output path')
    path.write_bytes(buf)
    print(path.name,hashlib.sha256(buf).hexdigest())
