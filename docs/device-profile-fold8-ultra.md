# Switch Play — Fold8 Ultra device target profile

Status: hardware inventory confirmed; runtime tuning not yet validated.

## Confirmed from the user's AIDA64 report

- SoC: Qualcomm Snapdragon 8 Elite Gen 5 (SM8850)
- CPU: 8-core Qualcomm Oryon, ARMv9-A, arm64-v8a
- GPU: Qualcomm Adreno 840
- Android: 17, API level 37
- Kernel architecture: aarch64
- Display report: 1080 x 2520, Foldable Dynamic LTPO AMOLED 2X
- Refresh rate shown in the report: 60 Hz
- OpenGL ES: 3.2
- Qualcomm GPU driver string shown: V@0842.19.11

The AIDA64 report does not establish the Vulkan API/driver capabilities, total available RAM, thermal limits, or sustained CPU/GPU clocks. Those must be queried on-device before selecting device-specific runtime overrides.

## Default rendering policy: Adaptive

The intended default is adaptive per-game tuning:
1. Prioritize stable frame pacing over peak benchmark FPS.
2. Start from a conservative internal resolution and increase only after repeatable tests.
3. Adjust render scale before changing accuracy-sensitive emulation settings.
4. Reduce GPU load when sustained thermal throttling or frame-time variance is detected.
5. Store settings per game and separately account for folded/unfolded display modes.
6. Do not force third-party GPU drivers, overclocking, or undocumented system properties.

## Eden integration requirements

- Use the upstream Eden Android application as the base, retaining its Java/Kotlin, JNI, native C++ and backend/IPC architecture.
- Build arm64-v8a only for the first device-specific validation artifact, while keeping upstream-supported variants available in the source.
- Verify Vulkan capabilities and the Adreno 840 system driver on the actual device.
- Verify NCE availability and behavior on this Android ARM64 target; do not assume it is enabled merely because the ABI is arm64.
- Test cold start, shader compilation, game loading, inner/outer display transitions, controller input, and sustained sessions.
- Keep the first build on the upstream Standard flavor as a baseline. Consider Optimized only after confirming the exact features it enables and validating compatibility.

## Current project limitation

The current Switch Play repository is still a Compose game-library prototype and does not contain Eden's emulator core. This profile documents the target and acceptance criteria; it does not claim that these optimizations have already been implemented or benchmarked.

## Legal and licensing

Eden is GPL-3.0-or-later. Preserve notices and comply with corresponding-source obligations for any distributed derivative. Do not bundle Nintendo firmware, keys, or game content.
