#!/usr/bin/env python3
"""Step 2: turn the parsed verses into data/prabandhams/*.json.

- Splits verses 1..4000 into prabandhams using the standard numbering (canon.py)
- Works out each pasuram's own reference: "29" (Thiruppavai), "4.9" (Perumal Thirumozhi),
  "6.10.10" (Thiruvaimozhi)
- Keeps meanings, notes and themes already written in data/prabandhams/ (matched by reference)

Run: python3 scripts/import/make_prabandhams.py WORKDIR/verses_merged.json
     (siriya.json from merge_sources.py is read from the same folder)
"""
import json
import re
import sys
from pathlib import Path

from canon import PRABANDHAMS

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "prabandhams"
PERIYALWAR_PATHU_SIZES = [9, 10, 10, 10, 4]   # thirumozhis in each pathu (as headed in the source)


def follows(a, b):
    """True if reference b can come right after a (next pasuram, or start of a later thirumozhi)."""
    return (b[:-1] == a[:-1] and b[-1] == a[-1] + 1) or (b[-1] == 1 and b[:-1] > a[:-1])


def interpolate(refs):
    """refs: list of tuples or None. Drop numbers that are typos (they don't fit either
    neighbour), then fill the gaps from the nearest known neighbours."""
    refs = list(refs)
    for i in range(1, len(refs) - 1):
        a, b, c = refs[i - 1], refs[i], refs[i + 1]
        if a and b and c and not follows(a, b) and not follows(b, c) and follows(a, c[:-1] + (c[-1] - 1,)) | (c[-1] == 2):
            refs[i] = None
    known = [i for i, r in enumerate(refs) if r]
    out = list(refs)
    for i, r in enumerate(refs):
        if r:
            continue
        before = max((k for k in known if k < i), default=None)
        after = min((k for k in known if k > i), default=None)
        if after is not None and refs[after][-1] - (after - i) >= 1:
            b = refs[after]
            out[i] = b[:-1] + (b[-1] - (after - i),)
        elif before is not None:
            a = refs[before]
            out[i] = a[:-1] + (a[-1] + (i - before),)
    return out


def local_refs(verses, structure, pid):
    n = len(verses)
    if structure == "flat":
        return [str(i + 1) for i in range(n)]

    if pid == "thiruvaimozhi":
        # 100 thiruvaimozhis of 11 pasurams, except 2.7 which has 13. Computed rather than
        # read, because the source mislabels a few (8.10 is printed as 9.9).
        out = []
        for p in range(1, 11):
            for t in range(1, 11):
                out += [f"{p}.{t}.{k}" for k in range(1, (14 if (p, t) == (2, 7) else 12))]
        assert len(out) == n == 1102
        return out

    tails = [v["tail"] for v in verses]
    if sum(1 for t in tails if "." in t) > n / 2:
        refs = [tuple(int(x) for x in t.split(".")) if "." in t else None for t in tails]
        refs = interpolate(refs)
        return [".".join(map(str, r)) for r in refs]

    # plain local numbers that restart at each thirumozhi
    tm, k, prev, refs = 0, 0, None, []
    for t in tails:
        x = int(t) if t.isdigit() else None
        if prev is None or (x is not None and (x == 1 or (prev is not None and x <= prev))):
            tm, k = tm + 1, 0
        k += 1
        prev = x if x is not None else (prev + 1 if prev else None)
        refs.append((tm, k))
    if structure == "tm":
        return [f"{a}.{b}" for a, b in refs]
    # ptm without dotted numbers: map running thirumozhi number to pathu
    sizes = PERIYALWAR_PATHU_SIZES if pid == "periyalwar-thirumozhi" else None
    if not sizes or sum(sizes) != refs[-1][0]:
        raise SystemExit(f"{pid}: found {refs[-1][0]} thirumozhis, expected {sum(sizes or [])}")
    starts, acc = [], 0
    for s in sizes:
        starts.append(acc)
        acc += s
    out = []
    for a, b in refs:
        p = max(i for i, s in enumerate(starts) if a > s)
        out.append(f"{p + 1}.{a - starts[p]}.{b}")
    return out


