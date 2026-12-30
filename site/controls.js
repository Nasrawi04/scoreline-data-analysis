// Nicer dropdowns and number boxes. The real <select> and <input> stay the source of truth.
const chevron = '<svg viewBox="0 0 12 8" width="12" height="8" aria-hidden="true"><path d="M1 1.5 6 6.5 11 1.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

function dropdown(select) {
  const name = select.closest("label").firstChild.textContent.trim(), id = select.id;
  const box = document.createElement("div"), field = select.closest("label");
  // A label would send every click inside it to the hidden select, so swap it for a plain div.
  const div = document.createElement("div"); div.className = "field " + field.className;
  const text = document.createElement("span"); text.id = id + "-l"; text.textContent = name;
  field.replaceWith(div); div.append(text, box);
  box.className = "drop"; select.hidden = true;
  box.innerHTML = `<button type="button" class="drop-btn" role="combobox" aria-haspopup="listbox" aria-expanded="false" aria-controls="${id}-o" aria-labelledby="${id}-l ${id}-v"><span id="${id}-v"></span>${chevron}</button><ul class="drop-list" id="${id}-o" role="listbox" aria-labelledby="${id}-l" hidden></ul>`;
  box.append(select);
  const btn = box.querySelector("button"), ul = box.querySelector("ul");
  let at = 0, typed = "", timer;
  const open = () => !ul.hidden;
  const mark = i => {
    at = Math.max(0, Math.min(ul.children.length - 1, i));
    [...ul.children].forEach((li, n) => li.classList.toggle("on", n === at));
    btn.setAttribute("aria-activedescendant", `${id}-${at}`);
    const li = ul.children[at]; // scroll the list only, never the page
    if (li.offsetTop < ul.scrollTop) ul.scrollTop = li.offsetTop - 6;
    else if (li.offsetTop + li.offsetHeight > ul.scrollTop + ul.clientHeight) ul.scrollTop = li.offsetTop + li.offsetHeight - ul.clientHeight + 6;
  };
  const toggle = show => {
    if (show === open()) return;
    ul.hidden = !show; btn.setAttribute("aria-expanded", show);
    if (!show) return btn.removeAttribute("aria-activedescendant");
    const r = btn.getBoundingClientRect(), below = innerHeight - r.bottom - 16, up = below < 220 && r.top > below;
    ul.classList.toggle("up", up); ul.style.maxHeight = Math.min(320, up ? r.top - 16 : below) + "px";
    mark(select.selectedIndex);
  };
  const choose = i => {
    toggle(false);
    if (i === select.selectedIndex) return;
    select.selectedIndex = i; sync(); select.dispatchEvent(new Event("change"));
  };
  const sync = () => {
    ul.innerHTML = [...select.options].map((o, i) => `<li role="option" id="${id}-${i}" aria-selected="${i === select.selectedIndex}">${o.text}</li>`).join("");
    box.querySelector(`#${id}-v`).textContent = select.selectedOptions[0]?.text || "";
  };
  btn.onclick = () => toggle(!open());
  ul.onpointerdown = e => e.preventDefault(); // keep focus on the button
  ul.onclick = e => { const li = e.target.closest("li"); if (li) choose([...ul.children].indexOf(li)); };
  ul.onpointermove = e => { const li = e.target.closest("li"); if (li && e.pointerType === "mouse") { const i = [...ul.children].indexOf(li); if (i !== at) mark(i); } };
  btn.onblur = () => toggle(false);
  btn.onkeydown = e => {
    const last = ul.children.length - 1, k = e.key;
    if (!open() && ["ArrowDown", "ArrowUp", "Enter", " "].includes(k)) { e.preventDefault(); return toggle(true); }
    if (open() && k === "Escape") { e.preventDefault(); return toggle(false); }
    if (open() && k === "Tab") return choose(at);
    if (open() && (k === "Enter" || (k === " " && !typed))) { e.preventDefault(); return choose(at); }
    const move = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: last, PageDown: at + 8, PageUp: at - 8 }[k];
    if (open() && move != null) { e.preventDefault(); return mark(move); }
    if (k.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey) { // type to jump to a name
      e.preventDefault(); toggle(true); typed += k.toLowerCase(); clearTimeout(timer); timer = setTimeout(() => typed = "", 700);
      const i = [...select.options].findIndex(o => o.text.toLowerCase().startsWith(typed)), j = i < 0 ? [...select.options].findIndex(o => o.text.toLowerCase().includes(typed)) : i;
      if (j >= 0) mark(j);
    }
  };
  select.sync = sync; sync();
}

function stepper(input) {
  const label = input.closest("label"), name = label.firstChild.textContent.trim(), step = +(input.dataset.step || input.step || 1);
  const div = document.createElement("div"); div.className = "field"; label.replaceWith(div); div.append(label);
  label.htmlFor = input.id;
  const box = document.createElement("div"); box.className = "stepper"; div.append(box);
  const button = (sign, word) => {
    const b = document.createElement("button"); b.type = "button"; b.tabIndex = -1; // arrow keys already work in the box
    b.setAttribute("aria-label", `${word} ${name}`);
    b.innerHTML = `<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><path d="M2 7h10${sign > 0 ? "M7 2v10" : ""}" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`;
    let wait, repeat;
    const stop = () => { clearTimeout(wait); clearInterval(repeat); };
    b.onclick = e => { if (e.detail === 0) nudge(sign); }; // screen readers and keyboards
    b.onpointerdown = e => { if (e.button) return; nudge(sign); wait = setTimeout(() => repeat = setInterval(() => nudge(sign), 70), 400); };
    b.onpointerup = b.onpointerleave = b.onpointercancel = stop; b.oncontextmenu = e => e.preventDefault();
    return b;
  };
  const nudge = sign => {
    const now = readNumber(input), places = (String(step).split(".")[1] || "").length;
    const start = Number.isNaN(now) ? +input.min : now, k = start / step, near = Math.abs(k - Math.round(k)) < 1e-6 ? Math.round(k) + sign : sign > 0 ? Math.ceil(k) : Math.floor(k);
    writeNumber(input, Math.max(+input.min, Math.min(input.dataset.max || input.max ? +(input.dataset.max || input.max) : Infinity, +(near * step).toFixed(places))));
    input.dispatchEvent(new Event("input"));
  };
  box.append(button(-1, "Lower"), input, button(1, "Raise"));
  if (input.type === "text") {
    input.onfocus = () => { const n = readNumber(input); if (!Number.isNaN(n)) input.value = n; };
    input.onblur = () => { const n = readNumber(input); if (!Number.isNaN(n)) writeNumber(input, n); };
    input.onkeydown = e => { if (e.key === "ArrowUp" || e.key === "ArrowDown") { e.preventDefault(); nudge(e.key === "ArrowUp" ? 1 : -1); } };
  }
}
// Prices show thousands commas, so they are text boxes read back as numbers.
const readNumber = i => { const t = i.value.replace(/[,\s]/g, ""); return t === "" ? NaN : Number(t); };
const writeNumber = (i, n) => { i.value = i.type === "text" && document.activeElement !== i ? n.toLocaleString("en-US") : n; };
