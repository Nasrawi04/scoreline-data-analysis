// Dropdowns in the site's own style. The real <select> stays underneath and keeps the value, so everything else works as before.
const Drop = (() => {
  let icon = () => "", open1 = null, count = 0; const made = new WeakMap(), pop = "showPopover" in HTMLElement.prototype;
  const esc = t => t.replace(/&/g, "&amp;").replace(/[<]/g, "&lt;"), face = (s, o) => `${icon(s, o.value)}<span>${esc(o.textContent)}</span>`;
  const sync = s => { const m = made.get(s); if (!m) return; const o = s.options[s.selectedIndex]; m.btn.innerHTML = o ? face(s, o) : ""; m.btn.setAttribute("aria-label", `${m.label}: ${o ? o.textContent : ""}`); };
  function place({ btn, list }) {
    const r = btn.getBoundingClientRect(), below = innerHeight - r.bottom - 16, above = r.top - 16, up = below < 260 && above > below, w = Math.min(innerWidth - 16, Math.max(r.width, 210));
    list.style.cssText = `width:${w}px;left:${Math.max(8, Math.min(r.left, innerWidth - w - 8))}px;max-height:${Math.min(380, up ? above : below)}px;${up ? `bottom:${innerHeight - r.bottom + r.height + 6}px;top:auto` : `top:${r.bottom + 6}px;bottom:auto`}`;
  }
  function mark(m, k) { m.now = Math.max(0, Math.min(m.list.children.length - 1, k)); [...m.list.children].forEach((x, i) => x.classList.toggle("at", i === m.now)); const x = m.list.children[m.now]; if (!x) return; m.btn.setAttribute("aria-activedescendant", x.id); const a = x.offsetTop - 6, b = x.offsetTop + x.offsetHeight + 6; if (a < m.list.scrollTop) m.list.scrollTop = a; else if (b > m.list.scrollTop + m.list.clientHeight) m.list.scrollTop = b - m.list.clientHeight; }
  function shut() { const m = open1; if (!m) return; open1 = null; m.btn.setAttribute("aria-expanded", "false"); m.btn.removeAttribute("aria-activedescendant"); if (pop && m.list.matches(":popover-open")) m.list.hidePopover(); m.list.hidden = true; }
  function show(m) {
    shut(); open1 = m; m.list.innerHTML = [...m.sel.options].map((o, i) => `<div role="option" id="${m.list.id}-${i}" aria-selected="${o.selected}">${face(m.sel, o)}</div>`).join("");
    m.btn.focus({ preventScroll: true }); m.list.hidden = false; if (pop) m.list.showPopover(); place(m); m.btn.setAttribute("aria-expanded", "true"); mark(m, m.sel.selectedIndex);
  }
  function take(m, k) {
    const s = m.sel, changed = k !== s.selectedIndex, where = s.id ? "#" + s.id : `[data-pick="${s.dataset.pick}"]`; shut(); m.btn.focus({ preventScroll: true }); if (!changed) return;
    s.selectedIndex = k; sync(s); s.dispatchEvent(new Event("change", { bubbles: true })); if (!m.btn.isConnected) { make(); made.get(document.querySelector(where))?.btn.focus({ preventScroll: true }); }
  }
  function build(s) {
    const box = document.createElement("span"), btn = document.createElement("button"), list = document.createElement("div"), l = s.closest("label"), m = { sel: s, btn, list, now: 0, typed: "", label: l ? [...l.childNodes].filter(n => n !== s && !n.contains?.(s)).map(n => n.textContent).join(" ").trim() : s.getAttribute("aria-label") || "Choose" };
    box.className = "dd"; btn.type = "button"; btn.setAttribute("role", "combobox"); btn.setAttribute("aria-haspopup", "listbox"); btn.setAttribute("aria-expanded", "false"); list.id = "dd" + ++count; list.className = "ddl"; list.setAttribute("role", "listbox"); list.setAttribute("aria-label", m.label); list.hidden = true; if (pop) list.popover = "manual"; btn.setAttribute("aria-controls", list.id);
    const had = document.activeElement === s; s.replaceWith(box); box.append(btn, s, list); s.hidden = true; s.focus = o => btn.focus(o); made.set(s, m); sync(s); if (had) btn.focus();
    btn.onclick = e => { e.preventDefault(); e.stopPropagation(); open1 === m ? shut() : show(m); };
    list.onclick = e => { e.preventDefault(); e.stopPropagation(); const o = e.target.closest("[role=option]"); if (o) take(m, [...list.children].indexOf(o)); };
    list.onpointermove = e => { const o = e.pointerType === "mouse" && e.target.closest("[role=option]"); if (o && !o.classList.contains("at")) { m.now = [...list.children].indexOf(o); [...list.children].forEach(x => x.classList.toggle("at", x === o)); } };
    btn.onkeydown = e => {
      const k = e.key, on = open1 === m; if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (["ArrowDown", "ArrowUp", "Home", "End"].includes(k)) { e.preventDefault(); on ? mark(m, k === "Home" ? 0 : k === "End" ? 1e3 : m.now + (k === "ArrowDown" ? 1 : -1)) : show(m); }
      else if ((k === "Enter" || k === " " && !m.typed) && on) { e.preventDefault(); take(m, m.now); } else if (k === "Escape" && on) { e.preventDefault(); e.stopPropagation(); shut(); } else if (k === "Tab") shut();
      else if (k.length === 1 && (k !== " " || m.typed)) { e.preventDefault(); if (!on) show(m); m.typed += k.toLowerCase(); clearTimeout(m.wait); m.wait = setTimeout(() => m.typed = "", 700); const i = [...s.options].findIndex(o => o.textContent.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").startsWith(m.typed)); if (i >= 0) mark(m, i); }
    };
  }
  const make = () => document.querySelectorAll("select").forEach(s => made.has(s) || build(s));
  document.addEventListener("pointerdown", e => { if (open1 && !open1.list.contains(e.target) && !open1.btn.contains(e.target)) shut(); });
  document.addEventListener("scroll", e => { if (open1 && e.target !== open1.list) shut(); }, true); addEventListener("resize", shut); addEventListener("hashchange", shut);
  new MutationObserver(() => { if (open1 && !open1.btn.isConnected) open1 = null; make(); }).observe(document.body, { childList: true, subtree: true });
  return { sync, make, icons: f => { icon = f; document.querySelectorAll("select").forEach(sync); } };
})();
