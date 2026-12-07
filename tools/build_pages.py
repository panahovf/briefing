# Builds the briefing site from the edition bodies in tools/editions/.
#
# Each edition is one HTML fragment: the four <section class="group"> blocks,
# exactly as the morning email reads. This script wraps every fragment in the
# page, writes the newest one as the site's front page and the rest under their
# own dates, and writes brief.json for the Monitor's front page to read.
#
# Run it from the briefing folder:  python3 tools/build_pages.py

import io
import json
import os
import shutil

# ---------------------------------------------------------------
# Step 1. Read the editions that exist, newest first, and keep the newest four.
# Anything older is dropped: from this list, from the site, and from the folders,
# so neither the site nor the repository grows without end.
# ---------------------------------------------------------------
KEEP = 4

editions = []
for name in sorted(os.listdir("tools/editions"), reverse=True):
    if name.endswith(".json"):
        editions.append(json.load(io.open("tools/editions/" + name, encoding="utf-8")))

if not editions:
    raise SystemExit("No editions in tools/editions/ - run tools/convert.py first.")

dropped = editions[KEEP:]
editions = editions[:KEEP]

for old in dropped:
    for path in ["tools/editions/" + old["date"] + ".json", "tools/inbox/" + old["date"] + ".html"]:
        if os.path.exists(path):
            os.remove(path)
            print("dropped", path)

# ---------------------------------------------------------------
# Step 2. The shared parts of every page. {up} is "" on the front page and
# "../" on a dated page, so the stylesheets resolve from either depth.
# ---------------------------------------------------------------
head = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Morning Briefing · {shown} | Monitor</title>
<meta name="description" content="{headline}">
<link rel="canonical" href="https://panahovf.github.io/briefing/{canon}">
<meta property="og:type" content="article">
<meta property="og:url" content="https://panahovf.github.io/briefing/{canon}">
<meta property="og:title" content="Morning Briefing · {shown}">
<meta property="og:description" content="{headline}">
<meta name="twitter:card" content="summary">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600;8..60,700&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<!-- the portfolio's stylesheet, then the monitor's, then this page's -->
<link rel="stylesheet" href="https://panahovf.github.io/assets/css/style.css?v=5">
<link rel="stylesheet" href="{up}assets/monitor.css?v=1">
<link rel="stylesheet" href="{up}assets/briefing.css?v=1">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%232148cc'/><text x='50' y='71' text-anchor='middle' font-size='58' font-family='Georgia,serif' fill='%23ffffff'>F</text></svg>">
</head>
<body data-page="topic" data-topic="briefing">

<header class="topbar">
  <div class="wrap">
    <div class="brand">
      <span class="dot"></span><span class="first"><a href="/monitor/">Monitor</a></span><a class="last by" href="https://panahovf.github.io/index.html">by Farhad Panahov</a>
    </div>
  </div>
</header>

<section class="pagehead ed-head">
  <div class="wrap">
    <div class="inner">
    <a class="crumb" href="/monitor/">&larr; All topics</a>
    <p class="label">Morning Briefing</p>
    <h1>{headline}</h1>
    <p class="updated">{shown} &middot; {read}</p>
    </div>
  </div>
</section>

<nav class="rail">
  <div class="wrap">
    <div class="railrow">
{rail}
    </div>
  </div>
</nav>

<main class="wrap ed">

"""

foot = """

</main>

<footer class="footer" id="contact">
  <div class="wrap">
    <div class="row2">
      <div>
        <div class="name">Farhad Panahov</div>
        <div class="place">Economist &middot; Toronto, Canada</div>
      </div>
      <div class="social social--dark">
        <a href="https://www.linkedin.com/in/panahov/" rel="me noopener noreferrer" target="_blank"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9h4v12H3zM9 9h3.8v1.7h.05c.53-1 1.83-2.05 3.77-2.05 4.03 0 4.78 2.65 4.78 6.1V21h-4v-5.5c0-1.3-.02-3-1.83-3-1.83 0-2.11 1.43-2.11 2.9V21H9z"/></svg> LinkedIn</a>
        <a href="https://github.com/panahovf" rel="me noopener noreferrer" target="_blank"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 .5a12 12 0 0 0-3.79 23.4c.6.1.82-.26.82-.58v-2.2c-3.34.73-4.04-1.6-4.04-1.6-.55-1.4-1.34-1.77-1.34-1.77-1.09-.75.08-.73.08-.73 1.2.08 1.84 1.24 1.84 1.24 1.07 1.84 2.8 1.3 3.49 1 .1-.78.42-1.3.76-1.6-2.67-.3-5.47-1.34-5.47-5.96 0-1.32.47-2.39 1.24-3.23-.13-.3-.54-1.53.12-3.18 0 0 1.01-.33 3.3 1.23a11.5 11.5 0 0 1 6.01 0c2.29-1.56 3.3-1.23 3.3-1.23.66 1.65.25 2.88.12 3.18.77.84 1.23 1.91 1.23 3.23 0 4.63-2.8 5.65-5.48 5.95.43.37.81 1.1.81 2.22v3.29c0 .32.22.69.83.58A12 12 0 0 0 12 .5z"/></svg> GitHub</a>
        <a href="mailto:panahovf93@gmail.com"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 5.5A1.5 1.5 0 0 1 3.5 4h17A1.5 1.5 0 0 1 22 5.5v.3l-10 6-10-6zM2 8.1l9.47 5.68a1 1 0 0 0 1.06 0L22 8.1V18.5a1.5 1.5 0 0 1-1.5 1.5h-17A1.5 1.5 0 0 1 2 18.5z"/></svg> Email</a>
      </div>
    </div>
    <div class="footer-bottom">
      <p class="fine">&copy; 2026 Farhad Panahov. Views expressed here are my own.</p>
      <nav><a href="https://panahovf.github.io/index.html">Home</a><a href="https://panahovf.github.io/research.html">Research</a><a href="https://panahovf.github.io/cv.html">CV</a><a href="https://panahovf.github.io/econnobel/">EconNobel</a><a href="https://panahovf.github.io/monitor/">Monitor</a></nav>
    </div>
  </div>
