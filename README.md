# XGate

A 2D top-down maze shooter built with Python and Pygame.

## Features

- **Ice-like movement physics** - Slide around with momentum-based controls
- **Switch & Door mechanics** - Find and activate switches to open corresponding doors
- **Multiple enemy types** - Basic, Fast, and Tank enemies with unique behaviors
- **Custom crosshair** - Precise aiming with a custom crosshair reticle
- **Save/Load system** - Save your progress at any time (F5 or Pause menu)
- **2 unique levels** - "First Steps" and "The Gauntlet"

## Controls

| Input | Action |
|---|---|
| W/A/S/D or Arrow Keys | Move |
| Mouse | Aim |
| Left Click | Shoot (hold for auto-fire) |
| F5 | Quick Save |
| ESC | Pause |

## Installation

### Ubuntu/Debian (.deb)

```bash
sudo dpkg -i xgate_1.0.0_all.deb
sudo apt-get install -f  # Install dependencies
xgate
```

### Windows

1. Ensure [Python 3.8+](https://www.python.org/downloads/) is installed (check "Add to PATH")
2. Double-click `XGate.bat`

### Any platform (source)

```bash
pip install -r requirements.txt
python main.py
```

## Building the .deb

```bash
chmod +x build_deb.sh
./build_deb.sh
```

## Screenshots

Run the game to experience the spinning X menu, ice physics, and maze combat!

## License

MIT
