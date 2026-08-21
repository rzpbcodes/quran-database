const STORAGE_KEY = "quran-ayah-review-decisions-v2";
const REVIEWER_KEY = "quran-ayah-reviewer";

const state = {
  metadata: null,
  all: [],
  list: [],
  index: 0,
  decisions: loadLocalDecisions(),
  auditFile: null,
};

const PRESENTATION_FILTERS = {
  hamza_encoding: "alternate hamza",
  rubu_marker: "rubʿ al-hizb marker",
  small_yeh_encoding: "alternate small yeh",
  tatweel_carrier: "tatweel carrier",
};

const $ = (id) => document.getElementById(id);

function loadLocalDecisions() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch (_error) {
    return {};
  }
}

function codepoints(text) {
  return [...text]
    .map((character) => {
      const codepoint = character.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
      return `${character}  U+${codepoint}`;
    })
    .join("\n");
}

function comparisonTokens(text) {
  const retained = [];
  for (const character of text.normalize("NFD")) {
    const codepoint = character.codePointAt(0);
    const isPresentationMark = codepoint >= 0x06d6 && codepoint <= 0x06ed;
    if (character === "ـ" || character === "ء" || /\p{M}/u.test(character) || isPresentationMark) {
      continue;
    }
    if (/\s/u.test(character) || /\p{L}/u.test(character)) {
      retained.push(character);
    }
  }
  return retained.join("").split(/\s+/u).filter(Boolean);
}

function lcsChanged(left, right) {
  const rows = left.length + 1;
  const columns = right.length + 1;
  const matrix = Array.from({ length: rows }, () => new Uint16Array(columns));
  for (let leftIndex = left.length - 1; leftIndex >= 0; leftIndex -= 1) {
    for (let rightIndex = right.length - 1; rightIndex >= 0; rightIndex -= 1) {
      matrix[leftIndex][rightIndex] = left[leftIndex] === right[rightIndex]
        ? matrix[leftIndex + 1][rightIndex + 1] + 1
        : Math.max(matrix[leftIndex + 1][rightIndex], matrix[leftIndex][rightIndex + 1]);
    }
  }

  const changed = new Set();
  let leftIndex = 0;
  let rightIndex = 0;
  let lastMatch = -1;
  while (leftIndex < left.length && rightIndex < right.length) {
    if (left[leftIndex] === right[rightIndex]) {
      lastMatch = leftIndex;
      leftIndex += 1;
      rightIndex += 1;
    } else if (matrix[leftIndex + 1][rightIndex] >= matrix[leftIndex][rightIndex + 1]) {
      changed.add(leftIndex);
      leftIndex += 1;
    } else {
      changed.add(lastMatch >= 0 ? lastMatch : Math.min(leftIndex, left.length - 1));
      rightIndex += 1;
    }
  }
  while (leftIndex < left.length) changed.add(leftIndex++);
  while (rightIndex < right.length) {
    changed.add(lastMatch >= 0 ? lastMatch : Math.max(0, left.length - 1));
    rightIndex += 1;
  }
  return changed;
}

function graphemes(text) {
  if (typeof Intl.Segmenter === "function") {
    return [...new Intl.Segmenter("ar", { granularity: "grapheme" }).segment(text)]
      .map((item) => item.segment);
  }
  return [...text];
}

function highlightRepository(item) {
  const target = $("repository");
  target.replaceChildren();
  if (item.category === "exact") {
    target.textContent = item.repository;
    return;
  }

  let units;
  let changed;
  if (item.category === "spacing") {
    units = item.repository.split(/(\s+)/u);
    const words = units.filter((unit) => !/^\s+$/u.test(unit));
    const changedWords = lcsChanged(words, item.reference.split(/\s+/u));
    let wordIndex = -1;
    changed = new Set();
    units.forEach((unit, index) => {
      if (!/^\s+$/u.test(unit)) {
        wordIndex += 1;
        if (changedWords.has(wordIndex)) changed.add(index);
      }
    });
  } else {
    units = graphemes(item.repository);
    changed = lcsChanged(units, graphemes(item.reference));
  }

  units.forEach((unit, index) => {
    const node = document.createElement(changed.has(index) ? "mark" : "span");
    if (changed.has(index)) node.className = "text-difference";
    node.textContent = unit;
    target.append(node);
  });
  const note = document.createElement("small");
  note.className = "difference-note";
  note.textContent = item.category === "spacing"
    ? "The highlighted word contains the spacing difference."
    : "Highlighted grapheme(s) differ in Unicode from the reference.";
  target.append(note);
}

