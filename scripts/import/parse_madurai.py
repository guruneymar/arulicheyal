#!/usr/bin/env python3
"""Step 1 of importing the Project Madurai text: find every numbered verse.

Reads the raw text (all seven Project Madurai pages pasted one after another)
and writes a JSON list of {num, lines, tail, src_line} in global order 1..4000.
Run: python3 scripts/import/parse_madurai.py SRC.txt OUT.json
"""
import json
import re
import sys

# a verse number on its own line: "12", "12:", "3913@", "2 010", or "1748 பெரிய திருமொழி"
# (but not thirumozhi headings like "1 தையொரு திங்கள்")
MARK = re.compile(r"^\s*(\d{1,4}|\d \d{3})\s*[:.@]?\s*$|^\s*(\d{3,4})\s+[\u0b80-\u0bff ]+$")
# a verse's last line ends with its number: "5.", "(2) 12.", "10.1.1", "(4.1.1)", "3"
# ("(2)" on its own means "recite twice", not a number)
TAIL = re.compile(r"\s*(\(\s*\d\s*\))?\s*\(?((\d{1,2}\.){0,2}\d{1,3})(?(3)\)?|)\s*\.?\s*$")

METRE = re.compile("^\\S*(விருத்தம்|வெண்பா|கலிப்பா|தாழிசை|ஆசிரியப்பா|வஞ்சிப்பா|துறை|செந்துறை)$")

# Typing artefacts in the Project Madurai text, and what they stand for
FIXES = [
    (re.compile(r"<\s*br\s*>"), " "),                               # HTML leftovers
    (re.compile(r"<"), ""),
    (re.compile(r"f"), ""),                                         # stray letter
    (re.compile("\u00b7"), "\u0b83"),                               # · -> ஃ (aytham)
    (re.compile("\u0ba8\u0bc1a"), "\u0ba8\u0bc2"),                  # நுa -> நூ
    (re.compile("\\s?[\u00a1\u0bbe]?\u00a3"), "\u0bb0\u0bc0"),      # ¡£ / ா£ -> ரீ (புண்டரீகன், சிரீதரன்)
    (re.compile("_\\s?(?=[\u0bb2\u0bb1])"), "\u0ba8\u0bc2"),        # _ before ல/ற -> நூ (நூல், நூறு)
    (re.compile("_"), "\u0ba8\u0bc1"),                              # other _ -> நு (நுண், நுகர், நுதல், நும்)
]


def clean_line(s):
    for pat, rep in FIXES:
        s = pat.sub(rep, s)
    s = re.sub("[\u00a0]", " ", s)
    s = re.sub("[\u200b\u200c\u200d]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    # a Tamil word never starts with a bare consonant (மெய்): "ஒட்டோ ம்" -> "ஒட்டோம்"
    s = re.sub(" (?=[\u0b95-\u0bb9]\u0bcd)", "", s)
    return s


def main(src, out):
    L = open(src, encoding="utf-8").read().split("\n")
    marks = [(i, int((m.group(1) or m.group(2)).replace(" ", ""))) for i, l in enumerate(L) if (m := MARK.match(l))]

    # Fix typos in the numbering: a number that breaks the sequence while its
    # neighbours agree is replaced by the expected one (e.g. 3888 between 3787 and 3789),
    # and a number that jumps backwards (780 after 799) continues the sequence.
    fixed = []
    for k, (i, n) in enumerate(marks):
        prev = fixed[-1][1] if fixed else 0
        nxt = marks[k + 1][1] if k + 1 < len(marks) else None
        if prev and n != prev + 1 and (nxt == prev + 2 or n <= prev):
            n = prev + 1
        fixed.append((i, n))

    verses = []
    for k, (i, n) in enumerate(fixed):
        end = fixed[k + 1][0] if k + 1 < len(fixed) else len(L)
        block = []
        for l in L[i + 1:end]:
            if "திருவடிகளே சரணம்" in l:
                break
            if not l.strip():
                # Thiruvezhukootrirukkai (2672) is one long poem with blank lines inside it
                if block and n != 2672:
                    break
                continue
            block.append(clean_line(l))
        # keep up to the last line that ends with a verse number; drop metre labels etc. after it
        last = max((j for j, l in enumerate(block) if TAIL.search(l) and re.search("[\u0b80-\u0bff]", l)),
                   default=len(block) - 1)
        block = block[: last + 1]
        # a metre label ("அறுசீர்க்கழிநெடிலடியாசிரியவிருத்தம் 1.") is not part of the verse
        while len(block) > 1 and METRE.match(TAIL.sub("", block[-1])):
            block.pop()
        tail = ""
        if block:
            m = TAIL.search(block[-1])
            if m:
                tail = m.group(2)
                block[-1] = block[-1][: m.start()].rstrip(" ,.")
            block[-1] = re.sub(r"\s*\(\s*\d\s*\)\s*$", "", block[-1])   # "(2)" = recite twice
        verses.append({"num": n, "lines": block, "tail": tail, "src_line": i + 1})

    json.dump(verses, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    nums = [v["num"] for v in verses]
    missing = sorted(set(range(1, 4001)) - set(nums))
    dup = sorted({x for x in nums if nums.count(x) > 1})
    print(f"{len(verses)} verses; missing {len(missing)}: {missing[:12]}{'...' if len(missing) > 12 else ''}; duplicates: {dup}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
