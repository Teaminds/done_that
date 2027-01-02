# Done That

## Table of contents

- [What the project does](#what-the-project-does)
- [Screenshots](#screenshots)
- [The idea behind it](#the-idea-behind-it)
- [Project principles](#project-principles)
- [Use of AI](#use-of-ai)
  - [Involvement scale](#involvement-scale)
  - [In this project](#in-this-project)
- [Roadmap](#roadmap)
- [A note on the implementation](#a-note-on-the-implementation)
- [Project structure](#project-structure)
- [Technical details](#technical-details)
  - [Development setup on Windows](#development-setup-on-windows)
    - [Run without `dclimplode`](#run-without-dclimplode)
    - [Run the tests](#run-the-tests)
    - [Run the full catalog](#run-the-full-catalog)
    - [Start with an empty catalog](#start-with-an-empty-catalog)
    - [Building `dclimplode` locally](#building-dclimplode-locally)
  - [Build a standalone Windows executable](#build-a-standalone-windows-executable)
- [License](#license)

## What the project does

Done That gives you a completion achievement for games that don't have one of
their own. It reads save files locally on your computer and checks whether
they meet the game's completion criteria. If they do, the achievement is yours.

See [Supported games](SUPPORTED_GAMES.md) for compatible editions and the save
files each achievement needs.

## Screenshots

![Achievement catalog in light mode, showing five games and all three achievement states](docs/screenshots/achievement-catalog.png)

![Achievement catalog in dark mode](docs/screenshots/achievement-catalog-dark.png)

![Space Quest V achievement details, showing the save folder, earned status and credits](docs/screenshots/achievement-details.png)

![Project credits, AI involvement and third-party licenses](docs/screenshots/credits.png)

## The idea behind it

I've always loved achievements in games. For me, they've been a way to say to
myself, “I finished this game.” When I really like a game on Steam, I still try
to earn 100% of its achievements so I can check off the whole game by Steam's
standards. Whether a game has achievements often affects whether I buy it. I
want to know if I'll be able to mark it as finished.

That turned out to matter a surprising amount to me, and I suspect I'm not
alone. While working on this project, I had a great time replaying *Space Quest V*
(1993) and *UFO: Enemy Unknown* (1994), also known as *X-COM: UFO Defense*. A big
part of the fun was knowing I'd have a way to mark them as finished afterward.

I hope this project gives others like me a reason to play their old favorites
again.

## Project principles

- **Give credit where it's due.** Credit the people whose work helped the
  project, even when their contribution was indirect. This includes direct
  contributions, assets such as icons, libraries and modules, and information
  from game wikis, official documentation, and other sources.
- **Respect games and their creators.** This project grew out of a love of
  games. Treat the games and the people behind them with respect. Disrespectful
  or discriminatory behavior is unacceptable.
- **Put people first in content creation.** Prefer making content by hand or
  buying work made by people. Keep the use of AI-generated content limited.
- **Favor open source.** When choosing tools or buying assets, prefer open-source
  options with licenses that allow free use.
- **Respect copyright.** The project omits game logos and screenshots to reduce
  the risk of legal claims.

## Use of AI

I used AI in parts of the project. Its role varied by area.

### Involvement scale

| Level | Role | Criteria |
| --- | --- | --- |
| 0 | No AI | The author works without AI. |
| 1 | Support | AI helps with tools and workflows without changing the content. |
| 2 | Advisor | AI gives advice, answers questions, and reviews work. The author creates and edits the content. |
| 3 | Assistant | The author creates the main content. AI edits it, creates supporting content, or both. |
| 4 | Collaborator | AI and the author create the main content together. The author independently makes substantial changes. |
| 5 | Freelancer | AI creates the main content. The author directs the work without making substantive changes of their own. |

### In this project

| Area | Role | How I used AI |
| --- | --- | --- |
| Idea | (2) Advisor | I talked through the idea, features, which games to support, and what was feasible. Who else was I going to talk to? =) |
| Code | (4) Collaborator | I wrote about 90% of the core by hand, with AI reviewing it at level 2 (Advisor). Later, AI wrote much of the supporting code, including tests, configuration, validation, and error handling, as well as substantial parts of the UI, which I then edited. Some game-specific save validators were written entirely by AI at level 5 (Freelancer). |
| Text | (3) Assistant | I drafted the main project text. AI edited it, often extensively, and created supporting material such as translations and other text about the project. |
| Audio | (0) No AI | The app has no audio. |
| Graphics | (3) Assistant | AI helped with the GUI’s visual design and code. The project uses no AI-generated images. |

**AI Usage Code** `24303`

## Roadmap

These four tracks can progress in parallel.

1. **Release on Steam and integrate Steam achievements.** Earning a Steam
   achievement will require buying the corresponding game on Steam.
2. **Add completion achievements for more games.**

   - ~~Space Quest V~~ **Done!**
   - ~~X-COM: UFO Defense~~ **Done!**
   - ~~X-COM: Terror from the Deep~~ **Done!**
   - X-COM: Apocalypse
   - Star Wars Jedi Knight: Jedi Academy
   - Heroes of Might and Magic
   - Heroes of Might and Magic II
   - GTA 2
   - ~~Assassin's Creed~~ **Done!**
   - Metal Fatigue
   - ~~Rogue~~ **Done!**
   - Commander Keen
   - Silver
   - Wolfenstein 3D
   - TRON 2.0
   - Dungeon Siege
   - Enclave
   - Majesty
   - Master of Orion II

3. **Improve the interface.** The current UI is a placeholder and needs more
   work.
4. **Explore new features.** This is the least defined track. I'm still deciding
   what it should include.

## A note on the implementation

I'm a hobbyist programmer, and I enjoy working on this project. Some of my
technical choices can be naive or less than ideal. That will probably stay
true as the project grows.

## Project structure

- [Core](src/done_that/core) handles the shared logic for loading the catalog,
  managing profiles, and checking achievements.
- [Catalog](src/done_that/catalog) contains the supported products, games, and
  achievements, along with their metadata and game-specific save validation.
  This is where new products, games, and achievements go. Some entries only
  need a configuration file. Others also need Python code.
- [GUI](src/done_that/gui) provides the PySide6 desktop interface and uses the
  core and catalog to display games and achievements and let you check saves.

## Technical details

### Development setup on Windows

#### Run without `dclimplode`

Use the `no-dclimplode` configuration if you want to run the app without building
or installing `dclimplode`. It excludes the Space Quest V achievement and loads
the rest of the catalog. For a fresh checkout, create an environment with Python
3.11 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m done_that --config no-dclimplode
```

#### Run the tests

Tests are organized into three suites:

- `tests/catalog/`: game-specific integrations, save-file validators, and save-folder detection.
- `tests/core/`: catalog loading, profile persistence and migration, ownership, and achievement logic.
- `tests/gui/`: interface behavior, navigation, and settings, using Qt in offscreen mode.

Catalog and core tests that use the application profile run with temporary
profiles rather than the user's real profile. Run the full suite or select
a suite by path:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest tests/catalog
.\.venv\Scripts\python.exe -m pytest tests/core
.\.venv\Scripts\python.exe -m pytest tests/gui
```

#### Run the full catalog

The default `all` configuration includes Space Quest V and needs the
`all-content` extra. On Windows x64, PyPI provides a
[`dclimplode` wheel for Python 3.11](https://pypi.org/project/dclimplode/0.0.1.0/#files).

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=dclimplode -e ".[test,all-content]"
.\.venv\Scripts\python.exe -m done_that --config all
```

If PyPI has no wheel for your Python version, follow the instructions for
[building `dclimplode` locally](#building-dclimplode-locally).

#### Start with an empty catalog

Select `local_with_nothing_else` to load only the local platform.

```powershell
.\.venv\Scripts\python.exe -m done_that --config local_with_nothing_else
```

Catalog configurations live in `src/done_that/core/configs/`. Each section uses
`mode = "all"`, `"none"`, `"only"`, or `"except"`. The `only` and `except` modes
take an `ids` list.

The app stores its save data at `%LOCALAPPDATA%\DoneThat\save.json`.
On first launch, if this file is absent, Done That reads the old
`profile.json`, migrates its data if required, and writes `save.json`.
The old file remains unchanged. Earlier versions use `profile.json` and
cannot overwrite the new save; progress made in an older version after
migration is not synchronized automatically.

#### Building `dclimplode` locally

Install the [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
with the **Desktop development with C++** workload. Then install the full
catalog. Pip builds `dclimplode` from source if a compatible wheel is unavailable.
The build constraints select a compatible `setuptools` version.

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade "pip>=25.3"
.\.venv\Scripts\python.exe -m pip install --build-constraint build-constraints.txt -e ".[test,all-content]"
```

### Build a standalone Windows executable

Run the build on Windows x64 from the repository root. Install PyInstaller and
the dependencies for the `all` configuration in `.venv`. If your Python version
needs to build `dclimplode` from source, follow the C++ Build Tools instructions
above and add `--build-constraint build-constraints.txt` to the install command.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[build,all-content]"
```

Run the build script to rebuild all three executables. It replaces outputs for
the same version after all three builds succeed. The output names include the
version from `pyproject.toml`, and the Windows file properties include the
version and author.

```powershell
.\.venv\Scripts\python.exe .\build_windows.py
```

- `build/release/DoneThat-0.3.0.exe` contains the full catalog.
- `build/release/DoneThat-no-dclimplode-0.3.0.exe` excludes the Space Quest V achievement.
- `build/release/DoneThat-debug-0.3.0/DoneThat-debug-0.3.0.exe` contains the full
  catalog and opens with a console. Keep the executable with the rest of its folder.
  Its separate save is stored in `_internal/done_that/profile/save.json` inside
  the debug build, not in the normal application data folder.

For individual builds, run PyInstaller with `DoneThat.spec` and a fresh output
directory.

Build a folder with a console to diagnose startup errors and check that the
catalog loads.

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --distpath .\build\manual .\DoneThat.spec -- --config all --debug
.\build\manual\DoneThat-debug-0.3.0\DoneThat-debug-0.3.0.exe
```

Build the single-file app and copy `build/manual/DoneThat-0.3.0.exe` to the test VM.

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --distpath .\build\manual .\DoneThat.spec -- --config all
```

Each executable starts with the configuration selected at build time. For a
build without `dclimplode`, install `.[build]` and pass `--config no-dclimplode`
after the `--` separator. The single-file output is
`build/manual/DoneThat-no-dclimplode-0.3.0.exe` for the manual command above.

## License

The original Done That code is available under the [MIT License](LICENSE).
Commercial and closed-source forks are allowed. Keep the copyright and license
notices with copies or substantial portions of the code. Public credit and a
link to the original project are welcome and optional.

Third-party dependencies and assets are governed by their respective licenses.
See the notices for the [core](src/done_that/core/licenses),
[GUI](src/done_that/gui/licenses), and individual
[achievements](src/done_that/catalog/achievements).
Contribution terms are in [CONTRIBUTING.md](CONTRIBUTING.md).