function currentItem() {
  return state.list[state.index];
}

function presentationTags(repository, reference, result) {
  if (result !== "presentation") return [];
  const tags = [];
  if (repository.includes("ء") || reference.includes("ٔ")) tags.push("hamza_encoding");
  if (repository.includes("۞") && !reference.includes("۞")) tags.push("rubu_marker");
  if (repository.includes("ۦ") || reference.includes("ۧ")) tags.push("small_yeh_encoding");
  if (!tags.length && !repository.includes("ـ") && reference.includes("ـ")) {
    tags.push("tatweel_carrier");
  }
  return tags;
}

function applyFilter() {
  const filter = $("category").value;
  state.list = state.all.filter((item) => {
    const reviewed = Boolean(state.decisions[item.verse]);
    if (filter === "all") return true;
    if (filter === "pending") return !reviewed;
    if (filter === "reviewed") return reviewed;
    if (filter === "differences") return item.category !== "exact";
    if (filter in PRESENTATION_FILTERS) return item.presentationTags.includes(filter);
    return item.category === filter;
  });
  state.index = Math.min(state.index, Math.max(0, state.list.length - 1));
  render();
}

function render() {
  const item = currentItem();
  $("review-card").hidden = !item;
  $("empty-state").hidden = Boolean(item);
  $("filter-count").textContent = `${state.list.length.toLocaleString()} ayahs in this set`;
  $("position").textContent = item
    ? `${(state.index + 1).toLocaleString()} of ${state.list.length.toLocaleString()}`
    : "No matching ayahs";
  if (!item) return;

  $("verse").textContent = `Surah ${item.surah}, Ayah ${item.ayah} (${item.verse})`;
  $("badge").textContent = item.category;
  $("issue-tags").textContent = item.presentationTags
    .map((tag) => PRESENTATION_FILTERS[tag])
    .join(" · ");
  highlightRepository(item);
  $("reference").textContent = item.reference;
  $("uthmani").textContent = item.uthmani;
  $("nastaleeq").textContent = item.nastaleeq;
  $("repo-tokens").textContent = comparisonTokens(item.repository).join(" | ");
  $("ref-tokens").textContent = comparisonTokens(item.reference).join(" | ");
  $("repo-codepoints").textContent = codepoints(item.repository);
  $("ref-codepoints").textContent = codepoints(item.reference);

  const saved = state.decisions[item.verse];
  document.querySelectorAll("[name=decision]").forEach((radio) => {
    radio.checked = saved?.decision === radio.value;
  });
  document.querySelectorAll("[name=visual_result]").forEach((radio) => {
    radio.checked = saved?.visual_result === radio.value;
  });
  $("note").value = saved?.note || "";
  $("saved").textContent = saved ? `Saved by ${saved.reviewer}` : "";
  $("previous").disabled = state.index === 0;
  $("next").disabled = state.index === state.list.length - 1;
  $("quick-verify").disabled = item.category !== "exact";
}

function move(delta) {
  state.index = Math.max(0, Math.min(state.list.length - 1, state.index + delta));
  render();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function persistDecisions() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.decisions));
  } catch (error) {
    alert(`Could not save locally: ${error}. Export the audit JSON now.`);
  }
}

