| CPU input extension at $120000. No player physics, damage, weapons or
| stage state are written here. $FFB0..CF follow the display cache.
.equ cpu1,0xffffffb0
.equ cpu2,0xffffffb1
.equ join2,0xffffffb2
.equ lost2,0xffffffb4
.equ flags,0xfffff705
.equ players,0xffffa200
.equ mode,0xffffa284
.equ p1,0xffffa400
.equ p2,0xffffa600
.equ z1,0xffffff3a
.equ z2,0xffffff3b
.equ rush,0xffffff40
.equ round,0xffffff42
.equ mem1,0xffffffb8
.equ mem2,0xffffffc4
.equ classic,0xffffff5c
.equ button,0
.equ next,1
.equ last_x,2
.equ clock,4
.equ last_aim,6
.equ jump_time,7
.equ target_y,8
.equ target_x,10
.equ right,8
.equ left,4
.equ down,2
.equ up,1
.equ shoot,16
.equ jump,32

| Check the real pads once per game update. Preserve both Start buttons
| and the native pause latch, including Plus's transition lockout.
.org 0
poll:
        jsr 0xc36.l
        bsr.w check_partner
        move.w z1.w,d0
        andi.w #0x0101,d0
        bne.s pressed
        tst.b cpu2.w
        beq.w finished
        cmpi.w #0x20,mode.w
        beq.w choose
finished:
        jmp 0xc88.l
pressed:
        cmpi.w #0x20,mode.w
        beq.w select_cpu
        cmpi.w #0x38,mode.w
        bne.w finished
        btst #6,flags.w
        beq.w finished
        cmpi.w #0x4252,rush.w
        bne.s valid
        tst.w 0xffffff44.w
        bne.w finished
        tst.w 0xffffff50.w
        bne.w finished
        cmpi.w #0x260,0xffffc980.w
        beq.w finished
valid:
        tst.b flags.w
        bmi.s partner
        | Start + Z on the resume tick still belongs to the pause menu.
        tst.b 0xfffff708.w
        bmi.s partner
        btst #8,d0
        beq.s other
        btst #0,players.w
        beq.s other
        eori.b #1,cpu1.w
        clr.l mem1.w
        clr.l mem1+4.w
        clr.l mem1+8.w
other:
        tst.b lost2.w
        bne.w finished
        btst #0,d0
        beq.w finished
partner:
        | Only an explicit P1 Z edge while paused can spend vitality
        | after a CPU partner is lost. No re-entry on a held button.
        tst.b lost2.w
        beq.s available
        btst #8,d0
        beq.w finished
available:
        btst #1,players.w
        beq.s toggle
        tst.w p2+0x24.w
        ble.w finished
toggle:
        bsr.s flip2
        clr.b join2.w
        btst #1,players.w
        bne.w finished
        tst.b cpu2.w
        beq.w finished
        | A new partner enters through the native join selection. Only
        | request this on an explicit toggle, never automatically on death.
        cmpi.w #2,p1+0x24.w
        blt.s cancel
        tst.w p2+0xc0.w
        bmi.s cancel
        move.b #1,join2.w
        bra.w finished
cancel:
        clr.b cpu2.w
        bra.w finished
flip2:
        eori.b #1,cpu2.w
        clr.l mem2.w
        clr.l mem2+4.w
        clr.l mem2+8.w
        rts
select_cpu:
        cmpi.b #3,players.w
        bne.w finished
        bsr.s flip2
choose:
        | In two-player select, Z delegates the other side. Pulse Start
        | through both confirmation steps even with port 2 disconnected.
        tst.b cpu2.w
        beq.w finished
        cmpi.b #3,players.w
        bne.w finished
        move.w 0xffffa280.w,d0
        andi.w #7,d0
        bne.w finished
        ori.b #0x80,0xfffff707.w
        ori.b #0x80,0xfffff709.w
        bra.w finished

