#!/usr/bin/env python3
"""Draw one or more graph files written by links.py into one viz.html.

    python -I _tools/viz.py graph.jsonl [more.jsonl ...] [-o viz.html]

Writes viz.html beside the first graph file unless -o names another path. Standard library only.
The output HTML is self-contained (inline SVG graph and Markdown renderer) and works offline.
- A node is a .md file; catalogs and logs (AGENTS.md and its pointers, index.md, _index.md,
  log.md) are left out because they link to everything.
- Colors follow the frontmatter type, most common type first. The first node shown is the
  most-linked one.
- Draw several graph files together and the links between them become edges.
"""
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PALETTE = ["#1d4ed8", "#15803d", "#c2410c", "#7e22ce", "#b45309", "#0e7490",
           "#b91c1c", "#0f766e", "#ea580c", "#475569", "#be185d", "#4d7c0f"]
CATALOGS = {"agents.md", "claude.md", "gemini.md", "index.md", "_index.md", "log.md"}
LINK = re.compile(r"\[([^\]]*)\]\((<[^>]+>|[^)\s]+)\)")


def load(path):
    root, nodes, edges = None, [], []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            item = json.loads(line)
            if "root" in item:
                root = (path.resolve().parent / item["root"]).resolve()  # relative to the graph file
            elif "node" in item:
                nodes.append(item)
            elif "edge" in item:
                edges.append(item["edge"])
    return root, nodes, edges


def body_of(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:].lstrip("\n")
    return text


def heading_of(path):
    if path.exists():
        for line in body_of(path).splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    return ""


def rel_href(target, base, quote=False):
    try:
        rel = Path(os.path.relpath(target, base)).as_posix()
        return urllib.parse.quote(rel) if quote else rel
    except ValueError:  # another drive on Windows
        return target.resolve().as_uri()


def main():
    args = sys.argv[1:]
    out = None
    if "-o" in args:
        i = args.index("-o")
        out = Path(args[i + 1]).resolve()
        del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    graphs = [load(Path(a)) for a in args]
    out = out or Path(args[0]).resolve().parent / "viz.html"
    many = len(graphs) > 1

    folders = [root.name for root, _, _ in graphs]
    ids, nodes, names = {}, [], []
    for root, items, _ in graphs:
        names.append(heading_of(root / "AGENTS.md") or heading_of(root / "CLAUDE.md") or heading_of(root / "index.md") or root.name)
        prefix = root.name if folders.count(root.name) == 1 else f"{root.parent.name}/{root.name}"
        for n in items:
            if Path(n["node"]).name.lower() in CATALOGS:
                continue
            nid = (f"{prefix}/" if many else "") + n["node"][:-3]
            ids[(root / n["node"]).resolve()] = nid
            tags = [t.strip() for t in (n.get("tags") or "").strip("[]").split(",") if t.strip()]
            nodes.append({"data": {"id": nid, "label": n["title"], "type": n["type"] or "untyped",
                                   "description": n["description"], "tags": tags, "size": 30,
                                   "resource": rel_href(root / n["node"], out.parent)}})

    edges = set()
    for root, _, items in graphs:
        for a, b in items:
            src, dst = ids.get((root / a).resolve()), ids.get((root / b).resolve())
            if src and dst and src != dst:
                edges.add((src, dst))

    def rewrite(file):
        def fix(m):
            label, target = m.group(1), m.group(2)
            raw = target[1:-1] if target.startswith("<") else target
            if re.match(r"^[a-z]+:", raw) or raw.startswith("#"):
                return m.group(0)
            path = (file.parent / urllib.parse.unquote(raw.split("#")[0])).resolve()
            if path in ids:
                return f"[{label}](/{ids[path]}.md)"
            if path.exists():
                return f"[{label}]({rel_href(path, out.parent, quote=True)})"
            return m.group(0)
        return LINK.sub(fix, body_of(file))

    bodies = {nid: rewrite(path) for path, nid in ids.items()}

    degree = {}
    for s, t in edges:
        degree[s] = degree.get(s, 0) + 1
        degree[t] = degree.get(t, 0) + 1
    top = max(degree.values(), default=1)
    counts = {}
    for n in nodes:
        n["data"]["size"] = round(16 + 26 * (degree.get(n["data"]["id"], 0) / top) ** 0.5)
        counts[n["data"]["type"]] = counts.get(n["data"]["type"], 0) + 1
    types = sorted(counts, key=lambda t: (-counts[t], t))
    palette = {t: PALETTE[i % len(PALETTE)] for i, t in enumerate(types)}
    for n in nodes:
        n["data"]["color"] = palette[n["data"]["type"]]
    nodes.sort(key=lambda n: (types.index(n["data"]["type"]), n["data"]["id"]))

    bundle = {"nodes": nodes, "bodies": bodies, "types": types, "palette": palette,
              "edges": [{"data": {"id": f"{s}__{t}", "source": s, "target": t}} for s, t in sorted(edges)],
              "root": max(degree, key=degree.get) if degree else (nodes[0]["data"]["id"] if nodes else "")}
    data = json.dumps(bundle, ensure_ascii=False).replace("</", "<\\/")
    html = SHELL.replace("__NAME__", json.dumps(" + ".join(names))).replace("__DATA__", data)
    out.write_text(html, encoding="utf-8", newline="\n")
    print(f"wrote {out.name}: {len(nodes)} nodes, {len(edges)} edges")