async function saveDecision({ quick = false } = {}) {
  const item = currentItem();
  if (!item) return;
  const reviewer = $("reviewer").value.trim();
  if (!reviewer) {
    alert("Enter the reviewer name before saving.");
    $("reviewer").focus();
    return;
  }

  let visual = document.querySelector("[name=visual_result]:checked")?.value;
  let decision = document.querySelector("[name=decision]:checked")?.value;
  if (quick && item.category === "exact") {
    visual = "verified_both_fonts";
    decision = "verified_repository";
  }
  if (!visual || !decision) {
    alert("Select both a visual result and a text decision.");
    return;
  }

  const note = $("note").value.trim();
  if (["correction_candidate", "scholar_review"].includes(decision) && !note) {
    alert("Add evidence or a follow-up note for this decision.");
    $("note").focus();
    return;
  }

  state.decisions[item.verse] = {
    verse: item.verse,
    category: item.category,
    presentation_tags: item.presentationTags,
    visual_result: visual,
    decision,
    note,
    reviewer,
    reviewed_at: new Date().toISOString(),
  };
  persistDecisions();
  const fileSaved = state.auditFile ? await writeAuditFile() : false;
  $("saved").textContent = fileSaved
    ? `Saved by ${reviewer} · audit file updated`
    : `Saved by ${reviewer} · browser backup updated`;
  updateProgress();

  if ($("category").value === "pending") {
    state.list.splice(state.index, 1);
    state.index = Math.min(state.index, Math.max(0, state.list.length - 1));
    render();
  } else if ($("auto-advance").checked && state.index < state.list.length - 1) {
    move(1);
  }
}

function updateProgress() {
  const counts = state.metadata.counts;
  const reviewed = Object.keys(state.decisions).filter((key) => state.metadata.keys.has(key)).length;
  $("summary").textContent = `${reviewed.toLocaleString()} reviewed; ${counts.differences.toLocaleString()} detected differences`;
  $("progress").value = reviewed;
  $("progress-text").textContent = `${reviewed.toLocaleString()} of ${counts.all.toLocaleString()} reviewed`;
}

function sortedDecisions() {
  return Object.values(state.decisions)
    .filter((item) => state.metadata.keys.has(item.verse))
    .sort((left, right) => {
      const [leftSurah, leftAyah] = left.verse.split(":").map(Number);
      const [rightSurah, rightAyah] = right.verse.split(":").map(Number);
      return leftSurah - rightSurah || leftAyah - rightAyah;
    });
}

function auditPayload() {
  const decisions = sortedDecisions();
  return {
    schema_version: 2,
    generated_at: new Date().toISOString(),
    reference: state.metadata.reference,
    sources: state.metadata.sources,
    ayah_count: state.metadata.counts.all,
    reviewed_count: decisions.length,
    decisions,
  };
}

function exportAudit() {
  const payload = auditPayload();
  const url = URL.createObjectURL(
    new Blob([`${JSON.stringify(payload, null, 2)}\n`], { type: "application/json" }),
  );
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `quran-ayah-review-${new Date().toISOString().slice(0, 10)}.json`;
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function writeAuditFile() {
  try {
    const writable = await state.auditFile.createWritable();
    await writable.write(`${JSON.stringify(auditPayload(), null, 2)}\n`);
    await writable.close();
    $("file-status").textContent = `Autosaving to ${state.auditFile.name}`;
    return true;
  } catch (error) {
    $("file-status").textContent = "Audit file write failed; browser backup is still active";
    alert(`Could not update the audit file: ${error.message}`);
    return false;
  }
}

async function connectAuditFile() {
  if (!("showSaveFilePicker" in window)) return;
  try {
    const handle = await window.showSaveFilePicker({
      id: "quran-ayah-review-audit",
      suggestedName: `quran-ayah-review-${new Date().toISOString().slice(0, 10)}.json`,
      types: [{ description: "Quran review audit", accept: { "application/json": [".json"] } }],
    });
    const existing = await handle.getFile();
    if (existing.size > 0) {
      const imported = await mergeAuditPayload(JSON.parse(await existing.text()));
      if (!imported) return;
    }
    state.auditFile = handle;
    await writeAuditFile();
  } catch (error) {
    if (error.name !== "AbortError") {
      alert(`Could not connect the audit file: ${error.message}`);
    }
  }
}

function sourceHashesMatch(imported) {
  const expected = state.metadata.sources;
  return ["repository", "uthmani", "nastaleeq", "reference"].every(
    (name) => imported?.[name]?.sha256 === expected[name].sha256,
  );
}

async function importAudit(file) {
  try {
    const payload = JSON.parse(await file.text());
    await mergeAuditPayload(payload);
  } catch (error) {
    alert(`Could not import audit JSON: ${error.message}`);
  } finally {
    $("import-file").value = "";
  }
}

async function mergeAuditPayload(payload) {
  if (payload.schema_version !== 2 || !Array.isArray(payload.decisions)) {
    throw new Error("Unsupported audit schema");
  }
  if (!sourceHashesMatch(payload.sources)) {
    throw new Error("The audit was created from different Quran source files");
  }
  const imported = {};
  for (const decision of payload.decisions) {
    if (!state.metadata.keys.has(decision.verse)) {
      throw new Error(`Unknown ayah in audit: ${decision.verse}`);
    }
    imported[decision.verse] = decision;
  }
  if (!window.confirm(`Import ${Object.keys(imported).length.toLocaleString()} decisions and overwrite matching local decisions?`)) {
    return false;
  }
  state.decisions = { ...state.decisions, ...imported };
  persistDecisions();
  updateProgress();
  applyFilter();
  return true;
}

function goToAyah(value) {
  const key = value.trim();
  const index = state.all.findIndex((item) => item.verse === key);
  if (index < 0) {
    alert("Enter a valid ayah key such as 2:255.");
    return;
  }
  $("category").value = "all";
  state.list = state.all;
  state.index = index;
  render();
}

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.json();
}

