#!/usr/bin/env python3
"""Read the University of Hamburg TEI edition of the Nalayira Divya Prabandham
(github.com/UHH-Tamilex/NalayiratTivviyapPirapantam, CC BY-NC-SA 4.0) and write
its text in Tamil script: {prabandham id: {reference: [lines]}}.

Run: python3 -I scripts/import/uhh_to_json.py PATH/TO/uhh OUT.json
"""
import json
import os
import re
import sys

# file prefix in the TEI edition -> our prabandham id
PREFIX = {
    "PaLTPA": "thiruppallandu", "PaLTM": "periyalwar-thirumozhi", "TPa": "thiruppavai",
    "NTM": "nachiyar-thirumozhi", "PeruTM": "perumal-thirumozhi", "TCV": "thiruchanda-viruttam",
    "TMaL": "thirumalai", "TPal": "thiruppalliyezhuchi", "AAP": "amalanadhipiran", "KC": "kanninun-siruthambu",
    "PTM": "periya-thirumozhi", "TKT": "thirukkurunthandagam", "TNT": "thirunedunthandagam",
    "MTA": "mudhal-thiruvandhadhi", "ITA": "irandam-thiruvandhadhi", "MuTA": "moonram-thiruvandhadhi",
    "MuTa": "moonram-thiruvandhadhi", "NMT": "nanmugan-thiruvandhadhi", "TV": "thiruviruttam",
    "TaC": "thiruvasiriyam", "PTA": "periya-thiruvandhadhi", "CM": "siriya-thirumadal",
    "TVM": "thiruvaimozhi", "INA": "ramanuja-nootrandhadhi",
}

CONS = {"k": "க", "ṅ": "ங", "c": "ச", "ñ": "ஞ", "ṭ": "ட", "ṇ": "ண", "t": "த", "n": "ந", "p": "ப", "m": "ம",
        "y": "ய", "r": "ர", "l": "ல", "v": "வ", "ḻ": "ழ", "ḷ": "ள", "ṟ": "ற", "ṉ": "ன", "j": "ஜ",
        "ś": "ஶ", "ṣ": "ஷ", "s": "ஸ", "h": "ஹ"}
VOWEL = {"a": "அ", "ā": "ஆ", "i": "இ", "ī": "ஈ", "u": "உ", "ū": "ஊ", "e": "எ", "ē": "ஏ", "ai": "ஐ",
         "o": "ஒ", "ō": "ஓ", "au": "ஔ"}
SIGN = {"a": "", "ā": "ா", "i": "ி", "ī": "ீ", "u": "ு", "ū": "ூ", "e": "ெ", "ē": "ே", "ai": "ை",
        "o": "ொ", "ō": "ோ", "au": "ௌ"}
VIRAMA = "்"


def to_tamil(s):
    s = s.replace("ḵ", "ஃ")
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        two = s[i:i + 2]
        if ch in CONS:
            # kṣ is a conjunct of two consonants; handle as க்ஷ
            j = i + 1
            v = s[j:j + 2] if s[j:j + 2] in ("ai", "au") else s[j:j + 1]
            if v in SIGN:
                out.append(CONS[ch] + SIGN[v])
                i = j + len(v)
            else:
                out.append(CONS[ch] + VIRAMA)
                i = j
        elif two in ("ai", "au"):
            out.append(VOWEL[two]); i += 2
        elif ch in VOWEL:
            out.append(VOWEL[ch]); i += 1
        else:
            out.append(ch); i += 1
    return "".join(out)


def clean(line):
    line = re.sub(r"<[^>]+>", "", line)          # inline tags
    line = re.sub(r"\s+", " ", line).strip()
    return to_tamil(line)


def main(src, out):
    data = {}
    for f in sorted(os.listdir(src)):
        m = re.match(r"([A-Za-z]+?)([\d.]*\d)?\.?xml$", f)
        if not m or m.group(1) not in PREFIX:
            continue
        pid, ref = PREFIX[m.group(1)], (m.group(2) or "1")
        s = open(os.path.join(src, f), encoding="utf-8").read()
        lg = re.search(r'<lg xml:id="[^"]+"[^>]*>(.*?)</lg>', s, re.S)
        if not lg:
            continue
        lines = [clean(x) for x in re.findall(r"<l[^>]*>(.*?)</l>", lg.group(1), re.S)]
        data.setdefault(pid, {})[ref] = [x for x in lines if x]
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    print({k: len(v) for k, v in data.items()})


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