| Only the normal local input dispatch slot points here. Scripted actions,
| replays and input lockouts continue through the game's own handlers.
.org 0x200
local_input:
        tst.w cpu1.w
        beq.s manual
        cmpi.w #0x38,mode.w
        bne.s manual
        cmpa.w #0xa400,a5
        bne.s second
        tst.b cpu1.w
        beq.s manual
        movem.l d3-d7/a1-a4,-(sp)
        lea mem1.w,a3
        lea p2.w,a4
        bra.s automatic
second:
        cmpa.w #0xa600,a5
        bne.s manual
        tst.b cpu2.w
        beq.s manual
        movem.l d3-d7/a1-a4,-(sp)
        lea mem2.w,a3
        lea p1.w,a4
        bra.s automatic
manual:
        jmp 0xf24c.l
automatic:
        move.w 0xca(a5),0x1fc(a5)
        tst.b classic.w
        beq.s enhanced
        clr.w 0x1fe(a5)
        bra.s configured
enhanced:
        clr.w 0x1fc(a5)
        cmpi.w #0x3fc,(a5)
        beq.s configured
        move.w #4,0x9c(a5)
configured:
        tst.b flags.w
        bmi.s freeze
        subq.b #1,next(a3)
        bgt.s apply
        move.b #4,next(a3)
        bsr.w think
        move.b d0,button(a3)
apply:
        move.b button(a3),d0
        | Bit 7 in the cached decision requests Enhanced Mode. Never
        | synthesize a Start press or override Original control settings.
        tst.b classic.w
        bne.s no_mode
        move.b 0x1fe(a5),d1
        move.w #0x8000,0x1fe(a5)
        bclr #7,d0
        beq.s buttons
        move.w #4,0x1fc(a5)
        clr.w 0x9c(a5)
        bset #3,0x1fe(a5)
        btst #3,d1
        bne.s buttons
        bset #3,0x1ff(a5)
        bra.s buttons
no_mode:
        bclr #7,d0
buttons:
        move.b 0x69(a5),d1
        move.b d1,d2
        eor.b d0,d2
        move.b d0,0x69(a5)
        and.b d2,d0
        and.b d2,d1
        move.b d0,0x6a(a5)
        move.b d1,0x6b(a5)
        movem.l (sp)+,d3-d7/a1-a4
        rts
freeze:
        clr.b 0x6a(a5)
        clr.b 0x6b(a5)
        clr.b next(a3)
        movem.l (sp)+,d3-d7/a1-a4
        rts

| Place a label in the blank HUD row directly above the portrait.
.org 0x300
cpu_status:
        jsr 0xa82a.l
        tst.w cpu1.w
        bne.s refresh
        tst.b 0xffffffb3.w
        beq.s clean
refresh:
        move.b #1,0xffffffb3.w
        tst.w cpu1.w
        bne.s write
        clr.b 0xffffffb3.w
write:
        lea 0xffffb202.w,a0
        tst.b cpu1.w
        bsr.s label
        lea 0xffffb22a.w,a0
        tst.b cpu2.w
label:
        beq.s erase
        cmpi.l #0x87c187ce,(a0)
        beq.s clean
        move.l #0x87c187ce,(a0)
        move.w #0x87d3,4(a0)
        bra.s dirty
erase:
        move.w (a0),d0
        andi.w #0x7ff,d0
        cmpi.w #0x7c1,d0
        bne.s clean
        move.l #0xe7ebe7eb,(a0)
        move.w #0xe7eb,4(a0)
dirty:
        ori.b #0x20,p1+0x81.w
clean:
        rts

.org 0x400
reset:
        clr.b lost2.w
        clr.l cpu1.w
        jmp 0x100000.l
.org 0x440
joining:
        move.b 0xfffff707.w,0x69(a5)
        move.b 0xfffff709.w,0x6a(a5)
        move.b 0xfffff70b.w,0x6b(a5)
        tst.b lost2.w
        beq.s request
        | The second pad's Start must not bypass a CPU knockout.
        andi.b #0x7f,0x6a(a5)