async function load() {
  const [comparison, repositoryData, uthmani, nastaleeq] = await Promise.all([
    fetchJson("comparison.json"),
    fetchJson("../data/quran.json"),
    fetchJson("../data/uthmani.json"),
    fetchJson("../data/nastaleeq.json"),
  ]);
  const repository = new Map();
  for (const page of repositoryData.pages) {
    for (const ayah of page.ayahs) repository.set(`${ayah[0]}:${ayah[1]}`, ayah[2]);
  }

  state.metadata = {
    ...comparison,
    keys: new Set(comparison.ayahs.map(([surah, ayah]) => `${surah}:${ayah}`)),
  };
  state.all = comparison.ayahs.map(([surah, ayah, result, reference]) => {
    const verse = `${surah}:${ayah}`;
    if (!repository.has(verse) || !uthmani[verse] || !nastaleeq[verse]) {
      throw new Error(`Missing source text for ${verse}`);
    }
    return {
      verse,
      surah,
      ayah,
      category: result,
      presentationTags: presentationTags(repository.get(verse), reference, result),
      repository: repository.get(verse),
      reference,
      uthmani: uthmani[verse],
      nastaleeq: nastaleeq[verse],
    };
  });
  if (state.all.length !== 6236) throw new Error(`Expected 6,236 ayahs, found ${state.all.length}`);

  for (const [filter, label] of Object.entries(PRESENTATION_FILTERS)) {
    const count = state.all.filter((item) => item.presentationTags.includes(filter)).length;
    const option = $("category").querySelector(`[value=${filter}]`);
    option.textContent = `${label} (${count.toLocaleString()}; overlaps)`;
  }

  $("reference-link").href = comparison.reference_url;
  $("license-link").href = comparison.license_url;
  if ("showSaveFilePicker" in window) $("connect-file").disabled = false;
  updateProgress();
  applyFilter();
}

$("category").addEventListener("change", () => {
  state.index = 0;
  applyFilter();
});
$("previous").addEventListener("click", () => move(-1));
$("next").addEventListener("click", () => move(1));
$("save").addEventListener("click", () => saveDecision());
$("quick-verify").addEventListener("click", () => saveDecision({ quick: true }));
$("export").addEventListener("click", exportAudit);
$("connect-file").addEventListener("click", connectAuditFile);
$("import").addEventListener("click", () => $("import-file").click());
$("import-file").addEventListener("change", (event) => {
  if (event.target.files[0]) importAudit(event.target.files[0]);
});
$("reviewer").value = localStorage.getItem(REVIEWER_KEY) || "";
$("reviewer").addEventListener("change", (event) => {
  localStorage.setItem(REVIEWER_KEY, event.target.value.trim());
});
if (!("showSaveFilePicker" in window)) {
  $("connect-file").disabled = true;
  $("file-status").textContent = "Direct file autosave requires a compatible Chromium browser; use Export otherwise";
}
$("verse-search").addEventListener("change", (event) => goToAyah(event.target.value));
document.addEventListener("keydown", (event) => {
  if (event.target.matches("input, textarea, select")) return;
  if (event.key === "ArrowLeft") move(-1);
  if (event.key === "ArrowRight") move(1);
});

load().catch((error) => {
  $("summary").textContent = `Could not load review data: ${error.message}`;
  console.error(error);
});