SHELL = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>OKF Bundle Viewer</title>
<style>
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
  font-size: 14px;
  color: #0f172a;
  background: #f8fafc;
  display: flex;
  flex-direction: column;
  height: 100vh;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background: #fff;
  border-bottom: 1px solid #e2e8f0;
  flex-shrink: 0;
}
.title strong { font-size: 16px; margin-right: 8px; }
.muted { color: #64748b; font-size: 12px; }
.controls { display: flex; gap: 8px; }
.controls input, .controls select, .controls button {
  font-size: 13px;
  padding: 5px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  background: #fff;
}
.controls input { width: 220px; }
.controls button { cursor: pointer; background: #f1f5f9; }
.controls button:hover { background: #e2e8f0; }

main {
  display: flex;
  flex: 1;
  min-height: 0;
}
#graph {
  flex: 1 1 60%;
  background: #fff;
  border-right: 1px solid #e2e8f0;
  min-width: 0;
  position: relative;
  overflow: hidden;
  user-select: none;
}
#graph svg .dim { opacity: 0.15; }
#graph svg .g-node { cursor: pointer; }
#graph svg .g-node.selected circle { stroke: #f59e0b; stroke-width: 3px; }
#graph svg line.selected { stroke: #f59e0b; stroke-width: 2.5px; }
#detail {
  flex: 0 0 40%;
  overflow-y: auto;
  padding: 18px 22px;
  background: #fff;
}
#detail-empty {
  text-align: center;
  margin-top: 40px;
}