request:
        tst.b join2.w
        beq.s normal
        cmpi.w #0x38,mode.w
        bne.s normal
        tst.b flags.w
        bmi.s normal
        | A returning player skips the character and weapon prompts.
        | Keep pulsing only while the explicit join is still pending.
        tst.w p2+0xc0.w
        bmi.s abort_join
        cmpi.w #2,p1+0x24.w
        blt.s abort_join
        move.b #0x80,0x69(a5)
        move.b #0x80,0x6a(a5)
normal:
        jmp 0xa852.l
abort_join:
        clr.b join2.w
        clr.b cpu2.w
        bra.s normal

| The title's up/down handlers normally skip both two-player choices
| with an empty port. A six-button P1 can instead delegate P2 with Z.
.org 0x4a0
two_players:
        btst #7,0xffffff38.w
        beq.s physical
        cmpi.b #0x0d,0xffffff06.w
        rts
physical:
        cmpi.w #0x0d0d,0xffffff06.w
        rts

.org 0x4c0
check_partner:
        cmpi.w #0x38,mode.w
        bne.s checked
        btst #1,players.w
        beq.s absent
        clr.b join2.w
        clr.b lost2.w
        rts
absent:
        tst.b join2.w
        bne.s checked
        tst.b cpu2.w
        beq.s checked
        move.b #1,lost2.w
        clr.b cpu2.w
checked:
        rts

.org 0x500
think:
        addq.w #1,clock(a3)
        move.w 0x10(a5),d6
        move.w 0x14(a5),d7
        suba.l a2,a2
        move.w #0x300,d5
        move.w 0xfffff738.w,d4
        beq.s targets_done
        cmpi.w #96,d4
        bhi.s targets_done
        subq.w #1,d4
        lea 0xffffb980.w,a0
target:
        movea.w (a0)+,a1
        | Prioritize the nearest valid shootable box in screen space.
        move.w 0x34(a1),d1
        add.w 0x36(a1),d1
        asr.w #1,d1
        sub.w d6,d1
        move.w 0x30(a1),d2
        add.w 0x32(a1),d2
        asr.w #1,d2
        sub.w d7,d2
        move.w d1,d3
        bpl.s abs_y
        neg.w d3
abs_y:
        move.w d2,d0
        bpl.s distance
        neg.w d0
distance:
        add.w d0,d3
        cmp.w d5,d3
        bhs.s farther
        move.w d3,d5
        movea.l a1,a2
        move.w d1,target_x(a3)
        move.w d2,target_y(a3)
farther:
        dbra d4,target
targets_done:
        move.w target_x(a3),d1
        move.w target_y(a3),d2
        cmpi.w #0x3fc,(a5)
        beq.w ship
        cmpi.w #0x540,(a5)
        beq.w ship
        cmpi.w #0x3ec,(a5)
        beq.w mine
        cmpi.w #0x3f0,(a5)
        beq.w mine
        cmpi.w #0x3c,4(a5)
        beq.w pull_up
        cmpi.w #0x40,4(a5)
        beq.w pull_up
        cmpi.w #8,0xffffa204.w
        bne.s walk
        cmpi.w #8,0xffffa950.w
        blo.w climb
walk:
        | Boss bodies are the target even when a foot or segment is closer.
        tst.w 0xffffa204.w
        bne.s ordinary
        cmpi.w #0x130,0xffffc980.w
        beq.w roader
        cmpi.w #0x10,0x6e(a5)
        beq.s ordinary
        cmpi.w #0x20,0xffffc980.w
        beq.w plant
        cmpi.w #0x18,0xffffc980.w
        beq.w plant
        cmpi.w #0x14,0xffffa950.w
        bne.s ordinary
        cmpi.w #0x1f8,0xffffa800.w
        bne.s ordinary
        | Keep the guns level while the second soldier rushes in.
        moveq #right+shoot,d0
        cmpi.w #170,d6
        blo.s let_fire
        bset #7,d0
let_fire:
        rts
ordinary:
        moveq #0,d0
        move.w 0x10(a4),d3
        sub.w d6,d3
        tst.w (a4)
        beq.s solo
        tst.w 0x24(a4)
        ble.s solo
        tst.b cpu1.w
        beq.s follow
        tst.b cpu2.w
        beq.s follow
        cmpa.w #0xa400,a5
        beq.s solo
