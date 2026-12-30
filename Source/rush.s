| Gunstar Heroes USA. This binary is installed at $100000.
| Use PC-relative references for all internal data and routines.
.equ column,0xffffff3e
.equ active,0xffffff40
.equ round,0xffffff42
.equ done,0xffffff44
.equ room,0xffffff46
.equ mode,0xffffa284
.equ submode,0xffffa286
.equ stage,0xffffa204
.equ players,0xffffa200
.equ scroll,0xffffa950
.equ locks,0xffffa958
.equ stream,0xffffa20e
.equ boss,0xffffc980
.equ focus,0xffff80d8
.equ seen,0xffffff48
.equ gun1,0xffffff4a
.equ gun2,0xffffff4c
.equ unarmed,0xffffff4e
.equ incoming,0xffffff50
.equ oldscroll,0xffffff52
.equ loading,0xffffff54
.equ vitality1,0xffffff60
.equ vitality2,0xffffff62
.equ carry_players,0xffffff64
.equ wave_ticks,160
.equ magic,0x4252

.org 0
title:
        clr.w carry_players.w
        clr.l column.w
        clr.l round.w
        clr.w room.w
        bsr.w upload_plus
        move.w #4,0xfffff74a.w
        rts
titles:
        .word 0xe7c0,0xe7cd,0xe7d1,0xe7d1,0,0xe7d0,0xe7d3,0xe7d1,0xe7c6
draw:
        lea 0xffffa100.w,a0
        moveq #0,d1
        move.w #0x148,d3
        lea titles(pc),a2
        moveq #8,d4
        jmp 0x1b908.l
.org 0x100
menu:
        jsr 0x1b922.l
        move.w #0x128,d0
        bsr.w draw
        move.w #0x138,d0
        bsr.w draw
        jsr 0x1b828.l
        cmpi.w #4,0xffffa28a.w
        beq.s left
        move.b 0xfffff708.w,d0
        or.b 0xfffff709.w,d0
        andi.b #12,d0
        beq.s cursor
        andi.w #8,d0
        cmp.w column.w,d0
        beq.s cursor
        move.w d0,column.w
        move.b #0xad,d0
        jsr 0x3196.l
cursor:
        tst.w column.w
        beq.s ret
        move.w #0x13c,0xffffc990.w
ret:    rts
left:
        clr.w column.w
        rts
.org 0x200
choose:
        tst.w column.w
        beq.s normal
        move.w #magic,active.w
        clr.w round.w
normal:
        cmpi.w #4,0xffffa28a.w
        rts
.org 0x300
weapon_done:
        move.w #0x28,mode.w
        cmpi.w #magic,active.w
        beq.s rush_start
        jmp 0x1e424.l
rush_start:
        jmp 0x1ecee.l

| Each entry is a stage number times four, followed by a checkpoint.
| Ordinary locked encounters are included as well as named bosses.
route:
        .byte 0,0, 0,0, 0,0, 0,4, 0,4, 4,4, 8,4
        .byte 12,0, 12,0
        .rept 17
        .byte 12,4
        .endr
        .byte 16,0, 16,0, 16,0, 16,4, 20,0, 24,4, 16,4
        .byte 20,0, 20,0, 20,4, 24,0, 24,0, 24,0, 24,0, 24,0
.org 0x400
load_stage:
        cmpi.w #magic,active.w
        beq.s setup
        jmp 0x3900.l
setup:
        clr.w done.w
        clr.w seen.w
        clr.w unarmed.w
        clr.w room.w
        move.w round.w,d0
        add.w d0,d0
        lea route(pc),a0
        moveq #0,d1
        move.b (a0,d0.w),d1
        move.w d1,stage.w
        lsr.w #1,d1
        lea 0xffffa212.w,a1
        moveq #0,d2
        move.b 1(a0,d0.w),d2
        move.w d2,(a1,d1.w)
        move.w round.w,d0
        cmpi.w #9,d0
        blo.s init
        cmpi.w #25,d0
        bhi.s init
        subi.w #8,d0
        cmpi.w #17,d0
        bne.s slot
        addq.w #1,d0
slot:   add.w d0,d0
        move.w d0,room.w
init:
        move.w #-1,incoming.w
        tst.w room.w
        beq.s animate
        clr.w incoming.w
animate:
        move.w #magic,loading.w
        cmpi.w #32,round.w
        beq.s rooftop
        cmpi.w #29,round.w
        bne.s regular
rooftop:
        jsr 0x705e.l
        bra.s ready
regular:
        jsr 0x3900.l
ready:
        | Native starting health still applies to new runs and continues.
        | Restore survivors after $ef94 and before the first HUD update.
        move.b carry_players.w,d0
        clr.w carry_players.w
        and.b players.w,d0
        btst #0,d0
        beq.s check_p2
        move.w vitality1.w,0xffffa424.w
check_p2:
        btst #1,d0
        beq.s vitality_ready
        move.w vitality2.w,0xffffa624.w
vitality_ready:
        clr.w loading.w
        move.w round.w,d0
        add.w d0,d0
        lea setup_table(pc),a0
        adda.w (a0,d0.w),a0
        jmp (a0)
setup_table:
        .word soldier-setup_table,papaya-setup_table,soldier2-setup_table,keep-setup_table,pinky-setup_table
        .word keep-setup_table,ship-setup_table,turret-setup_table,turret-setup_table
        .rept 17
        .word dice-setup_table
        .endr
        .word town-setup_table,town2-setup_table,town3-setup_table,town4-setup_table,space-setup_table,keep-setup_table,smash-setup_table
        .word gun-setup_table,seven-setup_table,core-setup_table
        .rept 5
        .word ark-setup_table
        .endr
keep:   rts
empty:
        move.l #0x1afde,stream.w
        rts
soldier:
        move.w #4,scroll.w
        moveq #0,d0
        bra.s duel
soldier2:
        move.w #0x14,scroll.w
        moveq #0x10,d0
duel:
        move.w #0x1a8,0xffffa800.w
        move.w d0,0xffffa806.w
        move.b #0x80,locks.w
        bra.s empty
