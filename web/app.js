// The page: takes a photo, finds the words, and hands them to the Python code in ../dohrao.
// All rules live in Python. This file only draws, listens and speaks.
const CDN = "https://cdn.jsdelivr.net/npm/";
const FILES = ["__init__", "words", "card", "listen", "medicines", "speak", "ask", "read", "app"];
const $ = (s, root = document) => root.querySelector(s);

const TEXT = {
  lead: ["पर्ची की फोटो लीजिए। पहले सुनिए, फिर अपने शब्दों में दोहराइए।", "Parchi ki photo lijiye. Pehle suniye, phir apne shabdon mein dohraiye.", "Take a photo of the prescription. Listen first, then say it back in your own words."],
  count: ["पहले बताइए: पर्ची पर कितनी दवाएँ हैं?", "Pehle bataiye: parchi par kitni dawayein hain?", "First: how many medicines are on the paper?"],
  photo: ["पर्ची की फोटो लीजिए", "Parchi ki photo lijiye", "Take a photo of the paper"],
  printed: ["सिर्फ छपी हुई पर्ची। हाथ की लिखावट के लिए केमिस्ट से पूछिए।", "Sirf chhapi hui parchi. Haath ki likhawat ke liye chemist se poochhiye.", "Printed prescriptions only. For handwriting, ask the chemist."],
  samples: ["या नमूना देखिए", "Ya namoona dekhiye", "Or try a sample"],
  s_cold: ["सर्दी और बुखार", "Sardi aur bukhar", "Cold and fever"],
  s_weekly: ["एक लाइन रोकी जाएगी", "Ek line roki jayegi", "One line gets stopped"],
  s_syrup: ["बच्चे का सिरप", "Bachche ka syrup", "Child's syrup"],
  loading: ["तैयार हो रहा है। पहली बार थोड़ा समय लगता है।", "Taiyaar ho raha hai. Pehli baar thoda samay lagta hai.", "Getting ready. The first time takes a little longer."],
  reading: ["पर्ची तीन बार पढ़ी जा रही है, ताकि गलती न हो।", "Parchi teen baar padhi ja rahi hai, taaki galti na ho.", "Reading the paper three times, to be sure."],
  none: ["कोई दवा साफ नहीं पढ़ी गई। रोशनी में, पास से दूसरी फोटो लीजिए।", "Koi dawa saaf nahi padhi gayi. Roshni mein, paas se doosri photo lijiye.", "No medicine could be read. Take another photo, closer and in good light."],
  fail: ["कुछ लोड नहीं हुआ। इंटरनेट देखकर पेज दोबारा खोलिए।", "Kuch load nahi hua. Internet dekhkar page dobara kholiye.", "Something did not load. Check the internet and open the page again."],
  notes: ["सावधान: पर्ची की सारी दवाएँ नहीं पढ़ी गईं। दूसरी फोटो लीजिए या केमिस्ट से पूछिए।", "Saavdhaan: parchi ki saari dawayein nahi padhi gayin. Doosri photo lijiye ya chemist se poochhiye.", "Careful: not every medicine on the paper was read. Take another photo or ask the chemist."],
  listen: ["सुनिए", "Suniye", "Listen"],
  stop: ["यह दवा पढ़कर नहीं सुनाई जाएगी। केमिस्ट से पूछिए।", "Yeh dawa padhkar nahi sunayi jayegi. Chemist se poochhiye.", "This one will not be read out. Ask the chemist."],
  show: ["केमिस्ट को यह दिखाइए:", "Chemist ko yeh dikhaiye:", "Show this to the chemist:"],
  now_you: ["अब आप बताइए, यह दवा कैसे लेंगे?", "Ab aap bataiye, yeh dawa kaise lenge?", "Now you tell me: how will you take it?"],
  mic: ["बोलिए", "Boliye", "Speak"], check: ["जाँचिए", "Jaanchiye", "Check"], send: ["पूछिए", "Poochhiye", "Ask"],
  ask_title: ["कोई सवाल?", "Koi sawaal?", "Any question?"],
  strip_title: ["क्या यही दवा है? पत्ता मिलाइए", "Kya yahi dawa hai? Patta milaiye", "Is this the right strip?"],
  strip_photo: ["पत्ते की फोटो", "Patte ki photo", "Photo of the strip"], strip_sample: ["नमूना पत्ता", "Namoona patta", "Sample strip"],
  again: ["नई पर्ची", "Nayi parchi", "New prescription"],
  foot1: ["यह एक शोध का नमूना है, इलाज की सलाह नहीं। अभी किसी फार्मासिस्ट ने इसे जाँचा नहीं है। नमूने की पर्चियाँ बनावटी हैं।", "Yeh ek research ka namoona hai, ilaaj ki salah nahi. Abhi kisi pharmacist ne ise jaancha nahi hai. Namoone ki parchiyan banawati hain.", "This is a research demo, not medical advice. A pharmacist has not reviewed it yet. The sample papers are made up."],
  foot2: ["फोटो आपके फोन से बाहर नहीं जाती। बोलने वाला बटन आपके ब्राउज़र की सेवा इस्तेमाल करता है, जो आवाज़ बाहर भेज सकती है।", "Photo aapke phone se bahar nahi jaati. Bolne wala button aapke browser ki service istemaal karta hai, jo aawaaz bahar bhej sakti hai.", "The photo stays on your phone. The Speak button uses your browser's own service, which may send your voice out."],
  morning: ["सुबह", "Subah", "Morning"], noon: ["दोपहर", "Dopahar", "Noon"], evening: ["शाम", "Shaam", "Evening"], night: ["रात", "Raat", "Night"],
  one_in_7: ["7 दिन में सिर्फ 1 दिन", "7 din mein sirf 1 din", "Only 1 day in 7"],
  alternate: ["एक दिन लें, एक दिन छोड़ें", "Ek din lein, ek din chhodein", "One day yes, one day no"],
};
const PLACE = { hi: 0, hg: 1, en: 2 };
let lang = "hi", count = null, py = null, worker = null, picture = null, items = [];
const t = (key) => TEXT[key][PLACE[lang]];

