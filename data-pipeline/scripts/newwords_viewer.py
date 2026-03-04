#!/usr/bin/env python3
"""Lightweight local web viewer/editor for newwords table."""

from __future__ import annotations

import json
import sqlite3
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "korean-history.db"
HOST = "127.0.0.1"
PORT = 8787


def parse_json_array(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(v) for v in parsed]
    except (TypeError, json.JSONDecodeError):
        pass
    return []


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


HTML = """<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>newwords 편집기</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Noto Sans KR", sans-serif; margin: 0; background: #f5f5f5; }
    .wrap { display: grid; grid-template-columns: 360px 1fr; height: 100vh; }
    .pane { padding: 12px; overflow: auto; }
    .left { border-right: 1px solid #ddd; background: #fff; }
    .right { background: #fafafa; }
    input, textarea, button { width: 100%; box-sizing: border-box; font-size: 14px; }
    input, textarea { border: 1px solid #ccc; border-radius: 8px; padding: 8px; margin: 6px 0 10px; }
    textarea { min-height: 90px; resize: vertical; }
    .item { padding: 10px; border: 1px solid #eee; border-radius: 8px; margin-bottom: 8px; cursor: pointer; background: #fff; display: flex; justify-content: space-between; gap: 8px; }
    .item:hover { border-color: #bbb; }
    .item.active { border-color: #39904d; background: #eef8f0; }
    .row { display: flex; gap: 8px; }
    .row button { width: auto; padding: 10px 14px; border-radius: 8px; border: 0; cursor: pointer; }
    .save { background: #39904d; color: #fff; }
    .reload { background: #555; color: #fff; }
    .status { margin: 8px 0 12px; font-size: 13px; color: #333; }
    .hint { font-size: 12px; color: #666; margin-top: -6px; margin-bottom: 8px; }
  </style>
</head>
<body>
  <div class="wrap">
    <section class="pane left">
      <input id="q" placeholder="키워드 검색" />
      <div class="row">
        <button class="reload" id="searchBtn">검색</button>
      </div>
      <p class="status" id="listStatus"></p>
      <div id="list"></div>
    </section>
    <section class="pane right">
      <h3 style="margin: 4px 0 8px">newwords 편집</h3>
      <div id="editor" style="display:none">
        <label>id</label>
        <input id="id" disabled />
        <label>keyword</label>
        <input id="keyword" disabled />
        <label>summary</label>
        <textarea id="summary"></textarea>
        <label>links (한 줄에 하나씩 URL)</label>
        <textarea id="links"></textarea>
        <p class="hint">저장 시 JSON 배열로 저장됩니다.</p>
        <label>details</label>
        <textarea id="details"></textarea>
        <label>descriptions (읽기 전용)</label>
        <textarea id="descriptions" disabled></textarea>
        <label>key_desc (한 줄에 하나씩)</label>
        <textarea id="key_desc"></textarea>
        <p class="hint">저장 시 JSON 배열로 저장됩니다.</p>
        <div class="row">
          <button class="save" id="saveBtn">저장</button>
          <button class="reload" id="reloadBtn">다시 불러오기</button>
        </div>
        <p class="status" id="saveStatus"></p>
      </div>
      <p id="empty">왼쪽에서 키워드를 선택하세요.</p>
    </section>
  </div>
<script>
let selectedId = null;

function toLines(arr) {
  return (arr || []).join("\\n");
}
function fromLines(text) {
  return text.split("\\n").map(v => v.trim()).filter(Boolean);
}

async function loadList() {
  const q = document.getElementById("q").value.trim();
  const res = await fetch(`/api/newwords?q=${encodeURIComponent(q)}&limit=5000`);
  const data = await res.json();
  const list = document.getElementById("list");
  list.innerHTML = "";
  document.getElementById("listStatus").textContent = `총 ${data.items.length}개`;
  for (const item of data.items) {
    const el = document.createElement("div");
    el.className = "item" + (selectedId === item.id ? " active" : "");
    const left = document.createElement("span");
    left.textContent = `${item.keyword} (${item.id})`;
    const right = document.createElement("span");
    right.textContent = `${item.desc_count}/${item.key_desc_count}`;
    right.style.color = "#666";
    el.appendChild(left);
    el.appendChild(right);
    el.onclick = () => selectItem(item.id);
    list.appendChild(el);
  }
}

async function selectItem(id) {
  selectedId = id;
  await loadList();
  const res = await fetch(`/api/newwords/${encodeURIComponent(id)}`);
  if (!res.ok) return;
  const data = await res.json();
  document.getElementById("editor").style.display = "block";
  document.getElementById("empty").style.display = "none";
  document.getElementById("id").value = data.id || "";
  document.getElementById("keyword").value = data.keyword || "";
  document.getElementById("summary").value = data.summary || "";
  document.getElementById("links").value = toLines(data.links || []);
  document.getElementById("details").value = data.details || "";
  document.getElementById("descriptions").value = toLines(data.descriptions || []);
  document.getElementById("key_desc").value = toLines(data.key_desc || []);
  document.getElementById("saveStatus").textContent = "";
}

async function saveItem() {
  if (!selectedId) return;
  const payload = {
    summary: document.getElementById("summary").value,
    links: fromLines(document.getElementById("links").value),
    details: document.getElementById("details").value,
    key_desc: fromLines(document.getElementById("key_desc").value),
  };
  const res = await fetch(`/api/newwords/${encodeURIComponent(selectedId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById("saveStatus").textContent = res.ok ? "저장 완료" : `저장 실패: ${data.error || "unknown"}`;
  if (res.ok) await loadList();
}

document.getElementById("searchBtn").onclick = loadList;
document.getElementById("saveBtn").onclick = saveItem;
document.getElementById("reloadBtn").onclick = () => selectedId && selectItem(selectedId);
document.getElementById("q").addEventListener("keydown", (e) => { if (e.key === "Enter") loadList(); });
loadList();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _text(self, payload: str, status: int = HTTPStatus.OK) -> None:
        body = payload.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/":
            self._text(HTML)
            return

        if path == "/api/newwords":
            q = parse_qs(parsed.query).get("q", [""])[0].strip()
            with get_conn() as conn:
                cur = conn.cursor()
                if q:
                    cur.execute(
                        "SELECT id, keyword, json_array_length(descriptions) AS desc_count, json_array_length(key_desc) AS key_desc_count FROM newwords WHERE json_array_length(descriptions) >= 3 AND keyword LIKE ? ORDER BY keyword",
                        (f"%{q}%",),
                    )
                else:
                    cur.execute(
                        "SELECT id, keyword, json_array_length(descriptions) AS desc_count, json_array_length(key_desc) AS key_desc_count FROM newwords WHERE json_array_length(descriptions) >= 3 ORDER BY keyword",
                    )
                rows = [dict(row) for row in cur.fetchall()]
            self._json({"items": rows})
            return

        if path.startswith("/api/newwords/"):
            word_id = path.split("/api/newwords/", 1)[1]
            with get_conn() as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id, keyword, summary, links, details, descriptions, key_desc FROM newwords WHERE id = ?",
                    (word_id,),
                )
                row = cur.fetchone()
            if row is None:
                self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
                return
            payload = dict(row)
            payload["links"] = parse_json_array(payload.get("links"))
            payload["descriptions"] = parse_json_array(payload.get("descriptions"))
            payload["key_desc"] = parse_json_array(payload.get("key_desc"))
            self._json(payload)
            return

        self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def do_PATCH(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/newwords/"):
            self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return

        word_id = parsed.path.split("/api/newwords/", 1)[1]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            self._json({"error": "invalid json"}, HTTPStatus.BAD_REQUEST)
            return

        summary = str(body.get("summary", ""))
        details = str(body.get("details", ""))
        links = body.get("links", [])
        key_desc = body.get("key_desc", [])
        if not isinstance(links, list) or not all(isinstance(v, str) for v in links):
            self._json({"error": "links must be string array"}, HTTPStatus.BAD_REQUEST)
            return
        if not isinstance(key_desc, list) or not all(isinstance(v, str) for v in key_desc):
            self._json({"error": "key_desc must be string array"}, HTTPStatus.BAD_REQUEST)
            return
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE newwords
                SET summary = ?, links = ?, details = ?, key_desc = ?
                WHERE id = ?
                """,
                (
                    summary,
                    json.dumps(links, ensure_ascii=False),
                    details,
                    json.dumps(key_desc, ensure_ascii=False),
                    word_id,
                ),
            )
            if cur.rowcount == 0:
                self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
                return
            conn.commit()
        self._json({"ok": True})


def main() -> None:
    print(f"newwords viewer: http://{HOST}:{PORT}")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