follow:
        cmpi.w #58,d3
        bgt.s catch_right
        cmpi.w #-58,d3
        blt.s catch_left
        cmpa.w #0,a2
        bne.w attack
        cmpi.w #30,d3
        bgt.s catch_right
        cmpi.w #-30,d3
        blt.s catch_left
        bra.w travel
catch_right:
        moveq #right,d0
        bra.s close_gap
catch_left:
        moveq #left,d0
close_gap:
        | Sprint to catch up with a running human. Otherwise cover them.
        move.b 0x69(a4),d4
        and.b d0,d4
        bne.w footing
        bra.w travel
solo:
        | A leader should keep advancing during scrolling sections.
        | Leave locked arenas and close attackers to normal targeting.
        tst.b 0xffffa958.w
        bmi.s fight
        cmpi.w #64,d5
        blo.s fight
        move.w clock(a3),d4
        andi.w #31,d4
        cmpi.w #12,d4
        blo.s fight
        moveq #right,d0
        bra.w travel
fight:
        cmpa.w #0,a2
        bne.w attack
        tst.b 0xffffa958.w
        bmi.s travel
        moveq #right,d0
travel:
        ori.b #shoot,d0
        bra.w footing
attack:
        moveq #shoot,d0
        move.w d1,d3
        bpl.s facing
        neg.w d3
facing:
        moveq #right,d4
        tst.w d1
        bpl.s vertical
        moveq #left,d4
vertical:
        | Close distance with Free Shot. Plant the gun to cover targets
        | already in range without running through them.
        tst.b classic.w
        bne.s approaching
        cmpi.w #0x10,0x6e(a5)
        beq.s approaching
        | Direct shots reach farther than the tracking weapon. Fire
        | needs to run into close range before committing to a stance.
        move.w #230,d0
        cmpi.w #4,0x6e(a5)
        beq.s in_range
        move.w #188,d0
        cmpi.w #8,0x6e(a5)
        beq.s in_range
        move.w #165,d0
in_range:
        cmp.w d0,d5
        bhi.s approaching
        cmpi.w #48,d5
        blo.s approaching
        move.w d5,-(sp)
        bsr.w sight
        move.w (sp)+,d5
        bra.w dodge
approaching:
        moveq #shoot,d0
        cmpi.w #-35,d2
        bgt.s level
        ori.b #up,d0
        cmpi.w #20,d3
        blt.s footing
        bra.s point
level:
        | Hold position when already facing a close target. Turn only
        | when necessary so Free Shot does not run through the enemy.
        cmpi.w #64,d3
        bgt.s point
        tst.b 0x72(a5)
        beq.s point
        btst #3,0xe(a5)
        beq.s was_right
        tst.w d1
        bmi.s footing
        bra.s point
was_right:
        tst.w d1
        bpl.s footing
point:
        or.b d4,d0
footing:
        | Fixed Shot users must release fire to move on the ground.
        tst.w 0x1fc(a5)
        beq.s dodge
        move.b d0,d4
        andi.b #12,d4
        beq.s dodge
        cmpa.w #0,a2
        beq.s release
        cmpi.w #124,d5
        ble.s dodge
        btst #1,clock+1(a3)
        beq.s dodge
release:
        andi.b #12,d0
dodge:
        tst.b jump_time(a3)
        beq.s jump_check
        subq.b #1,jump_time(a3)
        bra.w remember
jump_check:
        | Mirror a teammate climbing, clear a blocked path, and vault
        | incoming threats. Launch only from a grounded state.
        move.w 4(a5),d4
        cmpi.w #0x14,d4
        ble.s grounded
        cmpi.w #0x60,d4
        bne.w remember
grounded:
        tst.w (a4)
        beq.s obstacle
        move.w 0x14(a4),d4
        addi.w #36,d4
        cmp.w d7,d4
        blt.w leap
        btst #5,0x69(a4)
        bne.w leap
