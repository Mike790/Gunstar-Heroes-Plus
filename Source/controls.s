| Gunstar Heroes USA, GNU as for 68000
| File offsets in ROM. Relative branches stay inside each patch.
| The original code has read directions, A/B/C and Start, leaving TH high
| after one rising edge. Preserve d0 for the existing button remapper.
.equ original_controls,0xffffff5c
.equ cfg,0x1fc
.equ held,0x1fe
.equ edge,0x1ff
.equ pads,0xffffFF38
.equ slot,0x18                 | a3 = $ff20 + port
.org 0x7fb10
poll:
        not.b d0
        moveq #0,d1
        moveq #64,d2
        move.b d1,(a2)
        nop
        nop
        nop
        move.b d2,(a2)
        nop
        nop
        nop
        move.b d1,(a2)
        nop
        nop
        nop
        move.b (a2),d3
        andi.b #15,d3
        move.b d2,(a2)
        nop
        nop
        nop
        move.b (a2),d1
        move.b #0,(a2)
        nop
        nop
        nop
        move.b (a2),d2
        move.b #64,(a2)
        tst.b d3
        bne.s absent
        andi.b #15,d2
        cmpi.b #15,d2
        bne.s absent
        not.b d1
        andi.b #15,d1
        ori.b #128,d1
        bra.s store
absent:
        moveq #0,d1
store:
        move.b slot(a3),d2
        move.b d1,slot(a3)
        eor.b d1,d2
        andi.b #15,d2
        and.b d2,d1
        move.b d1,slot+2(a3)
        eor.b d1,d2
        move.b d2,slot+4(a3)
        jmp 0x311e.l
.org 0x7fbb0
disconnect:
        clr.b (a1)
        clr.b 2(a1)
        move.b slot(a3),d1
        andi.b #15,d1
        move.b d1,slot+4(a3)
        clr.b slot+2(a3)
        clr.b slot(a3)
        jmp 0x30da.l

| Preserve original character (+ca) for animation, muzzle offsets,
| throws, voice and double jump. Only direct local controls use extras.
.org 0x7fbe0
input:
        move.w 0xca(a5),cfg(a5)
        clr.w held(a5)
        move.w 0x7a(a5),d0
        beq.s enabled
        jmp 0xf25e.l
enabled:
        | Keep character-specific cfg, native firing timing and no extras.
        tst.b original_controls.w
        bne.s original
        tst.w 0x74(a5)
        bne.s original
        lea pads.w,a0
        cmpa.w #0xa400,a5
        beq.s local
        cmpa.w #0xa600,a5
        bne.s original
        addq.l #1,a0
local:
        move.b (a0),d0
        bpl.s timing
        move.b d0,held(a5)
        move.b 2(a0),edge(a5)
        andi.w #8,d0
        lsr.w #1,d0
        move.w d0,cfg(a5)
timing:
| Apply the original startup/release delay to the NEXT weapon phase.
| Never edit an in-flight phase, countdown or angle on a MODE change.
        cmpi.w #0x3fc,(a5)     | the pilot has one common flight scheme
        beq.s original
        move.w cfg(a5),d0
        eori.w #4,d0
        move.w d0,0x9c(a5)
original:
        jmp 0xf21a.l

.org 0x7fc60
action:
        move.w 4(a5),d0
        tst.b held(a5)
        bpl.w dispatch
        cmpi.w #0x9c,d0
        bne.s check
        btst #1,held(a5)
        beq.w dispatch
        ori.b #0x30,0x69(a5)   | sustain native guard only in guard state
        bra.w dispatch
check:
        btst #7,0x22(a5)       | damage always wins
        bne.w dispatch
        cmpi.w #0x60,d0
        bne.s shortcuts
        tst.w cfg(a5)
        beq.s shortcuts
        move.w #8,d0
        move.w d0,4(a5)
        clr.l 0x18(a5)
shortcuts:
        btst #1,edge(a5)
        bne.s request
        btst #2,held(a5)       | X continues after recovery, including on landing
        beq.w dispatch
request:
        cmpi.w #4,d0
        blo.w dispatch
        cmpi.w #0x14,d0
        bls.s ground
        cmpi.w #0x60,d0
        beq.s ground
        cmpi.w #0x80,d0
        beq.s ground
        cmpi.w #0x84,d0
        beq.s ground
        cmpi.w #0x3c,d0        | hanging, with or without a gun
        beq.s hanging
        cmpi.w #0x40,d0
        beq.s hanging
        cmpi.w #0x18,d0
        blo.w dispatch
        cmpi.w #0x28,d0
        bhi.w dispatch
        tst.w 0x82(a5)
        bne.s dispatch
        bra.s aerial
hanging:
        tst.w 0x82(a5)
        beq.s dispatch
        btst #1,0x47(a5)
        bne.s dispatch
aerial:
        btst #1,held(a5)
        bne.s dispatch
        tst.b 0xaa(a5)         | original one aerial attack per jump
        bne.s dispatch
        bsr.s end_fire
        jmp 0x103ea.l
ground:
        tst.w 0x82(a5)
        beq.s dispatch
        btst #1,held(a5)
        beq.s punch
        cmpi.w #4,0x76(a5)
        bne.s dispatch
guard:
        bsr.s end_fire
        jmp 0x10280.l
punch:
        bsr.s end_fire
        jmp 0x10334.l
dispatch:
        asr.w #1,d0
        jmp 0xf724.l
end_fire:
| Same transient firing fields cleared by the original melee transition.
| Inventory at +6e/+70 and selection at +72 are never touched.
        clr.b 0x96(a5)
        clr.w 0x94(a5)
        rts

| The engine can finish a punch and reconsider input in one tick,
| without going through action again. Intercept the held-fire check
| after the native damage, guard and jump decisions. Never synthesize B.
.org 0x7fd5a
repeat_ground:
        btst #2,held(a5)       | held is zero for nonlocal and three-button inputs
        beq.s normal_ground
        btst #1,held(a5)
        beq.s punch
        cmpi.w #4,0x76(a5)     | Y takes priority only in valid guard states
        beq.s guard
normal_ground:
        btst #4,0x69(a5)
        jmp 0xfa36.l

| A jump at the end of recovery also checks for fire on that same tick.
| Retain the native +aa check so the air punch can only happen once.
.org 0x7fd7e
repeat_jump:
        btst #2,held(a5)       | held is cleared unless a local six-button pad is active
        beq.s normal_jump
        btst #1,held(a5)
        bne.s normal_jump
        jmp 0x10536.l
normal_jump:
        btst #4,0x69(a5)
        jmp 0x10516.l

| Mine-cart rail movement. Clear any velocity left by the previous
| Free Shot frame when locking aim, retaining the rail's own scroll.
.org 0x7fda0
horizontal:
        tst.w cfg(a5)
        beq.s slide_x
        tst.b original_controls.w
        bne.s locked_x
        clr.l 0x18(a5)
locked_x:
        rts
slide_x:
        jmp 0x15320.l
.org 0x7fdc0
vertical:
        tst.w cfg(a5)
        beq.s slide_y
        tst.b original_controls.w
        bne.s locked_y
        clr.l 0x1c(a5)
locked_y:
        rts
slide_y:
        jmp 0x15356.l
