#!/usr/bin/env python3
"""Build tools/index.html from tools/tools.json.

To add or edit a tool: change tools.json, then run
    python3 tools/build.py
from the repository root and commit both files.
"""
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "tools.json").read_text(encoding="utf-8"))
cats = data["categories"]
tools = data["tools"]

KIND = {
    "oss": ("Open source", "k-oss"),
    "data": ("Open data", "k-data"),
    "free": ("Free licence", "k-free"),
    "strx": ("STR-X experiment", "k-strx"),
}


def e(s):
    return html.escape(s or "", quote=True)


def link(href, label, cls):
    ext = '' if not href.startswith("http") else ' target="_blank" rel="noopener"'
    return f'<a class="{cls}" href="{e(href)}"{ext}>{e(label)}</a>'


def card(t):
    kind_label, kind_cls = KIND[t["kind"]]
    tags = " ".join(t["tags"])
    chips = "".join(f'<span class="tag">{e(cats[c])}</span>' for c in t["tags"])
    links = []
    if t.get("app"):
        links.append(link(t["app"], t.get("appLabel", "Launch"), "tl tl-app"))
    if t.get("site"):
        links.append(link(t["site"], t.get("siteLabel", "Website"), "tl"))
    if t.get("repo"):
        links.append(link(t["repo"], "GitHub", "tl"))
    extra = ""
    if t.get("note"):
        extra += f'<p class="tnote">{e(t["note"])}</p>'
    if t.get("cite"):
        extra += f'<p class="tcite">Cite: {e(t["cite"])}</p>'
    search = e(" ".join([t["name"], t["what"], t["teach"], t["platform"], t["license"]]).lower())
    return f"""   <article class="tool" data-tags="{tags}" data-search="{search}">
    <div class="tool-head"><h3>{e(t["name"])}</h3><span class="kind {kind_cls}">{kind_label}</span></div>
    <p class="tool-what">{e(t["what"])}</p>
    <p class="tool-teach"><b>Use it for</b> {e(t["teach"])}</p>
    <dl class="tool-meta"><dt>Licence</dt><dd>{e(t["license"])}</dd><dt>Runs on</dt><dd>{e(t["platform"])}</dd></dl>
    {extra}<div class="tags">{chips}</div>
    <div class="tool-links">{"".join(links)}</div>
   </article>"""


def webapp_row(t):
    ext = ' target="_blank" rel="noopener"' if t["app"].startswith("http") else ""
    return f"""   <li><a href="{e(t["app"])}"{ext}><b>{e(t["name"])}</b><span>{e(t["what"])}</span><i>{e(t.get("appLabel", "Launch"))} &rarr;</i></a></li>"""


webapps = [t for t in tools if t.get("app")]
featured = [t for t in tools if t.get("featured")]
filters = "".join(
    f'<button type="button" class="chip" data-filter="{k}" aria-pressed="false">{e(v)}</button>'
    for k, v in cats.items()
)

page = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Open Anatomy Tools | STR-X Labs</title>
<meta name="description" content="A curated, licence-checked library of open-source medical and neuroanatomy software, web apps and cerebrovascular datasets for medical educators and researchers. Curated by STR-X Labs, Mayo Clinic Jacksonville.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@200;300;400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../style.css">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#050b1f">
</head><body>
<a class="skip" href="#top">Skip to content</a>
<header class="nav">
 <a class="logo" href="../index.html">STR<span>-X</span> LABS</a>
 <nav id="site-menu">
  <a href="../index.html#mission">Mission</a>
  <a href="../index.html#astral">ASTRAL</a>
  <a href="../index.html#sites">Global sites</a>
  <a href="../index.html#team">Leadership</a>
  <a href="../index.html#board">Board</a>
  <a href="../index.html#learn">Fellowship</a>
  <a href="../conference/">Conference Platform</a>
  <a href="./" aria-current="page">Open Tools</a>
  <a href="../index.html#social">Social</a>
 </nav>
 <button type="button" class="menu-toggle" aria-controls="site-menu" aria-expanded="false" aria-label="Open menu"><span aria-hidden="true"></span></button>