obstacle:
        tst.b 0x72(a5)
        beq.s projectiles
        cmpi.w #46,d5
        blt.w leap
        move.w d0,d4
        andi.w #12,d4
        beq.s projectiles
        btst #7,d0
        bne.s projectiles
        cmp.w last_x(a3),d6
        beq.s leap
        move.w d0,-(sp)
        move.w d6,d0
        addi.w #20,d0
        cmpi.w #right,d4
        beq.s ahead
        subi.w #40,d0
ahead:
        move.w d7,d1
        addi.w #12,d1
        jsr 0xba4c.l
        move.w (sp)+,d0
        tst.w d2
        beq.s leap
projectiles:
        move.w 0xfffff73a.w,d4
        beq.w remember
        cmpi.w #96,d4
        bhi.s remember
        subq.w #1,d4
        lea 0xffffba40.w,a0
danger:
        movea.w (a0)+,a1
        move.w 0x3c(a1),d1
        sub.w d6,d1
        addi.w #44,d1
        cmpi.w #98,d1
        bhi.s clear
        move.w 0x38(a1),d1
        sub.w d7,d1
        addi.w #36,d1
        cmpi.w #48,d1
        bls.s leap
clear:
        dbra d4,danger
        bra.w remember
leap:
        ori.b #jump,d0
        move.b #10,jump_time(a3)
remember:
        move.w d6,last_x(a3)
        rts

pull_up:
        | A hanging gunner needs a fresh jump edge to climb through.
        moveq #up,d0
        btst #5,0x69(a5)
        bne.s climbing_out
        ori.b #jump,d0
climbing_out:
        rts

climb:
        | The first platform of stage 3 is short. Wait for a higher
        | platform to scroll down, then jump upward before the old one
        | falls out of view. Avoid running off its open right edge.
        moveq #shoot+up,d0
        cmpi.w #0xac,d6
        bge.s inside
        moveq #right+shoot,d0
inside:
        cmpi.w #0xc4,d6
        ble.s climbing
        moveq #left+shoot,d0
climbing:
        cmpi.w #0x110,d7
        blo.s climb_done
        cmpi.w #0x14,4(a5)
        bls.s climb_jump
        cmpi.w #0x60,4(a5)
        bne.s climb_done
climb_jump:
        ori.b #jump,d0
climb_done:
        rts

direction:
        moveq #0,d0
        cmpi.w #14,d1
        ble.s west
        moveq #right,d0
        bra.s elevation
west:
        cmpi.w #-14,d1
        bge.s elevation
        moveq #left,d0
elevation:
        cmpi.w #-24,d2
        bge.s lower
        ori.b #up,d0
        rts
lower:
        cmpi.w #24,d2
        ble.s flat
        ori.b #down,d0
flat:
        rts
ship:
        | The fighter turns while fire is released, then strafes.
        cmpi.w #0x28,0xffffa950.w
        beq.w gun
        cmpa.w #0,a2
        beq.s forward
        bsr.s direction
        bra.s aim
forward:
        moveq #right,d0
aim:
        tst.b d0
        beq.s strafe
        cmp.b last_aim(a3),d0
        beq.s strafe
        move.b d0,last_aim(a3)
        rts
strafe:
        moveq #shoot,d0
        cmpi.w #0x108,d6
        ble.s rise
        ori.b #left,d0
rise:
        cmpi.w #0xb0,d6
        bge.s weave
        ori.b #right,d0
weave:
        btst #3,clock+1(a3)
        beq.s ascend
        cmpi.w #0x130,d7
        bge.s flat
        ori.b #down,d0
        rts
ascend:
        cmpi.w #0xb0,d7
        ble.s flat
        ori.b #up,d0
        rts
gun:
        | The 1000mm Gun is to the left. Keep the ship out of the
        | gun barrel while sweeping the vertical span of the launchers.
        cmpi.b #left,last_aim(a3)
        beq.s gun_ready
        move.b #left,last_aim(a3)
        moveq #left,d0
        rts
