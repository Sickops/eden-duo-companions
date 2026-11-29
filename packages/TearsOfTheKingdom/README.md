# The Legend of Zelda: Tears of the Kingdom companion

Title `0100F2C0115B6000`, supported game versions **1.0.0 – 1.2.1** (`082CE09B06E33A12`, `D5AD6AC71EF53E3E`, `B424BE150A8E7D78`, `9A10ED9435C06733`, `6F32C68DD3BC7D77`, `9B4E43650501A4D4`).
Companion 2.0.0 (Interactive Purah Pad Edition) for Eden Duo (`min_runtime: 22` or newer). For the read-only **1.0.0** companion (game version **1.4.3**), see the [tears-of-the-kingdom-1.0.0 release by aldotms89](https://github.com/igawa6/eden-duo-companions/releases/tag/tears-of-the-kingdom-1.0.0).

The Purah Pad moves to the second screen: equip gear, fuse materials, browse all 3 map layers, track shrines/koroks/bosses/quests/compendium, simulate upgrades, and fast-travel without interrupting gameplay.

- **Ready (`TABLETTE` — Purah Pad HUD)**:
  - Live mini-map following Link with coordinates (`X, Y, Alt`), region name, in-game clock, temperature, weather forecast, stealth, and active food buff.
  - Equipped Weapon, Bow, and Shield cards with attack/defense ratings, durability gauges, and attached Fuse info.
  - One-tap Purah Pad Abilities (`Ultrahand`, `Fuse`, `Ascend`, `Recall`, `Autobuild`, `Camera`), Sage Vow toggles, hearts/stamina, Zonai Energy Battery (`X / 16`), and currencies (`Rupees`, `Arrows`, `Zonaite`).
- **Map (`CARTE` — 3-Layer Hyrule Map)**:
  - Multi-layer map switching between **Sky**, **Surface**, and **Depths** with viewport-prioritized marker rendering.
  - Real-time completion tracking from save memory: **152 Shrines**, **120 Lightroots**, **15 Skyview Towers**, **900 Koroks** (`800` Hidden + `100` Carry `x2`), and **260 Major Bosses** across 7 families.
  - Category & `"To-Do Only"` filters, custom pins (`0/8`), **1-tap Fast Travel**, Blood Moon & Boss locator, and **Purah Sensor+** target picker.
- **Inventory (`SAC` — Live Pouch & Crafting)**:
  - **Weapons, Bows, Shields, Armor, Materials, Meals/Elixirs, Zonai Devices**.
  - Equip gear, save custom outfit sets, inspect Great Fairy upgrade requirements & track missing materials, simulate fusions, hold/fuse/attach materials & Zonai capsules, and browse the **Recipe Grimoire**.
- **Hyrule Compendium (`ENCYCL.`) & Adventure Log (`JOURNAL`)**:
  - Track all **509 Compendium entries** with missing/acquired filters and 1-tap Purah Sensor+ targeting.
  - Track all **285 Quests** across 4 categories with live status and map pinning.

The package ships **no game assets**: icons, map tiles, game font (decoded from `Font/Font.Nin_NX_NVN.bfarc.zs`), and localized game text are dynamically read and decoded from the player's own game files at runtime. All companion UI frames, gauges, and map marker icons are code-drawn.

## Layout

| Path | What it is |
|---|---|
| `dualscreen/manifest.json` | Pages, widgets, actions, page binds, and derived state. |
| `dualscreen/totk_font.txt` | Font selector (`nintendo_NTLG-DB_DH_002:30`) decoded at runtime from RomFS. |
| `dualscreen/<BUILD16>.json` | Per-build metadata for TotK v1.0.0 – v1.2.1. |
| `dualscreen/load-plans/` | Guest helper load plan for v1.2.0 (`min_runtime >= 19`). |
| `native/modules/0100F2C0115B6000.cpp` | Native companion module (`DecodeFont`, `LoadImage`, live memory sampling & actions). |
| `native/modules/totk_assets.cpp` | Runtime RomFS BNTX/ASTC/BFOTF decoder and procedural Purah Pad UI renderer. |

## Building the Package

```sh
python tools/totk/compile_totk_so.py
python tools/totk/build_totk_package.py
```

## Credits and feedback

Community companion by Sickops, built for igawa6's Eden Duo. Icons, map tiles, font, and game text are read and decoded at runtime from the player's own game files. [Support Sickops on Ko-fi](https://ko-fi.com/hyacinthejeandelsickops)
