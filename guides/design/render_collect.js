// Read by render_check.py and run in the rendered mockup: every element's computed style, as the browser drew it,
// and the boxes of its touch targets and text. Returns plain data; render_check.py judges it. Colours come back
// as rgb(), rgba() or color(srgb ...).
(fonts) => {
  const SKIP = new Set(["HEAD", "SCRIPT", "STYLE", "META", "LINK", "TITLE", "NOSCRIPT", "TEMPLATE", "BASE", "BR", "WBR"]);
  const SHAPES = new Set(["path", "circle", "ellipse", "line", "polyline", "polygon", "rect", "text", "tspan", "textPath", "use"]);
  const TEXT_INPUTS = new Set(["", "text", "email", "password", "search", "tel", "url", "number", "date", "time",
    "datetime-local", "month", "week"]);
  const VALUE_BUTTONS = new Set(["submit", "button", "reset"]);
  const NATIVE = new Set(["checkbox", "radio", "range"]);
  const COLOR = /(?:rgba?|color|hsla?|hwb|lab|lch|oklab|oklch)\([^()]*\)|\bcurrentcolor\b/gi;
  // An emoji drawn as one: emoji by default, a pictograph past U+1F000 (no text font draws those), or any
  // pictograph asking for emoji presentation. A text symbol such as a check mark or a star is not one.
  const PICT = "(?:\\p{Emoji_Presentation}|(?=\\p{Extended_Pictographic})[\\u{1F000}-\\u{1FAFF}]|\\p{Extended_Pictographic}\\uFE0F)";
  const EMOJI = new RegExp(PICT, "gu");
  const EMOJI_ONLY = /^(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}|\p{Emoji_Modifier}|\u200D|\uFE0F|\s)+$/u;
  const EMOJI_EDGE = new RegExp(`^${PICT}|${PICT}\\uFE0F?$`, "u");
  const ICONISH = "button, a, h1, h2, h3, h4, h5, h6, label, li, th, dt, nav, summary, [role=button], [role=tab], [role=link], " +
    ".chip, .tabs-item, .tab, .list-item-title, .empty-icon, .empty-title, .avatar, .icon, .navbar-title";
  const BLURRED_OK = new Set(["img", "video", "canvas", "picture"]);
  const probe = document.createElement("span");
  probe.style.setProperty("display", "none", "important");
  document.documentElement.appendChild(probe);
  const cache = new Map();
  const norm = (value, current) => {
    const v = value.trim();
    if (/^currentcolor$/i.test(v)) return current;
    if (/^rgba?\(/i.test(v) || /^color\(srgb /i.test(v)) return v;
    if (v === "transparent") return "rgba(0, 0, 0, 0)";
    if (cache.has(v)) return cache.get(v);
    probe.style.setProperty("color", "rgb(1, 2, 3)", "important");
    probe.style.setProperty("color", `color-mix(in srgb, ${v} 100%, transparent)`, "important");
    let out = getComputedStyle(probe).color;
    if (out === "rgb(1, 2, 3)") out = v;
    cache.set(v, out);
    return out;
  };
  const colorsIn = (text, current) => (text.match(COLOR) || []).map((c) => norm(c, current));
  const stack = (family) => {
    probe.style.setProperty("font-family", family, "important");
    return getComputedStyle(probe).fontFamily;
  };
  const stacks = {};
  for (const [k, v] of Object.entries(fonts)) stacks[k] = stack(v);

  const label = (el) => {
    if (el.ownerSVGElement || (el instanceof SVGElement && el.tagName.toLowerCase() !== "svg")) {
      const host = el.closest("svg");
      return (host ? label(host) + " " : "") + el.tagName.toLowerCase();
    }
    let s = el.tagName.toLowerCase();
    if (el.id) return s + "#" + el.id;
    const cls = [...el.classList].slice(0, 3);
    if (cls.length) s += "." + cls.join(".");
    const sec = el.closest("section[id]");
    return (sec && sec !== el ? "#" + sec.id + " " : "") + s;
  };
  const ownText = (el) => {
    let t = "";
    for (const n of el.childNodes) if (n.nodeType === 3) t += n.textContent;
    return t.replace(/\s+/g, " ").trim();
  };
  const num = (v) => parseFloat(v) || 0;

  const nodes = [...document.querySelectorAll("*")].filter((el) => el !== probe && !SKIP.has(el.tagName) && !el.closest("head, template, noscript"));
  const index = new Map(nodes.map((el, i) => [el, i]));
  const opacity = new Map();
  const out = [];

  const record = (el, cs, pseudo, parent, vis, w, h, text) => {
    const tag = el.tagName.toLowerCase();
    const svg = el instanceof SVGElement;
    const current = cs.color;
    const colors = [];
    const textBearing = text !== null && text !== "";
    if (textBearing) {
      colors.push(["color", norm(cs.color, current)]);
      if (cs.textDecorationLine !== "none") colors.push(["text-decoration-color", norm(cs.textDecorationColor, current)]);
      const fill = cs.webkitTextFillColor;
      if (fill && fill !== cs.color) colors.push(["-webkit-text-fill-color", norm(fill, current)]);
      for (const c of colorsIn(cs.textShadow, current)) colors.push(["text-shadow", c]);
    }
    colors.push(["background-color", norm(cs.backgroundColor, current)]);
    if (tag !== "select") for (const c of colorsIn(cs.backgroundImage, current)) colors.push(["background-image", c]);
    const borders = [];
    for (const side of ["Top", "Right", "Bottom", "Left"]) {
      const style = cs[`border${side}Style`], width = num(cs[`border${side}Width`]);
      if (style !== "none" && style !== "hidden" && width > 0) {
        const c = norm(cs[`border${side}Color`], current);
        colors.push([`border-${side.toLowerCase()}-color`, c]);
        borders.push([c, width]);
      }
    }
    if (cs.outlineStyle !== "none" && num(cs.outlineWidth) > 0) colors.push(["outline-color", norm(cs.outlineColor, current)]);
    for (const c of colorsIn(cs.boxShadow, current)) colors.push(["box-shadow", c]);
    if (svg && (SHAPES.has(tag) || tag === "svg")) {
      if (SHAPES.has(tag) && tag !== "line" && cs.fill !== "none" && !/^url\(/.test(cs.fill)) colors.push(["fill", norm(cs.fill, current)]);
      if (SHAPES.has(tag) && cs.stroke !== "none" && !/^url\(/.test(cs.stroke)) colors.push(["stroke", norm(cs.stroke, current)]);
    }
    if (tag === "stop") colors.push(["stop-color", norm(cs.stopColor, current)]);
    let nativeAccent = null;
    const type = (el.getAttribute("type") || "").toLowerCase();
    if (!pseudo && ((tag === "input" && NATIVE.has(type)) || tag === "progress" || tag === "meter") && cs.appearance !== "none") {
      if (cs.accentColor === "auto") nativeAccent = "auto";
      else colors.push(["accent-color", norm(cs.accentColor, current)]);
    }
    const spacing = [];
    if (!pseudo && !svg) {
      for (const p of ["padding-top", "padding-right", "padding-bottom", "padding-left", "margin-top", "margin-right", "margin-bottom", "margin-left"]) {
        spacing.push([p, num(cs.getPropertyValue(p))]);
      }
      if (/flex|grid/.test(cs.display)) {
        for (const p of ["row-gap", "column-gap"]) if (cs.getPropertyValue(p) !== "normal") spacing.push([p, num(cs.getPropertyValue(p))]);
      }
    }
    const classes = pseudo ? [] : [...(el.classList || [])];
    // Where the button's --btn-radius was set: the root (Clarity's own media query) or a drawn frame of the page.
    let scope = null;
    if (classes.includes("btn")) {
      const value = cs.getPropertyValue("--btn-radius").trim();
      let at = el;
      while (at.parentElement && getComputedStyle(at.parentElement).getPropertyValue("--btn-radius").trim() === value) at = at.parentElement;
      scope = { value, root: at === document.documentElement, w: at.getBoundingClientRect().width, sel: label(at) };
    }
    const iconOnly = !pseudo && (tag === "button" || el.getAttribute("role") === "button") && !classes.includes("btn-icon") &&
      (el.innerText || "").trim() === "" && !!el.querySelector("svg, img");
    // Generic tells: an emoji standing in for an icon, a gradient background, a blur on page content.
    const emojis = textBearing ? text.match(EMOJI) || [] : [];
    const emojiIcon = emojis.length > 0 && (EMOJI_ONLY.test(text) || !!pseudo || (!!el.closest(ICONISH) && EMOJI_EDGE.test(text.trim())));
    const gradients = [];
    for (const g of cs.backgroundImage.match(/(?:repeating-)?(?:linear|radial|conic)-gradient\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)/g) || []) {
      gradients.push({ kind: g.replace(/^repeating-/, "").split("-")[0], value: g, colors: colorsIn(g, current) });
    }
    const blur = !pseudo && !svg && !BLURRED_OK.has(tag) && /blur\(/.test(cs.filter) ? cs.filter : "";
    out.push({
      sel: label(el) + (pseudo ? "::" + pseudo : ""), text: (text || "").slice(0, 40), tag, pseudo, parent, vis, w, h, colors,
      nativeAccent, text_bearing: textBearing, svg,
      fontFamily: cs.fontFamily, fontSize: num(cs.fontSize), fontWeight: num(cs.fontWeight),
      lineHeight: cs.lineHeight === "normal" ? null : num(cs.lineHeight),
      radius: svg ? [] : [cs.borderTopLeftRadius, cs.borderTopRightRadius, cs.borderBottomRightRadius, cs.borderBottomLeftRadius],
      btn: classes.includes("btn"), scope, icon: classes.includes("btn-icon") || (!pseudo && el.matches(".stepper > button")), iconOnly,
      boxShadow: cs.boxShadow, color: textBearing ? norm(cs.color, current) : null, bg: norm(cs.backgroundColor, current),
      bgImage: tag !== "select" && cs.backgroundImage !== "none", opacity: opacity.get(el) ?? 1,
      disabled: !pseudo && !!(el.matches(":disabled") || el.closest('[aria-disabled="true"], fieldset:disabled, [inert]')),
      control: !pseudo && ((tag === "input" && TEXT_INPUTS.has(type)) || tag === "textarea" || tag === "select" ||
        classes.includes("input") || classes.includes("switch")),
      borders, spacing, emoji: emojiIcon ? emojis.join(" ") : "", gradients, blur,
    });
    return out.length - 1;
  };

  const pending = [];
  nodes.forEach((el) => {
    const cs = getComputedStyle(el);
    const up = el.parentElement && index.has(el.parentElement) ? el.parentElement : null;
    opacity.set(el, (up ? opacity.get(up) : 1) * num(cs.opacity === "" ? "1" : cs.opacity));
    const box = el.getBoundingClientRect();
    const tag = el.tagName.toLowerCase();
    const inGradient = tag === "stop";
    const vis = inGradient || (box.width > 0 && box.height > 0 && cs.visibility === "visible" && opacity.get(el) > 0);
    const type = (el.getAttribute("type") || "").toLowerCase();
    let text = ownText(el);
    if (tag === "input") {
      text = TEXT_INPUTS.has(type) || VALUE_BUTTONS.has(type) ? (el.value || "") : "";
      if (type === "password" && text) text = "•".repeat(text.length);
    } else if (tag === "textarea") text = el.value || "";
    else if (tag === "select") text = el.selectedOptions && el.selectedOptions[0] ? el.selectedOptions[0].textContent.trim() : "";
    else if (tag === "option" || tag === "optgroup") text = "";
    const parent = up ? pending[index.get(up)] : -1;
    const i = record(el, cs, "", parent, vis, box.width, box.height, text);
    pending[index.get(el)] = i;
    if (!vis) return;
    for (const p of ["before", "after"]) {
      const pcs = getComputedStyle(el, "::" + p);
      if (pcs.content === "none" || pcs.content === "normal" || pcs.display === "none") continue;
      const quoted = pcs.content.match(/^"(.*)"$/);
      const ptext = quoted ? quoted[1].trim() : /counter|attr/.test(pcs.content) ? pcs.content : "";
      record(el, pcs, p, i, pcs.visibility === "visible", box.width, box.height, ptext);
    }
    if ((tag === "input" || tag === "textarea") && el.placeholder && !el.value) {
      const pcs = getComputedStyle(el, "::placeholder");
      record(el, pcs, "placeholder", i, true, box.width, box.height, el.placeholder);
    }
  });

  // A group's rows sit inside its side padding: how close its nearest text, control or picture comes to each side.
  const INSET = "svg, img, input, select, textarea, button, .avatar, .chip, .switch";
  const groups = [...document.querySelectorAll(".group")].filter((g) => {
    const r = g.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(g).visibility === "visible";
  }).map((g) => {
    const box = g.getBoundingClientRect();
    const edge = { left: [Infinity, "", ""], right: [Infinity, "", ""] };
    const near = (r, el, text) => {
      if (r.width <= 0 || r.height <= 0) return;
      if (r.left - box.left < edge.left[0]) edge.left = [r.left - box.left, label(el), text];
      if (box.right - r.right < edge.right[0]) edge.right = [box.right - r.right, label(el), text];
    };
    // Text a box inside the group clips (a name cut with an ellipsis) is measured only where it is drawn.
    const clipIn = (el) => {
      for (let a = el; a && a !== g; a = a.parentElement) {
        if (["hidden", "clip"].includes(getComputedStyle(a).overflowX)) return a.getBoundingClientRect();
      }
      return null;
    };
    const walker = document.createTreeWalker(g, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (!n.textContent.trim() || !n.parentElement || getComputedStyle(n.parentElement).visibility !== "visible") continue;
      const range = document.createRange();
      range.selectNodeContents(n);
      const clip = clipIn(n.parentElement);
      for (const r of range.getClientRects()) {
        const left = clip ? Math.max(r.left, clip.left) : r.left, right = clip ? Math.min(r.right, clip.right) : r.right;
        near({ left, right, width: right - left, height: r.height }, n.parentElement, n.textContent.replace(/\s+/g, " ").trim().slice(0, 40));
      }
    }
    for (const el of g.querySelectorAll(INSET)) {
      if (getComputedStyle(el).visibility === "visible" && !el.closest("svg")?.parentElement?.closest("svg")) near(el.getBoundingClientRect(), el, "");
    }
    const side = (e) => (e[0] === Infinity ? null : e);
    return { sel: label(g), left: side(edge.left), right: side(edge.right) };
  });
  const seen = (e) => !e || !e.checkVisibility || e.checkVisibility({ opacityProperty: true, visibilityProperty: true });
  // What draws something to see: text, an image, a control or a frame, or a box that paints (a background, a border,
  // a shadow or generated content). A box that only takes room draws nothing.
  const DRAWN = "img, svg, canvas, video, picture, iframe, object, embed, input, button, select, textarea, progress, meter, hr";
  const paints = (e) => {
    const cs = getComputedStyle(e);
    return e.matches(DRAWN) || cs.backgroundImage !== "none" || !/^(transparent|rgba\(0, 0, 0, 0\))$/.test(cs.backgroundColor) ||
      cs.boxShadow !== "none" || ["Top", "Right", "Bottom", "Left"].some((d) => parseFloat(cs[`border${d}Width`]) > 0 && cs[`border${d}Style`] !== "none") ||
      ["::before", "::after"].some((p) => !/^(none|normal)$/.test(getComputedStyle(e, p).content));
  };
  // A section set to display: contents has no box of its own: the box of what it holds stands for it, as in
  // render_check.py's SECTION_BOX, which places the screenshots.
  const sectionBox = (s) => {
    if (getComputedStyle(s).display !== "contents") return s.getBoundingClientRect();
    const range = document.createRange();
    range.selectNodeContents(s);
    return range.getBoundingClientRect();
  };
  const sections = [...document.querySelectorAll("section[id]")].map((s) => {
    const contents = getComputedStyle(s).display === "contents";
    const r = sectionBox(s);
    // Drawn: a box with size, not hidden by visibility or opacity on it or an ancestor, holding something to see.
    // The section's own background is the screen's ground, not something drawn on it.
    const visible = contents ? seen(s.parentElement) && getComputedStyle(s).visibility === "visible" : seen(s);
    const holds = !!s.innerText.trim() || getComputedStyle(s).backgroundImage !== "none" ||
      ["::before", "::after"].some((p) => !/^(none|normal)$/.test(getComputedStyle(s, p).content)) ||
      [...s.querySelectorAll("*")].some((e) => { const b = e.getBoundingClientRect(); return b.width >= 1 && b.height >= 1 && seen(e) && paints(e); });
    const shown = r.width >= 1 && r.height >= 1 && visible && holds;
    return { id: s.id, x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height, shown };
  });
  const frames = [...document.querySelectorAll("iframe, frame, object, embed")].filter((f) => f.getBoundingClientRect().width > 0).map(label);

  // Touch targets on the screens (inside section[id]; the opening's links are the mockup's, not the product's):
  // links, buttons and fields as drawn, a checkbox or radio with its label. A link inside a sentence is inline.
  const vw = document.documentElement.clientWidth;
  const TARGETS = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, [role="button"], [role="link"], ' +
    '[role="tab"], [role="checkbox"], [role="radio"], [role="switch"], [role="menuitem"], [tabindex]:not([tabindex="-1"])';
  const targets = [];
  const tapped = [];
  const taken = new Set();
  for (const el of document.querySelectorAll(TARGETS)) {
    if (!el.closest("section[id]") || el.closest('[inert], [aria-hidden="true"]')) continue;
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute("type") || "").toLowerCase();
    let box = el;
    if (tag === "input" && (type === "checkbox" || type === "radio")) {
      box = el.closest("label") || (el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`)) || el;
    }
    if (taken.has(box)) continue;
    taken.add(box);
    const cs = getComputedStyle(box);
    const rects = [box.getBoundingClientRect()];
    if (box !== el && getComputedStyle(el).visibility === "visible" && (opacity.get(el) ?? 1) > 0) rects.push(el.getBoundingClientRect());
    const left = Math.min(...rects.map((r) => r.left)), top = Math.min(...rects.map((r) => r.top));
    const right = Math.max(...rects.map((r) => r.right)), bottom = Math.max(...rects.map((r) => r.bottom));
    // Not drawn, drawn off the screen (a skip link), or visually hidden (a 1px box): not a target anyone taps.
    if (right - left <= 1 || bottom - top <= 1 || cs.visibility !== "visible" || (opacity.get(box) ?? 1) === 0 || right <= 0 || left >= vw) continue;
    let inline = false;
    if (tag === "a" && cs.display === "inline" && el.parentElement) {
      inline = [...el.parentElement.childNodes].some((n) => n !== el && n.textContent.trim() !== "");
    }
    const name = (box.innerText || box.value || box.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim().slice(0, 40);
    targets.push({ sel: label(box), text: name, x: left + scrollX, y: top + scrollY, w: right - left, h: bottom - top, inline });
    tapped.push([box, el]);
  }

  // Text that runs off the side of the window, or is cut off by a box that hides its overflow without an
  // ellipsis. Text in a box that scrolls sideways is allowed; text drawn wholly off the screen is hidden on purpose.
  const overflow = [];
  const clipOf = (el) => {
    for (let a = el; a && a !== document.documentElement && a !== document.body; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.overflowX === "auto" || cs.overflowX === "scroll") return { scroll: true };
      if (cs.overflowX === "hidden" || cs.overflowX === "clip") {
        const r = a.getBoundingClientRect();
        if (r.width <= 2 || r.height <= 2) return { hidden: true }; // a visually hidden label
        return { r, el: a, ellipsis: cs.textOverflow === "ellipsis" };
      }
    }
    return null;
  };
  // The box a text is drawn on: the nearest block or inline-block with a background or a border, within three levels.
  const drawnBox = (el) => {
    let a = el;
    for (let i = 0; a && i < 3 && a !== document.body; i++, a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.display === "inline" || cs.display === "contents") continue;
      const bg = cs.backgroundColor.match(/[\d.]+/g);
      const painted = (bg && (bg.length < 4 || Number(bg[3]) > 0)) || cs.backgroundImage !== "none" ||
        ["Top", "Right", "Bottom", "Left"].some((s) => parseFloat(cs[`border${s}Width`]) > 0 && cs[`border${s}Style`] !== "none");
      if (painted) return { r: a.getBoundingClientRect(), el: a };
    }
    return null;
  };
  const textWalker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const flagged = new Set();
  for (let n = textWalker.nextNode(); n; n = textWalker.nextNode()) {
    const el = n.parentElement;
    if (!el || !n.textContent.trim() || flagged.has(el) || el.closest("head, script, style, template, noscript") ||
      getComputedStyle(el).visibility !== "visible" || (opacity.get(el) ?? 1) === 0) continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    const rs = [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
    if (!rs.length) continue;
    const left = Math.min(...rs.map((r) => r.left)), right = Math.max(...rs.map((r) => r.right));
    const clip = clipOf(el);
    if (clip && (clip.scroll || clip.hidden)) continue;
    const text = n.textContent.replace(/\s+/g, " ").trim().slice(0, 40);
    if (right <= 0 || left >= vw) continue;
    if (clip && !clip.ellipsis && (right > clip.r.right + 1 || left < clip.r.left - 1)) {
      flagged.add(el);
      overflow.push({ sel: label(el), text, kind: "text cut off", value: `${Math.round(right - left)}px of text in a ${Math.round(clip.r.width)}px box (${label(clip.el)})`,
        allowed: "text that wraps or ends in an ellipsis" });
    } else if (!clip && (right > vw + 1 || left < -1)) {
      flagged.add(el);
      overflow.push({ sel: label(el), text, kind: "text off the screen", value: `${Math.round(left)}px to ${Math.round(right)}px`,
        allowed: `inside the ${vw}px window` });
    } else {
      // Text wider than the button, chip or card it is drawn on spills past its edges, where it can vanish into
      // the page or run under its neighbour.
      // Only what is drawn counts: text an ellipsis box clips ends at that box.
      const box = drawnBox(el), seenL = clip ? Math.max(left, clip.r.left) : left, seenR = clip ? Math.min(right, clip.r.right) : right;
      if (box && (seenR > box.r.right + 2 || seenL < box.r.left - 2)) {
        flagged.add(el);
        overflow.push({ sel: label(el), text, kind: "text out of its box", value: `${Math.round(right - left)}px of text on a ${Math.round(box.r.width)}px box (${label(box.el)})`,
          allowed: "text that wraps or ends in an ellipsis inside its box" });
      }
    }
  }
  // A target drawn under something else: a bar, a card or a sheet on its middle, where a tap lands on the cover.
  // Each target is scrolled to the middle of every box that scrolls and of the window first, so a bar that a
  // person scrolls past is not a cover. Inert content takes no taps but is still drawn over what lies beneath,
  // so it counts. A page's own controls under a dialog, its backdrop or an open menu are covered on purpose.
  const hidden = [];
  const LAYER = 'dialog, [role="dialog"], [role="alertdialog"], [aria-modal="true"], [role="menu"], [role="listbox"], [role="tooltip"], [popover]';
  const MODAL = 'dialog, [role="dialog"], [role="alertdialog"], [aria-modal="true"]';
  const inert = [...document.querySelectorAll("[inert]")].map((el) => [el, el.getAttribute("inert")]);
  for (const [el] of inert) el.removeAttribute("inert");
  const winX = scrollX, winY = scrollY, moved = new Map();
  const behindModal = (el) => {
    if (el.closest(MODAL)) return false;
    const sec = el.closest("section[id]");
    return [...sec.querySelectorAll(MODAL)].some((d) => {
      const r = d.getBoundingClientRect();
      return r.width > 1 && r.height > 1 && getComputedStyle(d).visibility === "visible";
    });
  };
  for (const [box, el] of tapped) {
    if (behindModal(el)) continue;
    const mid = () => { const r = box.getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; };
    for (let a = box.parentElement; a && a !== document.body && a !== document.documentElement; a = a.parentElement) {
      const cs = getComputedStyle(a);
      const sx = /auto|scroll/.test(cs.overflowX) && a.scrollWidth > a.clientWidth + 1;
      const sy = /auto|scroll/.test(cs.overflowY) && a.scrollHeight > a.clientHeight + 1;
      if (!sx && !sy) continue;
      if (!moved.has(a)) moved.set(a, [a.scrollLeft, a.scrollTop]);
      const r = a.getBoundingClientRect(), [x, y] = mid();
      if (sx) a.scrollLeft += x - (r.left + a.clientLeft + a.clientWidth / 2);
      if (sy) a.scrollTop += y - (r.top + a.clientTop + a.clientHeight / 2);
    }
    let [x, y] = mid();
    scrollTo(scrollX + x - innerWidth / 2, scrollY + y - innerHeight / 2);
    [x, y] = mid();
    if (x < 0 || y < 0 || x >= document.documentElement.clientWidth || y >= document.documentElement.clientHeight) continue;
    // A middle cut off by a box that hides its overflow: wholly clipped is hidden on purpose (a collapsed panel);
    // partly shown, it is a control cut in half, which a person can neither read nor tap there.
    let cut = null;
    for (let a = box.parentElement; a && a !== document.body && a !== document.documentElement; a = a.parentElement) {
      if (getComputedStyle(a).overflow === "visible") continue;
      const r = a.getBoundingClientRect();
      if (x < r.left || x >= r.right || y < r.top || y >= r.bottom) { cut = a; break; }
    }
    if (cut) {
      const b = box.getBoundingClientRect(), r = cut.getBoundingClientRect();
      const seen = Math.min(b.right, r.right) - Math.max(b.left, r.left) >= 1 && Math.min(b.bottom, r.bottom) - Math.max(b.top, r.top) >= 1;
      if (seen) {
        const name = (box.innerText || box.value || box.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim().slice(0, 40);
        hidden.push({ sel: label(box), text: name, cover: "cut off by " + label(cut) + ", which hides its overflow" });
      }
      continue;
    }
    const hit = document.elementFromPoint(x, y);
    if (!hit || hit === box || hit === el || box.contains(hit) || hit.contains(box) || el.contains(hit)) continue;
    const lab = hit.closest("label");
    if (lab && (lab.control === el || lab.contains(el))) continue;
    // The cover is named by its first box that is placed on top (sticky, fixed or absolute), else what was hit.
    let layer = false, cover = null;
    for (let a = hit; a && !a.contains(box); a = a.parentElement) {
      if (a.matches(LAYER) || a.querySelector(LAYER)) { layer = true; break; }
      if (!cover && /sticky|fixed|absolute/.test(getComputedStyle(a).position)) cover = a;
    }
    if (layer) continue;
    cover = cover || hit;
    const name = (box.innerText || box.value || box.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim().slice(0, 40);
    const what = (cover.innerText || cover.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim().slice(0, 40);
    hidden.push({ sel: label(box), text: name, cover: label(cover) + (what ? ` "${what}"` : "") });
  }
  for (const [a, [l, t]] of [...moved].reverse()) { a.scrollLeft = l; a.scrollTop = t; }
  scrollTo(winX, winY);
  for (const [el, v] of inert) el.setAttribute("inert", v);

  const theme = document.documentElement.getAttribute("data-theme");
  probe.remove();
  return {
    elements: out, sections, frames, groups, fonts: stacks, targets, hidden, overflow,
    theme: theme === "light" || theme === "dark" ? theme : null,
    scheme: /dark/.test(getComputedStyle(document.documentElement).colorScheme) ? "dark" : "light",
    sheets: [...document.styleSheets].filter((s) => s.href && !s.disabled).map((s) => s.href),
    wide: document.documentElement.scrollWidth,
  };
}