</footer>

<script>
// Keep the rail in step with the scroll: the live group is the last one whose
// top has passed just under the rail.
const links = document.querySelectorAll(".rail a");
const groups = document.querySelectorAll(".group");

window.addEventListener("scroll", () => {
  let current = 0;
  for (let i = 0; i < groups.length; i++) {
    if (groups[i].getBoundingClientRect().top <= 72) current = i;
  }
  if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 2) {
    current = groups.length - 1;
  }
  for (let i = 0; i < links.length; i++) {
    links[i].classList.toggle("on", i === current);
  }
}, { passive: true });
</script>
</body>
</html>
"""

# ---------------------------------------------------------------
# Step 3. Clear out dated folders the list no longer names, so the site keeps
# only the editions above and old ones don't linger.
# ---------------------------------------------------------------
keep = []
for edition in editions:
    keep.append(edition["date"])

for name in sorted(os.listdir("site")):
    looks_like_a_date = len(name) == 10 and name[4] == "-" and name[7] == "-"
    if looks_like_a_date and name not in keep:
        shutil.rmtree(os.path.join("site", name))
        print("removed old edition:", name)

# ---------------------------------------------------------------
# Step 4. Write a page for every edition. The first in the list is the front
# page; the rest sit under their own date.
# ---------------------------------------------------------------
for position, edition in enumerate(editions):
    body = edition["body"].rstrip()

    # The archive lists every other edition, newest first. The newest edition
    # has no folder of its own: it is the site's front page, so it is linked as
    # the folder above.
    archive = ['  <section class="earlier">', "    <h2>Archive</h2>"]
    for place, other in enumerate(editions):
        if other["date"] == edition["date"]:
            continue
        if place == 0:
            link = "../"
        elif position == 0:
            link = other["date"] + "/"
        else:
            link = "../" + other["date"] + "/"
        archive.append(
            '    <a href="' + link + '"><span class="d2">' + other["short"]
            + '</span><span class="t2">' + other["headline"] + "</span></a>")
    archive.append("  </section>")

    if position == 0:
        folder = "site"
        up = ""
        canon = ""
    else:
        folder = os.path.join("site", edition["date"])
        up = "../"
        canon = edition["date"] + "/"
        if not os.path.isdir(folder):
            os.makedirs(folder)

    # Older editions were written before the rail was stored with them; they had
    # all four sections, so fall back to that.
    bar = edition.get("rail") or [
        {"id": "g-story", "label": "The Story"},
        {"id": "g-news", "label": "Latest News"},
        {"id": "g-worth", "label": "Worth Your Time"},
        {"id": "g-coming", "label": "Coming Up"},
    ]
    rail_links = []
    for place, step in enumerate(bar):
        live = ' class="on"' if place == 0 else ""
        rail_links.append('      <a href="#' + step["id"] + '"' + live + ">" + step["label"] + "</a>")

    page = head.format(shown=edition["shown"], headline=edition["headline"],
                       read=edition["read"], up=up, canon=canon,
                       rail="\n".join(rail_links))
    page = page + body + "\n\n" + "\n".join(archive) + foot

    io.open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(page)
    print("wrote", os.path.join(folder, "index.html"))

# ---------------------------------------------------------------
# Step 5. The small file the Monitor's front page reads for its briefing line.
# ---------------------------------------------------------------
latest = editions[0]
brief = {
    "headline": latest["headline"],
    "date": latest["short"],
    "read": latest["read"],
    "url": "/briefing/",
}
io.open("site/brief.json", "w", encoding="utf-8").write(json.dumps(brief, indent=2) + "\n")
print("wrote site/brief.json")
