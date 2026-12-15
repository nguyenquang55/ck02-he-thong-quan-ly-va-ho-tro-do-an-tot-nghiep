/**
 * Orthogonal SVG connector engine for the CK02 Thesis Lifecycle Login Canvas.
 */
const CONNECTIONS = [
  { from: "start-top", fromSide: "right", to: "node-f01", toSide: "left" },
  { from: "node-f01", fromSide: "right", to: "node-dup", toSide: "left" },
  { from: "start-mid", fromSide: "right", to: "node-auth", toSide: "left", emphasis: true },
  { from: "node-auth", fromSide: "right", to: "gw-left", toSide: "left", emphasis: true },
  { from: "start-bot", fromSide: "right", to: "node-f02", toSide: "left" },
  { from: "node-f02", fromSide: "right", to: "node-gv", toSide: "left" },
  { from: "node-dup", fromSide: "bottom", to: "gw-left", toSide: "top" },
  { from: "node-gv", fromSide: "top", to: "gw-left", toSide: "bottom" },

  { from: "node-dup", fromSide: "top", to: "pill-reg", toSide: "left", dashed: true },
  { from: "pill-reg", fromSide: "right", to: "pill-tfidf", toSide: "left" },
  { from: "pill-tfidf", fromSide: "bottom", to: "login-card", toSide: "top", dashed: true },
  { from: "pill-tfidf", fromSide: "right", to: "node-f03", toSide: "top", dashed: true },

  { from: "node-gv", fromSide: "bottom", to: "pill-audit", toSide: "left", dashed: true },
  { from: "pill-audit", fromSide: "right", to: "pill-gate", toSide: "left" },
  { from: "pill-gate", fromSide: "top", to: "login-card", toSide: "bottom", dashed: true },
  { from: "pill-gate", fromSide: "right", to: "node-f06", toSide: "bottom", dashed: true },

  { from: "gw-left", fromSide: "right", to: "login-card", toSide: "left", emphasis: true },
  { from: "login-card", fromSide: "right", to: "gw-right", toSide: "left", emphasis: true },

  { from: "gw-right", fromSide: "top", to: "node-f03", toSide: "bottom" },
  { from: "gw-right", fromSide: "right", to: "node-f04", toSide: "left", emphasis: true },
  { from: "gw-right", fromSide: "bottom", to: "node-f06", toSide: "top" },

  { from: "node-f03", fromSide: "right", to: "end-top", toSide: "left" },
  { from: "node-f04", fromSide: "right", to: "end-mid", toSide: "left", emphasis: true },
  { from: "node-f06", fromSide: "right", to: "end-bot", toSide: "left" },
];

function anchor(rect, root, side) {
  const x = rect.left - root.left;
  const y = rect.top - root.top;
  if (side === "top") return { x: Math.round(x + rect.width / 2), y: Math.round(y) };
  if (side === "right") return { x: Math.round(x + rect.width), y: Math.round(y + rect.height / 2) };
  if (side === "bottom") return { x: Math.round(x + rect.width / 2), y: Math.round(y + rect.height) };
  return { x: Math.round(x), y: Math.round(y + rect.height / 2) };
}

function orthoPath(x1, y1, fs, x2, y2, ts) {
  if (Math.abs(y1 - y2) <= 2 && (fs === "left" || fs === "right")) return `M ${x1} ${y1} L ${x2} ${y1}`;
  if (Math.abs(x1 - x2) <= 2 && (fs === "top" || fs === "bottom")) return `M ${x1} ${y1} L ${x1} ${y2}`;
  if ((fs === "top" || fs === "bottom") && (ts === "left" || ts === "right")) return `M ${x1} ${y1} L ${x1} ${y2} L ${x2} ${y2}`;
  if ((fs === "left" || fs === "right") && (ts === "top" || ts === "bottom")) return `M ${x1} ${y1} L ${x2} ${y1} L ${x2} ${y2}`;
  if ((fs === "right" && ts === "left") || (fs === "left" && ts === "right")) {
    const mx = Math.round((x1 + x2) / 2);
    return `M ${x1} ${y1} L ${mx} ${y1} L ${mx} ${y2} L ${x2} ${y2}`;
  }
  const my = Math.round((y1 + y2) / 2);
  return `M ${x1} ${y1} L ${x1} ${my} L ${x2} ${my} L ${x2} ${y2}`;
}

export function initLoginCanvas() {
  const canvas = document.getElementById("auth-view");
  const svgEl = document.getElementById("login-svg");
  if (!canvas || !svgEl) return;

  const draw = () => {
    if (canvas.classList.contains("hidden") || window.innerWidth <= 1180) {
      svgEl.innerHTML = "";
      return;
    }
    const rootRect = canvas.getBoundingClientRect();
    const parts = [
      `<defs><marker id="ck-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#94a3b8"/></marker>`,
      `<marker id="ck-arr-em" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#82141a"/></marker></defs>`,
    ];
    for (const c of CONNECTIONS) {
      const aEl = canvas.querySelector(`[data-node="${c.from}"]`);
      const bEl = canvas.querySelector(`[data-node="${c.to}"]`);
      if (!aEl || !bEl) continue;
      const p1 = anchor(aEl.getBoundingClientRect(), rootRect, c.fromSide);
      const p2 = anchor(bEl.getBoundingClientRect(), rootRect, c.toSide);
      const d = orthoPath(p1.x, p1.y, c.fromSide, p2.x, p2.y, c.toSide);
      const stroke = c.emphasis ? "#82141a" : "#cbd5e1";
      const width = c.emphasis ? 1.8 : 1.3;
      const dash = c.dashed ? 'stroke-dasharray="4 4"' : "";
      const marker = c.emphasis ? 'marker-end="url(#ck-arr-em)"' : 'marker-end="url(#ck-arr)"';
      parts.push(`<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${width}" ${dash} ${marker}/>`);
    }
    svgEl.setAttribute("viewBox", `0 0 ${Math.round(rootRect.width)} ${Math.round(rootRect.height)}`);
    svgEl.innerHTML = parts.join("");
  };

  const ro = new ResizeObserver(() => requestAnimationFrame(draw));
  ro.observe(canvas);
  window.addEventListener("resize", () => requestAnimationFrame(draw));
  requestAnimationFrame(draw);
  return draw;
}