// ---------- start-up ----------
let ready = null;
function start() {
  ready ??= (async () => {
    const [{ loadPyodide }, tess] = await Promise.all([
      import(CDN + "pyodide@314.0.8/pyodide.mjs"), import(CDN + "tesseract.js@7.0.0/dist/tesseract.esm.min.js")]);
    const python = loadPyodide({ indexURL: CDN + "pyodide@314.0.8/" }).then(async (p) => {
      p.FS.mkdir("dohrao");
      for (const f of FILES) {
        const file = await fetch(`../dohrao/${f}.py`);
        if (!file.ok) throw new Error(`${f}.py did not load`);
        p.FS.writeFile(`dohrao/${f}.py`, await file.text());
      }
      return p.pyimport("dohrao.app");
    });
    [py, worker] = await Promise.all([python, tess.default.createWorker(["eng", "hin"])]);
  })().catch((e) => { ready = null; throw e; });
  return ready;
}

// ---------- photo ----------
function draw(source, width, height) {
  const c = document.createElement("canvas");
  c.width = width; c.height = height;
  c.getContext("2d", { willReadFrequently: true }).drawImage(source, 0, 0, width, height);
  return c;
}

// Same idea as even_light() in dohrao/photo.py: remove shadows, enlarge a little.
function evenLight(c) {
  const w = c.width, h = c.height, step = 10, sw = Math.ceil(w / step), sh = Math.ceil(h / step);
  const img = c.getContext("2d").getImageData(0, 0, w, h), d = img.data;
  const grey = new Float32Array(w * h), small = new Float32Array(sw * sh), n = new Uint16Array(sw * sh);
  for (let i = 0; i < w * h; i++) {
    grey[i] = 0.299 * d[4 * i] + 0.587 * d[4 * i + 1] + 0.114 * d[4 * i + 2];
    const s = Math.floor(Math.floor(i / w) / step) * sw + Math.floor((i % w) / step);
    small[s] += grey[i]; n[s]++;
  }
  small.forEach((v, i) => { small[i] = v / n[i]; });
  const area = (src, r, f) => src.map((_, i) => {
    const x = i % sw, y = Math.floor(i / sw), seen = [];
    for (let b = Math.max(0, y - r); b <= Math.min(sh - 1, y + r); b++)
      for (let a = Math.max(0, x - r); a <= Math.min(sw - 1, x + r); a++) seen.push(src[b * sw + a]);
    return f(seen);
  });
  const mean = (v) => v.reduce((a, b) => a + b) / v.length;
  const paper = area(area(small, 2, (v) => Math.max(...v)), 4, mean);
  for (let i = 0; i < w * h; i++) {
    const x = Math.min(sw - 1.001, Math.max(0, (i % w) / step - 0.5)), y = Math.min(sh - 1.001, Math.max(0, Math.floor(i / w) / step - 0.5));
    const a = Math.floor(x), b = Math.floor(y), p = b * sw + a, fx = x - a, fy = y - b;
    const light = (paper[p] * (1 - fx) + paper[p + 1] * fx) * (1 - fy) + ((paper[p + sw] ?? paper[p]) * (1 - fx) + (paper[p + sw + 1] ?? paper[p + 1]) * fx) * fy;
    d[4 * i] = d[4 * i + 1] = d[4 * i + 2] = Math.max(0, Math.min(255, grey[i] - light + 245));
  }
  const flat = document.createElement("canvas");
  flat.width = w; flat.height = h;
  flat.getContext("2d").putImageData(img, 0, 0);
  return draw(flat, Math.round(w * 1.3), Math.round(h * 1.3));
}