</header>

<section id="top" class="hero full tools-hero" style="--img:url(../assets/globe.jpg)">
 <div class="shade"></div>
 <div class="inner">
  <p class="kicker">Open resources · eXperimental education</p>
  <h1 class="page-title">Open Anatomy Tools</h1>
  <p class="sub">Neuroanatomy · cerebrovascular · 3D · AI</p>
  <p class="lead">A curated library of free and open-source software, web apps and datasets for teaching and researching medical anatomy, with a focus on the brain and its blood supply. Every entry links to its source, and every licence was checked against the project itself.</p>
  <p class="credit">Curated by STR-X Labs · {len(tools)} tools · {len(webapps)} run in a browser · licences checked {e(data["checked"])}</p>
  <a class="btn" href="#webapps">Launch a web app</a>
  <a class="btn ghost" href="#library">Browse the library</a>
 </div>
 <a class="scroll" href="#webapps">Scroll</a>
</section>

{"".join(f"""<section id="featured" class="band feature-band">
 <div class="inner">
  <p class="kicker">New from STR-X · v0.1</p>
  <h2 class="feature-title">{e(t["name"])}</h2>
  <p class="lead">{e(t["what"])}</p>
  <a class="btn" href="{e(t["app"])}">Open the app</a>
 </div>
</section>
""" for t in featured)}
<section id="webapps" class="band">
 <div class="inner">
  <p class="kicker">No install</p>
  <h2>Web apps</h2>
  <p class="lead">These run in an ordinary browser. Use only de-identified or public images; none of these is for clinical diagnosis.</p>
  <ul class="applist">
{chr(10).join(webapp_row(t) for t in webapps)}
  </ul>
 </div>
</section>

<section id="library" class="band dark">
 <div class="inner wide">
  <p class="kicker">The library</p>
  <h2>All tools</h2>
  <div class="tool-controls">
   <label class="tsearch"><span class="sr">Search tools</span><input id="tool-search" type="search" placeholder="Search: aneurysm, tractography, DICOM, Python…" autocomplete="off"></label>
   <div class="row" role="group" aria-label="Filter by category"><button type="button" class="chip" data-filter="all" aria-pressed="true">All</button>{filters}</div>
   <p class="tcount" id="tool-count" aria-live="polite">{len(tools)} tools</p>
  </div>
  <div class="tools-grid" id="tools-grid">
{chr(10).join(card(t) for t in tools)}
  </div>
  <p class="tempty" id="tool-empty" hidden>No tools match. Clear the search or choose All.</p>
 </div>
</section>

<section id="contribute" class="band">
 <div class="inner narrow">
  <p class="kicker">Use and contribute</p>
  <h2>Using this list</h2>
  <ol class="steps">
   <li><b>Education and research only</b><p>These tools are listed for teaching and research. None is endorsed by Mayo Clinic, and none should be used for clinical diagnosis or treatment decisions.</p></li>
   <li><b>Check the licence</b><p>“Open source” here means an OSI-style licence on the code. Some projects add their own terms for models, data or hosted services (for example, non-commercial model weights). Read the project's own terms before building on it.</p></li>
   <li><b>De-identified data only</b><p>Upload only public or properly de-identified images to any hosted web app.</p></li>
   <li><b>Suggest a tool</b><p>Know an open tool for anatomy or cerebrovascular teaching that belongs here? Email us with a link to its source code and licence.</p></li>
  </ol>
  <a class="btn" href="mailto:strxlabs@gmail.com?subject=Open%20Anatomy%20Tools%20suggestion">Suggest a tool</a>
 </div>
</section>

<footer><span>STR-X LABS · Mayo Clinic, Jacksonville, Florida</span><span>Not an official Mayo Clinic page</span></footer>

<script src="../main.js"></script>
<script src="tools.js"></script>
</body></html>
"""

(HERE / "index.html").write_text(page, encoding="utf-8")
print(f"wrote tools/index.html: {len(tools)} tools, {len(webapps)} web apps")
