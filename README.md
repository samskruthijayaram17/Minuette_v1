# Minuette — Floating Desktop Clock Widget

A premium pastel floating clock for Windows desktops built with Python and `tkinter`.

## ✨ Overview

`Minuette` is a lightweight, elegant desktop clock widget inspired by cute pastel aesthetics. It stays above other windows and offers a customizable floating interface with date display, opacity control, and theme support.

## 🌟 Key Features

- Floating clock widget that stays on top
- Soft pastel design with clean rounded UI
- Optional date display and seconds toggle
- 12-hour / 24-hour time mode
- Theme support via the `themes/` folder
- Graceful fallback when Pillow is not installed
- Saves user preferences in `~/.minuette_config.json`
- Easy PyInstaller packaging with custom icon support

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or newer
- `tkinter` (usually included with Python)

### Run locally
Just download the clock (2).exe file in the dist folder 

OR

1. Open a terminal in the `float clock` folder.
2. Run:

```bash
python clock.py
```

### Create a standalone Windows executable

Use PyInstaller with the bundled themes folder:

```bash
pyinstaller --onefile --noconsole --add-data "themes;themes" --icon=icon.ico --name="Minuette" clock.py
```

This generates a single executable in the `dist/` folder.


## 📁 Included Files

- `clock.py` — main app source code
- `clock.spec` — PyInstaller spec file
- `themes/` — bundled theme resources
- `icon.ico`, `icon.PNG` — application icons
- `dist/` — built executable output
- `build/` — PyInstaller build artifacts

## 💡 Notes

- The app automatically stores settings in `~/.minuette_config.json`
- If `Pillow` is not installed, the app still works using `tkinter` image support
- Designed to run comfortably on modern Windows desktops with polished pastel styling

## ❤️ Enjoy

Bring a charming floating clock to your desktop with `Minuette` and keep your workspace both useful and beautiful.
