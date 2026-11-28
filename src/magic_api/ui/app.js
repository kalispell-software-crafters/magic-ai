// Magic API UI: plain JS, no build step.
const EXAMPLES = [
  "blue creatures with flying, mana value 3 or less, for commander",
  "red instant that costs 1 or less",
  "legendary green creature",
  'artifact with "draw a card"',
  "named Sol Ring",
];

const $ = (id) => document.getElementById(id);
let backend = "";
let lastQuestion = "";
let offset = 0;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function showBanner(message) {
  $("banner").textContent = message;
  $("banner").style.display = message ? "block" : "none";
}

function renderCard(card) {
  const box = el("div", "card");
  if (card.image_uri) {
    const img = el("img");
    img.src = card.image_uri;
    img.alt = card.name;
    img.loading = "lazy";
    box.appendChild(img);
  } else {
    box.appendChild(el("div", "noimg", card.oracle_text || ""));
  }
  const meta = el("div", "meta");
  meta.appendChild(el("b", "", card.name));
  meta.appendChild(document.createTextNode(card.type_line || ""));
  if (card.scryfall_uri) {
    const link = el("a", "", " Scryfall");
    link.href = card.scryfall_uri;
    link.target = "_blank";
    link.rel = "noopener";
    meta.append(" ·", link);
  }
  box.appendChild(meta);
  return box;
}

async function ask(question, newSearch) {
  $("go").disabled = true;
  if (newSearch) {
    offset = 0;
    $("results").replaceChildren();
  }
  try {
    const res = await fetch(`${backend}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, offset }),
    });
    if (!res.ok) throw new Error(`Backend returned ${res.status}`);
    const data = await res.json();
    // Results accumulate across "Show more", so report the whole range shown.
    $("status").textContent = newSearch ? data.answer : data.answer.replace(/Showing \d+-/, "Showing 1-");
    $("interp").textContent = data.interpretation.length ? `Understood as: ${data.interpretation.join(", ")}` : "";
    for (const card of data.cards) $("results").appendChild(renderCard(card));
    offset = data.offset + data.cards.length;
    $("more").style.display = offset < data.total ? "block" : "none";
    showBanner("");
  } catch (err) {
    showBanner(`Could not reach the backend at ${backend} (${err.message}).`);
  } finally {
    $("go").disabled = false;
  }
}

async function init() {
  for (const text of EXAMPLES) {
    const chip = el("button", "", text);
    chip.type = "button";
    chip.addEventListener("click", () => { $("q").value = text; $("form").requestSubmit(); });
    $("examples").appendChild(chip);
  }
  try {
    backend = (await (await fetch("/config.json")).json()).backend_url;
    $("docs").href = `${backend}/docs`;
    const health = await (await fetch(`${backend}/health`)).json();
    if (health.cards === 0) {
      showBanner("No card data loaded yet. Run `python -m magic_api load-data`, then search again.");
    }
  } catch (err) {
    showBanner("Could not reach the backend. Is it running?");
  }
}

$("form").addEventListener("submit", (event) => {
  event.preventDefault();
  lastQuestion = $("q").value.trim();
  if (lastQuestion) ask(lastQuestion, true);
});
$("more").addEventListener("click", () => ask(lastQuestion, false));

init();
