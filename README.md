# Gunstar Heroes Plus 1.2

A Sega Genesis mod by **XeroShinobi**. Play the campaign with six-button controls or take on a 40-encounter Boss Rush alone or with a friend.

**[Download the 1.2 IPS patch](Gunstar-Heroes-Plus-1.2.ips)**

## What's new in 1.2

- Timeron's time bonus counts toward your score before the next fight, even when you hold fire.
- Black Fly leads directly into Green's fight by lift. Black's seat stays empty throughout the fight and ride.
- The 1000mm Gun and its missile launchers follow the campaign layout and timing.
- Pinky Roader, the airship, the fortress turret and Black Beat Stepper have more time for their defeat animations.
- Dice Palace rooms no longer replay the wave sound on entry. Start is ignored during transitions to prevent audio dropouts.
- The center railing in Core Guard System stays aligned when the background moves.

## Getting started

1. Make a copy of your original, headerless **Gunstar Heroes (USA)** ROM. The supported image is 1,048,576 bytes with CRC32 `B813CF0D`.
2. Apply the IPS patch once with an IPS patcher that supports ROM expansion. The patched image is 2,097,152 bytes with CRC32 `1D7369BA`.
3. Start the patched game from a cold boot. In an emulator, select a six-button Genesis controller and map **Mode** to a button you can hold while firing.

The original game, patched ROM, emulator and save states are excluded from this repository. Save states from earlier builds may be incompatible.

## Controls

**Enhanced** is the default. Change it under **Options → Config → Controls** with Left or Right. The choice applies to both players in the campaign and Boss Rush.

| Button | Enhanced controls |
| --- | --- |
| D-pad | Move and aim |
| A | Cycle weapons |
| B | Shoot, pick up or throw |
| C | Jump, then press again for the character's aerial attack |
| Mode | Hold for Fixed Shot and release for Free Shot |
| X | Punch or hold to repeat |
| Y | Hold to guard on the ground |
| Start | Pause |

A, B and C can be remapped. Both characters start with Free Shot movement on a six-button pad. Each keeps their own aerial attack. Three-button pads use the character's original controls. Mixed pads work in co-op.

**Original** keeps Free Shot mobile and Fixed Shot stationary while aiming on the ground. The extra buttons are disabled. Mine carts and spacecraft retain their special actions.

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
python Source/build.py "/path/to/Gunstar Heroes (USA).md" --out build
```

The build checks the input SHA-256 and produces a ROM and an IPS patch in `build/`. If your tools have different names, pass their paths with `--assembler` and `--objcopy`.

| File | SHA-256 |
| --- | --- |
| Original USA ROM | `f177810ce614be21c1a9214c0ca4d8f8d357b04a497c02fae185e4b2f97b6b87` |
| Plus 1.2 ROM | `05fe373420b06de0d3e851d026288930cf77e18981cd879c32e254d674bee2f2` |
| Plus 1.2 IPS | `234d74faa7183aac662c6309537f653870b2a42b4afd6a7d07d05848022ef35f` |

## Testing

The [Enhanced test log](tests/enhanced.txt) and [Original route log](tests/original.txt) cover assisted solo and co-op runs through the ending. The test scripts can change vitality, equipment, enemy damage and timed-goal positions in emulator memory. These assists are confined to the tests.

To repeat the checks, use a trusted Genesis Plus GX libretro core matching your Python architecture. Leave Python assertions enabled.

```sh
python Source/verify.py "path/to/genesis_plus_gx_libretro.dll" "original.md" "build/Gunstar Heroes Plus 1.2.md"
python Source/verify_original_route.py "path/to/genesis_plus_gx_libretro.dll" "original.md" "build/Gunstar Heroes Plus 1.2.md"
```

When reporting a problem, include your emulator and core version, player count, control scheme, difficulty and the encounter where it happened.