.detail-header { margin-bottom: 12px; }
.detail-header h1 {
  font-size: 18px;
  margin: 4px 0 2px;
  font-weight: 600;
}
.type-chip {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 600;
  color: #fff;
  background: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
dl.frontmatter {
  display: grid;
  grid-template-columns: 90px 1fr;
  row-gap: 4px;
  column-gap: 12px;
  margin: 8px 0 12px;
  font-size: 13px;
}
dl.frontmatter dt {
  color: #64748b;
  font-weight: 500;
}
dl.frontmatter dd { margin: 0; }
dl.frontmatter a { color: #2563eb; word-break: break-all; }

.tag {
  display: inline-block;
  padding: 1px 6px;
  margin: 0 4px 2px 0;
  border-radius: 4px;
  background: #f1f5f9;
  color: #475569;
  font-size: 11px;
}

hr { border: none; border-top: 1px solid #e2e8f0; margin: 14px 0; }

#detail-body { font-size: 13px; line-height: 1.55; }
#detail-body h1 {
  font-size: 16px; margin: 18px 0 6px;
  padding-bottom: 4px; border-bottom: 1px solid #e2e8f0;
}
#detail-body h2 { font-size: 14px; margin: 14px 0 4px; }
#detail-body h3 { font-size: 13px; margin: 12px 0 4px; }
#detail-body p { margin: 6px 0; }
#detail-body code {
  background: #f1f5f9;
  padding: 1px 4px;
  border-radius: 3px;
  font-size: 12px;
  font-family: ui-monospace, "SF Mono", Consolas, monospace;
}
#detail-body pre {
  background: #0f172a;
  color: #e2e8f0;
  padding: 10px 12px;
  border-radius: 6px;
  overflow-x: auto;
  font-size: 12px;
}
#detail-body pre code { background: transparent; color: inherit; padding: 0; }
#detail-body ul, #detail-body ol { padding-left: 22px; margin: 6px 0; }
#detail-body li { margin: 2px 0; }
#detail-body table { border-collapse: collapse; margin: 8px 0; }
#detail-body th, #detail-body td {
  border: 1px solid #e2e8f0; padding: 4px 8px; font-size: 12px;
}
#detail-body blockquote {
  border-left: 3px solid #cbd5e1;
  margin: 8px 0;
  padding: 2px 12px;
  color: #475569;
}
#detail-body a.internal { color: #2563eb; cursor: pointer; }
#detail-body a.external { color: #2563eb; }

#detail-backlinks { margin-top: 18px; }
#detail-backlinks h2 { font-size: 13px; color: #64748b; margin-bottom: 6px; }
#detail-backlinks ul { padding-left: 18px; }
#detail-backlinks a { color: #2563eb; cursor: pointer; }

</style>
</head>
<body>
<header>
  <div class="title">
    <strong id="bundle-name"></strong>
    <span class="muted">markdown graph</span>
  </div>
  <div class="controls">
    <input id="search" type="search" placeholder="Search title / id / tag">
    <select id="filter-type">
      <option value="">All types</option>
    </select>
    <select id="layout">
      <option value="cose">cose (force)</option>
      <option value="concentric">concentric</option>
      <option value="breadthfirst">breadth-first</option>
      <option value="circle">circle</option>
      <option value="grid">grid</option>
    </select>
    <button id="reset">Reset view</button>
  </div>
</header>

<main>
  <section id="graph"></section>
  <section id="detail">
    <div id="detail-empty" class="muted">Click a node to see its details.</div>
    <article id="detail-content" hidden>
      <header class="detail-header">
        <span class="type-chip" id="detail-type"></span>
        <h1 id="detail-title"></h1>
        <div class="muted" id="detail-id"></div>
      </header>
      <dl class="frontmatter">
        <dt>Description</dt><dd id="detail-description"></dd>
        <dt>Resource</dt><dd id="detail-resource"></dd>
        <dt>Tags</dt><dd id="detail-tags"></dd>
      </dl>
      <hr>
      <div id="detail-body"></div>
      <section id="detail-backlinks" hidden>
        <h2>Cited by</h2>
        <ul id="backlinks-list"></ul>
      </section>
    </article>
  </section>
</main>

