"""Builds the HTML + CSV test report (no extra plugins needed)."""
import csv
import datetime
import html
import re


def split_doc(doc, fallback):
    """'TC-LOG-01: Valid login' -> ('TC-LOG-01', 'Valid login')."""
    first = (doc or "").strip().splitlines()[0] if doc and doc.strip() else ""
    m = re.match(r"^(TC-[A-Z]+-\d+)\s*[:\-]\s*(.+)$", first)
    if m:
        return m.group(1), m.group(2)
    return "", first or fallback


def short_error(rep):
    """The 'E   ...' lines of a failure, which say why it failed."""
    text = getattr(rep, "longreprtext", "") or ""
    lines = [ln[1:].strip() for ln in text.splitlines() if ln.startswith("E ")]
    msg = " ".join(lines[:3]) if lines else (text.strip().splitlines() or [""])[-1]
    msg = msg.split("Call log:")[0].strip()
    return msg[:400]


class ReportCollector:
    def __init__(self):
        self.results = {}
        self.order = []
        self.started = datetime.datetime.now()

    def add(self, item, rep):
        nodeid = item.nodeid
        if nodeid not in self.results:
            self.order.append(nodeid)
        tc_id, title = split_doc(item.function.__doc__, item.name)
        param = ""
        if "[" in item.name:
            param = item.name[item.name.index("["):]
        outcome = rep.outcome.upper()
        if rep.when == "setup" and rep.failed:
            outcome = "ERROR"
        self.results[nodeid] = {
            "id": (tc_id + param) if tc_id else item.name,
            "title": title,
            "module": item.module.__name__.replace("test_", "").replace("_", " ").title(),
            "outcome": {"PASSED": "PASS", "FAILED": "FAIL", "SKIPPED": "SKIP"}.get(outcome, outcome),
            "duration": round(rep.duration, 2),
            "reason": short_error(rep) if rep.failed else "",
            "screenshot": self.results.get(nodeid, {}).get("screenshot", ""),
            "video": self.results.get(nodeid, {}).get("video", ""),
            "trace": self.results.get(nodeid, {}).get("trace", ""),
        }

    def attach(self, nodeid, key, value):
        if nodeid in self.results:
            self.results[nodeid][key] = value

    def counts(self):
        rows = [self.results[n] for n in self.order]
        c = {k: sum(1 for r in rows if r["outcome"] == k) for k in ("PASS", "FAIL", "SKIP", "ERROR")}
        c["TOTAL"] = len(rows)
        run = c["TOTAL"] - c["SKIP"]
        c["RATE"] = round(100 * c["PASS"] / run, 1) if run else 0
        return c

    def write_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Test Case ID", "Module", "Test Scenario", "Result", "Duration (s)",
                        "Failure Reason", "Screenshot", "Trace", "Video"])
            for n in self.order:
                r = self.results[n]
                w.writerow([r["id"], r["module"], r["title"], r["outcome"], r["duration"],
                            r["reason"], r["screenshot"], r["trace"], r["video"]])

    def write_html(self, path, meta):
        c = self.counts()
        took = (datetime.datetime.now() - self.started).total_seconds()
        rows_html = []
        for n in self.order:
            r = self.results[n]
            media = ""
            if r["screenshot"]:
                media += (f'<a href="{html.escape(r["screenshot"])}" target="_blank">'
                          f'<img src="{html.escape(r["screenshot"])}" alt="failure screenshot"></a>')
            if r["video"]:
                media += f'<a class="vid" href="{html.escape(r["video"])}" target="_blank">&#9654; video</a>'
            if r["trace"]:
                media += f'<a class="vid" href="{html.escape(r["trace"])}">Download trace</a>'
            rows_html.append(
                f'<tr class="{r["outcome"].lower()}"><td class="id">{html.escape(r["id"])}</td>'
                f'<td>{html.escape(r["module"])}</td><td>{html.escape(r["title"])}</td>'
                f'<td><span class="badge {r["outcome"].lower()}">{r["outcome"]}</span></td>'
                f'<td>{r["duration"]}s</td><td class="reason">{html.escape(r["reason"])}</td>'
                f'<td>{media}</td></tr>')
        meta_html = "".join(f"<div><b>{html.escape(k)}</b> {html.escape(str(v))}</div>"
                            for k, v in meta.items())
        doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QA Automation Report - IT Asset Inventory</title>
<style>
body{{font-family:"Segoe UI",Roboto,Arial,sans-serif;margin:0;background:#f3f5f8;color:#1d2733}}
header{{background:#0b3d66;color:#fff;padding:22px 32px}} header h1{{margin:0;font-size:24px}}
header p{{margin:6px 0 0;opacity:.85}} main{{padding:24px 32px}}
.cards{{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:18px}}
.card{{background:#fff;border-radius:10px;padding:14px 20px;min-width:120px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.card .n{{font-size:28px;font-weight:700}} .card .l{{font-size:12px;color:#5b6876;text-transform:uppercase}}
.card.pass .n{{color:#1e8a44}} .card.fail .n{{color:#c0392b}} .card.rate .n{{color:#1f6fb2}}
.meta{{display:flex;gap:22px;flex-wrap:wrap;font-size:13px;color:#4a5866;margin-bottom:18px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08);font-size:14px}}
th,td{{padding:10px 12px;border-bottom:1px solid #e6eaef;text-align:left;vertical-align:top}}
th{{background:#eef2f6;font-size:12px;text-transform:uppercase;color:#4a5866}}
td.id{{font-family:Consolas,monospace;white-space:nowrap}} td.reason{{color:#a52a1f;max-width:380px}}
tr.fail{{background:#fff6f5}}
.badge{{padding:3px 10px;border-radius:12px;font-weight:700;font-size:12px}}
.badge.pass{{background:#e3f4e8;color:#1e6b37}} .badge.fail,.badge.error{{background:#fdecea;color:#a52a1f}}
.badge.skip{{background:#eceff2;color:#59636e}}
img{{width:180px;border:2px solid #c0392b;border-radius:4px}} a.vid{{display:block;font-size:13px}}
</style></head><body>
<header><h1>QA Automation Report &mdash; IT Asset Inventory</h1>
<p>Playwright + Pytest &middot; generated {datetime.datetime.now():%Y-%m-%d %H:%M}</p></header>
<main>
<div class="cards">
<div class="card"><div class="n">{c['TOTAL']}</div><div class="l">Total</div></div>
<div class="card pass"><div class="n">{c['PASS']}</div><div class="l">Passed</div></div>
<div class="card fail"><div class="n">{c['FAIL'] + c['ERROR']}</div><div class="l">Failed</div></div>
<div class="card"><div class="n">{c['SKIP']}</div><div class="l">Skipped</div></div>
<div class="card rate"><div class="n">{c['RATE']}%</div><div class="l">Pass rate</div></div>
<div class="card"><div class="n">{took:.0f}s</div><div class="l">Run time</div></div>
</div>
<div class="meta">{meta_html}</div>
<table><thead><tr><th>Test Case ID</th><th>Module</th><th>Test Scenario</th><th>Result</th>
<th>Time</th><th>Failure Reason</th><th>Evidence</th></tr></thead>
<tbody>{''.join(rows_html)}</tbody></table>
</main></body></html>"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)