def existing_notes():
    notes = {}
    for f in OUT.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for p in d.get("pasurams", []):
            if p.get("meaning"):
                notes[(d["id"], p["num"])] = p
    return notes


def apply_corrections(verses):
    c = json.loads((Path(__file__).parent / "corrections.json").read_text(encoding="utf-8"))
    lo, hi = c["words_range"]
    word_res = [(re.compile(f"(?<![\u0b80-\u0bff]){re.escape(a)}(?![\u0b80-\u0bff])"), b) for a, b in c["words"].items()]
    changed = 0
    for n, v in verses.items():
        text = "\n".join(v["lines"])
        before = text
        for a, b in c["verses"].get(str(n), []):
            if a not in text:
                print(f"  warning: correction for {n} not found: {a!r}")
            text = text.replace(a, b)
        if lo <= n <= hi:
            for pat, b in word_res:
                text = pat.sub(b, text)
        if text != before:
            changed += 1
            v["lines"] = text.split("\n")
    print(f"Corrections applied to {changed} pasurams")


SIRIYA = None


def main(verses_path):
    global SIRIYA
    siriya = Path(verses_path).with_name("siriya.json")
    if siriya.exists():
        SIRIYA = json.loads(siriya.read_text(encoding="utf-8"))
    verses = {v["num"]: v for v in json.load(open(verses_path, encoding="utf-8"))}
    apply_corrections(verses)
    notes = existing_notes()
    for f in OUT.glob("*.json"):
        f.unlink()

    report = []
    for order, pid, ta, en, alwar, alwar_en, first, last, structure in PRABANDHAMS:
        vs = [verses[n] for n in range(first, last + 1) if n in verses]
        missing = [n for n in range(first, last + 1) if n not in verses]
        extra = {}
        if pid == "siriya-thirumadal" and SIRIYA:
            # one continuous poem; shown as its 78 kannis (couplets) rather than the 40 numbers
            vs = [{"num": None, "lines": k} for k in SIRIYA]
            missing = []
            extra = {"unitName": "கண்ணி", "source": "University of Hamburg TEI edition (CC BY-NC-SA 4.0)"}
        if extra:
            refs = [str(i + 1) for i in range(len(vs))]
        else:
            refs = local_refs(vs, structure, pid) if vs and not missing else [str(v["num"] - first + 1) for v in vs]
        if len(set(refs)) != len(refs):
            raise SystemExit(f"{pid}: duplicate references")
        pasurams = []
        for v, ref in zip(vs, refs):
            lines = [re.sub(r"\.(?=[\u0b80-\u0bff])", " ", l) for l in v["lines"]]   # stray full stops inside lines
            p = {"num": ref, "global": v["num"], "tamil": lines}
            if v["num"] is None:
                del p["global"]
            old = notes.pop((pid, ref), None)
            if old:
                if old.get("translit"):
                    p["tamil"] = old["tamil"]          # hand-checked text (typed with its transliteration)
                for key in ("translit", "meaning", "english", "acharya", "vyakhyanam", "themes", "keywords", "desams"):
                    if old.get(key):
                        p[key] = old[key]
            pasurams.append(p)
        data = {"id": pid, "name": ta, "nameEn": en, "order": order, "alwar": alwar, "alwarEn": alwar_en,
                "first": first, "last": last, "pasurams": pasurams}
        data.update(extra)
        if missing:
            data["missing"] = missing
        if True:   # written even when empty, so the site can list it as "coming soon"
            (OUT / f"{order:02d}-{pid}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        report.append(f"{order:2} {ta:28} {len(pasurams):5}/{last - first + 1:<5}" + (f"  MISSING {len(missing)}" if missing else ""))
    print("\n".join(report))
    if notes:
        print("Notes not matched to any pasuram:", list(notes))


if __name__ == "__main__":
    main(sys.argv[1])