papaya:
        move.b #3,0xfffff7e7.w
        move.w #12,scroll.w
        move.b #0x80,locks.w
        move.l #0x1ae3a,stream.w
        rts
pinky:
        | Replay the slide's collision-map correction, then let the original
        | post-claw state set the player bounds on the first stage update.
        jsr 0x42ba.l
        move.w #0x4c,scroll.w
        move.b #0x83,0xfffff764.w
        move.w #0x1c,0xffffa952.w
        move.w #0x100,locks.w
        clr.w 0xffffa95a.w
        clr.b 0xfffff7e7.w
        move.w #0x130,boss.w
        move.w #0x100,0xffffc982.w
        move.w #0x140,0xffffc990.w
        move.w #0xf0,0xffffc994.w
        move.w #0x7fff,0xffffc9a4.w
        move.w #0x8000,0xffff808a.w
        move.w #2,0xffff808c.w
        move.l #0x1ae7a,stream.w
        rts
ship:
        | Airship checkpoint already has Orange's patterns. Restore the
        | flying soldier until the native swap at $5c2a.
        lea 0x1e0be.l,a0
        jsr 0x22de.l
        clr.w 0xffffa206.w
        move.w #0x20,scroll.w
        move.b #0x80,locks.w
        move.w #0x200,0xffffa810.w
        move.w #0x80,0xffffa814.w
        rts
turret:
        move.w #4,scroll.w
        move.l #0x1b096,stream.w
        move.b #0x80,locks.w
        rts
dice:
        bra.w empty
town:
        bsr.w town_start
        move.w #8,scroll.w
        moveq #0x50,d0
        bra.w duel
town2:
        bsr.w town_start
        move.w #0x14,scroll.w
        moveq #0x60,d0
        bra.w duel
town3:
        bsr.w town_start
        move.w #0x20,scroll.w
        moveq #0x70,d0
        bra.w duel
town4:
        move.w #0x30,scroll.w
        move.w #0x80,d0
        bra.w duel
space:
        move.w #4,scroll.w
        move.w #0xc,0xffffc984.w
        move.w #8,0xffff80c2.w
        move.l #0x39abc,0xffff80c8.w
        bra.w flight
gun:
        move.w #0x24,scroll.w
        move.w #0x34,0xffffc984.w
        move.w #0x18,0xffffc9ca.w
        moveq #0,d5
        jsr 0x49392.l
        | The campaign carries the gun from $1cf to $af before the
        | camera locks. Both launchers count down during that approach.
        lea 0xffffcb00.w,a0
        moveq #2,d7
position:
        tst.w (a0)
        beq.s positioned
        move.w #0xaf,0x10(a0)
        cmpi.w #0x508,(a0)
        bne.s positioned
        | One native update runs on entry. Leave 640 / 896 ticks.
        subi.w #383,0x48(a0)
positioned:
        lea 96(a0),a0
        dbra d7,position
        jsr 0x497b2.l
        move.w #0x180,0xffffa410.w
        move.w #0x180,0xffffa610.w
        move.w #0x8000,0xffffa49a.w
        move.w #0x8000,0xffffa69a.w
        bra.w flight_ready
seven:
        move.w #0x30,scroll.w
        move.b #0x80,locks.w
        move.w #0x40,0xffffc984.w
        lea 0x9586.l,a0
        jsr 0x22de.l
flight:
        | Timeron and the Seven Force rematch start on the left.
        move.w #0xc0,0xffffa410.w
        move.w #0xc0,0xffffa610.w
flight_ready:
        move.w #0xc,0xffffa952.w
        move.w #0xc,0xffffa98c.w
        cmpi.w #30,round.w
        beq.s launch
        clr.w 0xffffa98c.w
launch:
        move.l 0xffffa924.w,0xffffa994.w
        move.w #0xa40,0xffffa920.w
        move.w #0x8000,0xffff808a.w
        jsr 0x49018.l
        jmp 0x41be.l
core:
        move.w #0x3c,scroll.w
        jmp 0x7ec6.l

smash:
        move.w #0x34,scroll.w
        move.b #0x80,locks.w
        move.l #0x1b1d2,stream.w
        rts
.org 0x800
tick:
        cmpi.w #magic,active.w
        bne.w native
        | Keep the turret arena stationary while the last blasts finish.
        cmpi.w #7,round.w
        bne.s check_room
        tst.w seen.w
        beq.w native
        rts
check_room:
        tst.w room.w
        beq.w native
        | Keep the board hidden while the room tiles are being decompressed.
        cmpi.w #0x260,boss.w
        bne.s check_focus
        cmpi.w #0x40,0xffffc984.w
        bne.w native
        cmpi.w #0x40,0xffffc9ce.w
        bne.w native
        move.w #4,0xffffc9ce.w
        bra.w native
check_focus:
        btst #0,players.w
        beq.w second
        move.w #0xa400,focus.w
        btst #1,players.w
        beq.w native
        move.w 0xffffa610.w,d0
        move.w 0xffffa614.w,d1
        move.w round.w,d2
        cmpi.w #12,d2
        bne.s maze
        subi.w #0x180,d0
        cmpi.w #32,d0
        bhs.s native
        subi.w #0xb6,d1
        cmpi.w #4,d1
        blo.s second
        bra.s native
maze:
        cmpi.w #17,d2
        bne.s items
        cmpi.w #0x110,d1
        bne.s native
        subi.w #0x158,d0
        cmpi.w #32,d0
        blo.s second
        bra.s native
items:
        cmpi.w #10,d2
        beq.s exit
        cmpi.w #18,d2
        beq.s exit
        cmpi.w #24,d2
        bne.s native
exit:
        cmpi.w #0x130,d1
        blo.s native
        cmpi.w #0x1a0,d0
        blo.s native
second:
        move.w #0xa600,focus.w
native:
        jmp 0x391c.l
restore:
        tst.w unarmed.w
        beq.s restored
        move.w gun1.w,0xffffa472.w
        move.w gun2.w,0xffffa672.w
        clr.w unarmed.w
restored:
        rts

