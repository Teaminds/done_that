# Supported games

Done That checks local save files from the Steam editions listed below. The
checks run without the Steam client, and earned achievements are recorded in
your local Done That profile. If you select a save folder manually, make sure
the supported edition is marked as **Owned** before clicking **Check**.

## Rogue (1980)

**Experimental support.** The score-table format has been checked against a
real Steam installation, and the victory criterion has been tested with
synthetic data. A real winning score entry has not yet been verified.

- **Edition** — Epyx Rogue 1.49 for MS-DOS on Steam (AppID 1443430).
- **Achievement** — *"Rogue (1980)" is done!* Find the Amulet of Yendor on level
  26 and return to the surface alive. Open the high-score table after the win
  and let the game create the score file if prompted. In Done That, select the
  folder containing `ROGUE.SCR` or the Rogue installation folder (where the
  table is at `c/ROGUE/ROGUE.SCR`), then click **Check**. The table keeps the
  ten highest scores, so later scores can displace a winning entry.
- **Builds** — Available in both `all` and `no-dclimplode`.

## Space Quest V (1993)

- **Edition** — The 2016 version of *Space Quest Collection* on Steam.
- **Achievement** — *"Space Quest V (1993)" is done!* Save in the transporter
  room during the final evacuation. Select the folder containing `SQ5SG.DIR`
  and the numbered `SQ5SG` save files, then click **Check**.
- **Dependency** — Done That uses `dclimplode` to decompress the save data.
  To run from source, follow the [full catalog setup](README.md#run-the-full-catalog).

**Space Quest V is unavailable in the `no-dclimplode` build.**

## X-COM: UFO Defense (1994)

- **Edition** — The original game (*UFO: Enemy Unknown*) as distributed on Steam.
- **Achievement** — *"X-COM: UFO defense (1994)" is done!* Win the final
  mission at Cydonia. Select the game folder containing `MISSDAT/MISSION2.dat`
  with the mission result, then click **Check**.
- **Save format and builds** — The check expects the original game's mission
  result file. It has no game-specific dependencies and is available in both
  `all` and `no-dclimplode`.

## X-COM: Terror from the Deep (1995)

- **Edition** — The original DOS game distributed with DOSBox on Steam (App ID 7650).
- **Achievement** — *"X-COM: Terror from the Deep (1995)" is done!* Win the
  third stage of T’Leth. Select `TFD` or its parent folder and click **Check**
  immediately after the victory cinematic, before starting another battle or
  a new campaign.
- **Save format and builds** — The check reads `MISSDAT/MISSION2.DAT` to
  confirm victory on the third stage. Verified on Steam build 251843 after
  finishing the campaign, watching the victory cinematic, and exiting the game.
  A clean installation can be selected before `MISSION2.DAT` exists. The check
  is available in both `all` and `no-dclimplode`.

## Assassin's Creed (2007)

- **Edition** — [Assassin's Creed: Director's Cut Edition](https://store.steampowered.com/app/15100/Assassins_Creed_Directors_Cut_Edition/)
  (2008) on Steam, registered as a local product with App ID `15100`.
- **Achievement** — *"Assassin's Creed (2007)" is done!* Win the final fight and watch the credits
  to the end. Select the game's `Saved Games` folder and click **Check**. Any save
  in that folder that confirms completion will unlock the achievement.
- **Save folder** — `%APPDATA%\Ubisoft\Assassin's Creed\Saved Games` on Windows.
- **Save format** — Done That checks `.sav` files for the campaign completion
  flag and the final fight and credits markers observed in PC Director's Cut saves.
