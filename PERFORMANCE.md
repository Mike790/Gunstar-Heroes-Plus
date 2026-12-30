# Gunstar Heroes Plus 1.3 performance results

Version 1.4 retains the same gameplay code. The commands below use the current build filenames.

Version 1.3 combines XeroShinobi's Plus features with the speed improvements and sample playback fix from [satelliteoflove's Genesis performance patch 1.1](https://github.com/satelliteoflove/gunstar-genesis-improvement/tree/7488544f52234890603fa8d262e1657a9daba937). It adds faster collision checks and faster movement calculations for the Seven Force rematch.

## Measured slowdown

Each entry counts extra video refreshes spent waiting for the game to finish an update. Lower is better. The middle column of results uses the upstream routines integrated into Plus with the same memory layout and transition safeguards as the final build. This isolates the benefit of the additional changes.

| Scene | Players | Updates | Plus 1.2 | Upstream port | Performance |
| --- | ---: | ---: | ---: | ---: | ---: |
| Seven Force rematch | 2 | 1,800 | 1,262 | 16 | 10 |
| Core Guard System | 2 | 1,200 | 846 | 1 | 1 |
| Golden Silver | 2 | 1,500 | 1,054 | 52 | 46 |
| Airship | 2 | 1,200 | 161 | 1 | 1 |
| Timeron | 2 | 550 | 52 | 0 | 0 |
| Campaign stage 1 | 2 | 900 | 400 | 84 | 62 |
| Campaign stage 3 | 2 | 1,200 | 220 | 0 | 0 |
| Campaign stage 5 | 2 | 1,000 | 413 | 9 | 8 |
| Campaign stage 6 | 2 | 1,200 | 102 | 0 | 0 |
| Seven Force rematch | 1 | 1,800 | 82 | 1 | 1 |
| **Total** | | **12,350** | **4,592** | **164** | **129** |

The final build missed **97.2% fewer refreshes** than Plus 1.2 and **21.3% fewer** than the port in these tests. Stage 1 and Golden Silver still account for 108 of the 129 misses. In a separate two-player Seven Force test covering 20 weapon configurations for 420 updates each, the counts were 3,465, 44 and 31. This second test overlaps the first and is excluded from the total.

These are scripted stress tests in Genesis Plus GX at stock NTSC timing. They measure game slowdown independently of host speed. The main test holds fire with double flame and high test vitality, moving right in campaign stages. Results will vary during normal play. The measurements do not cover every stage or physical hardware.

## Integration

- All upstream performance modules are included. They cover object and projectile processing, sprites and layers, tile transfers, collision, terrain, movement, backgrounds, bosses, controller mapping, status displays and sound. The upstream title banner conflicts with the Plus logo and is omitted.
- Plus keeps its Boss Rush code at `$100000`. The imported code starts at `$104000`. Display caches move to `$FFFF80–$FFFFA4` to avoid Boss Rush progress, controls and health. Transition waves invalidate the cached line-scroll pointer before rewriting the screen. The builder checks source fingerprints, section bounds and hook conflicts.
- The additional movement code uses exact signed products of the cartridge's sine and cosine data for radii 0 through 31. Other values use the original multiply path.
- Shots with a single collision role go directly to the correct list. A single mask checks three exclusion flags. With at least six enemies and six shots, the engine checks the entire horizontal range of the shots first. It skips an enemy only when the ranges are strictly separate. Touching edges and potential hits still use the ordered collision loop.

## Verification and limits

The [benchmark](tests/performance/benchmark.txt) instruments temporary copies of the ROMs. It counts late VBlanks and independently checks that total video refreshes equal game updates plus misses. It replays shared snapshots with the appropriate Z80 sample routine restored. Player, object, sprite table and scroll table CRCs matched at every shared completed update. The test requires at least 95% overlap and records the number of comparable updates per scene. It also checks all 10,240 lookup entries and compares the actual 68000 collision routine with 1.2 in 1,024 synthetic cases, including registers and object records.

Faster graphics loading can change the idle animation seed and encounter start timing. Timeron's graphics job completed one game update earlier in the entrance test. The combat comparison starts once the job finishes. The control tests align the initial idle timer, exercise firing before the first soldier enters throw range and check recoil from two positions.

Both [Enhanced](tests/enhanced.txt) and [Original](tests/original.txt) passed assisted solo and cooperative Boss Rush routes through all 40 encounters and the ending. Campaign coverage includes controls, character animation, selected encounters and [checkpoint loads](tests/performance/checkpoints.txt) at all seven stage starts. The tests use emulator memory assists. They do not constitute a complete unassisted campaign playthrough.

## Rebuild

Follow the [build instructions](README.md#build-from-source) first. For the baseline, apply the 1.2 IPS to the original USA ROM and name that copy `base12.bin`. To build the port with CPU support and without the extra collision and movement optimizations, then repeat the comparison, run the following commands. Replace CORE with the path to Genesis Plus GX.

```sh
python Source/build.py original.md --port-only --out build
python Source/benchmark.py CORE base12.bin "build/Gunstar Heroes Plus 1.4 Port.md" "build/Gunstar Heroes Plus 1.4.md"
```