<script>
window.BUNDLE_NAME = __NAME__;
window.BUNDLE = __DATA__;
</script>
<script>
(function () {
  const bundle = window.BUNDLE;
  const bundleName = window.BUNDLE_NAME;
  document.title = `${bundleName} — OKF Viewer`;
  document.getElementById("bundle-name").textContent = bundleName;

  // Populate type filter
  const typeSelect = document.getElementById("filter-type");
  for (const t of bundle.types) {
    const opt = document.createElement("option");
    opt.value = t;
    opt.textContent = t;
    typeSelect.appendChild(opt);
  }

  // Build reverse-link index for backlinks
  const backlinks = {};
  for (const edge of bundle.edges) {
    const { source, target } = edge.data;
    (backlinks[target] ||= []).push(source);
  }

  // Look up node label/type by id
  const nodeIndex = {};
  for (const n of bundle.nodes) nodeIndex[n.data.id] = n.data;

  // Minimal self-contained Markdown renderer (HTML-escaped first)
  function esc(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function inlineMd(text) {
    const codes = [];
    let t = String(text).replace(/`([^`]+)`/g, (_, c) => {
      codes.push(c);
      return "\uE000" + (codes.length - 1) + "\uE001";
    });
    t = esc(t);
    t = t.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, lbl, rawUrl) => {
      const clean = rawUrl.replace(/&amp;/g, "&");
      if (/^(?:javascript|data|vbscript):/i.test(clean)) return lbl;
      return `<a href="${esc(clean)}">${lbl}</a>`;
    });
    t = t.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/__([^_]+)__/g, "<strong>$1</strong>");
    t = t.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
    return t.replace(/\uE000(\d+)\uE001/g, (_, idx) => `<code>${esc(codes[Number(idx)])}</code>`);
  }

  function splitTableRow(line) {
    let s = line.trim();
    if (s.startsWith("|")) s = s.slice(1);
    if (s.endsWith("|")) s = s.slice(0, -1);
    return s.split("|").map((c) => c.trim());
  }

  function renderMarkdown(md) {
    const lines = String(md || "").replace(/\r\n/g, "\n").split("\n");
    const out = [];
    let i = 0;
    const isTableSep = (s) => /^\s*\|?(?:\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$/.test(s || "");
    const isBlockStart = (idx) => {
      const s = lines[idx] || "";
      return (
        !s.trim() ||
        /^(\s*)(`{3,}|~{3,})/.test(s) ||
        /^(#{1,6})\s+/.test(s) ||
        /^\s*(?:[-*_]\s*){3,}$/.test(s) ||
        /^\s*>\s?/.test(s) ||
        /^\s*(?:[-*+]|\d+\.)\s+/.test(s) ||
        (s.includes("|") && isTableSep(lines[idx + 1]))
      );
    };

    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) {
        i++;
        continue;
      }
      const fence = line.match(/^(\s*)(`{3,}|~{3,})/);
      if (fence) {
        const mark = fence[2].slice(0, 3);
        const buf = [];
        i++;
        while (i < lines.length && !lines[i].trimStart().startsWith(mark)) {
          buf.push(lines[i++]);
        }
        if (i < lines.length) i++;
        out.push(`<pre><code>${esc(buf.join("\n"))}</code></pre>`);
        continue;
      }
      const h = line.match(/^(#{1,6})\s+(.*?)\s*#*\s*$/);
      if (h) {
        out.push(`<h${h[1].length}>${inlineMd(h[2])}</h${h[1].length}>`);
        i++;
        continue;
      }
      if (/^\s*(?:[-*_]\s*){3,}$/.test(line)) {
        out.push("<hr>");
        i++;
        continue;
      }
      if (line.includes("|") && isTableSep(lines[i + 1])) {
        const head = splitTableRow(line);
        i += 2;
        const rows = [];
        while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
          rows.push(splitTableRow(lines[i++]));
        }
        const ths = head.map((c) => `<th>${inlineMd(c)}</th>`).join("");
        const trs = rows
          .map((r) => `<tr>${head.map((_, idx) => `<td>${inlineMd(r[idx] || "")}</td>`).join("")}</tr>`)
          .join("");
        out.push(`<table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`);
        continue;
      }
      if (/^\s*>\s?/.test(line)) {
        const q = [];
        while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
          q.push(lines[i++].replace(/^\s*>\s?/, ""));
        }
        out.push(`<blockquote>${renderMarkdown(q.join("\n"))}</blockquote>`);
        continue;
      }
      if (/^\s*[-*+]\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
          items.push(`<li>${inlineMd(lines[i++].replace(/^\s*[-*+]\s+/, ""))}</li>`);
        }
        out.push(`<ul>${items.join("")}</ul>`);
        continue;
      }
      if (/^\s*\d+\.\s+/.test(line)) {
        const items = [];
        while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
          items.push(`<li>${inlineMd(lines[i++].replace(/^\s*\d+\.\s+/, ""))}</li>`);
        }
        out.push(`<ol>${items.join("")}</ol>`);
        continue;
      }
      const p = [line.trim()];
      i++;
      while (i < lines.length && !isBlockStart(i)) {
        p.push(lines[i++].trim());
      }
      out.push(`<p>${inlineMd(p.join(" "))}</p>`);
    }
    return out.join("\n");
  }

  // Self-contained interactive SVG graph viewer
  const NS = "http://www.w3.org/2000/svg";
  const graphEl = document.getElementById("graph");
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("width", "100%");
  svg.setAttribute("height", "100%");
  svg.style.display = "block";
  svg.style.cursor = "grab";

  const defs = document.createElementNS(NS, "defs");
  defs.innerHTML =
    '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">' +
    '<path d="M 0 1 L 10 5 L 0 9 z" fill="#cbd5e1"></path></marker>';
  svg.appendChild(defs);

  const vp = document.createElementNS(NS, "g");
  const edgesLayer = document.createElementNS(NS, "g");
  const nodesLayer = document.createElementNS(NS, "g");
  vp.appendChild(edgesLayer);
  vp.appendChild(nodesLayer);
  svg.appendChild(vp);
  graphEl.appendChild(svg);

  const pos = {};
  const degree = {};
  const adj = {};
  for (const n of bundle.nodes) {
    pos[n.data.id] = { x: 0, y: 0 };
    degree[n.data.id] = 0;
    adj[n.data.id] = [];
  }
  for (const e of bundle.edges) {
    const { source, target } = e.data;
    if (pos[source] && pos[target]) {
      degree[source]++;
      degree[target]++;
      adj[source].push(target);
      adj[target].push(source);
    }
  }

  const nodeEls = {};
  const edgeEls = [];

  for (const e of bundle.edges) {
    const { source, target } = e.data;
    if (!pos[source] || !pos[target]) continue;
    const line = document.createElementNS(NS, "line");
    line.setAttribute("stroke", "#cbd5e1");
    line.setAttribute("stroke-width", "1.5");
    line.setAttribute("marker-end", "url(#arrow)");
    edgesLayer.appendChild(line);
    edgeEls.push({ el: line, source, target });
  }

  for (const n of bundle.nodes) {
    const d = n.data;
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "g-node");
    g.dataset.id = d.id;

    const title = document.createElementNS(NS, "title");
    title.textContent = `${d.label} (${d.id})`;
    g.appendChild(title);

    const c = document.createElementNS(NS, "circle");
    c.setAttribute("r", String(d.size / 2));
    c.setAttribute("fill", d.color);
    c.setAttribute("stroke", "#0f172a");
    c.setAttribute("stroke-width", "1");
    g.appendChild(c);

    const txt = document.createElementNS(NS, "text");
    txt.setAttribute("y", String(d.size / 2 + 13));
    txt.setAttribute("text-anchor", "middle");
    txt.setAttribute("font-size", "11");
    txt.setAttribute("fill", "#0f172a");
    const shortLabel = (d.label || d.id).length > 26 ? (d.label || d.id).slice(0, 25) + "…" : (d.label || d.id);
    txt.textContent = shortLabel;
    g.appendChild(txt);

    nodesLayer.appendChild(g);
    nodeEls[d.id] = g;
  }

  let tx = 0, ty = 0, scale = 1;
  function updateViewport() {
    vp.setAttribute("transform", `translate(${tx},${ty}) scale(${scale})`);
  }

  function updatePositions() {
    for (const n of bundle.nodes) {
      const id = n.data.id;
      const p = pos[id];
      nodeEls[id].setAttribute("transform", `translate(${p.x},${p.y})`);
    }
    for (const e of edgeEls) {
      const a = pos[e.source];
      const b = pos[e.target];
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.hypot(dx, dy) || 1;
      const rSrc = (nodeIndex[e.source]?.size || 20) / 2;
      const rTgt = (nodeIndex[e.target]?.size || 20) / 2 + 2;
      const x1 = dist > rSrc + rTgt ? a.x + (dx / dist) * rSrc : a.x;
      const y1 = dist > rSrc + rTgt ? a.y + (dy / dist) * rSrc : a.y;
      const x2 = dist > rSrc + rTgt ? b.x - (dx / dist) * rTgt : b.x;
      const y2 = dist > rSrc + rTgt ? b.y - (dy / dist) * rTgt : b.y;
      e.el.setAttribute("x1", String(x1));
      e.el.setAttribute("y1", String(y1));
      e.el.setAttribute("x2", String(x2));
      e.el.setAttribute("y2", String(y2));
    }
  }

  function computeLayout(name) {
    const ids = bundle.nodes.map((n) => n.data.id);
    const N = ids.length;
    if (!N) return;
    if (N === 1) {
      pos[ids[0]] = { x: 0, y: 0 };
      updatePositions();
      return;
    }
    if (name === "circle") {
      const R = Math.max(90, N * 22);
      ids.forEach((id, idx) => {
        const ang = (2 * Math.PI * idx) / N - Math.PI / 2;
        pos[id] = { x: R * Math.cos(ang), y: R * Math.sin(ang) };
      });
    } else if (name === "grid") {
      const cols = Math.ceil(Math.sqrt(N));
      ids.forEach((id, idx) => {
        pos[id] = { x: (idx % cols) * 145, y: Math.floor(idx / cols) * 115 };
      });
    } else if (name === "concentric") {
      const sorted = [...ids].sort((a, b) => degree[b] - degree[a]);
      pos[sorted[0]] = { x: 0, y: 0 };
      let idx = 1, ring = 1;
      while (idx < N) {
        const cap = Math.min(N - idx, ring * 6);
        const R = ring * 120;
        for (let k = 0; k < cap; k++) {
          const ang = (2 * Math.PI * k) / cap - Math.PI / 2;
          pos[sorted[idx++]] = { x: R * Math.cos(ang), y: R * Math.sin(ang) };
        }
        ring++;
      }
    } else if (name === "breadthfirst") {
      const start = pos[bundle.root] ? bundle.root : ids[0];
      const seen = new Set([start]);
      const layers = [];
      let queue = [start];
      while (queue.length) {
        layers.push(queue);
        const next = [];
        for (const u of queue) {
          for (const v of adj[u] || []) {
            if (!seen.has(v)) {
              seen.add(v);
              next.push(v);
            }
          }
        }
        queue = next;
      }
      const rest = ids.filter((id) => !seen.has(id));
      if (rest.length) layers.push(rest);
      layers.forEach((row, rIdx) => {
        const offset = ((row.length - 1) * 140) / 2;
        row.forEach((id, cIdx) => {
          pos[id] = { x: cIdx * 140 - offset, y: rIdx * 120 };
        });
      });
    } else {
      // Deterministic spring-repulsion force layout ("cose")
      const R = Math.max(90, Math.sqrt(N) * 70);
      ids.forEach((id, idx) => {
        const ang = (2 * Math.PI * idx) / N;
        pos[id] = { x: R * Math.cos(ang), y: R * Math.sin(ang) };
      });
      for (let iter = 0; iter < 140; iter++) {
        const disp = {};
        for (const id of ids) disp[id] = { x: 0, y: 0 };
        const temp = Math.max(2, 32 * (1 - iter / 140));
        for (let a = 0; a < N; a++) {
          for (let b = a + 1; b < N; b++) {
            const u = ids[a], v = ids[b];
            const dx = pos[u].x - pos[v].x;
            const dy = pos[u].y - pos[v].y;
            const d2 = dx * dx + dy * dy + 1;
            const d = Math.sqrt(d2);
            const f = 11000 / d2;
            const fx = (dx / d) * f;
            const fy = (dy / d) * f;
            disp[u].x += fx;
            disp[u].y += fy;
            disp[v].x -= fx;
            disp[v].y -= fy;
          }
        }
        for (const e of edgeEls) {
          const u = e.source, v = e.target;
          const dx = pos[v].x - pos[u].x;
          const dy = pos[v].y - pos[u].y;
          const d = Math.hypot(dx, dy) || 1;
          const f = (d - 125) * 0.05;
          const fx = (dx / d) * f;
          const fy = (dy / d) * f;
          disp[u].x += fx;
          disp[u].y += fy;
          disp[v].x -= fx;
          disp[v].y -= fy;
        }
        for (const id of ids) {
          disp[id].x -= pos[id].x * 0.012;
          disp[id].y -= pos[id].y * 0.012;
          const m = Math.hypot(disp[id].x, disp[id].y) || 1;
          const step = Math.min(m, temp);
          pos[id].x += (disp[id].x / m) * step;
          pos[id].y += (disp[id].y / m) * step;
        }
      }
    }
    updatePositions();
  }

  function fitView() {
    const ids = bundle.nodes.map((n) => n.data.id);
    if (!ids.length) return;
    const rect = graphEl.getBoundingClientRect();
    const W = rect.width || 720;
    const H = rect.height || 540;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const id of ids) {
      const p = pos[id];
      minX = Math.min(minX, p.x - 50);
      minY = Math.min(minY, p.y - 35);
      maxX = Math.max(maxX, p.x + 50);
      maxY = Math.max(maxY, p.y + 45);
    }
    const bw = Math.max(1, maxX - minX);
    const bh = Math.max(1, maxY - minY);
    scale = Math.max(0.2, Math.min(1.6, Math.min((W - 60) / bw, (H - 60) / bh)));
    tx = W / 2 - ((minX + maxX) / 2) * scale;
    ty = H / 2 - ((minY + maxY) / 2) * scale;
    updateViewport();
  }

  function centerOnNode(id) {
    const p = pos[id];
    if (!p) return;
    const rect = graphEl.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    scale = Math.max(scale, 1.0);
    tx = rect.width / 2 - p.x * scale;
    ty = rect.height / 2 - p.y * scale;
    updateViewport();
  }

  // Pan, zoom, and node dragging
  let dragState = null;
  svg.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return;
    const nodeG = e.target.closest(".g-node");
    dragState = {
      id: nodeG ? nodeG.dataset.id : null,
      startX: e.clientX,
      startY: e.clientY,
      lastX: e.clientX,
      lastY: e.clientY,
      moved: false,
    };
    if (!dragState.id) svg.style.cursor = "grabbing";
  });

  window.addEventListener("mousemove", (e) => {
    if (!dragState) return;
    const dx = e.clientX - dragState.lastX;
    const dy = e.clientY - dragState.lastY;
    if (Math.hypot(e.clientX - dragState.startX, e.clientY - dragState.startY) > 3) {
      dragState.moved = true;
    }
    dragState.lastX = e.clientX;
    dragState.lastY = e.clientY;
    if (dragState.id) {
      pos[dragState.id].x += dx / scale;
      pos[dragState.id].y += dy / scale;
      updatePositions();
    } else {
      tx += dx;
      ty += dy;
      updateViewport();
    }
  });

  window.addEventListener("mouseup", () => {
    if (!dragState) return;
    const st = dragState;
    dragState = null;
    svg.style.cursor = "grab";
    if (!st.moved) {
      if (st.id) showDetail(st.id);
      else clearSelection();
    }
  });

  svg.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const rect = svg.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const factor = e.deltaY < 0 ? 1.12 : 1 / 1.12;
      const next = Math.max(0.15, Math.min(4, scale * factor));
      tx = mx - (mx - tx) * (next / scale);
      ty = my - (my - ty) * (next / scale);
      scale = next;
      updateViewport();
    },
    { passive: false }
  );

  function applyFilters() {
    const q = document.getElementById("search").value.trim().toLowerCase();
    const t = document.getElementById("filter-type").value;
    const dimmed = new Set();
    for (const n of bundle.nodes) {
      const d = n.data;
      const hay =
        (d.label || "").toLowerCase() + " " +
        d.id.toLowerCase() + " " +
        (d.tags || []).join(" ").toLowerCase();
      const matchQ = !q || hay.includes(q);
      const matchT = !t || d.type === t;
      const isDim = !(matchQ && matchT);
      nodeEls[d.id].classList.toggle("dim", isDim);
      if (isDim) dimmed.add(d.id);
    }
    for (const e of edgeEls) {
      e.el.classList.toggle("dim", dimmed.has(e.source) || dimmed.has(e.target));
    }
  }

  document.getElementById("layout").addEventListener("change", (e) => {
    computeLayout(e.target.value);
    fitView();
  });

  document.getElementById("reset").addEventListener("click", () => {
    fitView();
    clearSelection();
  });

  document.getElementById("search").addEventListener("input", applyFilters);
  document.getElementById("filter-type").addEventListener("change", applyFilters);

  function clearSelection() {
    for (const g of Object.values(nodeEls)) g.classList.remove("selected");
    document.getElementById("detail-empty").hidden = false;
    document.getElementById("detail-content").hidden = true;
  }

  function showDetail(conceptId) {
    const data = nodeIndex[conceptId];
    if (!data) return;
    for (const [id, g] of Object.entries(nodeEls)) {
      g.classList.toggle("selected", id === conceptId);
    }

    document.getElementById("detail-empty").hidden = true;
    const content = document.getElementById("detail-content");
    content.hidden = false;

    const chip = document.getElementById("detail-type");
    chip.textContent = data.type;
    chip.style.background = data.color;

    document.getElementById("detail-title").textContent = data.label;
    document.getElementById("detail-id").textContent = conceptId;
    document.getElementById("detail-description").textContent = data.description || "—";

    const resourceEl = document.getElementById("detail-resource");
    resourceEl.innerHTML = "";
    if (data.resource) {
      const a = document.createElement("a");
      a.href = data.resource;
      a.textContent = data.resource;
      a.target = "_blank";
      a.rel = "noopener";
      a.className = "external";
      resourceEl.appendChild(a);
    } else {
      resourceEl.textContent = "—";
    }

    const tagsEl = document.getElementById("detail-tags");
    tagsEl.innerHTML = "";
    if (data.tags && data.tags.length) {
      for (const t of data.tags) {
        const span = document.createElement("span");
        span.className = "tag";
        span.textContent = t;
        tagsEl.appendChild(span);
      }
    } else {
      tagsEl.textContent = "—";
    }

    const body = bundle.bodies[conceptId] || "";
    const bodyEl = document.getElementById("detail-body");
    bodyEl.innerHTML = renderMarkdown(body);
    rewriteInternalLinks(bodyEl);

    const bl = backlinks[conceptId] || [];
    const blSection = document.getElementById("detail-backlinks");
    const blList = document.getElementById("backlinks-list");
    blList.innerHTML = "";
    if (bl.length) {
      blSection.hidden = false;
      for (const src of bl) {
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.textContent = nodeIndex[src]?.label || src;
        a.dataset.target = src;
        a.addEventListener("click", () => showDetail(src));
        li.appendChild(a);
        const muted = document.createElement("span");
        muted.className = "muted";
        muted.textContent = ` (${src})`;
        li.appendChild(muted);
        blList.appendChild(li);
      }
    } else {
      blSection.hidden = true;
    }

    centerOnNode(conceptId);
  }

  function rewriteInternalLinks(root) {
    root.querySelectorAll("a[href]").forEach((a) => {
      const href = a.getAttribute("href");
      if (!href) return;
      if (href.startsWith("/") && href.endsWith(".md")) {
        const target = href.slice(1, -3);
        if (nodeIndex[target]) {
          a.className = "internal";
          a.setAttribute("href", "javascript:void(0)");
          a.addEventListener("click", (e) => {
            e.preventDefault();
            showDetail(target);
          });
          return;
        }
      }
      a.className = "external";
      a.setAttribute("target", "_blank");
      a.setAttribute("rel", "noopener");
    });
  }

  computeLayout("cose");
  fitView();

  // Show the most-linked node first
  const initial =
    bundle.nodes.find((n) => n.data.id === bundle.root) ||
    bundle.nodes[0];
  if (initial) showDetail(initial.data.id);
})();

</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
