# Supported games

Done That checks local save files from the Steam editions listed below. The
checks run without the Steam client, and earned achievements are recorded in
your local Done That profile.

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
