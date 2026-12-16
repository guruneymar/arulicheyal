# அருளிச்செயல்

Search the Alwars' pasurams by theme, with meanings and notes from the acharyas' vyakhyanams. The site is in Tamil.

## How it's organised

```
data/
  themes.json               theme groups and names
  prabandhams/              one JSON file per prabandham (the number is its traditional order)
scripts/build_data.py       checks the data and builds site/data/pasurams.json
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

## About the content

The pasurams are free to use. Meanings and vyakhyanam notes are short summaries written in our own words, following the acharyas' explanations and credited to them.
