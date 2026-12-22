# Wrong Century

A 2D platform brawler for one to four players on one screen. Sixteen fighters from different eras, a caveman to a modern soldier. Each fighter and each arena is made in the art of its own time: cave paint, mosaic, glazed brick, stained glass, woodblock, copper engraving, a wanted poster, a night-vision feed.

## Run it

There is no build step. The game loads files, so it needs a web server rather than a double click:

```
python3 -m http.server 8000
```

Then open <http://localhost:8000>. Any other static server works too, GitHub Pages included.

## Controls

| | Alone | Two on one keyboard: player 1 | Player 2 | Gamepad (Xbox) |
|---|---|---|---|---|
| Move and aim | WASD or arrows | WASD | Arrows | Left stick or d-pad |
| Jump | Space | Space | N | A |
| Light | J | F | J | X |
| Heavy, hold to charge | K | G | K | Y |
| Skill | L | H | L | B |
| Block and parry | I | R | I | LT or RT |
| Dodge and break free | Shift | Left Shift | O or right Shift | RB |
| Legend | U | T | U | LB |

Light, heavy and skill each change with up, down, forward and back. Light and heavy change again in the air. "Fighters and moves" in the menu plays every move and shows the buttons for it.

## How a fight works

- **Combos.** A light that lands goes into another light, a heavy, a skill or a jump. A heavy that lands goes into a skill. The same hit cannot be used twice in one string, and hits hold the rival for less time the longer it goes on.
- **Getting out.** Dodge while being hit to break free. It takes 16 seconds to come back.
- **Parry.** Raise the block within 0.13 s of the hit. The attacker staggers and time slows for everyone but you. Parried shots fly back faster.
- **Perfect dodge.** Dodge at the last moment for slowed time and a stronger next hit.
- **Perfect release.** Let go of a charge the instant the ring closes.
- **Clash.** Two similar attacks that meet cancel out.
- **Breakable arenas.** Smash the posts and the platform falls on whoever is below. Crates can hold food, or a lucky coin that stops one big hit.
- The wildest moment of each match is framed and replayed on the results screen.

## Where things are

| File | What it holds |
|---|---|
| `cast.js` | The fighters and all their moves. Most tuning happens here |
| `sim.js` | The rules: movement, hits, blocking, projectiles, breakable arenas, computer opponents. Runs without a browser |
| `arenas.js` | Platforms, posts and props for each arena |
| `anim.js`, `rig.js` | Poses and the jointed figures |
| `view.js`, `pics.js` | Drawing |
| `moves.js` | The move list and button names |
| `audio.js` | Sound effects and music playback |
| `main.js`, `index.html` | Menus, input and the loop |
| `assets/` | Baked art, portraits, fonts and music |
| `tools/` | How the art and music are made, and balance tests |

`npm run balance` plays 480 matches between computer opponents and prints how often each fighter wins, where 1.00 is an even share. The `POWER` table at the top of `sim.js` holds the result of that tuning.

## Remaking the art and music

The figures are drawn as flat shapes (`tools/shapes.js`, `things.js`, `arena.js`), then turned into each medium by image filters (`tools/media.py`).

```
npm i playwright && npx playwright install chromium
pip install numpy opencv-python pillow tinysoundfont

node tools/export.mjs && python3 tools/bake.py          # fighters, objects, props
node tools/rig.mjs                                       # joints, after changing shapes
node tools/exarena.mjs && python3 tools/bake_arenas.py   # arenas
node tools/portraits.mjs                                 # menu portraits
python3 tools/songs.py                                   # music
```

The music needs ffmpeg and the MuseScore soundfont `MS Basic.sf3`, saved as `tools/ms.sf3`. It is 51 MB, so it is not in this repository. Get it from the [MuseScore source](https://github.com/musescore/MuseScore/tree/master/share/sound).

See [CREDITS.md](CREDITS.md) for tunes, fonts and sounds.