.org 0xc00
advance:
        move.b #0xf9,d0
        jsr 0x3196.l
        cmpi.w #magic,active.w
        bne.s standard_clear
        bsr.w restore
        move.w round.w,d0
        lea next(pc),a0
        move.b (a0,d0.w),d0
        bmi.s standard_clear
        | $2a12 clears both actors before the next stage is initialized.
        | Only a successful advance arms this one-shot transfer.
        move.w 0xffffa424.w,vitality1.w
        move.w 0xffffa624.w,vitality2.w
        move.b players.w,carry_players.w
        move.w d0,round.w
        move.w #0x34,mode.w
        clr.w submode.w
        rts
standard_clear:
        jmp 0x200b6.l

| The prototype used indices 30 and 31 for entire stages. The additional
| arenas deliberately retain stable indices for the other encounters.
| Round 7 enters the Palace directly. Keep index 8 reserved so the
| remaining room, camera and ending indices stay unchanged.
next:
        .byte 1,2,3,4,5,6,7,9,9,10,11,12,13,14,15,16
        .byte 17,18,19,20,21,22,23,24,25,26,27,28,29,32,33,-1,30,34,35,36,37,38,39,40,31
.org 0xd00
camera:
        cmpi.w #magic,active.w
        bne.w redraw
        move.w round.w,d0
        lsl.w #2,d0
        lea arenas(pc),a0
        move.w (a0,d0.w),d1
        beq.w redraw
        move.w d1,0xffffa900.w
        move.w d1,0xffffa920.w
        move.w 2(a0,d0.w),0xffffa908.w
        move.w 2(a0,d0.w),0xffffa928.w
        cmpi.w #16,stage.w
        beq.w city_origin
        cmpi.w #33,round.w
        blo.s forest
        cmpi.w #34,round.w
        bhi.s upper
        move.w #0x610,0xffffa904.w
        move.w #0x610,0xffffa924.w
        bra.w redraw
upper:
        cmpi.w #36,round.w
        bls.w redraw
        move.w #0x200,0xffffa904.w
        move.w #0x200,0xffffa924.w
        bra.w redraw
forest:
        cmpi.w #7,round.w
        beq.w gun_map
        | Rear forest repeats from the stage origin even at the second duel.
        cmpi.w #2,round.w
        bne.s forest_next
        move.w #0x100,0xffffa928.w
forest_next:
        cmpi.w #4,round.w
        bne.w redraw
        | Bravoo shares the joint and pilot patterns in VRAM at $D680.
        lea 0x325ce.l,a0
        jsr 0x22de.l
        lea 0x90a8.l,a0
        jsr 0x22de.l
        jsr 0x40d8.l
        move.w #0x700,0xffffa904.w
        move.w #0x700,0xffffa924.w
        move.w #0x100,0xffffa90c.w
        move.w #0x100,0xffffa92c.w
redraw:
        jmp 0xa692.l
arenas:
        .word 0x5b0,0x26c, 0x6f0,0x2bc, 0xb00,0x3c0, 0,0, 0x1d80,0x7c5
        .word 0,0, 0,0, 0x380,0x1e0, 0x380,0x1e0
        .rept 17
        .long 0
        .endr
        .word 0x758,0x1233, 0xb84,0x1b72, 0x1000,0x2355, 0x1780,0x200, 0xa80,0x200, 0,0, 0x1780,0x200
        .word 0xa80,0x200, 0xa80,0x200, 0,0
        .word 0x350,0x200, 0xad0,0x200, 0x1000,0x200, 0x1300,0x200, 0x1450,0x200

.org 0x1100
palace:
        jsr 0x41044.l
        jsr 0x41052.l
        cmpi.w #magic,active.w
        bne.w board
        tst.w room.w
        beq.w board
        move.w room.w,d0
        move.w d0,0xffff8040.w
        move.w d0,0xffff8042.w
        lea 0xffff9800.w,a0
        move.w (a0,d0.w),d0
        andi.w #31,d0
        add.w d0,d0
        move.w d0,6(a5)
        | The checkpoint queues Stage 4 music after 18 ticks. Direct room
        | entry reaches $41a34 sooner. Preserve Black's native exception.
        cmpi.w #0x0a,d0
        beq.s palace_focus
        cmpi.b #0x8a,0xfffff764.w
        bne.s palace_focus
        clr.b 0xfffff764.w
        clr.w 0xfffff762.w
palace_focus:
        move.w #0xa400,focus.w
        move.w #0xde80,0xffff8046.w
        btst #0,players.w
        bne.s start_room
        move.w #0xa600,focus.w
        move.w #0xdee0,0xffff8046.w
start_room:
        bset #7,0xffffa4c0.w
        bset #7,0xffffa6c0.w
        jsr 0x40e8e.l
        move.w #0x3c,4(a5)
        move.w #wave_ticks*8,0xffff801c.w
        move.w #wave_ticks*16,0xffff801e.w
        move.l #0xfff8fff8,0xffff8014.w
        move.l #0xfff8fff8,0xffff8018.w
        clr.l 0xfffff75c.w
        jmp 0x36a4.l
board:
        jmp 0x40b36.l

.org 0x1200
spawn:
        clr.w 4(a5)
        cmpi.w #magic,active.w
        bne.s one
        tst.w room.w
        beq.s one
        lea 0x4128a.l,a0
        move.w 6(a5),d2
        add.w d2,d2
        move.w (a0,d2.w),d0
        move.w 2(a0,d2.w),d1
        moveq #0,d2
        move.l a5,-(sp)
        jsr 0xf070.l
        movea.l (sp)+,a5
        cmpi.w #12,round.w
        beq.s disarm
        cmpi.w #21,round.w
        bne.s armed
disarm:
        move.w 0xffffa472.w,gun1.w
        move.w 0xffffa672.w,gun2.w
        move.w #1,unarmed.w
        clr.w 0xffffa472.w
        clr.w 0xffffa672.w
armed:
        rts
one:
        jmp 0x4103e.l

.org 0x1400
| Check the result of the previous object update before advancing the camera.
frame:
        cmpi.w #magic,active.w
        bne.w play
        tst.w incoming.w
        bne.w arrive
        tst.w done.w
        bne.w wave
        | After the Palace has drawn the maps and queued the room title,
        | run a bounded, display-only wave before resuming object updates.
        tst.w room.w
        beq.s outside_room
        cmpi.w #0x260,boss.w
        bne.s outside_room
        cmpi.w #0x44,0xffffc984.w
        bne.s outside_room
        cmpi.w #8,0xffff801c.w
        bne.w begin_room_wave
