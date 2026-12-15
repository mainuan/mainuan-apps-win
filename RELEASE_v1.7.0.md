# Release data (GitHub → Releases → Draft a new release)

- **Tag:** `v1.7.0`
- **Target:** `main`
- **Release title:** `Mainuan APPS WIN 1.7.0`
- **Asset to upload:** `mainuan-apps-win_1.7.0_all.deb`
- **Pre-release:** no

## Release notes (paste)
### Highlights
- RAM and CPU are freed automatically once a Windows app is closed (WINE background services are stopped).
- Plus the command-line options, Flatpak winetricks and everything from 1.5.0: more dependencies and tools, double click on `.exe` / `.msi`, Flatpak alternatives, game profile.

### Install
```sh
sudo apt install ./mainuan-apps-win_1.7.0_all.deb
```
Full list of changes: [CHANGELOG.md](CHANGELOG.md).

## Suggested repository data
- **Name:** `mainuan-apps-win`
- **Description:** Install Windows apps and games (EXE/MSI) on Linux with WINE — auto dependencies, game profile, Flatpak alternatives.
- **Topics:** `wine`, `winetricks`, `proton`, `gtk3`, `python`, `linux`, `windows-apps`, `deb`
- **License:** GPL-3.0-or-later
