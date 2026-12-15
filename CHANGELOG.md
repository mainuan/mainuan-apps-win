# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [SemVer](https://semver.org/).

## [1.7.0] - 2026-12-15
### Added
- Automatic release of RAM/CPU: when a Windows app is closed, a tiny detached watcher (`mainuan-apps-win --reap <prefix>`) detects that only WINE's own helper services are left (wineserver, services.exe, winedevice.exe, explorer.exe, ...) and stops them with `wineserver -k`. A prefix that still runs a real program is never touched.
- Installs (finished, failed or cancelled) always stop every WINE process of the temporary prefix.
- The manager itself keeps no background service, timer or daemon after its window is closed.

## [1.6.0] - 2026-12-14
### Added
- Command-line options: `mainuan-apps-win [--type=KIND] [--equivalent=APP] [--winetricks=VERBS] [--title=TITLE] file.exe`
  - `--type`: installer kind (`inno`, `nsis`, `wix`, `msi`, `installshield`, `squirrel`, `portable`) or profile (`app`, `game`)
  - `--equivalent`: Linux app to suggest (Flatpak id or name); `none` disables the suggestion
  - `--winetricks`: extra winetricks verbs (comma separated)
  - `--title`: name of the installed app
  The same options work with `--cli-install`.
### Changed
- winetricks is run through the **Flatpak WINE** (`org.winehq.Wine`) when it is installed; otherwise the system winetricks is used. `MAINUAN_WINETRICKS=host|flatpak|auto` overrides the choice.

## [1.5.0] - 2026-12-14
### Removed
- The Windows app store (winget / Bottles catalog) and its auto-update.
### Changed
- Package dependencies: `unzip`, `p7zip-full`, `winbind` are now required; `upx-ucl`, `innoextract`, Vulkan drivers / tools and `gamemode` are recommended; `umu-launcher`, `mangohud` suggested. The helper also installs missing optional tools (UPX, innoextract, vulkan-tools, gamemode, umu-launcher) on first use.
- More automatic dependency detection from the installed program's imports (VB6, MFC 4.2, VC++ 2003, PhysX, OpenAL, XInput).
- The app is set as the default for `.exe` / `.msi` on every start unless the user switched it off in *About*.
- Linux (Flatpak first, then native) alternatives are still suggested when installing a Windows program.

## [1.4.0] - 2026-12-14
### Added
- Store: before installing a program from the store, the smart guide suggests a native / Flatpak Linux alternative (same dialog as for EXE / MSI files).
- Store catalog **auto-update**: on startup (at most every 6 h, in the background) the app checks `microsoft/winget-pkgs` for newer versions of the store programs and applies them; installs also fetch the newest manifest.
### Fixed
- Package scripts (`postinst` / `postrm`) can never abort `dpkg` (removed `set -e`).

## [1.3.1] - 2026-12-14
### Changed
- Game-related packages (`umu-launcher`, `vulkan-tools`, `mesa-vulkan-drivers`, `gamemode`, `mangohud`) moved from *Recommends* to *Suggests*, so installing or removing the DEB through a software center no longer pulls extra packages that could make `dpkg` fail.

## [1.3.0] - 2026-12-14
### Added
- **Game profile**: games are detected (DirectX / Steam imports or Bottles game recipes) and get `vcrun2022`, `d3dx9`, `d3dcompiler_47`, `xact` (+ DXVK / VKD3D without umu).
- Games start through **Proton-GE with `umu-run`** when available, with GameMode; optional **MangoHud** switch in *About*.
### Not included yet
- Epic (Legendary), Amazon (Nile), GOG and Lutris integration.

## [1.2.2] - 2026-12-14
### Added
- UPX-packed installers are retried once unpacked with `upx -d` when they install nothing.
- `corefonts` for the Adobe bootstrapper profile.

## [1.2.1] - 2026-12-14
### Added
- Electron apps start with `--disable-gpu --no-sandbox`; `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` set (fixes black / white windows).
- Warning before installing programs known to work poorly under WINE (Adobe / Office bootstrappers).
- Dependency counter `(2/5)` in the progress text.
### Removed
- Docker and PowerToys from the store catalog.

## [1.2.0] - 2026-12-14
### Added
- Estimated and remaining installation time.
- Header buttons order: add, store, about.
- Double click on `.exe` / `.msi` opens the app (user + system default, switch in *About*).

## [1.1.1] - 2026-12-14
### Changed
- Faster installs: only the dependencies a program really needs; pristine WINE prefix cached and copied; per-dependency time limits.
- Registers .NET 4.8 for NSIS / electron-builder installers; winedbg crash windows disabled.

## [1.1.0] - 2026-12-13
### Added
- **Store**: catalog of ~110 programs from `microsoft/winget-pkgs` (installer URL, SHA-256, silent switches, live manifest refresh) and 30 recipes from `bottlesdevs/programs`.
- Verified downloads (SHA-256), dedicated WINE prefix per app.

## [1.0.2 – 1.0.7] - 2026-12
### Added
- About dialog; smart install guide (native / Flatpak alternative, opens Mainuan Store with the search and details ready).
### Fixed
- DEB install / remove errors caused by half-installed `wine32:i386` (repair helper, no forced multiarch).

## [1.0.1] - 2026-12
### Fixed
- `wineserver64` not found with WINE 10.

## [1.0.0] - 2026-12
### Added
- First release: install EXE / MSI through WINE with progress bar, automatic winetricks dependencies, protected `/APPS WINDOWS` folder, menu integration, uninstall, light / dark theme, pt-PT / pt-BR / es / fr / en.

# 👤 Autor

Desenvolvido e mantido por David Caixinha.