outside_room:
        tst.b players.w
        bne.s living
        bsr.w restore
        bra.w play
living:
        tst.b 0xfffff705.w
        bmi.w play
        move.w round.w,d0
        | Golden Silver uses the campaign fade into the epilogue.
        cmpi.w #31,d0
        beq.w play
        cmpi.w #39,d0
        beq.w black_to_green
        tst.b 0xffffa002.w
        bmi.w win
        cmpi.w #25,d0
        bne.s rooms
        cmpi.w #0x280,boss.w
        bne.w play
        | Black Beat Stepper sheds the broken shell before the clear card.
        cmpi.w #0x14c,0xffffc984.w
        bhs.w win
        bra.w play
rooms:
        tst.w room.w
        beq.s field
        cmpi.w #0x260,boss.w
        bne.w play
        cmpi.w #0x48,0xffffc984.w
        beq.w win
        bra.w play
field:
        cmpi.w #4,d0
        blo.w unlock
        bne.s later
        | Let Pinky Roader explode and land before the pilots emerge.
        cmpi.w #0x40,0xffffc984.w
        bhs.w win
        bra.w play
later:
        cmpi.w #5,d0
        bne.s aircraft
        cmpi.w #0x24,boss.w
        bne.w play
        cmpi.w #0x3c,0xffffc984.w
        beq.w win
        bra.w play
aircraft:
        cmpi.w #6,d0
        bne.s base
        cmpi.w #0x284,0xffffa800.w
        bne.w play
        | Let the airship explosions play up to the final flash.
        cmpi.w #0x38,0xffffa804.w
        bhs.w win
        bra.w play
base:
        cmpi.w #7,d0
        beq.w turret_finish
        cmpi.w #8,d0
        bls.w unlock
        bra.s city
gone:
        tst.w seen.w
        bne.w win
        bra.w play
city:
        cmpi.w #29,d0
        bls.w unlock
        cmpi.w #30,d0
        bne.s soldier_end
        | Wait for Timeron's bonus tally and its display to finish.
        cmpi.w #0x45c,0xffffc9e0.w
        bne.s watch
        cmpi.w #0x24,0xffffc9e4.w
        beq.w win
        bra.s watch
soldier_end:
        cmpi.w #32,d0
        bne.s device
        | State $b8 begins the defeat line. Wait for it to finish,
        | then cut at $bc before the camera follows the retreat.
        cmpi.w #0xbc,0xffff9c00.w
        beq.w win
        bra.s finale
device:
        cmpi.w #35,d0
        bne.s watch
        cmpi.w #0xb8,0xffffc984.w
        beq.w win
        bra.w play
watch:
        tst.b locks.w
        bpl.s gone
        move.w #1,seen.w
        bra.w play
finale:
        tst.b 0xffffa028.w
        bne.w win
        bra.w play
unlock:
        tst.b locks.w
        bpl.w win
play:
        jmp 0x1f566.l
win:
        clr.l 0xffffe000.w
        jsr 0x41b26.l
        clr.l 0xffff801c.w
        move.b #0xbb,d0
        jsr 0x3196.l
wave:
        addq.w #1,done.w
        addq.w #8,0xffff801c.w
        addi.w #16,0xffff801e.w
        bsr.w distort
        cmpi.w #wave_ticks-16,done.w
        bne.s fade
        move.w #0x100,0xfffff75c.w
        clr.w 0xfffff75e.w
fade:
        cmpi.w #wave_ticks,done.w
        blo.s wait
        clr.b 0xfffff7e7.w
        bra.w advance
wait:
        jmp 0x13a0.l
turret_finish:
        tst.b locks.w
        bmi.w play
        | The campaign queues a GO arrow when the turret unlocks.
        cmpi.w #0x58,0xffff80c2.w
        bne.s turret_blasts
        clr.w 0xffff80c2.w
turret_blasts:
        addq.w #1,seen.w
        cmpi.w #36,seen.w
        bls.w play
        bra.w win
black_to_green:
        | Keep the Ark controller running through the lift and pan.
        | Change the retry point only once it has spawned Green.
        cmpi.w #0x2c,scroll.w
        blo.w play
        cmpi.w #0x564,0xffffcb60.w
        bne.w play
        clr.w seen.w
        move.w #40,round.w
        bra.w play

.org 0x1700
| Set up the final stage controller and its supporting actors without crates.
ark:
        lea 0xffffc980.w,a5
        jsr 0x4fffe.l
        jsr 0x50122.l
        bsr.w audience
        move.w round.w,d0
        subi.w #36,d0
        add.w d0,d0
        lea ark_states(pc),a0
        moveq #0,d1
        move.b (a0,d0.w),d1
        move.w d1,scroll.w
        move.b 1(a0,d0.w),d1
        move.w d1,0xffffc984.w
        cmpi.w #2,d0
        bne.s green
        lea 0x50e82.l,a0
        jmp 0x22de.l
green:
        cmpi.w #8,d0
        bne.s prepared
        lea 0x50e70.l,a0
        jsr 0x22de.l
prepared:
        rts
ark_states:
        .byte 0,4, 0x10,0x10, 0x18,0x18, 0x20,0x22, 0x2c,0x2c

.org 0x1800
| Keep the native pause, clear timer and music only for the final victory.
ending:
        cmpi.w #magic,active.w
        bne.s show_clear
        cmpi.w #31,round.w
        bne.s skip_text
show_clear:
        move.w #0x2c,0xffff80c2.w
skip_text:
        rts

.org 0x1900
| Hold object dispatch, the warning script and particle creation until
| the line scroll unwinds. VBlank still runs the palette ramp and audio.
begin_room_wave:
        clr.l 0xffff8014.w
        clr.l 0xffff8018.w
        move.w #0xfe00,0xfffff75c.w
        move.w #0x1000,0xfffff75e.w
        bra.s hold_display
