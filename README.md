# அருளிச்செயல்

Search the Alwars' pasurams by theme, with meanings and notes from the acharyas' vyakhyanams. The site is in Tamil.

## How it's organised

```
data/
  themes.json               theme groups, names and search keywords
  desams.json               other names for each Divya Desam (for English search)
  prabandhams/              one JSON file per prabandham (the number is its traditional order)
scripts/build_data.py       checks the data and builds site/data/pasurams.json
scripts/import/             one-off import and correction of the Tamil text (see below)
site/                       the website (HTML, CSS, JS)
.github/workflows/          builds and publishes the site on every push
```

You only ever edit files in `data/` and `site/`. Never edit `site/data/pasurams.json` by hand; it's generated.

## First-time setup on GitHub

1. Create an empty repository on GitHub named `arulicheyal` (no README, no .gitignore).
2. In a terminal, inside this folder:

   ```bash
   git init
   git add .
   git commit -m "First version of அருளிச்செயல்"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/arulicheyal.git
   git push -u origin main
   ```

3. On GitHub, open the repository's **Settings → Pages**. Under **Build and deployment → Source**, choose **GitHub Actions**.
4. Open the **Actions** tab. If the first run failed because Pages wasn't turned on yet, open it and click **Re-run all jobs**.
5. After a minute the site is live at `https://YOUR-USERNAME.github.io/arulicheyal/`.

## Running it on your computer

The page loads its data with `fetch`, so it must be served over http (double-clicking `index.html` won't work).

```bash
python3 scripts/build_data.py
cd site
python3 -m http.server 8000
```

Then open http://localhost:8000.

## Adding or correcting a pasuram

Each pasuram in `data/prabandhams/*.json` looks like this:

```json
{
  "num": "29",
  "tamil": ["first line", "second line"],
  "translit": ["optional transliteration, line by line"],
  "meaning": "Tamil meaning",
  "english": "optional English meaning",
  "acharya": "பெரியவாச்சான் பிள்ளை",
  "vyakhyanam": "the vyakhyanam's key point, in our own words",
  "themes": {
    "kainkaryam": "why this pasuram belongs under this theme"
  },
  "desams": ["திருவேங்கடம்"]
}
```

- Theme ids (like `kainkaryam`) must exist in `data/themes.json`. Add new themes there first.
- Commit and push. GitHub runs `build_data.py`, which stops with a clear message if anything is wrong (missing field, unknown theme, duplicate number). The live site only updates when the data is valid.

## Where the Tamil text comes from

- **Project Madurai** (https://www.projectmadurai.org/): the base text, freely distributable.
- **University of Hamburg TEI edition** (https://github.com/UHH-Tamilex/NalayiratTivviyapPirapantam, CC BY-NC-SA 4.0):
  used to check the text, as the text of Thiruppallandu and Periyalwar Thirumozhi (Project Madurai runs their words
  together), and for Siriya Thirumadal (garbled in Project Madurai).
- **NDP Pann Prediction** (https://github.com/raghuyennamalli/NDP_Pann_Prediction): a third copy used to check the text,
  and the source of Ramanuja Nootrandhadhi 1–20 (missing in Project Madurai).

A letter was changed only where two of the three texts agree against the third, inside a word (differences in how
words are joined, sandhi, were left alone). Every automatic change is listed in `scripts/import/auto_corrections.txt`.
Because Hamburg edition text is included, the text data in this repository is shared under **CC BY-NC-SA 4.0**
(attribution, non-commercial, share-alike).

Siriya Thirumadal is one continuous poem; it is shown as its 78 kannis (couplets), while the traditional
count gives it 40 numbers (2673–2712).

## Correcting the Tamil text

To fix a mistake, edit the `tamil` lines of that pasuram in `data/prabandhams/*.json` and push.
If you ever re-run the import, add the fix to `scripts/import/corrections.json` too, so it isn't lost.

## About the content

The pasurams are free to use; the Tamil text is from Project Madurai (https://www.projectmadurai.org/), which allows free distribution. Meanings and vyakhyanam notes are short summaries written in our own words, following the acharyas' explanations and credited to them.
