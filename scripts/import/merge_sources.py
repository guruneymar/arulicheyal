#!/usr/bin/env python3
"""Step 1b: correct the Project Madurai text by comparing it with two other texts.

Sources
  PM   Project Madurai (the base text, verses.json from parse_madurai.py)
  UHH  University of Hamburg TEI edition (uhh.json from uhh_to_json.py), CC BY-NC-SA 4.0
  NDP  text collected by github.com/raghuyennamalli/NDP_Pann_Prediction (ndp_rows.json + ndp_match.json)

Rules
  * A letter in the base text is changed only when the two other texts agree on a
    different reading there (2 against 1). Changes are limited to inside a word, so
    differences in how words are joined at word boundaries (sandhi) are left alone.
  * Thiruppallandu and Periyalwar Thirumozhi are typed with words run together in PM,
    so for those the UHH text (spaced by metrical feet, like the rest of the text)
    is the base, corrected in the same 2-against-1 way.
  * Ramanuja Nootrandhadhi 1-20 (missing in PM) come from NDP, checked against UHH where it has them.
  * Siriya Thirumadal (garbled in PM) comes from UHH.

Writes verses_merged.json (same shape as verses.json, plus "source") and siriya.json,
and prints a report of every change to changes.txt.

Run: python3 scripts/import/merge_sources.py WORKDIR
"""
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from canon import PRABANDHAMS  # noqa: E402

UNIT = re.compile(r"[\u0b95-\u0bb9][\u0bbe-\u0bcd\u0bd7]?|[\u0b85-\u0b94]|\u0b83")
VOWEL_START = re.compile(r"^[\u0b85-\u0b94]")
UHH_BASE = {"thiruppallandu", "periyalwar-thirumozhi"}


def units(text):
    return UNIT.findall(unicodedata.normalize("NFC", text))


def tokenize(lines):
    """Skeleton: list of [unit, space_before, line_no, trailing_punct]."""
    out = []
    for ln, line in enumerate(lines):
        line = unicodedata.normalize("NFC", line)
        space = True
        pos = 0
        for m in UNIT.finditer(line):
            gap = line[pos:m.start()]
            if out and gap.strip() and out[-1][2] == ln:
                out[-1][3] += gap.strip()
            out.append([m.group(), space or bool(re.search(r"\s", gap)), ln, ""])
            space = False
            pos = m.end()
        tail = line[pos:].strip()
        if out and tail and out[-1][2] == ln:
            out[-1][3] += tail
    return out


def render(skel, nlines):
    lines = [""] * nlines
    for u, sp, ln, punct in skel:
        if sp and lines[ln]:
            lines[ln] += " "
        lines[ln] += u + punct
    return [l.strip() for l in lines if l.strip()]


def boundary(skel, i):
    """True if there is a word break before unit i (or i is the start/end)."""
    return i <= 0 or i >= len(skel) or skel[i][1] or skel[i][2] != skel[i - 1][2]


VIRAMA = "\u0bcd"


def base_consonant(u):
    return u[0]


def is_sandhi(old, new):
    """Differences that come from how words are joined, not from typing errors:
    an independent vowel (நீ என்னை / நீயென்னை), or a pure consonant that changes
    into a different one or appears/disappears (பலவும் திரிந்து / பலவுந்திரிந்து,
    போல் / போற்). A pure consonant becoming its own syllable (செநதாமரை -> செந்தாமரை)
    is still treated as a typo."""
    if any(VOWEL_START.match(u) for u in old + new):
        return True
    if len(old) != len(new):
        return any(u.endswith(VIRAMA) for u in old + new)
    for a, b in zip(old, new):
        if (a.endswith(VIRAMA) or b.endswith(VIRAMA)) and base_consonant(a) != base_consonant(b):
            return True
    return False


def junction_change(S, i1, i2, new):
    """A consonant that changes right after a pure consonant is sandhi too
    (தன் தாள் / தன்றாள், கண் துயில் / கண்டுயில், தன் நம்பி / தன்னம்பி)."""
    for k in range(i1, min(i2, i1 + len(new))):
        if k > 0 and S[k - 1].endswith(VIRAMA) and base_consonant(S[k]) != base_consonant(new[k - i1]):
            return True
    return False


def word_at(skel, i1, i2):
    """Start and end index of the skeleton word(s) covering units i1..i2."""
    a = i1
    while a > 0 and not boundary(skel, a):
        a -= 1
    b = max(i2, i1 + 1)
    while b < len(skel) and not boundary(skel, b):
        b += 1
    return a, b