arrive:
        bpl.s unwind
        jsr 0x1f566.l
hold_display:
        move.b 0xfffff7e7.w,oldscroll.w
        move.b #3,0xfffff7e7.w
        move.w #wave_ticks,incoming.w
        move.l 0xffffe000.w,0xffffff58.w
        clr.l 0xffffe000.w
unwind:
        move.l 0xffff801c.w,-(sp)
        move.w incoming.w,d0
        lsl.w #3,d0
        move.w d0,0xffff801c.w
        add.w d0,d0
        move.w d0,0xffff801e.w
        bsr.w distort
        move.l (sp)+,0xffff801c.w
        subq.w #1,incoming.w
        bne.w wait
        move.l 0xffffff58.w,0xffffe000.w
        move.b oldscroll.w,0xfffff7e7.w
        cmpi.w #35,round.w
        beq.s reset_core
        cmpi.w #31,round.w
        bne.s check_city
        | Golden Silver updates only the moving floor. Remove the wave
        | from the static walls before the native floor update resumes.
        move.l 0xffffe400.w,d0
        bra.s reset_lines
reset_core:
        | Core Guard switches to line scroll during its warning. The
        | perspective effect skips the rail at lines 112-127. Start
        | plane B at zero there and let the boss write the moving rows.
        move.l 0xffffe400.w,d0
        clr.w d0
reset_lines:
        lea 0xffffe460.w,a1
        move.w #199,d7
reset_hall:
        move.l d0,(a1)+
        dbra d7,reset_hall
        bra.w play
check_city:
        cmpi.w #16,stage.w
        bne.s other_map
        jsr 0x7590.l
        cmpi.w #32,round.w
        bne.s other_map
        | The approach normally moves the soldier into the arena while
        | the warning runs. Daisaku aims his kick and cue at this actor.
        jsr 0x1f566.l
        cmpi.w #0x10,0xffffdfa0.w
        bne.s rooftop_return
        move.w #0x12a,0xffffdfb0.w
        bclr #0,locks.w
rooftop_return:
        rts
other_map:
        tst.w room.w
        beq.w play
        | Resume at the Palace controller's final decrement only. It
        | clears effects, installs the encounter and calls spawn once.
        move.l #0x00080010,0xffff801c.w
        bra.w play
distort:
        .ifdef perf_scroll_ptr
        | The wave rewrites plane A behind the stage 6 scroll cache.
        | Force a real fill on the next call, even if the camera is still.
        clr.l perf_scroll_ptr.w
        .endif
        jsr 0x41a68.l
        | Preserve the arena origin when switching to line scrolling.
        lea 0xffffe460.w,a1
        move.w 0xffffe400.w,d0
        move.w 0xffffe402.w,d1
        move.w #199,d7
offsets:
        add.w d0,(a1)+
        add.w d1,(a1)+
        dbra d7,offsets
        rts

| Leave the VDP blank during normal stage decompression.
.org 0x1c00
start_maps:
        | Decode the selected Dice room during the load wave, before
        | the temporary name table is reclaimed by the board maps.
        cmpi.w #magic,active.w
        bne.s draw_maps
        tst.w room.w
        beq.s draw_maps
        cmpi.w #magic,loading.w
        bne.s draw_maps
        movem.l d0-d7/a0-a6,-(sp)
        lea 0x410e2.l,a0
        move.w room.w,d0
        move.w (a0,d0.w),d0
        andi.w #31,d0
        add.w d0,d0
        lea 0xffffc980.w,a5
        move.w d0,6(a5)
        jsr 0x413f4.l
        movem.l (sp)+,d0-d7/a0-a6
draw_maps:
        clr.w loading.w
        jsr 0x98ac.l
        jsr 0x976c.l
        jmp 0xa69a.l
.org 0x1d00
room_maps:
        cmpi.w #magic,active.w
        bne.s decompress
        tst.w room.w
        bne.s preloaded
decompress:
        jsr 0x413f4.l
preloaded:
        jsr 0x4112a.l
        jmp 0x41122.l

.org 0x2000
| Stage 5 uses a separate foreground offset for the lower eight rows.
city_origin:
        move.w round.w,d0
        subi.w #26,d0
        cmpi.w #3,d0
        bhs.s roof_origin
        add.w d0,d0
        lea city_ground(pc),a0
        clr.l 0xffffa928.w
        bra.s city_done
town_start:
        move.w round.w,d0
        subi.w #26,d0
        add.w d0,d0
        lea city_ground(pc),a0
        move.w (a0,d0.w),0xffffa990.w
        move.w #0x1000,0xffffa98e.w
        cmpi.w #2,d0
        bne.s town_ret
        move.w #0x800,0xffffa98e.w
town_ret:
        rts
roof_origin:
        move.w #0x2b08,0xffffa990.w
        move.w #0x408c,0xffffa908.w
city_done:
        bra.w redraw
city_ground:
        .word 0xc22,0x124c,0x178e

| Pink's cockpit art reuses the tiles occupied by her seat.
| Remove her when she boards. Clear Orange's independent render flags
| as well as his controller before the Black Fly and Green fights.
audience:
        move.w round.w,d0
        cmpi.w #37,d0
        blo.s present
        clr.l 0xffffcb00.w
        st 0xffffcb06.w
        cmpi.w #39,d0
        blo.s present
        clr.l 0xffffa800.w
        clr.l 0xffffa808.w
        st 0xffffa806.w
        | Black's seat must already be empty when Black Fly spawns.
        | Green's entrance later reuses the same sprite patterns.
        clr.l 0xffffcaa0.w
        st 0xffffcaa6.w
        cmpi.w #40,d0
        blo.s present
        | Green enters the arena as a separate actor during this fight.
        clr.l 0xffffca40.w
        st 0xffffca46.w
present:
        rts

| The campaign streams the last two columns of the rail on approach.
| Copy the adjacent rail cells into the map before the initial DMA.
gun_map:
        jsr 0x98ac.l
        jsr 0x976c.l
        jsr 0x97b4.l
        lea 0xffff0940.l,a0
        moveq #5,d0
rail:
        move.l 4(a0),(a0)
        lea 128(a0),a0
        dbra d0,rail
        jmp 0x9974.l

