from flask import Flask, jsonify, request

from .config import WEB_PORT
from .runner import RUNNER_STATUS, start_manual_upload, start_scheduler
from .store import load_settings, queue_snapshot, save_settings


app = Flask(__name__)


INDEX_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>YouTube Uploader</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0b1017;
      --panel: #151b24;
      --panel-2: #0d1219;
      --line: #2b3440;
      --text: #f4f7fb;
      --muted: #96a3b5;
      --blue: #4c9aff;
      --green: #3dd16f;
      --red: #ff5353;
      --gold: #d8a13a;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      letter-spacing: 0;
    }
    main {
      width: min(760px, calc(100vw - 32px));
      margin: 0 auto;
      padding: 38px 0 44px;
    }
    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding-bottom: 28px;
      border-bottom: 1px solid var(--line);
    }
    h1 {
      margin: 0;
      font-size: clamp(26px, 4vw, 38px);
      line-height: 1.1;
      font-weight: 800;
    }
    h1 span { color: var(--blue); }
    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
    }
    .mark { font-size: 32px; }
    .status-pill {
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 9px 14px;
      color: var(--muted);
      background: #111821;
      white-space: nowrap;
    }
    .toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      padding: 30px 0;
    }
    .schedule {
      display: flex;
      align-items: center;
      gap: 12px;
      color: var(--muted);
      font-size: 18px;
    }
    input[type="time"] {
      width: 128px;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 11px 14px;
      background: #121923;
      color: var(--blue);
      font: inherit;
      font-weight: 800;
    }
    button {
      min-height: 46px;
      border: 0;
      border-radius: 12px;
      padding: 0 18px;
      background: var(--blue);
      color: #07111f;
      font: inherit;
      font-weight: 800;
      cursor: pointer;
    }
    button.secondary {
      border: 1px solid var(--line);
      background: #121923;
      color: var(--text);
    }
    button:disabled {
      opacity: .55;
      cursor: wait;
    }
    .panel {
      border: 1px solid var(--line);
      border-radius: 18px;
      background: var(--panel);
      padding: 28px;
    }
    .panel-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 22px;
    }
    h2 {
      margin: 0;
      font-size: 24px;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
      margin-bottom: 28px;
    }
    .stat {
      min-height: 92px;
      border-radius: 10px;
      background: var(--panel-2);
      display: grid;
      place-items: center;
      text-align: center;
    }
    .num {
      color: var(--blue);
      font-size: 38px;
      line-height: 1;
      font-weight: 900;
    }
    .label {
      margin-top: 5px;
      color: var(--muted);
      font-size: 14px;
      letter-spacing: 1px;
    }
    .queue {
      margin: 0 0 26px;
      padding: 0 0 24px;
      border-bottom: 1px solid var(--line);
      list-style: none;
    }
    .item {
      display: grid;
      grid-template-columns: 10px 1fr;
      gap: 12px;
      align-items: center;
      min-height: 36px;
      color: var(--muted);
    }
    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--green);
    }
    .item strong {
      color: var(--text);
      font-weight: 700;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .section-label {
      color: var(--muted);
      font-size: 14px;
      letter-spacing: 1px;
      text-transform: uppercase;
      margin-bottom: 12px;
    }
    .recent {
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .recent .dot { background: var(--blue); }
    .recent .error .dot { background: var(--red); }
    .message {
      min-height: 22px;
      margin-top: 18px;
      color: var(--muted);
    }
    .progress-wrap {
      margin: 0 0 26px;
      padding: 16px;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: #111821;
    }
    .progress-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      color: var(--muted);
      font-size: 14px;
      margin-bottom: 10px;
    }
    .bar {
      width: 100%;
      height: 12px;
      overflow: hidden;
      border-radius: 999px;
      background: #090d13;
    }
    .bar-fill {
      width: 0%;
      height: 100%;
      border-radius: 999px;
      background: var(--blue);
      transition: width .25s ease;
    }
    .safety {
      margin-top: 10px;
      color: var(--gold);
      font-size: 14px;
    }
    a { color: var(--blue); text-decoration: none; }
    @media (max-width: 560px) {
      main { width: min(100vw - 24px, 760px); padding-top: 24px; }
      header, .toolbar, .panel-head { align-items: flex-start; flex-direction: column; }
      .panel { padding: 20px; }
      .stats { grid-template-columns: 1fr; }
      input[type="time"], button { width: 100%; }
      .schedule { width: 100%; flex-wrap: wrap; }
    }
  </style>
</head>
<body>
  <main>
    <header>
      <div class="brand">
        <div class="mark">🎬</div>
        <h1>YouTube <span>Uploader</span></h1>
      </div>
      <div id="status" class="status-pill">Ready</div>
    </header>

    <section class="toolbar">
      <div class="schedule">
        <span>⏰ Scheduled (CST):</span>
        <input id="uploadTimeMorning" type="time" value="08:00">
        <input id="uploadTimeEvening" type="time" value="20:00">
        <button id="saveTime" class="secondary">保存时间</button>
      </div>
      <button id="manualUpload">手动上传下一个</button>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h2>Upload Queue</h2>
      </div>
      <div class="stats">
        <div class="stat">
          <div>
            <div id="readyCount" class="num">0</div>
            <div class="label">READY</div>
          </div>
        </div>
        <div class="stat">
          <div>
            <div id="uploadedCount" class="num">0</div>
            <div class="label">UPLOADED</div>
          </div>
        </div>
        <div class="stat">
          <div>
            <div id="failedCount" class="num">0</div>
            <div class="label">FAILED</div>
          </div>
        </div>
      </div>

      <div class="progress-wrap">
        <div class="progress-meta">
          <span id="progressTitle">Upload progress</span>
          <strong id="progressText">0%</strong>
        </div>
        <div class="bar"><div id="progressFill" class="bar-fill"></div></div>
        <div id="cooldownText" class="safety"></div>
      </div>

      <div class="section-label">Next in queue</div>
      <ul id="queue" class="queue"></ul>

      <div class="section-label">Recent</div>
      <ul id="recent" class="recent"></ul>
      <div class="section-label" style="margin-top:20px;">Logs</div>
      <ul id="logs" class="recent"></ul>
      <div id="message" class="message"></div>
    </section>
  </main>
  <script>
    const els = {
      status: document.getElementById("status"),
      uploadTimeMorning: document.getElementById("uploadTimeMorning"),
      uploadTimeEvening: document.getElementById("uploadTimeEvening"),
      saveTime: document.getElementById("saveTime"),
      manualUpload: document.getElementById("manualUpload"),
      readyCount: document.getElementById("readyCount"),
      uploadedCount: document.getElementById("uploadedCount"),
      failedCount: document.getElementById("failedCount"),
      queue: document.getElementById("queue"),
      recent: document.getElementById("recent"),
      logs: document.getElementById("logs"),
      message: document.getElementById("message")
    };
    els.progressTitle = document.getElementById("progressTitle");
    els.progressText = document.getElementById("progressText");
    els.progressFill = document.getElementById("progressFill");
    els.cooldownText = document.getElementById("cooldownText");

    function item(text, colorClass = "") {
      const li = document.createElement("li");
      li.className = `item ${colorClass}`;
      li.innerHTML = `<span class="dot"></span><strong title="${text.replaceAll('"', '&quot;')}">${text}</strong>`;
      return li;
    }

    async function refresh() {
      const res = await fetch("/api/status");
      const data = await res.json();
      const progress = Number(data.runner.progress || data.active_upload_progress || 0);
      const cooldown = Number(data.cooldown_remaining_seconds || 0);
      els.readyCount.textContent = data.ready_count;
      els.uploadedCount.textContent = data.uploaded_count;
      els.failedCount.textContent = data.failed_count;
      const times = data.upload_times || [data.upload_time || "08:00", "20:00"];
      els.uploadTimeMorning.value = times[0] || "08:00";
      els.uploadTimeEvening.value = times[1] || "20:00";
      els.status.textContent = data.runner.busy ? "Uploading..." : (cooldown > 0 ? "Cooldown" : "Ready");
      els.manualUpload.disabled = data.runner.busy || cooldown > 0 || data.ready_count === 0;
      els.message.textContent = data.runner.message || "";
      els.progressText.textContent = `${progress.toFixed(1)}%`;
      els.progressFill.style.width = `${Math.max(0, Math.min(100, progress))}%`;
      els.progressTitle.textContent = data.runner.active_title || data.state.active_upload_title || "Upload progress";
      els.cooldownText.textContent = cooldown > 0
        ? `Safety cooldown: next upload allowed in ${Math.ceil(cooldown / 60)} minute(s).`
        : "Safety cooldown: ready.";

      els.queue.innerHTML = "";
      if (data.pending.length === 0) {
        els.queue.appendChild(item("No videos in queue"));
      } else {
        data.pending.forEach(video => els.queue.appendChild(item(video.title)));
      }

      els.recent.innerHTML = "";
      if (data.recent.length === 0) {
        els.recent.appendChild(item("No uploaded videos yet"));
      } else {
        data.recent.forEach(video => {
          const label = video.youtubeVideoId ? `${video.title} · ${video.youtubeVideoId}` : video.title;
          els.recent.appendChild(item(label));
        });
      }

      els.logs.innerHTML = "";
      if (!data.logs || data.logs.length === 0) {
        els.logs.appendChild(item("No log entries yet"));
      } else {
        data.logs.slice().reverse().forEach(line => els.logs.appendChild(item(line)));
      }
    }

    els.saveTime.addEventListener("click", async () => {
      els.saveTime.disabled = true;
      const res = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          upload_times: [els.uploadTimeMorning.value, els.uploadTimeEvening.value]
        })
      });
      const data = await res.json();
      els.message.textContent = data.message;
      els.saveTime.disabled = false;
      refresh();
    });

    els.manualUpload.addEventListener("click", async () => {
      els.manualUpload.disabled = true;
      const res = await fetch("/api/upload-next", { method: "POST" });
      const data = await res.json();
      els.message.textContent = data.message;
      refresh();
    });

    refresh();
    setInterval(refresh, 5000);
  </script>
