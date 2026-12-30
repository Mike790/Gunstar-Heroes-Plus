# Gunstar Heroes Plus 1.4

A Sega Genesis mod by **XeroShinobi**. Play the campaign or a 40-encounter Boss Rush solo, with a friend or with a CPU partner.

**[Download the 1.4 IPS patch](Gunstar-Heroes-Plus-1.4.ips)**

## What's new in 1.4

The selection cursor now stays fully visible when you highlight **Options**. The **V1.4** label remains in the lower left. This update changes only the title screen and ROM checksum.

## Included from 1.3

- The standard game now includes the [performance improvements](PERFORMANCE.md) based on [satelliteoflove's work](https://github.com/satelliteoflove/gunstar-genesis-improvement). In ten emulator stress tests, missed refreshes fell from 4,592 in 1.2 to 129 in 1.3. Actual results depend on the scene.
- Press **Z** to hand either player to the CPU. Both players start under manual control. CPU partners can switch firing styles with Enhanced controls and change rails against Seven Force.
- The Boss Rush credits read **Gunstar Heroes Plus!**

## Getting started

1. Make a copy of your original, headerless **Gunstar Heroes (USA)** ROM. The supported image is 1,048,576 bytes with CRC32 `B813CF0D`.
2. Apply the IPS patch once with an IPS patcher that supports ROM expansion. The patched image is 2,097,152 bytes with CRC32 `3E0389A9`.
3. Start the patched game from a cold boot. In an emulator, select a six-button Genesis controller and map **Mode** to a button you can hold while firing.

The original game, patched ROM, emulator and save states are excluded from this repository. Save states from earlier builds may be incompatible.

## Optional CPU players

Use a six-button Genesis pad in Campaign or Boss Rush. Enhanced and Original both support the following commands.

- **Z during play** switches your own character between manual and CPU control. Press Z again to take over. Both players can switch independently. A CPU label appears above each automated portrait.
- **P1 Start, then Z while paused** switches P2. Press Start again to resume. In a solo game this requests a partner through the game's join system and splits P1's current vitality when P2 enters. Press Z again before resuming to cancel. Allow at least two vitality to share.
- **Full-health co-op with one controller** is available even with port 2 empty. Choose 2 Players in either title column and press P1 Z on the character selection screen. P2 confirms the default choices automatically. Make your own selections as usual.

After a CPU P2 knockout, **P1 must press Start and Z** to authorize each return. Press them together or pause first and tap Z, then resume. Each request is consumed on re-entry. The second pad cannot spend P1's vitality after a CPU knockout. Normal human co-op retains the game's join controls.

Control settings carry between encounters and reset at the title. A CPU uses normal movement and attacks, takes damage and may need help with tricky jumps, timed goals or puzzles. You still handle the menus.

## Controls

**Enhanced** is the default. Change it under **Options > Config > Controls** with Left or Right. The choice applies to both players in the campaign and Boss Rush.

| Button | Enhanced controls |
| --- | --- |
| D-pad | Move and aim |
| A | Cycle weapons |
| B | Shoot, pick up or throw |
| C | Jump, then press again for the character's aerial attack |
| Mode | Hold for Fixed Shot and release for Free Shot |
| X | Punch or hold to repeat |
| Y | Hold to guard on the ground |
| Z | Toggle CPU control |
| Start | Pause |

A, B and C can be remapped. Both characters start with Free Shot movement on a six-button pad. Each keeps their own aerial attack. Three-button pads use the character's original controls. Mixed pads work in co-op.

**Original** keeps Free Shot mobile and Fixed Shot stationary while aiming on the ground. Mode, X and Y are disabled. Z still toggles the CPU. Mine carts and spacecraft retain their special actions.

## Boss Rush

Choose the difficulty in Options. Highlight **1 Player** or **2 Players** on the title screen, press **Right** to select **Boss Rush**, then press **Start**. Press Left to return to the campaign column.

- Each survivor keeps their vitality and weapons between encounters. Continue retries the current encounter with starting vitality.
- Both players enter all 16 playable Dice Palace rooms together. Either can reach the exit or timed goal. Both must follow the weapon restrictions in Rush and Go and No Arms.
- Timeron keeps the rocket launch. The 1000mm Gun and Seven Force rematch give you control as soon as the transition finishes.
- The ship starts on the right facing the 1000mm Gun on the left. Both missile launchers open and fire on Normal, Hard and Expert. Easy keeps the single gun.
- Defeating Golden Silver triggers **Boss Rush Clear**, the victory music and a custom ending that returns to the title. The campaign keeps its original ending.

## Build from source

Use Python 3.9 or newer and GNU binutils for the Motorola 68000. Run this from the repository root with the original ROM stored elsewhere.

```sh
git clone https://github.com/satelliteoflove/gunstar-genesis-improvement.git upstream
git -C upstream checkout --detach 7488544f52234890603fa8d262e1657a9daba937
python Source/build.py "/path/to/Gunstar Heroes (USA).md" --out build
```

The build checks the input SHA-256 and produces a ROM and an IPS patch in `build/`. If your tools have different names, pass their paths with `--assembler`, `--linker` and `--objcopy`. The builder reads the pinned sources in `upstream/`. Use `--performance PATH` for another checkout location. Performance and CPU support are included by default.

| File | SHA-256 |
| --- | --- |
| Original USA ROM | `f177810ce614be21c1a9214c0ca4d8f8d357b04a497c02fae185e4b2f97b6b87` |
| Plus 1.4 ROM | `bc8f064d68435c9df2e6c8717db89407ff475e27452512221c4ea442db5d76c3` |
| Plus 1.4 IPS | `ac7cf04f755a76e96d34ff577e60deafcccec919e6e1e69190c9ea7edd145f86` |

## Testing

The [Enhanced test log](tests/enhanced.txt) and [Original route log](tests/original.txt) cover assisted solo and co-op runs through the ending. The test scripts can change vitality, equipment, enemy damage and timed-goal positions in emulator memory. These assists are confined to the tests.

The [CPU tests](tests/cpu.txt) cover handoff, both firing styles and manual partner revival. The knockout tests lower P2's vitality to trigger a defeat. The [16 unassisted Normal trials](tests/trials.txt) start from boot using only controller input. All weapon pairings reached Seven Force. With Fire on both sides, the CPUs reached the Airship with 15 and 24 vitality before losing there. Timing can change the outcome.

To repeat the checks, use a trusted Genesis Plus GX libretro core matching your Python architecture. Leave Python assertions enabled.

```sh
python Source/verify_cpu.py "path/to/genesis_plus_gx_libretro.dll" "build/Gunstar Heroes Plus 1.4.md"
python Source/verify.py "path/to/genesis_plus_gx_libretro.dll" "original.md" "build/Gunstar Heroes Plus 1.4.md"
python Source/verify_original_route.py "path/to/genesis_plus_gx_libretro.dll" "original.md" "build/Gunstar Heroes Plus 1.4.md"
```

Append `--trial 3` to the CPU test command to watch dual Fire. Use 0 for Force, 1 for Lightning, 2 for Chaser or 3 for Fire. Two digits select different weapons in player order.

When reporting a problem, include your emulator and core version, player count, control scheme, difficulty and the encounter where it happened.