def correct(skel, other_a, other_b, log, label, freq=None):
    """Change skeleton letters where other_a and other_b agree against it."""
    if not other_a or not other_b:
        return skel
    S = [u[0] for u in skel]
    sm = difflib.SequenceMatcher(None, S, other_a, autojunk=False)
    edits = []
    b_str = "".join(other_b)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        new = other_a[j1:j2]
        # keep changes inside words: insertions/deletions must not sit on a word break,
        # and a replacement at a word break must not swap a vowel for a consonant (glides)
        at_edge = boundary(skel, i1) or (i2 > i1 and any(boundary(skel, k) for k in range(i1 + 1, i2))) or boundary(skel, i2)
        if at_edge:
            if tag != "replace" or (i2 - i1) != (j2 - j1):
                continue
            if any(bool(VOWEL_START.match(S[k])) != bool(VOWEL_START.match(new[k - i1])) for k in range(i1, i2)):
                continue
        if i2 - i1 > 3 or j2 - j1 > 3:
            continue                      # big differences are editions, not typos
        if is_sandhi(S[i1:i2], new) or junction_change(S, i1, i2, new):
            continue
        if freq:
            # tie-breaker: is the corrected word more common elsewhere than the original?
            a, b = word_at(skel, i1, i2)
            w_old = "".join(S[a:b])
            w_new = "".join(S[a:i1] + new + S[i2:b])
            # the verse itself contributes 2 copies of the new reading (PM, NDP) and 1 of the old (UHH)
            if freq(w_new) - 2 <= freq(w_old) - 1:
                continue
        # does other_b agree with other_a here? compare the local context
        ctx_new = "".join(S[max(0, i1 - 4):i1] + new + S[i2:i2 + 4])
        ctx_old = "".join(S[max(0, i1 - 4):i2 + 4])
        if ctx_new in b_str and ctx_old not in b_str:
            edits.append((i1, i2, new, ctx_old, ctx_new))
    rejected = set(json.loads((Path(__file__).parent / "corrections.json").read_text(encoding="utf-8")).get("rejected_auto", []))
    edits = [e for e in edits if f"{label}: {e[3]} -> {e[4]}" not in rejected]
    for i1, i2, new, old, nw in reversed(edits):
        first = skel[i1] if i1 < len(skel) else skel[-1]
        repl = [[u, (first[1] if k == 0 else False), first[2], ""] for k, u in enumerate(new)]
        if i2 > i1 and repl:
            repl[-1][3] = skel[i2 - 1][3]
        skel[i1:i2] = repl
        log.append(f"{label}: {old} -> {nw}")
    return skel


def main(work):
    work = Path(work)
    verses = {v["num"]: v for v in json.load(open(work / "verses.json", encoding="utf-8"))}
    uhh = json.load(open(work / "uhh.json", encoding="utf-8"))
    rows = json.load(open(work / "ndp_rows.json", encoding="utf-8"))
    match = {int(k): v for k, v in json.load(open(work / "ndp_match.json")).items()}

    # global number -> UHH lines, using the references in our prabandham files
    data_dir = Path(__file__).resolve().parents[2] / "data" / "prabandhams"
    uhh_by_num = {}
    for f in data_dir.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for p in d["pasurams"]:
            if p.get("global") and p["num"] in uhh.get(d["id"], {}):
                uhh_by_num[p["global"]] = uhh[d["id"]][p["num"]]

    def ndp_lines(i):
        return [l.strip() for l in rows[i]["song"].split("\n") if l.strip()]

    pid_of = {}
    for _, pid, *_, first, last, _ in PRABANDHAMS:
        for n in range(first, last + 1):
            pid_of[n] = pid

    # every text from every source, without spaces, for counting how common a word is
    corpus = "|".join(["".join(v["lines"]).replace(" ", "") for v in verses.values()] +
                      ["".join(ls).replace(" ", "") for p in uhh.values() for ls in p.values()] +
                      [r["song"].replace(" ", "").replace("\n", "") for r in rows])
    corpus = unicodedata.normalize("NFC", corpus)
    cache = {}

    def freq(w):
        if w not in cache:
            cache[w] = corpus.count(w) if len(w) >= 2 else 0
        return cache[w]

    log = []
    out = []
    for n in sorted(verses):
        v = verses[n]
        pm = v["lines"]
        nd = ndp_lines(match[n][0]) if n in match and match[n][1] >= 0.85 else None
        uh = uhh_by_num.get(n)
        U_pm, U_nd, U_uh = units("".join(pm)), units("".join(nd)) if nd else None, units("".join(uh)) if uh else None
        if pid_of.get(n) in UHH_BASE and uh:
            base, a, b, src = uh, U_pm, U_nd, "uhh+pm"
        else:
            base, a, b, src = pm, U_uh, U_nd, "pm"
        skel = tokenize(base)
        skel = correct(skel, a, b, log, f"{n}", freq if src == "uhh+pm" else None)
        if src == "pm" and a and b:
            # also the other direction: when NDP and UHH agree against PM, the call above handles it;
            # when UHH is missing, nothing is changed (NDP alone is not enough)
            pass
        lines = render(skel, len(base))
        rec = dict(v)
        rec["lines"] = lines
        rec["source"] = src
        out.append(rec)

    # Ramanuja Nootrandhadhi 1-20: NDP rows just before RN 21
    rn21 = match[3913][0]
    for k in range(20):
        n = 3893 + k
        nd = ndp_lines(rn21 - 20 + k)
        uh = uhh_by_num.get(n) or uhh.get("ramanuja-nootrandhadhi", {}).get(str(k + 1))
        skel = tokenize(nd)
        if uh:
            skel = correct(skel, units("".join(uh)), units("".join(uh)), log, f"{n} (RN {k + 1}, checked against UHH)")
        out.append({"num": n, "lines": render(skel, len(nd)), "tail": "", "src_line": 0, "source": "ndp"})
    out.sort(key=lambda r: r["num"])

    # Siriya Thirumadal: 155 lines from UHH, two lines per kanni
    cm = uhh["siriya-thirumadal"]["1"]
    kannis = [cm[i:i + 2] for i in range(0, len(cm), 2)]
    json.dump(kannis, open(work / "siriya.json", "w", encoding="utf-8"), ensure_ascii=False)

    json.dump(out, open(work / "verses_merged.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    (work / "changes.txt").write_text("\n".join(log), encoding="utf-8")
    print(f"{len(out)} verses, {len(log)} letter corrections, Siriya Thirumadal: {len(kannis)} kannis")


if __name__ == "__main__":
    main(sys.argv[1])