async function words(canvas, mode, scale = 1) {
  await worker.setParameters({ tessedit_pageseg_mode: String(mode) });
  const { data } = await worker.recognize(canvas, {}, { blocks: true });
  const lines = (data.blocks ?? []).flatMap((b) => b.paragraphs.flatMap((p) => p.lines));
  return lines.map((l) => l.words.filter((w) => w.text.trim()).map((w) => ({
    text: w.text, conf: w.confidence, box: [w.bbox.x0, w.bbox.y0, w.bbox.x1, w.bbox.y1].map((v) => v / scale) })))
    .filter((l) => l.length).sort((a, b) => a[0].box[1] - b[0].box[1]);
}

async function open(file) {
  const bmp = await createImageBitmap(file);
  const width = Math.min(1650, Math.max(1100, bmp.width));
  return draw(bmp, width, Math.round((bmp.height * width) / bmp.width));
}

async function readPhoto(file, n) {
  $("#start").hidden = true; $("#result").hidden = true;
  status(t("loading"));
  try {
    picture = await open(file);
    await start();
    status(t("reading"));
    const flat = evenLight(picture);
    const looks = [await words(flat, 6, 1.3), await words(flat, 4, 1.3), await words(picture, 6)];
    const out = JSON.parse(py.read(JSON.stringify(looks), n, lang));
    items = out.items;
    if (!items.length) { status(t("none")); $("#start").hidden = false; return; }
    status("");
    $("#notes").hidden = !out.notes.length; $("#notes").textContent = t("notes");
    $("#result").hidden = false;
    cards();
  } catch (e) {
    console.error(e);
    status(t("fail")); $("#start").hidden = false;
  }
}
const status = (text) => { const s = $("#status"); s.hidden = !text; s.textContent = text; };

// ---------- cards ----------
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

function crop([x0, y0, x1, y1]) {
  const pad = 14, x = Math.max(0, x0 - pad), y = Math.max(0, y0 - pad);
  const w = Math.min(picture.width - x, x1 - x0 + 2 * pad), h = Math.min(picture.height - y, y1 - y0 + 2 * pad);
  const c = el("canvas");
  c.width = w; c.height = h;
  c.getContext("2d").drawImage(picture, x, y, w, h, 0, 0, w, h);
  return c;
}

function blister(item) {
  const strip = el("div", "blister");
  strip.setAttribute("aria-hidden", "true");
  for (const slot of ["morning", "noon", "evening", "night"]) {
    const amount = item.slots[slot] ?? (slot === "night" ? item.slots.bed : undefined);
    const pocket = el("div", "pocket" + (amount ? " full" : "")), hole = el("div", "hole");
    if (amount && ["tablet", "capsule"].includes(item.unit) && amount <= 3 && (amount * 2) % 1 === 0) {
      for (let i = 0; i < Math.floor(amount); i++) hole.append(el("i", "pill"));
      if (amount % 1) hole.append(el("i", "pill part"));
    } else if (amount) hole.append(el("i", "pill text", `${amount} ${item.unit === "ml" ? "ml" : ""}`));
    pocket.append(hole, el("div", "", t(slot)));
    strip.append(pocket);
  }
  return strip;
}

// Seven pockets, so that "once a week" cannot be mistaken for "once a day".
function week(item) {
  const box = el("div"), strip = el("div", "blister seven");
  box.setAttribute("aria-hidden", "true");
  for (let day = 0; day < 7; day++) {
    const on = item.gap === 2 ? day % 2 === 0 : day === 0;
    const pocket = el("div", "pocket" + (on ? " full" : "")), hole = el("div", "hole");
    if (on) hole.append(el("i", "pill"));
    pocket.append(hole);
    strip.append(pocket);
  }
  box.append(strip, el("p", "under", t(item.gap === 2 ? "alternate" : "one_in_7")));
  return box;
}

