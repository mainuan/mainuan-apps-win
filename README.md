<div align="center">

![Mainuan Apps Win](usr/share/mainuan-apps-win/mainuan-apps-win-logo.png)

# Mainuan APPS WIN

![Versão](https://img.shields.io/badge/versão-1.7.0-0fb5c4)
![Licença](https://img.shields.io/badge/licença-GPL--3.0--or--later-blue)
![Plataforma](https://img.shields.io/badge/plataforma-Linux%20%7C%20KDE%20Plasma-lightgrey)
![Interface](https://img.shields.io/badge/interface-Qt6%20%2F%20QML-41cd52)

Install and manage **Windows programs (EXE / MSI)** on Linux with WINE, from a simple GTK3 app in the style of the Mainuan family (teal theme, light / dark, pt-PT / pt-BR / es / fr / en).

</div>

## 📸 Screenshots

<div align="center">
  <img src="assets/screenshots/screenshot1.png" width="45%" alt="Pagina principal"/>
</div>

## Features
- Install any `.exe` / `.msi` (double click, drag & drop or the **+** button) with a progress bar, estimated and remaining time.
- Dedicated WINE prefix per program; dependencies (`winetricks`: Visual C++, .NET, fonts, DirectX…) detected and installed automatically.
- Installed apps live in the protected `/APPS WINDOWS` folder, get a menu entry in the right category and can be uninstalled from the app.
- Smart guide: suggests a Flatpak (or native) Linux alternative first when one exists.
- **Game profile**: DXVK / VKD3D, Proton-GE through `umu-launcher`, GameMode, MangoHud.

## Command line
```sh
mainuan-apps-win [--type=KIND] [--equivalent=APP] [--winetricks=VERBS] [--title=TITLE] file.exe
```
| Option | Meaning |
|---|---|
| `--type=` | `inno`, `nsis`, `wix`, `msi`, `installshield`, `squirrel`, `portable` (installer kind) or `app` / `game` (profile) |
| `--equivalent=` | Linux app to suggest before installing (Flatpak id such as `org.videolan.VLC`, or a name); `none` = no suggestion |
| `--winetricks=` | extra verbs, comma separated (e.g. `vcrun2019,d3dx9`) |
| `--title=` | name shown for the installed app |

winetricks runs through the Flatpak WINE (`org.winehq.Wine`) when installed, otherwise the system one (`MAINUAN_WINETRICKS=host|flatpak|auto`).

## Install
Download the `.deb` from [Releases](../../releases) and run:
```sh
sudo apt install ./mainuan-apps-win_1.7.0_all.deb
```
Requires Ubuntu 24.04+/26.04 or Debian 12+ (WINE, winetricks and cabextract are installed as dependencies).

Optional for games: `sudo apt install umu-launcher mangohud` (Vulkan drivers, GameMode and UPX are recommended and installed by default).

## Build
```sh
./build.sh      # -> dist/mainuan-apps-win_<version>_all.deb
```

## Known limits
- Programs that are online bootstrappers or use their own browser engine (Adobe Creative Cloud, Microsoft 365 / Office Click-to-Run) are not reliably supported by WINE. Use native alternatives (LibreOffice, GIMP, Krita…).
- Epic / Amazon / GOG / Lutris integration is not implemented yet.

## Credits
Built on WINE, winetricks, Proton-GE and umu-launcher.

## License
GPL-3.0-or-later — see [LICENSE](LICENSE). © David Caixinha.

## 👤 Autor

**David Caixinha** — tugatechlaDC

## 🤝 Contribuição

Para reportar erros ou pedir funcionalidades, abre um [Issue](https://github.com/mainuan/mainuan-apps-win/issues). Para propor alterações, envia um pull request para o ramo `main` e regista qualquer alteração visível no [CHANGELOG.md](CHANGELOG.md).
