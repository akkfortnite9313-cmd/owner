# Brainrot design guide

Every brainrot lives in its own file `tools/creatures/<Id>.py`:

```python
from kit import *          # Model, helpers, accessories, colours
ID = "Bonkus"              # must equal the file name and the Id in src/shared/Config.luau

def build(stage=1):        # 1 = normal form, 2 = Mega (evolved) form
    m = Model()
    ...
    return m
```

`python3 tools/design_creatures.py` turns all files into `src/shared/CreatureModels.luau` (the game builds the
models from it at runtime) and `tools/preview/models.json` (same data for the preview renderer).

## Art direction
- Cute chibi **meme brainrot**: an animal/object mash-up with a big head, big glossy cartoon eyes, blush, an
  expressive mouth, and one or two signature accessories or food items. Bright, saturated, 2-4 main colours plus accents.
- **Original designs only.** Do not recreate existing meme characters (Tralalero, Tung Tung Sahur, Ballerina
  Cappuccina, Bombardiro, etc.), brands or logos.
- Smooth organic shapes: build bodies from overlapping ellipsoids (`m.E`), use cylinders/boxes/wedges for details.
  Limbs with `m.seg(p0, p1, d, colour, kind="E")`.
- Detail level: fur tufts, spots/patches, stripes, toes/claws, teeth, inner ears, belly patch, shoe laces, stitching,
  rims, gems... Every part must touch or sink into the body - nothing floats (use `Model.front()` to put things on
  an ellipsoid surface).

## Hard rules
| Rule | Value |
|---|---|
| Facing | the face looks toward **-Z** |
| Ground | feet/bottom at **y = 0** (the exporter drops the model onto the ground) |
| Size (stage 1) | about 4-7 studs tall, at most ~6.5 wide (X) and ~7 deep (Z) |
| Part budget | stage 1: **70-110** parts, stage 2: **100-150** parts (phones must stay smooth) |
| Mutations | pass `paint=True` on body/skin/fur parts (Gold/Diamond/Rainbow recolour them). Not on eyes, mouth, accessories |
| Blinking | every `m.eye(...)` / `m.eyes(...)` call passes `blink="<skin colour>"`, so the eye can blink in game |
| Materials | only names in `kit.MATERIALS` (SmoothPlastic, Neon, Glass, Metal, Foil, Fabric, Wood, Ice, ...). Neon = glowing |
| Effects | `m.fx.append("sparkle" | "fire" | "disco")` - optional, mostly for Legendary+ and Mega forms |

## Mega form (stage 2)
The evolved form of the same character, still clearly recognisable, but grander:
- unique evolved features for *this* creature (armour, wings, a bigger/fancier signature accessory, a glowing
  pattern, a sidekick, a throne, a cape...), not just a generic crown,
- more detail and a few Neon accents, maybe a more regal palette,
- do NOT scale it up yourself - the game already renders Mega forms 1.25x bigger.

## Checking your design
```bash
python3 tools/design_creatures.py --only <Id> --out tools/preview/tmp/<Id>.json
cd tools/preview
node shot.js heroes/<Id>_1.png "mode=hero&id=<Id>&stage=1&models=tmp/<Id>.json" 520 520 2
node shot.js heroes/<Id>_2.png "mode=hero&id=<Id>&stage=2&models=tmp/<Id>.json" 520 520 2
node shot.js heroes/<Id>_side.png "mode=hero&id=<Id>&stage=1&models=tmp/<Id>.json&yaw=90" 520 520 2
```
Open the PNGs and look at them critically (front, side `yaw=90`, back `yaw=180`). Fix floating parts, z-fighting,
parts poking through faces, unreadable silhouettes.