function cards() {
  const box = $("#cards");
  box.replaceChildren(...items.map((item) => {
    const card = el("article", "med" + (item.sentence ? "" : " held"));
    card.append(crop(item.box), el("h2", "", item.title));
    if (!item.sentence) {
      card.append(el("p", "why", t("stop")), ...item.held.map((h) => el("p", "", h)));
      const show = el("div", "chemist");
      show.append(el("strong", "", t("show")), document.createElement("br"), item.for_chemist);
      card.append(show);
      return card;
    }
    if (item.slots && item.gap === 1 && !item.as_needed) card.append(blister(item));
    if (!item.as_needed && (item.gap === 2 || (item.gap === 7 && item.per_gap === 1))) card.append(week(item));
    card.append(el("p", "said", item.sentence));
    const listen = el("button", "listen", t("listen"));
    listen.onclick = () => speak(`${item.title}. ${item.sentence}`);
    const form = el("form", "speak"), input = el("input"), mic = el("button", "mic", t("mic")), go = el("button", "", t("check"));
    input.id = `say-${item.index}`; input.autocomplete = "off"; input.setAttribute("aria-label", t("now_you"));
    mic.type = "button"; mic.onclick = () => hear(input, mic, () => form.requestSubmit());
    const reply = el("p", "reply"); reply.hidden = true; reply.setAttribute("role", "status");
    form.append(input, mic, go);
    form.onsubmit = (e) => {
      e.preventDefault();
      if (!input.value.trim()) return;
      const r = JSON.parse(py.say_back(item.index, input.value, lang));
      answer(reply, r.lines.join(" "), r.result);
      input.value = "";
    };
    card.append(listen, el("p", "ask", t("now_you")), form, reply);
    return card;
  }));
  if (!canHear) document.querySelectorAll(".mic").forEach((m) => { m.hidden = true; });
}

function answer(box, text, kind) {
  box.hidden = false; box.className = "reply " + kind; box.textContent = text;
  speak(text);
}

// ---------- voice ----------
const VOICE = { hi: "hi-IN", hg: "hi-IN", en: "en-IN" };
function speak(text) {
  if (!("speechSynthesis" in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = VOICE[lang]; u.rate = 0.85;
  const voice = speechSynthesis.getVoices().find((v) => v.lang.replace("_", "-") === u.lang);
  if (voice) u.voice = voice;
  speechSynthesis.speak(u);
}
const Hear = window.SpeechRecognition || window.webkitSpeechRecognition;
const canHear = Boolean(Hear);
function hear(input, button, done) {
  window.speechSynthesis?.cancel();
  const r = new Hear();
  r.lang = VOICE[lang]; r.interimResults = false;
  button.classList.add("on");
  r.onresult = (e) => { input.value = e.results[0][0].transcript; done(); };
  r.onend = r.onerror = () => button.classList.remove("on");
  r.start();
}

// ---------- buttons ----------
function texts() {
  document.documentElement.lang = lang === "hi" ? "hi" : lang === "en" ? "en" : "hi-Latn";
  document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = t(e.dataset.t); });
  document.querySelectorAll("[data-lang]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lang === lang));
  $("#ask-text").setAttribute("aria-label", t("ask_title"));
}
document.querySelectorAll("[data-lang]").forEach((b) => { b.onclick = () => {
  lang = b.dataset.lang; texts();
  $("#ask-reply").hidden = $("#strip-reply").hidden = true;
  if (py && items.length) { items = JSON.parse(py.show_json(lang)); $("#notes").textContent = t("notes"); cards(); }
}; });
function pick(n) {
  count = n;
  document.querySelectorAll("[data-n]").forEach((b) => b.setAttribute("aria-pressed", Number(b.dataset.n) === n));
  $("#photo").disabled = !n; $("#shoot").classList.toggle("wait", !n);
}
document.querySelectorAll("[data-n]").forEach((b) => { b.onclick = () => { pick(Number(b.dataset.n)); start().catch(() => {}); }; });
$("#photo").onchange = (e) => { if (e.target.files[0]) readPhoto(e.target.files[0], count); e.target.value = ""; };
const sample = async (name) => (await fetch(`samples/${name}.jpg`)).blob();
document.querySelectorAll("[data-sample]").forEach((b) => { b.onclick = async () => readPhoto(await sample(b.dataset.sample), Number(b.dataset.count)); });
$("#ask").onsubmit = (e) => {
  e.preventDefault();
  const q = $("#ask-text").value.trim();
  if (!q) return;
  const r = JSON.parse(py.question(q, lang));
  answer($("#ask-reply"), r.text, r.kind);
};
$("#ask .mic").onclick = (e) => hear($("#ask-text"), e.currentTarget, () => $("#ask").requestSubmit());
async function checkStrip(file) {
  const reply = $("#strip-reply");
  reply.hidden = false; reply.className = "reply"; reply.textContent = "…";
  const r = JSON.parse(py.strip(JSON.stringify(await words(await open(file), 6)), lang));
  answer(reply, r.text, r.ok ? "right" : "bad");
}
$("#strip").onchange = (e) => { if (e.target.files[0]) checkStrip(e.target.files[0]); e.target.value = ""; };
$("#strip-sample").onclick = async () => checkStrip(await sample("strip"));
$("#again").onclick = () => { items = []; pick(null); $("#ask-text").value = ""; $("#ask-reply").hidden = $("#strip-reply").hidden = true;
  $("#result").hidden = true; $("#start").hidden = false; status(""); scrollTo(0, 0); };
pick(null);
texts();
