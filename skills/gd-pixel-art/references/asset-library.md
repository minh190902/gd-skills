# Asset library: names, folders, loose pieces, renames, retiring

Use this when adding art to a game that already has many pictures, building a large scene, renaming assets in bulk, or clearing out old art. The aim is that anyone can find a piece, reuse it in another scene, and change it later without breaking something that nobody notices.

## Contents
- [Names](#names)
- [Folders and the catalog](#folders-and-the-catalog)
- [Scenes are built from loose pieces](#scenes-are-built-from-loose-pieces)
- [Renaming in bulk](#renaming-in-bulk)
- [Retiring old art](#retiring-old-art)

## Names
Fix one pattern for the whole game, write it in the art rules, and let a test hold it. A starting point:

`<thing>_<variant>_<season>_<hour>_<layer>`: lower case, underscores, one language, parts that do not apply left out.

| Part | Write | Example |
|---|---|---|
| Thing | the plain full word, no private abbreviation; proper names keep one agreed spelling | `barn`, `fishing_boat` |
| Variant | letters for different designs, numbers for copies of one design | `barn_b`, `sacks_3` |
| Size | a word that says which ruler it was drawn to | `barn_full`, `barn_compact` |
| Season, hour | only when it differs from the default | `barn_winter`, `ground_dusk` |
| Layer | masks, glows, shadows and other helper images | `barn_winter_glow` |

- **No version or ticket numbers** (`_v8`, `r3`, `final2`) in a file the game loads. They mean nothing a month later, and the next version makes the name a lie. Versions belong in history and in the raw-art store.
- **Same word for the same thing everywhere:** art file, card, bake script, data key. Two words for one season is enough to make a lookup miss.
- **Test the names:** a word list of allowed terms and proper names, and a check that fails on anything else. Without the test the old habits are back within weeks.

## Folders and the catalog
- **The id of a piece is its file name**, unique in the whole library. The folder only stores it. Two pieces with one name in two folders is an error, even when they are different kinds of thing.
- **One catalog file maps id to file.** Game code and bake scripts ask the catalog for an id. Neither joins a folder and a name by itself. Then a piece can move to a better folder without touching code.
- **A script writes the catalog** from the folder, keeps fields added by hand (size, view, source script, scene it came from), and has a check mode that fails when catalog and folder disagree.
- **Group by kind of thing** (`boat`, `fence`, `tree`), not by the scene that first needed it. Seasonal and lighting versions keep the same id in a parallel folder, so the code changes season without knowing names.
- **Files of one map stay together** in that map's folder, with short names (`ground`, `margin_winter`): the folder already says which map.

## Scenes are built from loose pieces
- **Everything a large scene shows as a thing has its own picture in the library**, not only a place in the baked background. Reasons: the next scene can use it, and only a separate picture can move. A tree painted into the background never sways.
- **Decide before baking what will move or be reused:** trees, flags, smoke, cloth, water, vehicles, anything a character walks behind. Give each its own layer from the start. Cutting it out of a finished picture later means painting what was hidden behind it.
- **Look in the library first.** For a new scene, list the things it needs and mark each one: in the library, close enough to adapt, or missing. Show the owner only the missing ones.
- **Do not copy a drawing function into a second scene.** Two copies drift apart, and a fix lands in one.
- **The library copy obeys the shared palette.** When a scene has its own approved colours, keep that scene's version beside the scene under the same id, and keep the clean version in the library.
- **A check compares the two:** draw every loose piece again and compare with the stored file, and fail when a scene shows a piece the library does not hold.
- Colours alone can pass while the picture is wrong, so put the loose pieces on one contact sheet and look at them: half a cart, a missing shadow or a cut edge shows at once.

## Renaming in bulk
Paths that are put together while the game runs (`folder + kind + season`) are the danger. A text search does not find them, and many games skip a missing picture without an error. The rename looks finished and a scene is missing its trees.

1. **Write the missing-art test first**, before any rename. It collects every picture the game can ask for, combined names included (every kind, season, hour, state), and fails when the file is not there. Known gaps go on an allow list, each with its reason. Run it before the rename so it starts from a known state.
2. **One table, old name to new name**, made by a script from rules, never typed by hand. The script reports clashes (two old names becoming one) and must report none. Keep the table in the repo: later it is how people look up an old name.
3. **Dry run each rule.** List the files that will move, the full paths that will be rewritten, and the bare names that need a person. Short names and names that are also ordinary words are never replaced blindly.
4. **One rule, one commit.** Move with version control so history follows, together with the engine's sidecar files (import settings, ids). When something breaks, one rule is undone, not all of them.
5. **Prove that no picture changed:** same bytes before and after, by hash. A rename commit that also touches pixels cannot be reviewed.
6. **Prove that the bake scripts still find their inputs:** bake one map or unit that uses the renamed pieces and compare byte for byte. When the output already differed before the rename, say so and compare with a bake from the commit before it.
7. **Keep ids that are stored in saves.** Either leave them alone and write down that this is on purpose, or change them together with a save migration.
8. **Raw art outside the repo keeps its old folder names.** A small table from new name to raw folder is cheaper and safer than renaming the store.
9. **Order the tests by cost.** After each rule: the missing-art test, the name test and the tests of the touched area. The full suite and the long bakes run once, when all the rules are in.
10. **Then the documents.** Search the living documents with the table, not from memory. Leave logs and past decisions as they were written: they describe that day, and the table explains the names.

## Retiring old art
Old art is moved out of the repo, not deleted, and the owner chooses.

1. **Collect evidence per picture:** which code, data, bake script and test names it, combined names included. "Nothing found by a text search" is weak evidence by itself. The stronger test: hide the picture, bake what might use it, and compare the bytes.
2. **Make a numbered sheet** in three groups: move out, keep, ask. Say in plain words what each picture is, where it was used and what replaced it. Finished art that has no place in the game yet belongs under "ask", never under "move out".
3. **Wait for the answer**, by number. Silence on a number is not a yes.
4. **Copy, verify, then remove.** Copy to the store outside the repo under the same relative path, compare the hashes of both sides, and only then remove the files from the repo, in a commit of their own that names the store folder.
5. **Follow up:** run the missing-art test, bake what was near it, and update the provenance table (moved to where, when, why).