gun_ready:
        moveq #shoot,d0
        cmpi.w #0x179,d6
        bge.s gun_high
        ori.b #right,d0
gun_high:
        bra.w weave

| Aim in eight directions. Stay on the horizontal axis for low targets
| and shoot vertically when the target is at least twice as high as wide.
sight:
        move.w d1,d3
        bpl.s positive_x
        neg.w d3
positive_x:
        move.w d2,d4
        bpl.s positive_y
        neg.w d4
positive_y:
        moveq #shoot,d0
        bset #7,d0
        move.w d3,d5
        add.w d5,d5
        cmp.w d4,d5
        blo.s pitch
        tst.w d1
        bmi.s aim_left
        ori.b #right,d0
        bra.s pitch
aim_left:
        ori.b #left,d0
pitch:
        cmpi.w #24,d4
        blo.s on_target
        add.w d4,d4
        cmp.w d3,d4
        blo.s on_target
        tst.w d2
        bpl.s below
        ori.b #up,d0
        rts
below:
        ori.b #down,d0
on_target:
        rts
plant:
        bsr.s center
        bra.s sight
center:
        move.w 0xffffc990.w,d1
        sub.w d6,d1
        move.w 0xffffc994.w,d2
        sub.w d7,d2
        rts
roader:
        moveq #shoot,d0
        cmpi.w #0x1c,0xffffc984.w
        bhs.s chase
        ori.b #right,d0
        rts
chase:
        bsr.s center
        | Stand a little back from the forward foot. Shoot diagonally
        | into the cab until it starts moving, then track it overhead.
        cmpi.w #0x20,0xffffc984.w
        bhi.s overhead
        | Jump to get a clear shot over the legs with ranged weapons.
        | Fire streams do more damage held steady on the diagonal.
        cmpi.w #0x10,0x6e(a5)
        beq.s flame_range
        cmpi.w #88,d1
        bra.s check_range
flame_range:
        cmpi.w #93,d1
check_range:
        bgt.s overhead
        cmpi.w #40,d1
        blt.s overhead
        moveq #shoot+right+up,d0
        bset #7,d0
        cmpi.w #0x10,0x6e(a5)
        beq.s in_place
        btst #1,clock+1(a3)
        beq.s in_place
        ori.b #jump,d0
in_place:
        rts
overhead:
        moveq #shoot+up,d0
        cmpi.w #14,d1
        bgt.s move_in
        cmpi.w #-14,d1
        bge.s lined_up
        ori.b #left,d0
        rts
move_in:
        ori.b #right,d0
lined_up:
        rts
mine:
        | A second jump in flight changes rails. Ride above the legs
        | during Crab Force and fire down into the body.
        cmpi.w #0x24,0xffffc980.w
        bne.w track
        cmpi.w #0x34,4(a5)
        blo.s horizontal
        cmpi.w #0x58,4(a5)
        blo.w vertical_rail
horizontal:
        | Against the twin guns, keep clear of the rotating body.
        | Hop over a shell on our own track without changing tracks.
        cmpi.w #0x138,0xffffc984.w
        blo.w roller
        cmpi.w #0x158,0xffffc984.w
        bhs.w track
        bsr.w center
        cmpi.w #286,d6
        blo.w go_right
        cmpi.w #306,d6
        bhi.w go_left
        bsr.w sight
        cmpi.w #0x24,4(a5)
        beq.s incoming
        cmpi.w #0xc,4(a5)
        bne.w wait_here
incoming:
        | Skip the first hitbox (the gun itself), then scan projectiles.
        move.w 0xfffff73a.w,d4
        subq.w #2,d4
        bmi.w wait_here
        cmpi.w #94,d4
        bhi.w wait_here
        lea 0xffffba42.w,a0
scan_shell:
        movea.w (a0)+,a1
        move.w 0x10(a1),d1
        sub.w d6,d1
        cmpi.w #-36,d1
        blt.s next_shell
        cmpi.w #8,d1
        bgt.s next_shell
        move.w 0x14(a1),d2
        sub.w d7,d2
        addi.w #24,d2
        cmpi.w #48,d2
        bhi.s next_shell
        moveq #jump+shoot,d0
        rts
