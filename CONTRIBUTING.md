# Contributing to Done That

## Ways to contribute

You can help Done That without writing a line of code. If you know a game
well, tell us what counts as finishing it, where to save near the end, or how
different editions handle saves. A note like that can give someone else a
starting point for a new achievement.

- Suggest games, achievement ideas, or improvements to the app.
- Add games to the catalog, research save formats, or write save validators.
- Create artwork, write game descriptions and unlock instructions, or improve
  existing text.
- Translate the [interface](src/done_that/gui/locales) or the text in the
  [catalog configs](src/done_that/catalog).
- Report bugs or fix them. If a bug affects a particular game, include the
  edition you played and the steps that reproduce it.

An idea, a sketch, or a few notes from a playthrough are all welcome.

## How to add a game

Add these files under [`src/done_that/catalog/`](src/done_that/catalog).

1. Put the game metadata in `games/<game_id>/config.toml`. List the IDs of
   supported editions in `products`.
2. For each new edition, add `products/<product_id>/config.toml` and
   `product.py` in the same folder. The product config identifies the platform
   and lists likely save locations.
3. Add `achievements/<achievement_id>/config.toml` with the game ID in `game`,
   the achievement's name and description, and any instructions for players.
   Put the validator in `save_validation.py` in the same folder and expose its
   class as `Implementation`. The validator should read the saves without
   modifying them.

Follow the existing entries for package layout, including `__init__.py` in
new product and achievement folders. While a detailed guide is in the works,
use the [X-COM: UFO Defense achievement](src/done_that/catalog/achievements/x_com_ufo_defense_1994_done)
or the [Space Quest V achievement](src/done_that/catalog/achievements/space_quest_v_done)
as a starting point. The [README](README.md#development-setup-on-windows) covers
running the app and tests.

## Credits

Record credits under `[contributions]` in the relevant achievement's
`config.toml`, or in the [main catalog config](src/done_that/catalog/config.toml)
for contributions to the project as a whole. For core and interface dependencies,
use a top-level table for each contributor in
[`core/contributions.toml`](src/done_that/core/contributions.toml) or
[`gui/contributions.toml`](src/done_that/gui/contributions.toml).

- Credit the information sources you relied on, including wikis, documentation,
  and research by other players. Link to the specific material where possible
  and say what it helped you establish.
- Identify any third-party code or assets you used. Include the creator or
  project name, where the material came from, what you used it for, and its
  license. Put required notices in the `licenses/` folder next to the TOML
  file that defines the credit. Reference each notice by filename in the
  credit entry's `licenses` table.
- Add yourself as a contributor with a `project_contribution` entry. Use the
  name or handle you want displayed, describe what you contributed, and include
  a link if you'd like.

## Licensing

By submitting a contribution for inclusion in Done That, you license the
material you created for that contribution under the [MIT License](LICENSE).

Use third-party code and assets only when their licenses allow the project's
intended use and redistribution. Follow those licenses and include the required
copyright and license notices.

We'll keep this guide up to date as the project grows and add more detailed
instructions for contributing games and achievements.