</body>
</html>
"""


@app.get("/")
def index():
    return INDEX_HTML


@app.get("/api/status")
def status():
    data = queue_snapshot()
    data["runner"] = RUNNER_STATUS
    return jsonify(data)


@app.post("/api/settings")
def settings():
    payload = request.get_json(silent=True) or {}
    upload_times = payload.get("upload_times")
    if not upload_times:
        upload_times = [payload.get("upload_time")]

    normalized = []
    for upload_time in upload_times:
        upload_time = str(upload_time or "").strip()
        if not upload_time:
            return jsonify({"ok": False, "message": "Upload time is required."}), 400

        parts = upload_time.split(":")
        if len(parts) != 2 or not all(part.isdigit() for part in parts):
            return jsonify({"ok": False, "message": "Use HH:MM time format."}), 400

        hour, minute = [int(part) for part in parts]
        if hour < 0 or hour > 23 or minute < 0 or minute > 59:
            return jsonify({"ok": False, "message": "Use a valid 24-hour time."}), 400
        normalized.append(f"{hour:02d}:{minute:02d}")

    current = load_settings()
    current["upload_times"] = sorted(set(normalized))
    current["upload_time"] = current["upload_times"][0]
    save_settings(current)
    return jsonify({"ok": True, "message": "Schedule saved.", "upload_times": current["upload_times"]})


@app.post("/api/upload-next")
def upload_next_api():
    result = start_manual_upload()
    if not result["started"]:
        return jsonify({"ok": False, "message": result["message"]}), 409
    return jsonify({"ok": True, "message": result["message"]})


def main() -> None:
    start_scheduler()
    app.run(host="0.0.0.0", port=WEB_PORT)


if __name__ == "__main__":
    main()

