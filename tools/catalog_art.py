"""The catalog page's pictures: the game's own zone icons, moment and style icons, and Forever's loading-screen drawings.

(2026-12-11, Sky: "make it a cool interface use wow assets from git repos that are open".) They are Blizzard Entertainment's
artwork. They are not part of FreeRock and not covered by this repository's licence, so they are never committed: this fetches
them into var/listen/catalog-art/ (on the assets drive, served by the server under /listen/catalog-art/) from a public mirror of the
game's interface art, pinned to one commit of its `forever` branch, and writes manifest.json there, which the page reads. The
page says whose they are. Without them the page draws plain tiles.

    cd app && uv run --no-sync python ../tools/catalog_art.py            fetch what is not there yet, write the manifest
    ... python ../tools/catalog_art.py --again                            fetch everything again

A picture the mirror does not have is said, the others are fetched, and the tool ends with 1.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

VAR = Path(__file__).resolve().parent.parent / "var"
# https://github.com/Gethe/wow-ui-textures, branch "forever", as it stood on 2026-11-29.
COMMIT = "04522546e468ac33a7685d5ee5a5f47a9404da76"
MIRROR = "https://raw.githubusercontent.com/Gethe/wow-ui-textures/%s/" % COMMIT
CREDIT = ("Zone, moment and style icons and the loading-screen drawings are Blizzard Entertainment's artwork from World of Warcraft, "
          "shown from a public mirror of the game's interface art (github.com/Gethe/wow-ui-textures). They are not part of FreeRock.")

# A zone of the atlas (its slug) -> its icon in the mirror's ICONS folder (the names are case-sensitive there).
ZONES = {
    "alterac-mountains": "Achievement_Zone_AlteracMountains_01", "arathi-highlands": "Achievement_Zone_ArathiHighlands_01",
    "ashenvale": "Achievement_Zone_Ashenvale_01", "azshara": "Achievement_Zone_Azshara_01", "badlands": "Achievement_Zone_Badlands_01",
    "blasted-lands": "Achievement_Zone_BlastedLands_01", "burning-steppes": "Achievement_Zone_BurningSteppes_01",
    "darkshore": "Achievement_Zone_Darkshore_01", "darnassus": "Achievement_Zone_Darnassus", "deadwind-pass": "Achievement_Zone_DeadwindPass",
    "desolace": "Achievement_Zone_Desolace", "dun-morogh": "Achievement_Zone_DunMorogh", "durotar": "Achievement_Zone_Durotar",
    "duskwood": "Achievement_Zone_Duskwood", "dustwallow-marsh": "Achievement_Zone_DustwallowMarsh",
    "eastern-plaguelands": "Achievement_Zone_EasternPlaguelands", "elwynn-forest": "Achievement_Zone_ElwynnForest",
    "felwood": "Achievement_Zone_Felwood", "feralas": "Achievement_Zone_Feralas", "hillsbrad-foothills": "Achievement_Zone_HillsbradFoothills",
    "ironforge": "Achievement_Zone_Ironforge", "loch-modan": "Achievement_Zone_LochModan", "moonglade": "Spell_Arcane_TeleportMoonglade",
    "mount-hyjal": "Achievement_Zone_Mount Hyjal", "mulgore": "Achievement_Zone_Mulgore_01", "orgrimmar": "Spell_Arcane_TeleportOrgrimmar",
    "redridge-mountains": "Achievement_Zone_RedridgeMountains", "searing-gorge": "Achievement_Zone_SearingGorge_01",
    "silithus": "Achievement_Zone_Silithus_01", "silverpine-forest": "Achievement_Zone_Silverpine_01",
    "stonetalon-mountains": "Achievement_Zone_Stonetalon_01", "stormwind-city": "Spell_Arcane_TeleportStormWind",
    "stranglethorn-vale": "Achievement_Zone_Stranglethorn_01", "swamp-of-sorrows": "Achievement_Zone_SwampSorrows_01",
    "tanaris": "Achievement_Zone_Tanaris_01", "teldrassil": "Achievement_Zone_Darnassus", "the-barrens": "Achievement_Zone_Barrens_01",
    "the-hinterlands": "Achievement_Zone_Hinterlands_01", "thousand-needles": "Achievement_Zone_ThousandNeedles_01",
    "thunder-bluff": "Spell_Arcane_TeleportThunderBluff", "tirisfal-glades": "Achievement_Zone_TirisfalGlades_01",
    "un-goro-crater": "Achievement_Zone_UnGoroCrater_01", "undercity": "Spell_Arcane_TeleportUnderCity",
    "western-plaguelands": "Achievement_Zone_WesternPlaguelands_01", "westfall": "Achievement_Zone_WestFall_01",
    "wetlands": "Achievement_Zone_Wetlands_01", "winterspring": "Achievement_Zone_Winterspring",
    # A place seen in play that the atlas does not list.
    "city-of-dalaran": "Spell_Arcane_TeleportDalaran",
}
# Zones new in Forever have no icon in the mirror: the page draws its own tile, or a cut of a loading screen (HERO_ZONES).
NO_ICON = ("riverglades", "shen-dralas", "zephras-isle")
# A kind of place -> the icon of a zone that is one.
KINDS = {"pastoral": "Achievement_Zone_ElwynnForest", "highland": "Achievement_Zone_ArathiHighlands_01", "haunted": "Achievement_Zone_Duskwood",
         "desert": "Achievement_Zone_Tanaris_01", "jungle": "Achievement_Zone_Stranglethorn_01", "infernal": "Achievement_Zone_BurningSteppes_01",
         "regal": "Achievement_Zone_Ironforge", "mystic": "Achievement_Zone_Ashenvale_01", "marsh": "Achievement_Zone_DustwallowMarsh",
         "coast": "Achievement_Zone_Darkshore_01", "frozen": "Achievement_Zone_Winterspring"}
# The moment a song is for -> an icon.
ROLES = {"wander": "Ability_Mount_RidingHorse", "town": "INV_Misc_Bell_01", "ember": "INV_Drink_05", "depths": "INV_Pick_02",
         "night": "Spell_Nature_StarFall", "camp": "INV_Camelot_Camping_WelcomingCampfire", "storm": "Spell_Nature_CallStorm",
         "battle": "Ability_Warrior_BattleShout", "boss": "INV_Misc_Head_Dragon_01", "battleground": "INV_BannerPVP_02"}
STYLES = {"knight": "INV_Axe_2H_UndeadGuitar_C_01", "warcraft": "INV_Misc_Horn_02", "house": "INV_Gizmo_GoblinBoomBox_01"}
# Forever's loading-screen drawings (2992 x 1684 with empty bands above and below): cut to the drawing, 1920 wide, as JPEG.
HERO = {"eastern-kingdoms": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_EasternKingdom.PNG",
        "kalimdor": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_Kalimdor.PNG",
        "zephras-isle": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_ZephrasIsle.PNG",
        "dalaran": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_Dalaran.PNG",
        "old-ironforge": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_OldIronforge.PNG",
        "ruins-of-lordaeron": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_RuinsofLordaeron.PNG",
        "excavation": "Glues/LOADINGSCREENS/Camelot160/Main/LoadScreen_Camelot_Excavation.PNG"}
# A zone whose picture is a square cut from the middle of a loading screen.
HERO_ZONES = {"zephras-isle": "zephras-isle"}


def fetch(path: str) -> bytes:
    with urllib.request.urlopen(MIRROR + urllib.parse.quote(path), timeout=60) as answer:
        return answer.read()


def drawing(data: bytes, width: int = 1920) -> Image.Image:
    """A loading screen cut to what is drawn on it (its bands above and below are empty or one flat tone) and made `width` wide."""
    picture = Image.open(io.BytesIO(data))
    box = picture.getchannel("A").getbbox() if picture.mode == "RGBA" else None
    picture = picture.convert("RGB")
    if box:
        picture = picture.crop(box)
    # Rows of one flat tone above and below the drawing (the mirror's export paints the bands grey): cut them too.
    small = picture.resize((64, picture.height))
    rows = [max(small.crop((0, y, 64, y + 1)).getextrema(), key=lambda pair: pair[1] - pair[0]) for y in range(small.height)]
    drawn = [y for y, (low, high) in enumerate(rows) if high - low > 24]
    if drawn:
        picture = picture.crop((0, drawn[0], picture.width, drawn[-1] + 1))
    return picture.resize((width, max(1, round(picture.height * width / picture.width))), Image.LANCZOS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The catalog page's pictures, fetched from the public mirror of the game's interface art.")
    parser.add_argument("--var", default=str(VAR))
    parser.add_argument("--again", action="store_true", help="fetch everything again")
    args = parser.parse_args(argv)
    out = Path(args.var) / "listen" / "catalog-art"
    manifest: dict = {"credit": CREDIT, "source": "https://github.com/Gethe/wow-ui-textures/tree/%s" % COMMIT,
                      "zones": {}, "kinds": {}, "roles": {}, "styles": {}, "hero": {}}
    failed: list[str] = []
    fetched = 0

    def icon(group: str, name: str, file: str) -> None:
        nonlocal fetched
        target = out / group / (name + ".png")
        if args.again or not target.is_file():
            try:
                data = fetch("ICONS/%s.PNG" % file)
            except (urllib.error.URLError, OSError) as error:
                failed.append("%s %s (ICONS/%s.PNG): %r" % (group, name, file, error))
                return
            target.parent.mkdir(parents=True, exist_ok=True)
            # Drawn four times its size once here, so that every browser shows the same soft picture on a large tile.
            Image.open(io.BytesIO(data)).convert("RGB").resize((256, 256), Image.LANCZOS).save(target)
            fetched += 1
        manifest[group][name] = "%s/%s.png" % (group, name)

    for group, names in (("zones", ZONES), ("kinds", KINDS), ("roles", ROLES), ("styles", STYLES)):
        for name, file in names.items():
            icon(group, name, file)
    for name, path in HERO.items():
        target = out / "hero" / (name + ".jpg")
        if args.again or not target.is_file():
            try:
                picture = drawing(fetch(path))
            except (urllib.error.URLError, OSError) as error:
                failed.append("hero %s (%s): %r" % (name, path, error))
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            picture.save(target, quality=86)
            fetched += 1
        manifest["hero"][name] = "hero/%s.jpg" % name
    for zone, hero in HERO_ZONES.items():
        source, target = out / "hero" / (hero + ".jpg"), out / "zones" / (zone + ".png")
        if source.is_file() and (args.again or not target.is_file()):
            picture = Image.open(source)
            side = picture.height
            left = (picture.width - side) * 2 // 3          # (the drawings keep their subject right of the middle)
            picture.crop((left, 0, left + side, side)).resize((256, 256), Image.LANCZOS).save(target)
        if target.is_file():
            manifest["zones"][zone] = "zones/%s.png" % zone
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    print("%s: %d pictures in the manifest, %d fetched now" % (out, sum(len(manifest[group]) for group in ("zones", "kinds", "roles", "styles", "hero")), fetched))
    for line in failed:
        print("NOT FETCHED: " + line, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