| Options / Config. Like the A/B/C assignments, the shared setting
| lives in the last RAM page, zeroed by cold boot and retained at title.
.equ original_controls,0xffffff5c
.equ cursor1,0xffffa28a
.equ cursor2,0xffffa296
.org 0x2200
config_remap:
        cmpi.w #12,d2
        beq.s no_remap
        subq.w #4,d2
        beq.s remap_shot
        jmp 0x1c640.l
remap_shot:
        jmp 0x1c6aa.l
no_remap:
        rts
.org 0x2240
config_update:
        jsr 0x1c5ca.l
        | Combine new presses so two pads can never toggle twice.
        moveq #0,d0
        cmpi.w #12,cursor1.w
        bne.s second_pad
        move.b 0xfffff708.w,d0
second_pad:
        cmpi.w #12,cursor2.w
        bne.s try_change
        or.b 0xfffff709.w,d0
try_change:
        andi.b #0x7c,d0
        beq.s draw_first
        eori.b #1,original_controls.w
        move.b #0xad,d0
        jsr 0x3196.l
draw_first:
        jmp 0x1c99c.l
.org 0x22a0
config_draw:
        jsr 0x1ca78.l
        jsr 0x1caac.l
        jsr 0x1cae2.l
        move.w #0x8700,d0
        cmpi.w #12,cursor1.w
        beq.s selected
        cmpi.w #12,cursor2.w
        bne.s scheme_text
selected:
        move.w #0xe700,d0
scheme_text:
        lea enhanced_text(pc),a0
        tst.b original_controls.w
        beq.s scheme_label
        lea original_text(pc),a0
scheme_label:
        jsr 0x18f8.l
        | Both labels are 20 tiles plus the terminator and one pad byte.
        addq.l #1,a0
        move.w #0x8700,d0
        jmp 0x18f8.l

enhanced_text:
        .long 0x48940083
        | CONTROLS    ENHANCED
        .byte 0xc1,0xcd,0xcc,0xd2,0xd0,0xcd,0xca,0xd1,0xb4,0xb4,0xb4,0xb4,0xc3,0xcc,0xc6,0xbf,0xcc,0xc1,0xc3,0xc2,0xff
        .even
        .long 0x498a0083
        | X PUNCH   Y BLOCK   MODE FIXED
        .byte 0xd6,0xb4,0xce,0xd3,0xcc,0xc1,0xc6,0xb4,0xb4,0xb4,0xd7,0xb4,0xc0,0xca,0xcd,0xc1,0xc9,0xb4,0xb4,0xb4,0xcb,0xcd,0xc2,0xc3,0xb4,0xc4,0xc7,0xd6,0xc3,0xc2,0xff
        .even

original_text:
        .long 0x48940083
        | CONTROLS    ORIGINAL
        .byte 0xc1,0xcd,0xcc,0xd2,0xd0,0xcd,0xca,0xd1,0xb4,0xb4,0xb4,0xb4,0xcd,0xd0,0xc7,0xc5,0xc7,0xcc,0xbf,0xca,0xff
        .even
        .long 0x498a0083
        | SHOT TYPE SET BY CHARACTER
        .byte 0xb4,0xb4,0xd1,0xc6,0xcd,0xd2,0xb4,0xd2,0xd7,0xce,0xc3,0xb4,0xd1,0xc3,0xd2,0xb4,0xc0,0xd7,0xb4,0xc1,0xc6,0xbf,0xd0,0xbf,0xc1,0xd2,0xc3,0xd0,0xb4,0xb4,0xff
        .even

.org 0x2400
| Only shorten the initial ship spawn. Keep normal respawn invulnerability.
ship_delay:
        move.w #32,0x92(a5)
        cmpi.w #magic,active.w
        bne.s normal_delay
        cmpi.w #-1,incoming.w
        bne.s normal_delay
        cmpi.w #33,round.w
        beq.s ready_now
        cmpi.w #34,round.w
        bne.s normal_delay
ready_now:
        move.w #1,0x92(a5)
normal_delay:
        rts

| Display is still disabled at the title loader hook. VRAM $6000
| is free between the title patterns and the next graphics bank.
upload_plus:
        lea plus_art(pc),a0
        move.w #0x8f02,0xc00004.l
        move.l #0x60000001,0xc00004.l
        move.w #167,d0
copy_plus:
        move.l (a0)+,0xc00000.l
        dbra d0,copy_plus
        rts

.org 0x2500
title_credits:
        lea plus_sprites(pc),a0
        jsr 0x222c.l
        lea 0xffffa100.w,a0
        move.w #0x144,d0
        moveq #0,d1
        move.w #0x144,d3
        lea 0x1b9ba.l,a2
        moveq #10,d4
        jsr 0x1b908.l
        lea footer_sprites(pc),a0
        jmp 0x222c.l
plus_sprites:
        .word 256,0xe00,0xe300,386, 256,0xa00,0xe30c,418, -1
footer_sprites:
        | The Options cursor is drawn last and reaches scanline 211.
        | Keep the footer at 19 sprites on lines 208-215 and to the
        | left of the widest cursor frame (x=40) for the version.
        | V1.4
        .word 336,0,0xe7d4,136, 336,0,0xe7b6,144, 336,0,0xe7fb,152, 336,0,0xe7b9,160
        | MOD BY
        .word 336,0,0xe7cb,296, 336,0,0xe7cd,304, 336,0,0xe7c2,312
        .word 336,0,0xe7c0,328, 336,0,0xe7d7,336
        | XEROSHINOBI. H and I are consecutive font tiles, so a single
        | two-tile sprite draws both without any new graphics in VRAM.
        .word 336,0,0xe7d6,352, 336,0,0xe7c3,360, 336,0,0xe7d0,368
        .word 336,0,0xe7cd,376, 336,0,0xe7d1,384, 336,0x400,0xe7c6,392
        .word 336,0,0xe7cc,408, 336,0,0xe7cd,416, 336,0,0xe7c0,424, 336,0,0xe7c7,432
        .word -1

