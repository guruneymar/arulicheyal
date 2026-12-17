#!/usr/bin/env python3
"""Build site/data/pasurams.json from the files in data/.

- data/themes.json            : theme groups and theme names
- data/prabandhams/*.json     : one file per prabandham, with its pasurams
- data/desams.json            : other names for each Divya Desam (for search)

The script checks the data and stops with a clear message if something is
wrong (missing field, unknown theme, duplicate pasuram number), so a broken
file never reaches the live site.

Run:  python3 scripts/build_data.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "site" / "data" / "pasurams.json"

PRABANDHAM_FIELDS = ["id", "name", "nameEn", "order", "alwar", "alwarEn", "pasurams"]
PASURAM_FIELDS = ["num", "tamil"]
# a pasuram with notes must have all of these
NOTE_FIELDS = ["meaning", "acharya", "vyakhyanam", "themes"]


def compact(d):
    """Leave out empty fields so the data file stays small."""
    return {k: v for k, v in d.items() if v not in ("", [], {}, None)}


def fail(errors):
    print("\nData has problems; nothing was built:\n", file=sys.stderr)
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    sys.exit(1)


def main():
    errors = []

    themes = json.loads((DATA / "themes.json").read_text(encoding="utf-8"))
    theme_ids = set()
    for group in themes["groups"]:
        for t in group["themes"]:
            if t["id"] in theme_ids:
                errors.append(f"themes.json: theme id '{t['id']}' is used twice")
            theme_ids.add(t["id"])

    desams_file = DATA / "desams.json"
    desam_aliases = {}
    if desams_file.exists():
        desam_aliases = {k: v for k, v in json.loads(desams_file.read_text(encoding="utf-8")).items()
                         if not k.startswith("_")}

    prabandhams = []
    pasurams = []
    for path in sorted((DATA / "prabandhams").glob("*.json")):
        name = path.name
        try:
            pb = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{name}: not valid JSON ({e})")
            continue

        missing = [f for f in PRABANDHAM_FIELDS if f not in pb]
        if missing:
            errors.append(f"{name}: missing {', '.join(missing)}")
            continue

        info = {k: pb[k] for k in PRABANDHAM_FIELDS if k != "pasurams"}
        info["count"] = len(pb["pasurams"])
        info["noted"] = sum(1 for p in pb["pasurams"] if p.get("meaning"))
        if pb.get("missing"):
            info["missing"] = len(pb["missing"])
        for k in ("unitName", "first", "last"):
            if pb.get(k):
                info[k] = pb[k]
        prabandhams.append(info)
        seen = set()
        for i, p in enumerate(pb["pasurams"], 1):
            where = f"{name} pasuram #{i} ({p.get('num', '?')})"
            missing = [f for f in PASURAM_FIELDS if not p.get(f)]
            if missing:
                errors.append(f"{where}: missing {', '.join(missing)}")
                continue
            if any(p.get(f) for f in NOTE_FIELDS):
                missing = [f for f in NOTE_FIELDS if not p.get(f)]
                if missing:
                    errors.append(f"{where}: has notes but is missing {', '.join(missing)}")
                    continue
            if p["num"] in seen:
                errors.append(f"{where}: number {p['num']} appears twice")
            seen.add(p["num"])
            for t in p.get("themes", {}):
                if t not in theme_ids:
                    errors.append(f"{where}: unknown theme '{t}' (add it to themes.json)")

            pasurams.append(compact({
                "id": f"{pb['id']}-{p['num']}",
                "prabandham": pb["id"],
                "ref": f"{pb['name']} {pb['unitName'] + ' ' if pb.get('unitName') else ''}{p['num']}",
                "refEn": f"{pb['nameEn']} {p['num']}",
                "alwar": pb["alwar"],
                "alwarEn": pb["alwarEn"],
                "order": pb["order"],
                "global": p.get("global"),
                "tamil": "\n".join(p["tamil"]),
                "translit": "\n".join(p.get("translit", [])),
                "meaning": p.get("meaning", ""),
                "english": p.get("english", ""),
                "acharya": p.get("acharya", ""),
                "vyakhyanam": p.get("vyakhyanam", ""),
                "why": p.get("themes", {}),
                "desams": p.get("desams", []),
                "keywords": p.get("keywords", []),
            }))
            for d in p.get("desams", []):
                if d not in desam_aliases:
                    print(f"  note: {where}: '{d}' has no entry in desams.json (English search won't find it)")

    if errors:
        fail(errors)

    prabandhams.sort(key=lambda x: x["order"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps({"themes": themes["groups"], "desams": desam_aliases,
                    "prabandhams": prabandhams, "pasurams": pasurams},
                   ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    noted = sum(1 for p in pasurams if p.get("meaning"))
    size = OUT.stat().st_size / 1024
    print(f"Built {OUT.relative_to(ROOT)}: {len(pasurams)} pasurams ({noted} with notes) "
          f"from {len(prabandhams)} prabandhams, {size:.0f} KB")


if __name__ == "__main__":
    main()
