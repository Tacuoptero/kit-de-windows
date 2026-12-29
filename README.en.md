# Kit de Windows (Windows Kit)

**Your programs' installers in one folder, ready for a freshly installed Windows. Add your own by searching for their name.**

Desktop app for Windows 10/11. A single portable `.exe`: nothing to install.

> The app's interface is in Spanish. *[Versión en castellano](README.md)*

![Main window with the programs in the kit](docs/capturas/01_principal.png)

## What it does

- **Carries the installers inside**, so it works offline.
- **It's yours.** Add and remove programs from the window: search by name, pick from what this PC already has, or choose a file of your own.
- **Helps you avoid fakes.** It searches winget, Microsoft's reviewed catalog, and shows who publishes each program, their website and the download server before downloading. Then it checks the file's hash and digital signature, and warns you if neither the server nor the signature is the author's.
- **Stays up to date.** It checks for newer versions, shows them, and downloads the ones you choose.
- **Takes your settings along** for the programs it knows, leaving out passwords and history.
- **Explains every step before doing it.**

## Download

Get `KitWindows.exe` from **[Releases](../../releases)**, put it in a folder of its own and open it.

> Windows may warn about an unknown publisher (it isn't signed). Click "More info" → "Run anyway". The full source is here.

A new kit starts with a list of suggestions, **not downloaded**. This repository contains no third-party installers: they come from their official sources when you choose them.

## How to use it

1. **Añadir programas** (add programs): type "Discord", tick it, and it's in your kit.
2. **Buscar versiones** (check versions): download the suggestions you like.
3. **Mi configuración** (my settings): save a copy of your programs' settings.
4. Copy the whole folder to a USB stick or another drive before reinstalling.
5. On the new Windows, open the kit, click **Los que me faltan** (the ones I'm missing) and **Instalar** (install).

## Good to know

- The app is about 12 MB; the rest of the folder is your installers.
- Installing opens each program's normal installer, one after another.
- Settings are only copied for programs the kit knows, because each one needs its passwords left out. For programs you add, only the installer travels.
- `datos\ajustes` holds your paths and connections. Delete it before giving the kit to someone else.
- Microsoft Store apps can't be carried.
- Searching and downloading need winget, included in Windows 11 and up-to-date Windows 10.

## Extending it

Your kit's list is a text file, `datos\programas.json`. Only `nombre`, `grupo`, `tipo` and `origen` (the winget id) are required. An optional `config` entry tells the kit which settings files to copy. See [how it works](docs/COMO_FUNCIONA.md) (in Spanish). To change the starting suggestions, edit `catalogo.py`.

**From source:** Python 3.11+, no dependencies: `python KitWindows.pyw`. **To build the `.exe`:** `pip install pyinstaller`, then `construir_exe.bat`.

## How it was made

Idea, experience design, testing and decisions: **Juan Carballo Díaz**. The code was written by **Claude** (Anthropic), an AI assistant, following my directions.

## License

[MIT](LICENSE) for the code. Program names and logos belong to their owners and are used only to identify them. Not affiliated with Microsoft or any of those authors.