.org 0x2900
| Reuse the two counter-rotating lines and letter patterns of the
| original clear screen. The last five share the lower line.
rush_clear:
        cmpi.w #magic,active.w
        beq.s custom_clear
        jmp 0x3958e.l
custom_clear:
        move.l a6,-(sp)
        lea clear_tiles(pc),a3
        jsr 0x3985c.l
        move.w #0x500,0xffffa102.w
        move.w #-1,0xffffa108.w
        lea clear_letters(pc),a6
letter_loop:
        lea 0xffffa100.w,a0
        move.w (a6)+,0xffffa104.w
        move.w (a6)+,0xffff80d6.w
        tst.w (a6)+
        beq.s lower_line
        jsr 0x396e6.l
        bra.s next_letter
lower_line:
        jsr 0x396a4.l
next_letter:
        | Both new lines have an odd span. Center the middle 16px glyph.
        movea.w 0xffffbe02.w,a0
        subq.w #8,-2(a0)
        tst.w (a6)
        bne.s letter_loop
        movea.l (sp)+,a6
        rts
clear_tiles:
        .long 0xd3f9e,0xd4638,0xd4840,0xd47be,0xd4944,0xd42aa,0xd4020,0xd44b2,0xd4124,0xd3f1c,-1
clear_letters:
        .word 0x8020,0xfffc,0x1
        .word 0x8024,0xfffd,0x1
        .word 0x8028,0xfffe,0x1
        .word 0x8028,0xffff,0x1
        .word 0x802c,0x1,0x1
        .word 0x8030,0x2,0x1
        .word 0x8028,0x3,0x1
        .word 0x8034,0x4,0x1
        .word 0x8038,0xfffe,0x0
        .word 0x803c,0xffff,0x0
        .word 0x8040,0x0,0x0
        .word 0x8044,0x1,0x0
        .word 0x802c,0x2,0x0
        .word 0

.org 0x2b00
| Substitute the seven epilogue lines only. Keep original portraits,
| timing, text sound, scrolling and the in-game cinematic.
epilogue_text:
        cmpi.w #magic,active.w
        bne.s original_text_ptr
        cmpi.w #0x44,mode.w
        bne.s original_text_ptr
        cmpi.w #0x94,d0
        blo.s original_text_ptr
        cmpi.w #0xac,d0
        bhi.s original_text_ptr
        | The second portrait fades 95 frames after it appears. Type
        | the full title before that fade and restore the usual cadence.
        cmpi.w #0x98,d0
        bne.s next_credit
        move.w #1,0x50(a5)
        bra.s custom_text
next_credit:
        cmpi.w #0x9c,d0
        bne.s custom_text
        move.w #4,0x50(a5)
custom_text:
        lea credit_offsets-0x94(pc),a0
        movea.l (a0,d0.w),a0
        move.l a0,0x54(a5)
        rts
original_text_ptr:
        move.l (a0,d0.w),0x54(a5)
        rts
credit_offsets:
        .long 0x100000+(roll0-title),0x100000+(roll1-title),0x100000+(roll2-title),0x100000+(roll3-title)
        .long 0x100000+(roll4-title),0x100000+(roll5-title),0x100000+(roll6-title)

.org 0x2c00
staff_roll:
        cmpi.w #magic,active.w
        beq.s back_to_title
        move.w #0x18,0xfffff74a.w
        jmp 0x2366c.l
back_to_title:
        clr.w active.w
        clr.w 0xfffff74a.w
        clr.w 0xfffff74e.w
        clr.b 0xfffff7e7.w
        move.b #0xf9,d0
        jsr 0x3196.l
        jmp 0x1b566.l

roll0:
        | MADE BY XEROSHINOBI
        .word 0xfffa,0x510,0x17,0xb,0xe,0xf,0x0,0xc,0x23,0x0,0x22,0xf,0x1c,0x19,0x1d,0x12,0x13,0x18,0x19,0xc,0x13
        | WITH ASTRA 6.3
        .word 0xfffe,0x610,0x21,0x13,0x1e,0x12,0x0,0xb,0x1d,0x1e,0x1c,0xb,0x0,0x7,0x47,0x4
        .word 0xffff

roll1:
        | GUNSTAR HEROES PLUS!
        .word 0xfffa,0x510,0x11,0x1f,0x18,0x1d,0x1e,0xb,0x1c,0x0,0x12,0xf,0x1c,0x19,0xf,0x1d,0x0,0x1a,0x16,0x1f,0x1d,0x44
        .word 0xffff

roll2:
        | ABOUT 20 PROMPTS LATER...
        .word 0xfffa,0x510,0xb,0xc,0x19,0x1f,0x1e,0x0,0x3,0x1,0x0,0x1a,0x1c,0x19,0x17,0x1a,0x1e,0x1d,0x0,0x16,0xb,0x1e,0xf,0x1c,0x47,0x47,0x47
        | BOSS RUSH WAS READY!
        .word 0xfffe,0x610,0xc,0x19,0x1d,0x1d,0x0,0x1c,0x1f,0x1d,0x12,0x0,0x21,0xb,0x1d,0x0,0x1c,0xf,0xb,0xe,0x23,0x44
        .word 0xffff

roll3:
        | ESTIMATED PLAYTEST TIME
        .word 0xfffa,0x510,0xf,0x1d,0x1e,0x13,0x17,0xb,0x1e,0xf,0xe,0x0,0x1a,0x16,0xb,0x23,0x1e,0xf,0x1d,0x1e,0x0,0x1e,0x13,0x17,0xf
        | 5 HOURS OF AI TEST RUNS
        .word 0xfffe,0x610,0x6,0x0,0x12,0x19,0x1f,0x1c,0x1d,0x0,0x19,0x10,0x0,0xb,0x13,0x0,0x1e,0xf,0x1d,0x1e,0x0,0x1c,0x1f,0x18,0x1d
        .word 0xffff

roll4:
        | 2 HOURS OF HUMAN PLAYTESTING
        .word 0xfffa,0x510,0x3,0x0,0x12,0x19,0x1f,0x1c,0x1d,0x0,0x19,0x10,0x0,0x12,0x1f,0x17,0xb,0x18,0x0,0x1a,0x16,0xb,0x23,0x1e,0xf,0x1d,0x1e,0x13,0x18,0x11
        | EACH RUN HELPED US
        .word 0xfffe,0x610,0xf,0xb,0xd,0x12,0x0,0x1c,0x1f,0x18,0x0,0x12,0xf,0x16,0x1a,0xf,0xe,0x0,0x1f,0x1d
        .word 0xffff

