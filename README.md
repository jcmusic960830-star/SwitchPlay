# Switch Play — Android starter 0.1.0

A foldable-friendly Android game-library shell for a future Switch emulator build.

## Current status
- Android / Jetpack Compose project scaffold.
- Adaptive layout: single-column phone layout and wider grid on unfolded displays.
- Android Storage Access Framework folder picker.
- Lists `.nsp` and `.xci` filenames from a user-selected folder.
- **Not yet an emulator.** No Switch CPU/GPU/audio emulation code is included, and game entries cannot launch yet.

## Display and performance target
- The app UI should support high-refresh displays up to 120 Hz when the device, display mode, and Android system allow it.
- Use frame pacing and avoid unnecessary recomposition / main-thread work.
- The emulator should expose an optional 120 FPS target only for games and configurations that can actually sustain it; do not force unsupported refresh rates or promise that every game runs at 120 FPS.
- Respect Samsung adaptive refresh, thermal limits, battery policy, and inner/cover display transitions. Provide a stable/balanced default profile.

## Branding and app icon
- Create a polished, original Switch Play launcher icon with a dual blue/red controller-inspired motif and a clear silhouette at small sizes.
- Use Nintendo Switch-inspired visual cues only as a broad design reference; do not copy Nintendo logos, Joy-Con trade dress, or copyrighted game characters/artwork.
- Supply adaptive icon foreground/background assets and test at launcher, notification, and store-icon sizes.

## Emulator core integration
The intended route is to work from the upstream Eden source and build a branded, compliant application rather than copying a closed binary into this project.

Eden is GPL-3.0-or-later. A distributed derivative must comply with GPL obligations, including providing corresponding source and preserving notices. Review the exact upstream license and all bundled third-party licenses before distribution.

Upstream:
- https://git.eden-emu.dev/eden-emu/eden/
- https://git.eden-emu.dev/eden-emu/eden/releases

A practical next engineering milestone is to fork the complete upstream Android application, apply the Switch Play branding and foldable UI changes in that source tree, then build the native C++/JNI components with the upstream toolchain. This starter is a UI prototype, not a drop-in wrapper for Eden's native core.

## Planned in-app game store
The store is intended to display both:
- Free homebrew and open-source games, with direct downloads only from official or otherwise authorized distribution sources.
- Commercial games, with product information and links to official stores or publisher-authorized purchase pages. It will not host or link to unauthorized ROM downloads.

The store flow should support search, categories, game details, compatibility notes, source attribution, download progress and resume for authorized downloadable files, integrity checks where publishers provide hashes, and automatic addition of completed downloads to the library. Purchased commercial games will be directed to their authorized source; the app will not claim that a purchase link itself provides a downloadable Switch game file.

## Legal / content
No Nintendo firmware, keys, game images, copyrighted artwork, or proprietary game data are included. Users must supply content they are legally entitled to use. This project does not bypass console security or provide decryption keys.

## Build
Requirements: Android Studio (current stable), JDK 17, Android SDK 35.

1. Open this folder in Android Studio.
2. Allow Gradle sync.
3. Connect an Android device with developer options/USB debugging enabled, or use an emulator.
4. Run the `app` configuration.

## Phone-only build route (cloud CI)
The GitHub Actions workflow builds a debug APK and uploads it as a workflow artifact. It installs Gradle on the runner, generates the official wrapper, and then builds the project.

This workflow builds only the Switch Play library shell, not a Switch emulator. There is no Eden native core in this repository yet. A real standalone build requires the complete, license-compliant Eden source tree, native dependencies, Android NDK/CMake toolchain, JNI integration, and a reproducible build. Retain upstream notices and provide corresponding source as required by GPL-3.0-or-later.
