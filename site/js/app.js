/* அருளிச்செயல் — theme search over the Divya Prabandham.
   Loads data/pasurams.json (built by scripts/build_data.py) and does all
   searching and filtering in the browser. */

const state = { q: "", themes: new Set(), alwar: "", desam: "", translit: false, english: false };
let THEMES = [];      // [{ name, themes: [{ id, name, nameEn }] }]
let THEME = {};       // id -> { name, nameEn }
let PASURAMS = [];
const $ = (id) => document.getElementById(id);

const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/* Sort "6.10.10" after "6.9.11" and "10" after "9". */
function numKey(num) {
  return num.split(".").map((n) => n.padStart(4, "0")).join(".");
}

function hl(text) {
  const safe = escapeHtml(text);
  const words = state.q.trim().split(/\s+/).filter((w) => w.length > 1).map((w) => escapeRe(escapeHtml(w)));
  if (!words.length) return safe;
  return safe.replace(new RegExp(`(${words.join("|")})`, "gi"), "<mark>$1</mark>");
}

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
      render();
    };
  });
}

function fillSelect(el, label, values) {
  el.innerHTML = `<option value="">${label}</option>` + values.map((v) => `<option>${escapeHtml(v)}</option>`).join("");
}

function matches(p) {
  if (state.alwar && p.alwar !== state.alwar) return false;
  if (state.desam && !p.desams.includes(state.desam)) return false;
  for (const t of state.themes) if (!p.why[t]) return false;
  const q = state.q.trim().toLowerCase();
  if (q) {
    const themeWords = Object.keys(p.why).flatMap((k) => [THEME[k].name, THEME[k].nameEn || ""]);
    const hay = [p.ref, p.refEn, p.alwar, p.alwarEn, p.tamil, p.translit, p.meaning, p.english,
      p.vyakhyanam, p.acharya, ...p.desams, ...themeWords, ...Object.values(p.why)].join(" ").toLowerCase();
    if (!q.split(/\s+/).every((w) => hay.includes(w))) return false;
  }
  return true;
}

function card(p) {
  const whyRows = Object.entries(p.why)
    .sort(([a], [b]) => state.themes.has(b) - state.themes.has(a))
    .map(([k, txt]) => `<div class="why ${state.themes.has(k) ? "hit" : ""}"><span class="tag">${escapeHtml(THEME[k].name)}</span><span>${hl(txt)}</span></div>`)
    .join("");
  return `
  <article class="card" id="${p.id}">
    <div class="card-head">
      <div class="ref">${hl(p.ref)}</div>
      <div class="alwar">${hl(p.alwar)}</div>
    </div>
    <div class="verse">${hl(p.tamil)}</div>
    ${state.translit && p.translit ? `<div class="translit">${hl(p.translit)}</div>` : ""}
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
      ${whyRows}
    </div>
    ${p.desams.length ? `<div class="desam">திவ்யதேசம்: ${p.desams.map(escapeHtml).join(", ")}</div>` : ""}
  </article>`;
}

function render() {
  renderThemes();
  const list = PASURAMS.filter(matches);
  const parts = [];
  if (state.themes.size) parts.push([...state.themes].map((t) => `<b>${escapeHtml(THEME[t].name)}</b>`).join(" + "));
  if (state.q.trim()) parts.push(`“<b>${escapeHtml(state.q.trim())}</b>”`);
  $("summary").innerHTML = `${list.length} பாசுரங்கள்` + (parts.length ? ` · ${parts.join(" · ")}` : "");
  $("results").innerHTML = list.length
    ? list.map(card).join("")
    : `<div class="empty"><div class="big">இந்தத் தேர்வுக்குப் பாசுரம் இல்லை</div>ஒரு கருப்பொருளையோ தேர்வையோ நீக்கிப் பாருங்கள்.</div>`;
}

function wireUp() {
  $("q").oninput = (e) => { state.q = e.target.value; render(); };
  $("alwarFilter").onchange = (e) => { state.alwar = e.target.value; render(); };
  $("desamFilter").onchange = (e) => { state.desam = e.target.value; render(); };
  $("showTranslit").onchange = (e) => { state.translit = e.target.checked; render(); };
  $("showEnglish").onchange = (e) => { state.english = e.target.checked; render(); };
  $("clear").onclick = () => {
    Object.assign(state, { q: "", themes: new Set(), alwar: "", desam: "" });
    $("q").value = ""; $("alwarFilter").value = ""; $("desamFilter").value = "";
    render();
  };
  document.querySelectorAll(".suggest a").forEach((a) => {
    a.onclick = () => {
      if (a.dataset.q) { state.q = a.dataset.q; $("q").value = a.dataset.q; }
      if (a.dataset.theme) state.themes = new Set([a.dataset.theme]);
      render();
    };
  });
}

async function init() {
  try {
    const res = await fetch("data/pasurams.json");
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    THEMES = data.themes;
    THEME = Object.fromEntries(THEMES.flatMap((g) => g.themes.map((t) => [t.id, t])));
    PASURAMS = data.pasurams.sort((a, b) => a.order - b.order || numKey(a.ref.split(" ").pop()).localeCompare(numKey(b.ref.split(" ").pop())));
  } catch (err) {
    $("results").innerHTML = `<div class="empty"><div class="big">தரவை ஏற்ற முடியவில்லை</div>Run <code>python3 scripts/build_data.py</code> first, then serve the <code>site</code> folder (see README).</div>`;
    return;
  }
  $("total").textContent = PASURAMS.length;
  fillSelect($("alwarFilter"), "எல்லா ஆழ்வார்களும்", [...new Set(PASURAMS.map((p) => p.alwar))]);
  fillSelect($("desamFilter"), "எல்லா திவ்யதேசங்களும்", [...new Set(PASURAMS.flatMap((p) => p.desams))].sort());
  wireUp();
  render();
}

init();
