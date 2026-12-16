#!/usr/bin/env python3
"""Build site/data/pasurams.json from the files in data/.

- data/themes.json            : theme groups and theme names
- data/prabandhams/*.json     : one file per prabandham, with its pasurams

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
PASURAM_FIELDS = ["num", "tamil", "meaning", "acharya", "vyakhyanam", "themes"]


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

        prabandhams.append({k: pb[k] for k in PRABANDHAM_FIELDS if k != "pasurams"})
        seen = set()
        for i, p in enumerate(pb["pasurams"], 1):
            where = f"{name} pasuram #{i} ({p.get('num', '?')})"
            missing = [f for f in PASURAM_FIELDS if not p.get(f)]
            if missing:
                errors.append(f"{where}: missing {', '.join(missing)}")
                continue
            if p["num"] in seen:
                errors.append(f"{where}: number {p['num']} appears twice")
            seen.add(p["num"])
            for t in p["themes"]:
                if t not in theme_ids:
                    errors.append(f"{where}: unknown theme '{t}' (add it to themes.json)")

            pasurams.append({
                "id": f"{pb['id']}-{p['num']}",
                "prabandham": pb["id"],
                "ref": f"{pb['name']} {p['num']}",
                "refEn": f"{pb['nameEn']} {p['num']}",
                "alwar": pb["alwar"],
                "alwarEn": pb["alwarEn"],
                "order": pb["order"],
                "tamil": "\n".join(p["tamil"]),
                "translit": "\n".join(p.get("translit", [])),
                "meaning": p["meaning"],
                "english": p.get("english", ""),
                "acharya": p["acharya"],
                "vyakhyanam": p["vyakhyanam"],
                "why": p["themes"],
                "desams": p.get("desams", []),
            })

    if errors:
        fail(errors)

    prabandhams.sort(key=lambda x: x["order"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps({"themes": themes["groups"], "prabandhams": prabandhams, "pasurams": pasurams},
                   ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"Built {OUT.relative_to(ROOT)}: {len(pasurams)} pasurams from {len(prabandhams)} prabandhams")


if __name__ == "__main__":
    main()
