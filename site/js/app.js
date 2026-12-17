/* அருளிச்செயல் — the Divya Prabandham, searchable by theme.
   Loads data/pasurams.json (built by scripts/build_data.py) and does all
   browsing, searching and filtering in the browser. */

const PAGE = 40;   // pasurams shown at a time

const state = {
  q: "", themes: new Set(), alwar: "", desam: "", prabandham: "", notedOnly: false,
  translit: false, english: false, limit: PAGE,
};
let THEMES = [];       // [{ name, themes: [{ id, name, nameEn, aliases }] }]
let THEME = {};        // id -> theme
let PRABANDHAMS = [];  // in traditional order
let PB = {};           // id -> prabandham
let PASURAMS = [];
let DESAMS = {};       // Divya Desam -> other names
const $ = (id) => document.getElementById(id);

const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/* The four thousands, as traditionally grouped */
const AAYIRAMS = [
  { name: "முதலாயிரம்", ids: ["thiruppallandu", "periyalwar-thirumozhi", "thiruppavai", "nachiyar-thirumozhi", "perumal-thirumozhi",
    "thiruchanda-viruttam", "thirumalai", "thiruppalliyezhuchi", "amalanadhipiran", "kanninun-siruthambu"] },
  { name: "இரண்டாமாயிரம்", ids: ["periya-thirumozhi", "thirukkurunthandagam", "thirunedunthandagam"] },
  { name: "மூன்றாமாயிரம் (இயற்பா)", ids: ["mudhal-thiruvandhadhi", "irandam-thiruvandhadhi", "moonram-thiruvandhadhi",
    "nanmugan-thiruvandhadhi", "thiruviruttam", "thiruvasiriyam", "periya-thiruvandhadhi", "thiruvezhukootrirukkai",
    "siriya-thirumadal", "periya-thirumadal", "ramanuja-nootrandhadhi"] },
  { name: "நான்காமாயிரம்", ids: ["thiruvaimozhi"] },
];

/* ---------- search ---------- */

/* Lowercase, and drop Latin diacritics (ā → a, ḷ → l) so English
   searches match the transliteration. Tamil vowel signs are kept. */