next_shell:
        dbra d4,scan_shell
        rts
roller:
        | Stay near the right end of the lower rail, underneath the
        | overhead barrage. Jump and keep aiming when the wheels pass.
        cmpi.w #0xd0,0xffffc984.w
        blo.s crab_form
        cmpi.w #0xf8,0xffffc984.w
        bhs.w track
        bsr.w center
        cmpi.w #290,d7
        blo.w sight
        cmpi.w #42,d1
        bge.s target_line
        cmpi.w #-42,d1
        ble.s target_line
        bsr.w sight
        btst #5,button(a3)
        bne.w wait_here
        ori.b #jump,d0
        rts
target_line:
        move.w #425,d3
        sub.w d6,d3
        cmpi.w #15,d3
        bgt.w go_right
        cmpi.w #-15,d3
        blt.w go_left
        bra.w sight
crab_form:
        cmpi.w #0x64,0xffffc984.w
        blo.w track
        cmpi.w #0x90,0xffffc984.w
        bhs.w track
        cmpi.w #250,d7
        blo.w track
change_wall:
        moveq #shoot,d0
        btst #5,button(a3)
        bne.w wait_here
        ori.b #jump,d0
        rts
track:
        cmpa.w #0,a2
        beq.s station
        cmpi.w #0x24,0xffffc980.w
        bne.s choose_range
        bsr.w center
        | During the claw sweep, offset the cart to aim diagonally
        | into the body. Line up vertically during the projectile fan.
        cmpi.w #0x84,0xffffc984.w
        bhs.s choose_range
        cmpi.w #0x68,0xffffc984.w
        blo.s choose_range
        addi.w #83,d1
        cmpi.w #12,d1
        bgt.s go_right
        cmpi.w #-12,d1
        blt.s go_left
        subi.w #83,d1
        bra.w sight
choose_range:
        cmpi.w #12,d1
        bgt.s go_right
        cmpi.w #-12,d1
        blt.s go_left
        bra.w sight
station:
        moveq #0,d0
        cmpi.w #285,d6
        bgt.s go_left
        cmpi.w #265,d6
        bge.s wait_here
go_right:
        moveq #right+shoot,d0
        rts
go_left:
        moveq #left+shoot,d0
wait_here:
        rts

vertical_rail:
        | Track the rotating arms from above until they crowd the
        | top of the shaft. Then move below them and shoot back up.
        bsr.w center
        cmpi.w #0x158,0xffffc984.w
        blo.s sweep
        move.w d2,d3
        cmpi.w #210,0xffffc994.w
        blt.s under
        subi.w #108,d3
        bra.s spinning
under:
        addi.w #108,d3
spinning:
        cmpi.w #21,d3
        bgt.w train_down
        cmpi.w #-21,d3
        bge.w sight
        moveq #up+shoot,d0
        rts
sweep:
        | Keep a firing lane near the middle of the shaft. Change
        | walls when a sweeping form closes on our side of the rail.
        cmpi.w #0xf8,0xffffc984.w
        blo.s tail
        cmpi.w #40,d1
        bge.s position
        cmpi.w #-40,d1
        ble.s position
        cmpi.w #80,d2
        bge.s position
        cmpi.w #-80,d2
        ble.s position
        bra.w change_wall
position:
        move.w #260,d3
        bra.s adjust
tail:
        cmpi.w #38,d1
        bge.s train_aim
        cmpi.w #-38,d1
        ble.s train_aim
        cmpi.w #112,d2
        bge.s train_aim
        cmpi.w #-112,d2
        ble.s train_aim
        bra.w change_wall
train_aim:
        move.w #270,d3
adjust:
        sub.w d7,d3
        cmpi.w #14,d3
        bgt.s train_down
        cmpi.w #-14,d3
        bge.w sight
        moveq #up+shoot,d0
        rts
train_down:
        moveq #down+shoot,d0
        rts
