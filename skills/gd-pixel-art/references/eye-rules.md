# Eye rules by asset family

Each rule is a check the owner applied by eye, with a short reason. Walk the list for the family you touched, at 1x and x4-x6, alone and in composite, at every target resolution. Numbers are starting points, tune per game. A rule the game's art bible overrides is the art bible's call.

## Contents
- [Every family](#every-family)
- [Ground and terrain](#ground-and-terrain)
- [Vegetation](#vegetation)
- [Buildings and props](#buildings-and-props) ([grounding props](#grounding-props))
- [Derived states](#derived-states)
- [Units and animation](#units-and-animation)
- [Portraits](#portraits)
- [Effects and lighting](#effects-and-lighting)
- [Scene and cover art](#scene-and-cover-art)
- [Whole-screen composite](#whole-screen-composite)

## Every family
- [ ] **Scale ruler.** Measured against the person height and camera angle of the game. Why: objects drawn at "what fits the tile" made doors too small and arrows look like rockets.
- [ ] **Same voice as the approved sibling:** shading steps, light direction, outline, brightness band, detail level. Why: "pretty alone, out of place together" was the most frequent rejection.
- [ ] **Just enough detail to tell apart.** Count colours; over the family cap usually means over-detailed. Why: owners asked to remove detail far more often than to add it.
- [ ] **Parts read as what they are** at x4-x6 and at 1x.
- [ ] **Grounded:** nothing floats; contact shadow where it touches the ground.
- [ ] **No accidental pattern:** even rows, stripes at a fixed interval, the same instance repeated side by side.
- [ ] **Whole pixels, alpha 0 or 255**, no stray single pixels that mean nothing (`pixel_check.py`).
- [ ] **No drift from the approved baseline:** when changing an approved asset, say what is kept, and check it still matches the earlier approved look. A rebake must not move approved files: compare their hashes with the commit that approved them.
- [ ] **Meaning reads at game size.** An object that is historically right but that players do not recognise is wrong (a period mourning band of rope read as a metal ring; a plain white cloth band read at once). When history and the eye disagree, follow the eye and record the gap.
- [ ] **Colours from the right group.** A colour taken from the shared palette can still break the project's own colour-group rules (ground colours only from ground ramps): run the project's checker right after choosing colours, before drawing.
- [ ] **Placed where it can physically be.** Not over a tree canopy, a river or a road it does not belong on; check the placement in the composite capture.
- [ ] **No stray marks in flat areas of a render:** dots, triangles or rings in the middle of a flat surface are usually hidden geometry poking through (routes.md, 3D step 6), not a pixel problem. One or two inked specks of another colour inside a part are usually a lower layer showing through a gap between stacked blocks (routes.md, Layered assets).
- [ ] **No shade step equal to the background.** A shade that reuses the colour the art is shown on (the board ground, a portrait's frame fill) to save a palette slot reads as a hole in the figure. Give it its own colour; `pixel_check.py` notes it (`background-inside`) once the family's `background_colors` are set.
- [ ] **A band under 3 px is all edge.** A strap or band 2 px wide has no inside, so an edge-softening pass recolours all of it (a dark strap on skin read as a wrinkle). Make it 3 px, or keep the ink line on a dark band. The same holds where an outline pass inks every pixel of an upper layer that touches the layer below: a lock of hair or a moustache over skin needs 3 px or more to keep any hair colour inside (start it thick, joined to the hair mass, and taper); a 2-px moustache came out as an ink line that read as a smile.
- [ ] **The outline closes narrow gaps.** A gap of background narrower than about two outline widths plus one pixel (under 5 px with a 2-px outline) fills with ink and joins the two shapes: a lock of hair hanging 3 px beside the jaw read as a sideburn beard. Keep such gaps at 5 px or more, or move the item (under the chin); this holds for every item next to a face or a body.
- [ ] **Stains and splashes as a few offset blots,** not an even noise pattern: even noise on a small area lines up into a cross or a grid (a stain came out as a red cross).
- [ ] **Overlapping rows show their edges.** Plates, scales, shingles or tiles laid in rows: each row's lower edge sits in front of the row below by the plate's thickness, or the row in front hides it and the surface reads as smooth cloth. The first row meets the edge it hangs from (a shoulder, a ridge). Gaps drawn as dotted lines read as fur spots, and yellow plates as feathers. Draw the gap lines in an ink colour, not in the colour of a layer they cover (once that layer is hidden, the colour is a new one).

## Ground and terrain
- [ ] Ground carries colour variation in large areas, not per-pixel noise; dither only locally, never across the whole surface.
- [ ] Fields are curved plots with banks, not one square per tile; roads and rivers continue past the play area to the image edge.
- [ ] Tile colour cap (12 per tile is a starting point) with named exceptions recorded (junctions, river banks), not hidden by raising the cap.
- [ ] The playfield border does not read as a frame: no straight dark strip along an edge.
- [ ] Margins outside the play area are one scene with the board (bake once, crop), slightly darker so they read as not walkable; confirm with the owner that they read that way.
- [ ] The map obeys its own mechanic: a trodden path does not lead to a hidden spot; scenery does not suggest cover or routes the rules do not give.

## Vegetation
- [ ] All trees, bamboo and bushes share one brightness band and one shading recipe. Why: a darker bamboo set read as a second art set.
- [ ] Bushes in clusters with offset centres and varied sizes, never in even rows.
- [ ] Canopy may overhang the play area's edge to show a forest beyond, instead of adding tiles that change the rules.
- [ ] Dark areas come from forest mass and tree shadow, not from darkening the approved trees (two-step dark canopies "looked odd").
- [ ] Outline for vegetation is usually colour (darkest step of the neighbouring ramp), on the shadow side only and never along the ground-contact edge (roots).
- [ ] **Hue-shift foliage ramps:** shifting value while keeping hue constant produces dull, muddy greens. Shift shadows toward cool blue-green, midtones olive, and sunlit highlights toward warm yellow-green.

## Buildings and props
- [ ] Tall structures compressed linearly (about 0.5 of true height), so stacked parts still add up; door at least 0.7 of a person.
- [ ] Building types in one place stay visibly different (roof material, shape) and follow the reference.
- [ ] Contact: grass is a continuous strip hugging the wall base; the yard is bare ground merged with the surroundings, not an ellipse "rug".
- [ ] Shadow height comes from each column's real foot line, not one line for the whole sprite; no uniform ink line along the base.
- [ ] One shadow source per object: baked contact shadow or engine-cast shadow, never both.
- [ ] Big objects may span several tiles; a cart, a well, a sack sized against a person.
- [ ] Thin diagonals (stakes, spokes, poles) one shade step along their length, at most a one-step lighter tip. Why: a 2-px diagonal whose two columns used different steps made small clusters that broke the cap and read as noise.
- [ ] Damaged or burning states are the same building in stages (catching, blaze, collapse), not a new building. Aged or weathered detail on a normal state must not read as scorch or burn marks when the game also has a burned state.

### Grounding props
Props look "pasted on" when they ignore the ground under them. Check these six points on every standing prop and tree:
- [ ] **Shared sun:** every prop shares the exact same sun as trees and buildings — same cast-shadow vector, same shadow darkness, same edge style.
- [ ] **No continuous bottom outline:** never draw an outline along the ground-contact edge (the lowest opaque pixels per column and bottom 1-2 rows where a curved base meets turf); shade that base edge with the object's own dark step blended toward the ground colour.
- [ ] **Purposeful earth patches:** bare or worn ground around an object must have a physical reason (a yard leading from a door to a path, trodden earth around a well or water jar), never an arbitrary round dirt ring or isolated 1-px speckles on open grass (skip bare-earth marks unless they form a purposeful, coherent patch).
- [ ] **Contact shadow and 1-px sink:** small props get a 2-3 step dark contact shadow directly under the base and sit sunk by about 1 art pixel so the turf covers the foot. On mottled or speckled grass, a shadow only 1 step darker vanishes into the texture — step each underlying ground pixel down at least 2-3 steps along the ground ramp (preserving ground texture variation rather than filling one flat dark colour), and draw shadows as filled ellipses or shapes rather than thin horizontal scanlines (which read as stripes).
- [ ] **Irregular grass overlap:** overlap the base with uneven blades or tufts sampled from the **post-lighting ground grass colour** (after any global ground brightness pass), never an even strip that reads as a new outline.
- [ ] **Small transition details:** add tiny coherent connecting pieces (2-px clusters rather than stray single dots) around the base where they fit (stepping stones, pebbles, scattered straw).
- [ ] **Idempotent in the generator:** run the grounding step inside the asset's bake script immediately before saving so re-running never darkens or sinks the base twice.

## Derived states
A state or variant of an approved asset (damaged, burning, collapsed, open, lit, snowed on). The parent is the baseline; the state inherits its locks.
- [ ] The game shows this state: a code path or data entry selects it. Why: a full set of stages was drawn for a state the game never reached.
- [ ] Same canvas size and anchor as the parent; the foot line, the outline at the base and the contact shadow are unchanged (`compare_sheet.py --keep-rows N` against the parent; `--cols` for several assets at once). Why: a state that shifts by one row makes the building jump when it changes.
- [ ] The diff against the parent (`--diff`) covers only the parts meant to change; nothing drifts elsewhere.
- [ ] Same shading recipe, outline and brightness band as the parent; new materials (char, ash, rubble) use ramps from the palette, not new colours outside it.
- [ ] Effects that sit on the state (fire, smoke) are separate layers with a whole-pixel anchor in the parent's coordinates, judged on the parent in the engine.
- [ ] States of one asset differ visibly from each other at 1x (`compare_sheet.py` fails near twins in a row).
- [ ] The engine code and tests that load the new files still pass: run the project's full test suite once, at the hand-off.

## Units and animation
- [ ] Frames baked at bake time from a skeleton or rig; no runtime interpolation or rotation of pixel pieces. Why: 10-18 flicker beats per action, broken grid at the joints.
- [ ] Frame budget about 14 per unit type: idle 2, walk 4, attack 3, hit 2, down 3. Every frame held at least 100 ms.
- [ ] Movement on screen fast and even: one step under 1 second, linear, no slow creeping; clamp travel time so long moves do not exceed it.
- [ ] One facing plus a horizontal flip; anchors on whole pixels so the flip does not shift the figure.
- [ ] Outline drawn on the composed figure, not per layer (per-layer outlines double in thin gaps); a bake filter breaks accidental 2x2 outline blocks and removes orphans.
- [ ] Faction read by head silhouette plus colour, never colour alone; check greyscale and colour-blind views (colour difference dE2000 of 10 or more between factions and against the ground). Why: purple lost its red under colour blindness, bronze-green sank into grass.
- [ ] Mount coat varies by a hash, not by faction: do not give meaning to what has none.
- [ ] Plain cloth darker than skin, so the face reads.
- [ ] Leaders taller or broader than rank and file; unit classes have distinct silhouettes, not one template.
- [ ] Held props anchored to the hand per frame; a torch has a shaft, a wrapped head and a fist around it, and the weapon stays visible in the attack frame.
- [ ] Hit flash: white inside the outline, the ink outline kept, short flashes (around 60 ms on, 60 off, 60 on) alternating with normal frames; a newer flash cancels the older.
- [ ] Falling mounted unit: rider and mount part ways; the first two frames of variants differ visibly.
- [ ] Markers on a unit (selection, target) are not hidden by the unit itself.

## Portraits
- [ ] No sun-direction half-face shadow: on a face it reads as a scar. Use a flat base face with soft form shading. A light patch on the cheekbone reads as a scar too: keep highlights inside the skin ramp's soft steps. The same for the neck and thin limbs: side light turns a thin neck into a dark patch on one side, which reads as a bruise at x1; light them evenly or drop the shade. A cheekbone bump in the 3D base casts a small shadow blotch (about 5 px) that reads as a rash at 1x; a cleanup pass that only drops patches above a size, or only on one side, keeps it. Leave the bump out on new faces, or clean that area on the base before the parts go on.
- [ ] Base face plus feature boxes (eyes, brows, mouth, beard); expressions change features only, never re-render the person.
- [ ] Mouth is one solid ink stroke, no stray dots at the corners, at most 7 px wide at 64 px (aim for 6). A smile at 64 px is the two end pixels one row above the middle: a step that trims the mouth to one row per column drops them, so it must keep (or restore) them. A one-sided smirk keeps two rows on the raised side.
- [ ] Fear and alarm at small size sit in the brows (inner ends raised), the mouth (slightly open) and an overlay (a sweat drop), not in enlarged eyes: wide AI eyes read as staring, most of all on young and female faces. Keep the base eye shape and put a variant with the pupils moved one pixel sideways (a glance) on the sheet.
- [ ] A mouth under a moustache or a thick beard does not carry the expression: a change to its corners by code barely shows. Put the expression in the brows and the eye shape (narrowed, curved eyes for a smile; raised brows for fear), or make that variant by the AI route.
- [ ] A closed eye is a sagging lid (both ends high, the middle one row lower) with a row of socket shade above it: a straight row of ink reads as a narrow open eye, since open eyes at this size are only 1-2 rows tall too.
- [ ] Inner face lines never in the darkest skin step (they turn into scars and dirt); a nose ridge copied from a render reads as a scar.
- [ ] Wounds from the skin's own steps, not solid red. A solid red line reads as a symbol (three scratches became a red "#") and a one-colour bruise as a sticker. A light scratch is dried blood broken by dark skin; a deep one a continuous blood core with a dark skin shadow under it and a drop at the end; a bruise a small core, skin two steps darker around it and one step at the rim, a mottled edge and a second, offset lobe so it is not an oval. At most one new core colour: a dark wine red (the darkest step of a red ramp) reads as a bruise, a dark purple core as a hole.
- [ ] Sweat, tears and blush as a separate overlay layer: a sweat drop painted in skin colours reads as a pimple. Place a drop from a landmark clear of the eye (hanging from the outer end of the brow, lower down): one placed by free search sat against the eye. Place it per expression, not in one fixed box: with raised brows a drop at the brow's end joined it and read as a white patch, like a bandage, at x4; move it down to the outer cheek there, and ask the owner, since a drop on the cheek can read as a tear. Soot is ash grey in 2x2 clumps with a charcoal core: soot drawn with darker skin steps reads as blush or a bruise, and long streaks as scratches. Dust after a battle falls from above: most of it on the shoulders and the cheeks, on the hair only a sparse 1-2 rows along the top edge; spread evenly over dark hair it reads as camouflage spots. Drop isolated pixels after scattering any overlay.
- [ ] Eye whites as small clumps, not scattered single pixels (speckle). Eyes from an AI image at small size (64 px) speckle even after the pixel fixer: rebuild them as a bake step from an eye template placed at each iris, and test that the step is idempotent (a second run changes nothing). Find the whites against the skin around the eye, not by a fixed saturation limit: an AI image's cream whites sat just over the limit, were taken for skin, and both eyes read closed. Wide-open eyes keep a full ring of white around the pupil, which reads as a cartoon eye at x4: narrow the white for that person.
- [ ] Brows survive every pass: a sharpening or palette step can drop light (grey) brows; check them after each pass. A pass that forces feature lines to a fixed set (ink, white, one skin step) turns grey or salt-and-pepper brows dark: take line colours from a ramp the person already has (grey hair, grey brows). This defect came back after a hand fix: pin it with a test on an old face.
- [ ] Age marks belong to the person, not the kit: line work made for an old face (hollow cheeks, shade under the eyes) ages a young one. Give lines per person, and tell an AI step what to leave out ("no hollow cheeks, no shade under the eyes").
- [ ] Cloth never uses the skin ramp (it reads as bare skin); give it its own ramp.
- [ ] Front-facing beats 3/4 at small sizes (3/4 squashed the eyes and read as sly).
- [ ] Each person has a silhouette mark (headwear, hair, beard shape); face width can be a per-person data field. Why: "everyone shares one face" was the main weakness of a code portrait kit. A hair block shared by the set can hide a flat hairline under headwear; a bare-headed person needs a hair shape of their own.
- [ ] Beard and hair stay shapes, not rectangles; check after every structural change. Facial hair has a minimum size per part, kept in a table: a horizontal moustache came out as a square ink bar, a beard strand under 1.5 px radius as a "T", a round dark chin tuft as an open mouth (a tapered, pointed tube read as a beard). With a 2-px outline a long beard needs a radius of about 4.4 px or more (at 3.2-3.6 the outline ate the inside and left a column about 5 px wide); a chin tuft is dropped, or made 4 px long or more and tapered. Hair along the cheeks reads at 1x only where it sticks out past the face's edge, by at most 4 px and tapered to a point; inside the edge the outline swallows it. The free skin around the chin under a moustache is small (about 30 px on one face): print that area as a character map before placing strands, and drop any strand that does not lie wholly inside it (a strand cut short becomes a lone dot that reads as a freckle). Light strands over hair (grey strands on dark hair) are short 4-connected runs of 2-4 px, not 1-px diagonal steps: diagonal strands were counted as orphans (over the family ceiling) and blurred at 1x, while connected ones read clearly with half the orphans.
- [ ] Headwear sits on the hair and inside the frame. A cap built on the skull clips into fuller hair (leaving only the top piece showing and causing dark or off-colour artefacts at the temples) or lets hair poke out in front: wrap it to the hair's outer contour (routes.md, Layered assets). A close-fitting cap over the hair with no distinct top or crown structure reads as a modern knit beanie (keep the defining top structure for period headwear). A pointed hat at head size sinks into the hair dome and only the brim shows: make it a cloth cap over the hair with a small cone on top. Count the rows between the brows and the brim before choosing the brim: one free row gives a one-row shade, two need a higher brim that shows the forehead. A tall hat stays below the frame's top row (at row 0 the frame cuts its outline, invisible at x4 and found only by measuring), so the heights left to choose from may be only a few pixels apart. Ties drawn on the hat's own layer get no boundary line and read as small wings at 1x. A dark cap on dark hair vanishes even when its band uses another colour: lighten the cap body at least one step above dark hair (for example warm or slate grey) or give its rim a light edge line; conversely, dark headwear on light or silver hair already separates and does not need lightening. When a face is near its colour cap, borrow colours already on the face or outfit (hair colour for an upper tier, collar trim for a rim). If several attempts at an unfamiliar period shape all miss, pause and study the shape at the target pixel size before iterating further. A dark band set low shows a 2-px strip of skin between two ink lines that reads as a light liner: change its colour, or make it wide enough to cover the hairline. A soft cloth cap bulges 1-2 px at the middle of its sides (straight vertical sides read as a metal helmet; a high bulge swallows knots and ties), and its **bottom edge curves along the hairline** with a slight sag and gentle base flare: a straight horizontal bottom row on a cylindrical cap reads as a rigid tin can or box even when colours are right, while a curved rim also hides stray forehead hair peeking below it. Cloth folds belong on the same unoutlined layer at one shade step darker with enough width (at least ~0.7 px at render scale so they do not break into dashed bricks): folds on an outlined layer read as paper-bag or envelope creases. A wide hair dome pushes the cap's shoulder step up by about 2 rows; to lower it, flatten the hair under the item.
- [ ] Hair parts read against the head's silhouette. A knot or bun stacked on the crown merges into one shadow with the hair and reads as a round cap: make it stand clear, overlapping by about 1 px, off the centre line. A lock that hangs out past the hair's edge by more than half a pixel turns the head into a mushroom. Hair over a shoulder sits at the coat's surface depth minus 1-2 px or the coat covers it; a knot behind the shoulders rises 6-7 px above the shoulder line or it vanishes.
- [ ] 2-px ink outline keeps the silhouette against any background; a 1-px colour outline lost it.
- [ ] No long thin line running parallel to the outline within 2 px (a chin strap along the cheek, a rim along the jaw): it reads as a second outline. Drop it, or keep only the part away from the outline (under the chin). A contrasting liner showing along a helmet's cheek guards read as two painted streaks down the face: show the liner only at the brow and keep the guards in the metal colour.
- [ ] Portrait colours stay off the board's faction colours: a bright clothing colour close to a faction's colour on the board reads as that faction. Step it down (a deeper step of the ramp) and check the portrait and the board side by side.
- [ ] Soft items around the neck (scarf, fur collar) are wider than the neck, with an uneven edge (alternating large and small bumps) and a liner under them that fills the gap: a thin ring blurs into a grey patch with white specks at 64 px.
- [ ] Rank and status read from the number of layers and repeated details (several collar layers showing, a row of stitch dots along an edge, a standing collar behind the neck), not from the size of one colour area: a single wide trim did not read as rank.
- [ ] Role comes from the outfit or the pose, not from an item pinned on. An item on the chest with no reason in the scene (a purse, a string of coins, a tag) reads as pasted on. When an item stays, at 64 px it needs a radius of 4 px or more to read as a shape, small beads strung together read as one band, and an item in the collar's tone is lost against it.

## Effects and lighting
- [ ] No placeholder primitives: nested triangles for fire, round blobs for smoke, a 4-point star in a circle for a hit spark.
- [ ] Fire as 2-3 big tongues with a bright core, not loose particles across a roof.
- [ ] Smoke starts at a tongue tip, is continuous, drifts with the wind from the base, and fades by removing pixels (quanta), not by alpha.
- [ ] Effects sized to their object (a one-tile fire on a 2x2 house looks tiny) and at most about 1.5 tiles tall so they do not cover units.
- [ ] Two layers: a lit layer (smoke, logs, dust, water: receives light) and a self-lit layer (flame, coals, spark cores); no baked glow pool on the ground once real lights exist.
- [ ] No baked glow on the self-lit layer that washes out a light-coloured parent (a pale wall that loses its texture). Before tuning the runtime light, render it at a few strengths (for example 1.0, 0.6, 0.4): if the look barely changes, the cause is baked into the art; fix the layer, not the light.
- [ ] The self-lit layer sits outside any darkening material or shader of its parent layer (a night shader on a margin layer darkened the glow too): give self-lit objects their own layer with no such material.
- [ ] A small effect has enough pixels to differ between frames; when frames come out identical, enlarge the effect or cut the frame count (`compare_sheet.py --strip W` shows the twins).
- [ ] Effect colour cap per frame (12 is a starting point) and a recorded orphan exception for sparks. Say which scope the cap means: per frame (`frame_width` or `frames` in the family's rule) or for the whole strip (no frame key; frames then share one cap, so a strip of varied frames needs a higher number). Mixing the two up either hides over-coloured frames or fails a clean strip.
- [ ] Frames stay inside their cell: no opaque pixel cut by the frame edge, the same anchor in every frame (`compare_sheet.py --strip W` lays the frames side by side).
- [ ] Light computed at art resolution (or a whole fraction of it), sampled at pixel centres, then scaled by a whole number; each pass has the right texture filter.
- [ ] Night stays readable: about 84 % dark pixels with fires lit, not 90 % or more; measure under the conditions the player sees (with the fires) and say how it was measured.
- [ ] **Time-of-day directional variants:** when sun direction shifts across the day, pre-shaded single-sun sprites break orientation and pre-darkened night sprites double-darken under night ambient. Bake directional variants plus an unlit night variant at normal material brightness, keep contact shadows in every variant, and include a runtime-ambient simulation row on the review sheet ([lighting-variants.md](lighting-variants.md)).
- [ ] Dawn and dusk by colour only: fog bands read as a light streak and cover bridges and boats.
- [ ] No dither on light gradients if it flickers or doubles rings; at a large palette, banding is milder than flicker.
- [ ] Info overlays (tile marks, ranges) are not lit by the scene light.
- [ ] Judge every effect in motion. GIF frame delays are whole hundredths of a second (a 83 ms frame becomes 80 or 90): judge timing in an engine clip, or pick timings that are multiples of 10 ms for a GIF preview.

## Scene and cover art
- [ ] Parallax moves in whole art pixels with timing by frame count; no slow sub-pixel drift (pixels jump out of rhythm).
- [ ] Night and alternate-light variants derived by code from the approved day image, not redrawn (a redrawn night changes the buildings).
- [ ] When the owner says "too crude", add depth cues first (overlap, value steps by distance, contact shadows), not more detail.
- [ ] Composition chosen per scene from a sheet; the same named character looks the same in every scene.
- [ ] **Small figures read as people, or are left out.** Background figures 6-15 px tall, drawn by code or shrunk from a larger sprite, came out as lumps with a head, and seated ones as boxes. At any size a figure shows head, shoulders, arms and legs, has a shadow at its feet and a pose with a reason (working, walking, watching something). Draw small figures at their size rather than shrinking them; find on a sheet the height below which they stop reading, and place no people under it.
- [ ] **Ask what stands where it has no reason.** Walk the scene asking what or who stands where it would not: a lamp alone in the middle of a yard, an object cut in half by the frame edge, a white blade that reads as a letter. Move or remove it before polishing.
- [ ] Scene resolution is bounded by the pixel rule: one art pixel at least 2 screen pixels at the smallest target resolution.
- [ ] Store capsules legible at their small sizes (for example 231x87, 184x69, 120x45 for small capsule formats): check each at real size; texture-heavy styles fail when small.

## Whole-screen composite
- [ ] Captured in the engine at every target resolution, with the real HUD.
- [ ] Screen noise: UI overlays (dot grids, hatching on every tile, permanent marks) were the main source of speckle; show them only on selection and danger.
- [ ] A screen-level light/dark target, if the game has one, is measured on the capture, not on tiles; reach it by changing the world (forest, shade, contrast), never by darkening approved art or adding a dark strip. Block-based metrics saturate: darkening an already dark area does not raise the score.
- [ ] Families sit together: the screen reads as one game, units stand out from the ground (contrast check), text and markers stay readable.
- [ ] Nothing important hides under UI or effects.