roll5:
        .word 0xfffb,0xfffb
        | FIND ONE MORE BUG!
        .word 0xfffe,0x610,0x10,0x13,0x18,0xe,0x0,0x19,0x18,0xf,0x0,0x17,0x19,0x1c,0xf,0x0,0xc,0x1f,0x11,0x44
        .word 0xffff

roll6:
        | THANKS FOR PLAYING!
        .word 0xfffa,0x510,0x1e,0x12,0xb,0x18,0x15,0x1d,0x0,0x10,0x19,0x1c,0x0,0x1a,0x16,0xb,0x23,0x13,0x18,0x11,0x44
        .word 0xffff

.org 0x3000
plus_art:
        .long 0x00000000,0x000000aa,0x00000acc,0x0000acff,0x0000acff,0x000acfff,0x000acfff,0x000ac222
        .long 0x000ac222,0x00ac333c,0x00ac444c,0x00a14444,0x00a11111,0x0a166666,0x0a177777,0x0a188811
        .long 0x0a19991a,0xa1bbb1aa,0xa1bbb1aa,0xa1ccc1a0,0xa1ddd1a0,0x0a111aa0,0x00aaaaa0,0x000aaa00
        .long 0x00000000,0xaaaaaa00,0xcccccca0,0xffffffca,0xffffffca,0xffffffca,0xffffffca,0xcccc222c
        .long 0xcaac222c,0xaac333cc,0xccc444cc,0x444441a1,0x111111a1,0x66611a16,0x7771aa17,0x111aaa18
        .long 0xaaaaaa19,0xaaaaa1bb,0x0000a1bb,0x0000a1cc,0x0000a1dd,0x00000a11,0x000000aa,0x0000000a
        .long 0x00000000,0x00aaa000,0x0accca00,0xacfffca0,0xacfffca0,0xcfffcaa0,0xcfffcaa0,0xc222ca00
        .long 0xc222ca00,0x333caa00,0x444caa00,0x4441a000,0x1111a000,0x661aa000,0x771aa000,0x881aaaa0
        .long 0x9911111a,0xbbbbbbb1,0xbbbbbbb1,0xccccccc1,0xddddddd1,0x1111111a,0xaaaaaaaa,0xaaaaaaaa
        .long 0x00000000,0x000000aa,0x00000acc,0x0000acff,0x0000acff,0x000acfff,0x000acfff,0x000ac222
        .long 0x000ac222,0x00ac333c,0x00ac444c,0x00a14441,0x00a11111,0x0a16661a,0x0a17771a,0x0a18881a
        .long 0x0a199911,0xa1bbbbbb,0xa1bbbbbb,0xaa1ccccc,0xaa1ddddd,0xa0a11111,0xa00aaaaa,0x0000aaaa
        .long 0x00000000,0xa0000aaa,0xca00accc,0xfcaacfff,0xfcaacfff,0xcaacfffc,0xcaacfffc,0xcaac222c
        .long 0xcaac222c,0xaac333cc,0xaac444cc,0xaa14441a,0xaa11111a,0xa16661aa,0xa17771aa,0xa18881aa
        .long 0x11999111,0xbbbb11bb,0xbbbb11bb,0xccc1a1cc,0xddd1a1dd,0x111aaa11,0xaaaaa0aa,0xaaaa000a
        .long 0x00000000,0x000aaaaa,0xa0accccc,0xcacfffff,0xcccfffff,0xcfffffff,0xcfffffff,0xc222cccc
        .long 0xc222caaa,0x333caaaa,0x444ccccc,0x14444444,0x11111111,0xa1111166,0x0aaaa177,0xaaaaa188
        .long 0x11111199,0xbbbbbbbb,0xbbbbbbbb,0xccccccc1,0xddddddd1,0x1111111a,0xaaaaaaaa,0xaaaaaaaa
        .long 0x00000000,0xaaaa0000,0xcccca000,0xffffca00,0xffffca00,0xfffcaa00,0xfffcaa00,0xcccaa000
        .long 0xaaaaa000,0xaaaa0000,0xca000000,0x41a00000,0x11a00000,0x61a00000,0x71a00000,0x81a00000
        .long 0x91a00000,0x1aa00000,0x1aa00000,0xaa000000,0xaa000000,0xa0000000,0xa0000000,0x00000000

.org 0x3400
| VBlank has already detected a Start edge from an active player.
| Block the pause request before $c68 latches the flag and mutes sound.
| Always allow an existing pause to be released through the native path.
pause_edge:
        tst.b d0
        bmi.s resume_game
        cmpi.w #magic,active.w
        bne.s pause_game
        cmpi.w #0x34,mode.w
        beq.s ignore_pause
        tst.w done.w
        bne.s ignore_pause
        tst.w incoming.w
        bne.s ignore_pause
        | The Palace controller sets up the room before its wave starts.
        tst.w room.w
        beq.s pause_game
        cmpi.w #0x260,boss.w
        beq.s ignore_pause
pause_game:
        jmp 0xc68.l
resume_game:
        jmp 0xc78.l
ignore_pause:
        rts

.org 0x3480
timer_bonus:
        | Enter the native "shot pressed" path before the prompt is drawn.
        | The game handles both the measured time and the timeout award.
        cmpi.w #magic,active.w
        bne.s timer_prompt
        cmpi.w #30,round.w
        bne.s timer_prompt
        jmp 0x4b874.l
timer_prompt:
        move.w #0x28,0xffff80c2.w
        jmp 0x4b844.l

.org 0x34c0
palace_sound:
        | The Rush exit wave already played $bb. The Palace board
        | otherwise queues it again just before starting the room music.
        cmpi.w #magic,active.w
        bne.s board_sound
        tst.w room.w
        bne.s skip_replay
board_sound:
        move.b #0xbb,d0
        jmp 0x3196.l
skip_replay:
        rts