function norm(s) {
  return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

/* Words that don't narrow a search ("narasimha avatar" means "narasimha"). */
const STOPWORDS = new Set(["avatar", "avataram", "avatara", "avatharam", "pasuram", "pasurams", "pasurangal",
  "the", "of", "a", "an", "and", "in", "on", "about", "for", "with", "to", "lord", "perumal",
  "அவதாரம்", "அவதார", "பாசுரம்", "பாசுரங்கள்", "பற்றிய", "பெருமாள்"]);

function queryWords() {
  const all = norm(state.q).split(/\s+/).filter(Boolean);
  const useful = all.filter((w) => !STOPWORDS.has(w));
  return useful.length ? useful : all;
}

/* Each pasuram gets two blobs of searchable text:
   "strong" = what it is about (themes and their keywords, Divya Desams, Alwar, reference)
   "text"   = what it says (verse, meanings, vyakhyanam note).
   A match in "strong" ranks higher. */
function buildIndex(p) {
  p.why = p.why || {};
  p.desams = p.desams || [];
  const themeText = Object.keys(p.why).flatMap((k) => [THEME[k].name, THEME[k].nameEn || "", ...(THEME[k].aliases || [])]);
  const desamText = p.desams.flatMap((d) => [d, ...(DESAMS[d] || [])]);
  p._strong = norm([p.ref, p.refEn, p.alwar, p.alwarEn, p.acharya, String(p.global || ""),
    ...themeText, ...desamText, ...(p.keywords || [])].join(" | "));
  p._text = norm([p.tamil, p.translit, p.meaning, p.english, p.vyakhyanam, ...Object.values(p.why)].join(" | "));
  // Tamil text without spaces, so "பல்லாண்டு பல்லாண்டு" also finds "பல்லாண்டுபல்லாண்டு"
  p._joined = norm(p.tamil).replace(/\s+/g, "");
}

/* How to test one query word. Tamil words match anywhere (Tamil joins words
   together). English words must start a word, and short ones (under 5 letters)
   must be the whole word, so "rama" doesn't match "trivikrama" or "ramanuja". */
function matcher(w) {
  if (!/^[a-z0-9]+$/.test(w)) return (s) => s.includes(w);
  const re = w.length >= 5 ? new RegExp(`(^|[^a-z])${w}`) : new RegExp(`(^|[^a-z])${w}([^a-z]|$)`);
  return (s) => re.test(s);
}

/* Returns a score (higher = more relevant), or 0 if the pasuram doesn't match. */
function searchScore(p, tests) {
  let score = 0;
  for (const t of tests) {
    if (t(p._strong)) score += 3;
    else if (t(p._text) || t(p._joined)) score += 1;
    else return 0;
  }
  return score;
}

/* Highlight query words, also inside transliteration with diacritics. */
const VARIANTS = { a: "aā", i: "iī", u: "uū", e: "eē", o: "oō", l: "lḷḻ", n: "nṇñṅṉ", r: "rṟ", t: "tṭ", d: "dḍ", s: "sśṣ", m: "mṁ", h: "hḥ" };
function hl(text) {
  const safe = escapeHtml(text || "");
  if (!state.q.trim()) return safe;
  const words = queryWords().filter((w) => w.length > 1);
  if (!words.length) return safe;
  const pats = words.map((w) => [...escapeHtml(w)].map((c) => (VARIANTS[c] ? `[${VARIANTS[c]}]` : escapeRe(c))).join(""));
  return safe.replace(new RegExp(`(${pats.join("|")})`, "gi"), "<mark>$1</mark>");
}

/* ---------- sidebar ---------- */

function countFor(id) {
  return PASURAMS.filter((p) => p.why[id]).length;
}

function renderThemes() {
  $("themeGroups").innerHTML = THEMES.map((group) => {
    const chips = group.themes
      .map((t) => `<button class="chip ${state.themes.has(t.id) ? "on" : ""}" data-k="${t.id}">${escapeHtml(t.name)}<span class="n">${countFor(t.id)}</span></button>`)
      .join("");
    return `<div class="theme-group"><h4>${escapeHtml(group.name)}</h4><div class="chips">${chips}</div></div>`;
  }).join("");
  document.querySelectorAll(".chip").forEach((c) => {
    c.onclick = () => {
      const k = c.dataset.k;
      state.themes.has(k) ? state.themes.delete(k) : state.themes.add(k);
      update();
    };
  });
}

function fillSelect(el, label, options) {
  el.innerHTML = `<option value="">${label}</option>` +
    options.map(([value, text]) => `<option value="${escapeHtml(value)}">${escapeHtml(text)}</option>`).join("");
}

/* ---------- results ---------- */

function passesFilters(p) {
  if (state.prabandham && p.prabandham !== state.prabandham) return false;
  if (state.alwar && p.alwar !== state.alwar) return false;
  if (state.desam && !p.desams.includes(state.desam)) return false;
  if (state.notedOnly && !p.meaning) return false;
  for (const t of state.themes) if (!p.why[t]) return false;
  return true;
}

function isHome() {
  return !state.q.trim() && !state.themes.size && !state.alwar && !state.desam && !state.prabandham && !state.notedOnly;
}

function card(p) {
  const head = `
    <div class="card-head">
      <div class="ref">${hl(p.ref)}</div>
      <div class="alwar">${hl(p.alwar)}${p.global ? `<span class="global">${p.global}</span>` : ""}</div>
    </div>
    <div class="verse">${hl(p.tamil)}</div>
    ${state.translit && p.translit ? `<div class="translit">${hl(p.translit)}</div>` : ""}`;
  if (!p.meaning) {
    return `<article class="card plain" id="${p.id}">${head}</article>`;
  }
  const whyRows = Object.entries(p.why)
    .sort(([a], [b]) => state.themes.has(b) - state.themes.has(a))
    .map(([k, txt]) => `<div class="why ${state.themes.has(k) ? "hit" : ""}"><span class="tag">${escapeHtml(THEME[k].name)}</span><span>${hl(txt)}</span></div>`)
    .join("");
  return `
  <article class="card" id="${p.id}">
    ${head}
    <div class="sect">
      <div class="sect-title">பொருள்</div>
      <p>${hl(p.meaning)}</p>
      ${state.english && p.english ? `<div class="english">${hl(p.english)}</div>` : ""}
    </div>
    <div class="sect">
      <div class="sect-title">வியாக்கியானத்திலிருந்து</div>
      <p><span class="acharya">${escapeHtml(p.acharya)}</span> விளக்கம்: ${hl(p.vyakhyanam)}</p>
    </div>
    <div class="sect">
      <div class="sect-title">இக்கருப்பொருள்களில் இடம்பெறுவது ஏன்</div>
      <div class="why-list">${whyRows}</div>
    </div>
    ${p.desams.length ? `<div class="desam">திவ்யதேசம்: ${p.desams.map(escapeHtml).join(", ")}</div>` : ""}
  </article>`;
}

/* Home: the prabandhams, grouped into the four thousands */
function renderHome() {
  $("summary").innerHTML = "";
  $("results").innerHTML = AAYIRAMS.map((a) => {
    const tiles = a.ids.map((id) => PB[id]).filter(Boolean).map((pb) => {
      const status = pb.count === 0 ? `<span class="soon">விரைவில்</span>`
        : `${pb.count} ${pb.unitName ? pb.unitName + "கள்" : "பாசுரங்கள்"}${pb.noted ? ` · <span class="noted">${pb.noted} விளக்கத்துடன்</span>` : ""}`;
      return `<button class="pb-tile" data-pb="${pb.id}" ${pb.count ? "" : "disabled"}>
        <span class="pb-name">${escapeHtml(pb.name)}</span>
        <span class="pb-alwar">${escapeHtml(pb.alwar)}</span>
        <span class="pb-count">${status}</span>
      </button>`;
    }).join("");
    return `<section class="aayiram"><h2>${a.name}</h2><div class="pb-grid">${tiles}</div></section>`;
  }).join("");
  document.querySelectorAll(".pb-tile").forEach((b) => {
    b.onclick = () => { state.prabandham = b.dataset.pb; $("pbFilter").value = state.prabandham; update(); window.scrollTo(0, 0); };
  });
}

function renderList() {
  let list = PASURAMS.filter(passesFilters);
  if (state.q.trim()) {
    const tests = queryWords().map(matcher);
    list = list
      .map((p) => [p, searchScore(p, tests)])
      .filter(([, score]) => score > 0)
      .sort((a, b) => b[1] - a[1])          // stable: equal scores keep traditional order
      .map(([p]) => p);
  }

  const parts = [];
  if (state.prabandham) {
    const pb = PB[state.prabandham];
    parts.push(`<b>${escapeHtml(pb.name)}</b> · ${escapeHtml(pb.alwar)}`);
  }
  if (state.themes.size) parts.push([...state.themes].map((t) => `<b>${escapeHtml(THEME[t].name)}</b>`).join(" + "));
  if (state.q.trim()) parts.push(`“<b>${escapeHtml(state.q.trim())}</b>”`);
  $("summary").innerHTML = `<a class="home-link" href="#" id="homeLink">← எல்லாப் பிரபந்தங்களும்</a>` +
    `<span>${list.length} ${state.prabandham && PB[state.prabandham].unitName ? PB[state.prabandham].unitName + "கள்" : "பாசுரங்கள்"}${parts.length ? ` · ${parts.join(" · ")}` : ""}</span>`;
  $("homeLink").onclick = (e) => { e.preventDefault(); clearAll(); };

  let notice = "";
  const pb = state.prabandham && PB[state.prabandham];
  if (pb && pb.missing) {
    notice = `<p class="notice">இதன் ${pb.missing} பாசுரங்கள் மூல உரையில் இல்லாததால் இன்னும் சேர்க்கப்படவில்லை.</p>`;
  }

  if (!list.length) {
    $("results").innerHTML = notice + `<div class="empty"><div class="big">இந்தத் தேர்வுக்குப் பாசுரம் இல்லை</div>ஒரு கருப்பொருளையோ தேர்வையோ நீக்கிப் பாருங்கள்.</div>`;
    return;
  }
  const shown = list.slice(0, state.limit);
  const rest = list.length - shown.length;
  $("results").innerHTML = notice + shown.map(card).join("") +
    (rest > 0 ? `<button class="more" id="more">மேலும் காட்டு (${rest} மீதம்)</button>` : "");
  if (rest > 0) $("more").onclick = () => { state.limit += PAGE; renderList(); };
}

function update() {
  state.limit = PAGE;
  renderThemes();
  isHome() ? renderHome() : renderList();
}

function clearAll() {
  Object.assign(state, { q: "", themes: new Set(), alwar: "", desam: "", prabandham: "", notedOnly: false });
  $("q").value = ""; $("alwarFilter").value = ""; $("desamFilter").value = ""; $("pbFilter").value = "";
  $("notedOnly").checked = false;
  update();
}

function wireUp() {
  let timer;
  $("q").oninput = (e) => { clearTimeout(timer); timer = setTimeout(() => { state.q = e.target.value; update(); }, 150); };
  $("pbFilter").onchange = (e) => { state.prabandham = e.target.value; update(); };
  $("alwarFilter").onchange = (e) => { state.alwar = e.target.value; update(); };
  $("desamFilter").onchange = (e) => { state.desam = e.target.value; update(); };
  $("notedOnly").onchange = (e) => { state.notedOnly = e.target.checked; update(); };
  $("showTranslit").onchange = (e) => { state.translit = e.target.checked; if (!isHome()) renderList(); };
  $("showEnglish").onchange = (e) => { state.english = e.target.checked; if (!isHome()) renderList(); };
  $("clear").onclick = clearAll;
  document.querySelectorAll(".suggest a").forEach((a) => {
    a.onclick = () => {
      if (a.dataset.q) { state.q = a.dataset.q; $("q").value = a.dataset.q; }
      if (a.dataset.theme) state.themes = new Set([a.dataset.theme]);
      update();
    };
  });
}

/* Sort "6.10.10" after "6.9.11" and "10" after "9". */
function numKey(num) {
  return String(num).split(".").map((n) => n.padStart(4, "0")).join(".");
}

async function init() {
  try {
    const res = await fetch("data/pasurams.json");
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    THEMES = data.themes;
    THEME = Object.fromEntries(THEMES.flatMap((g) => g.themes.map((t) => [t.id, t])));
    DESAMS = data.desams || {};
    PRABANDHAMS = data.prabandhams;
    PB = Object.fromEntries(PRABANDHAMS.map((p) => [p.id, p]));
    PASURAMS = data.pasurams.sort((a, b) =>
      a.order - b.order || numKey(a.ref.split(" ").pop()).localeCompare(numKey(b.ref.split(" ").pop())));
  } catch (err) {
    $("results").innerHTML = `<div class="empty"><div class="big">தரவை ஏற்ற முடியவில்லை</div>Run <code>python3 scripts/build_data.py</code> first, then serve the <code>site</code> folder (see README).</div>`;
    return;
  }
  PASURAMS.forEach(buildIndex);
  // the traditional count: Siriya Thirumadal is shown as 78 kannis but counts as 40
  $("total").textContent = PRABANDHAMS.reduce((n, p) => n + (p.first && p.last ? p.last - p.first + 1 : p.count), 0);
  fillSelect($("pbFilter"), "எல்லாப் பிரபந்தங்களும்", PRABANDHAMS.filter((p) => p.count).map((p) => [p.id, p.name]));
  const alwars = [...new Set(PRABANDHAMS.map((p) => p.alwar))];
  fillSelect($("alwarFilter"), "எல்லா ஆழ்வார்களும்", alwars.map((a) => [a, a]));
  fillSelect($("desamFilter"), "எல்லா திவ்யதேசங்களும்", [...new Set(PASURAMS.flatMap((p) => p.desams))].sort().map((d) => [d, d]));
  wireUp();
  update();
}

init();
