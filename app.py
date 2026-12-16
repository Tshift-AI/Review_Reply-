"""Local test page for the review-reply workflow."""

import importlib.util
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_workflow_path = Path(__file__).resolve().parent / "ourenv" / "Review_reply.py"
_spec = importlib.util.spec_from_file_location("review_reply_workflow", _workflow_path)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
workflow = _module.workflow

HOST = "127.0.0.1"
PORT = 8765

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Review reply tester</title>
  <style>
    :root {
      --ink: #1b2430;
      --muted: #5c6b7a;
      --line: #d9e0e7;
      --paper: #f3f6f8;
      --card: #ffffff;
      --teal: #0c6b6b;
      --teal-dark: #084f4f;
      --negative: #8d2f2f;
      --positive: #1d7a4a;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      color: var(--ink);
      background: var(--paper);
      font-family: "Segoe UI", sans-serif;
    }
    main {
      width: min(1080px, calc(100% - 32px));
      margin: 0 auto;
      padding: 36px 0 48px;
    }
    h1 { margin: 0 0 6px; font-size: 32px; letter-spacing: -0.03em; }
    .lede { margin: 0 0 24px; color: var(--muted); max-width: 62ch; }
    .layout { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
    .card {
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 18px;
    }
    label { display: block; font-weight: 650; margin-bottom: 8px; }
    textarea {
      width: 100%;
      min-height: 240px;
      resize: vertical;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
      font: inherit;
      line-height: 1.45;
    }
    .samples { display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0; }
    button, .ghost {
      border: 0;
      border-radius: 999px;
      padding: 10px 14px;
      font: inherit;
      cursor: pointer;
    }
    .ghost { background: #e7eef2; color: var(--ink); }
    #run {
      background: var(--teal);
      color: white;
      font-weight: 650;
    }
    #run:hover { background: var(--teal-dark); }
    #run:disabled { opacity: 0.6; cursor: wait; }
    .status { min-height: 1.4em; color: var(--muted); margin-top: 10px; }
    .status.error { color: var(--negative); }
    .badge {
      display: inline-block;
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 13px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .badge.negative { background: #f8e6e6; color: var(--negative); }
    .badge.positive { background: #e5f6ec; color: var(--positive); }
    .facts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 14px 0; }
    .fact { background: #f7fafb; border-radius: 12px; padding: 10px; }
    .fact span { display: block; color: var(--muted); font-size: 12px; margin-bottom: 4px; }
    .reply { white-space: pre-wrap; line-height: 1.5; margin: 0; }
    .empty { color: var(--muted); }
    @media (max-width: 800px) {
      .layout, .facts { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <main>
    <h1>Review reply tester</h1>
    <p class="lede">Paste a patient review. The same workflow as <code>Review_reply.py</code> classifies it and writes a reply.</p>
    <div class="layout">
      <section class="card">
        <label for="review">Patient review</label>
        <textarea id="review">I visited the diagnostic lab three days ago for a blood test, but the sample collection experience was very poor. The staff had difficulty collecting my blood and had to insert the needle twice, which caused unnecessary pain. On top of that, I was promised that my test report would be available within 24 hours, but it has already been three days and I still haven't received it. I tried contacting customer support several times, but nobody provided a proper update. This is extremely frustrating and unprofessional. I need my report urgently because my doctor is waiting for the results.</textarea>
        <div class="samples">
          <button class="ghost" type="button" data-sample="negative">Negative sample</button>
          <button class="ghost" type="button" data-sample="positive">Positive sample</button>
        </div>
        <button id="run" type="button">Generate reply</button>
        <p class="status" id="status"></p>
      </section>
      <section class="card" id="result">
        <p class="empty">The sentiment, diagnosis, and reply will show up here.</p>
      </section>
    </div>
  </main>
  <script>
    const samples = {
      negative: document.getElementById("review").value,
      positive: "The staff were kind, the blood draw was quick, and I received my report the same evening. I would recommend this lab to my family."
    };
    const review = document.getElementById("review");
    const status = document.getElementById("status");
    const result = document.getElementById("result");
    const run = document.getElementById("run");

    document.querySelectorAll("[data-sample]").forEach((button) => {
      button.addEventListener("click", () => {
        review.value = samples[button.dataset.sample];
      });
    });

    function show(data) {
      const sentiment = data.sentiment || "unknown";
      const diagnosis = data.diagnosis;
      const facts = diagnosis
        ? `<div class="facts">
            <div class="fact"><span>Issue</span><strong>${diagnosis.issue_type}</strong></div>
            <div class="fact"><span>Tone</span><strong>${diagnosis.tone}</strong></div>
            <div class="fact"><span>Urgency</span><strong>${diagnosis.urgency}</strong></div>
          </div>`
        : "";
      result.innerHTML = `
        <div class="badge ${sentiment}">${sentiment}</div>
        ${facts}
        <p class="reply"></p>`;
      result.querySelector(".reply").textContent = data.response || "";
    }

    run.addEventListener("click", async () => {
      const text = review.value.trim();
      if (!text) {
        status.textContent = "Enter a review first.";
        status.className = "status error";
        return;
      }
      run.disabled = true;
      status.className = "status";
      status.textContent = "Calling Groq. This usually takes 15 to 30 seconds.";
      try {
        const response = await fetch("/api/review", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ review: text })
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Request failed");
        show(data);
        status.textContent = "Done.";
      } catch (error) {
        status.textContent = error.message;
        status.className = "status error";
      } finally {
        run.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?", 1)[0] not in ("/", "/index.html"):
            self.send_error(404)
            return
        body = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/review":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            review = str(payload.get("review", "")).strip()
            if not review:
                self._send(400, {"error": "Enter a review first."})
                return
            result = workflow.invoke({"review": review})
            self._send(
                200,
                {
                    "sentiment": result.get("sentiment"),
                    "diagnosis": result.get("diagnosis"),
                    "response": result.get("response"),
                },
            )
        except Exception as exc:
            self._send(500, {"error": str(exc)})

    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print(f"[ui] {self.address_string()} {fmt % args}")


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Test UI: http://{HOST}:{PORT}", flush=True)
    server.serve_forever()
