# Tanks

A local tank game built with Python and Pygame CE. Choose a two-player match or
play against the computer; grab the flag in a randomly generated maze and carry
it back to your base while firing at your opponent.

## Play the packaged game

Double-click `Tanks.exe` to open the new-game menu. This standalone Windows
executable includes the Python runtime and game dependencies; players do not
need to install Python or any other runtime.

## Run from source

Python 3.10 or newer is required to run the game from source.

## Menu, controls, and rules

Use the opening menu with **Up/Down** and **Enter**, or click an option. Choose
**New game** to select a two-player match or a game against the computer.

| Player | Movement | Fire |
| --- | --- | --- |
| Player 1 | W, A, S, D | Space |
| Player 2 | Arrow keys | Enter |
| Computer | Automatic | Automatic |

- Movement is horizontal or vertical only; horizontal takes priority when two
  directions are pressed together.
- Hold a direction to move square by square; turns take effect after the
  current square is reached.
- The computer moves more slowly and fires less often than Player 1.
- If the tanks collide, both return to their bases without losing their scores;
  a carried flag is dropped where the collision happened.
- Each tank's starting tile is its base, marked with a pad in its color.
- Drive onto the flag to pick it up, then carry it back to your own base to
  score. The flag then reappears at a random open tile.
- Score three times to win.
- A hit sends the opposing tank back to its base. If it was carrying the flag,
  the flag drops on the tile where it was hit.
- The computer goes after the flag, and heads home once it has it.
- Press **R** to restart with a new random maze.
- Press **Esc** to go back from opponent selection or quit from the opening
  screen; in a match, **Esc** quits. Closing the window also quits.

## Build the Windows executable

The executable is a single windowed file, built for the current Windows
machine. Install the optional build dependency and run the build script:

```powershell
python -m pip install -e ".[build]"
python .\tools\build_exe.py
```

The result is `Tanks.exe` in the project root, beside this README. It can be
copied and run on Windows systems without a separate Python installation.
Build it on Windows to produce a Windows executable.

## Project layout

```text
Tanks.exe             Standalone Windows game
README.md             Setup, controls, build, and test instructions
pyproject.toml        Package metadata and dependencies
tanks.py              Direct source-checkout launcher
src/tanksgame/
    __init__.py       Public package API
    __main__.py       Installed module/console entry point
    menu.py           Opening screen and game-mode selection
    config.py         Display, arena, and color constants
    entities.py       Tank and bullet data models
    game.py           Match state, input, and simulation
    level.py          Maze generation and grid coordinates
    renderer.py       Pygame rendering and HUD
    theme.py          Random arena palettes and contrasting tank colors
tests/
    test_game.py      Match rules, restart, and computer opponent
    test_menu.py      Opening-menu keyboard navigation
    test_level.py     Random maze invariants
    test_theme.py     Map and tank color contrast
tools/
    build_exe.py      PyInstaller executable builder
```
