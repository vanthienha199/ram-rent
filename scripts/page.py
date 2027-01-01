"""Write docs/index.html, a page with the real bill of one Mac and a small calculator. One file, no outside parts."""
import os
import time
from html import escape

from ramrent import bill
from ramrent.prices import money

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = """
:root{--brick:#c2452d;--deep:#a5371f;--paper:#fbf6ea;--ink:#1f1a17;--soft:#6f6459;--pale:#ffe6dc}
*{box-sizing:border-box}
body{margin:0;background:var(--brick);color:var(--paper);font:17px/1.6 -apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1120px;margin:0 auto;padding:48px 24px 96px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,500px);gap:64px;align-items:start}
h1{font-size:clamp(2.6rem,6.4vw,5rem);line-height:1.02;letter-spacing:-.035em;margin:48px 0 24px;font-weight:850}
p{max-width:56ch;margin:0 0 16px}
code,.bill,input,.name{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace}
.cmd{display:inline-block;background:var(--ink);padding:12px 16px;margin:8px 0 24px;overflow-wrap:anywhere}
a{color:inherit;text-underline-offset:3px}a:focus-visible,input:focus-visible{outline:3px solid var(--paper);outline-offset:3px}
.bill{background:var(--paper);color:var(--ink);padding:32px 28px 48px;transform:rotate(1.2deg);box-shadow:14px 16px 0 var(--deep);font-size:15px}
.bill h2{font-size:28px;margin:0}.bill table{width:100%;border-collapse:collapse;margin:20px 0 12px}
.bill td,.bill th{padding:5px 0;text-align:right;white-space:nowrap;font-weight:400}.bill td:first-child,.bill th:first-child{text-align:left;white-space:normal}
.bill th{color:var(--soft);border-bottom:2px dashed var(--ink)}.bill tfoot td{border-top:2px dashed var(--ink);font-weight:800;font-size:19px;padding-top:12px}
.bill small{color:var(--soft);font-size:14px;display:block}
form{margin-top:40px;padding-top:24px;border-top:2px solid var(--deep)}label{display:inline-block;margin:0 16px 12px 0}
input{display:block;width:9.5em;font-size:18px;padding:8px 10px;border:0;background:var(--paper);color:var(--ink)}output{font-size:40px;font-weight:850;display:block}
@media(max-width:860px){main{grid-template-columns:minmax(0,1fr);gap:40px;padding-top:24px}h1{margin-top:24px}.bill{transform:none;padding:24px 16px 32px;font-size:13px;box-shadow:8px 10px 0 var(--deep)}}
"""


def build(r):
    p, cur = r["price"], r["price"]["currency"]
    t = time.localtime(r["taken"])
    day = time.strftime("%B ", t) + "%d, %d" % (t.tm_mday, t.tm_year)
    top, rest = r["tenants"][:12], r["tenants"][12:]
    rows = [(x["name"], x["held"], x["away"], x["rent"]) for x in top]
    if rest:
        rows.append(("%d smaller tenants" % len(rest), sum(x["held"] for x in rest), sum(x["away"] for x in rest), sum(x["rent"] for x in rest)))
    lines = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (escape(n), bill.size(h), bill.size(a), money(m, cur)) for n, h, a, m in rows)
    n = sum(c for _, c, _ in r["copies"])
    who = ", ".join("%s %d" % (escape(name), c) for name, c, _ in r["copies"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ram-rent: what do your apps owe?</title>
<meta name="description" content="Every app pays rent for the RAM it holds. The real bill of one Mac, and one command for yours.">
<meta property="og:title" content="What do your apps owe for the RAM they hold?">
<meta property="og:description" content="The real bill of one Mac, and one command for yours.">
<meta property="og:type" content="website"><meta property="og:url" content="https://vanthienha199.github.io/ram-rent/">
<meta property="og:image" content="https://raw.githubusercontent.com/vanthienha199/ram-rent/main/assets/social-preview.png">
<meta property="og:image:width" content="1280"><meta property="og:image:height" content="640"><meta name="twitter:card" content="summary_large_image">
<style>{STYLE}</style></head><body><main>
<section><span class="name">ram-rent</span>
<h1>My apps owe {money(r["rent"], cur)} for the RAM they sit in.</h1>
<p>This is the real bill of one Mac, {escape(r["chip"])} with {r["ram"] / bill.GB:.0f} GB, at one moment on {day}. {n} copies of the Chromium browser engine were running: {who}.</p>
<p>What do yours owe? One command, nothing is sent anywhere:</p>
<code class="cmd">npx github:vanthienha199/ram-rent</code>
<p>Rent means what that much RAM costs in a shop: <a href="{escape(p["source"])}">{money(p["price"], cur)} for {p["gigabytes"]:.0f} GB</a>, {escape(p["what"])}, read on {p["date"]}. Once, not per month. <a href="https://github.com/vanthienha199/ram-rent">Code and method</a></p>
<form onsubmit="return false"><p>No terminal? Type what your task manager shows for an app.</p>
<label>Memory in MB<input id="mb" type="number" min="0" value="500"></label>
<label>Price of 1 GB<input id="each" type="number" min="0" step="0.01" value="{p["each"]:.2f}"></label>
<output id="owes" for="mb each"></output></form></section>
<section class="bill"><h2>RENT DUE</h2><small>{day}. 1 GB of RAM = {money(p["each"], cur)}</small>
<table><thead><tr><th>Tenant</th><th>In RAM</th><th>Stored</th><th>Rent</th></tr></thead><tbody>{lines}</tbody>
<tfoot><tr><td>TOTAL</td><td></td><td></td><td>{money(r["rent"], cur)}</td></tr></tfoot></table>
<small>Stored: {bill.size(r["away"])} that did not fit in RAM. No rent.</small></section>
</main><script>
const mb=document.getElementById("mb"),each=document.getElementById("each"),owes=document.getElementById("owes");
function show(){{const v=mb.value/1024*each.value;owes.textContent=Number.isFinite(v)?"$"+v.toFixed(2):"";}}
mb.oninput=each.oninput=show;show();
</script></body></html>
"""


def write(r):
    path = os.path.join(ROOT, "docs", "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(build(r))
    return path
