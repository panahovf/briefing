# Turns a morning briefing email into an edition the site can publish.
#
# In:  tools/inbox/YYYY-MM-DD.html  - the email's HTML body, exactly as it was sent
# Out: tools/editions/YYYY-MM-DD.json - the same words, with the page's classes
#                                       instead of the email's inline styles
#
# The email follows a fixed template, so the work is recognising each block by the
# style the template gives it, swapping in a class, and then stripping every
# inline style that is left. Nothing is reworded and no link is dropped.
#
# Run it from the briefing folder:  python3 tools/convert.py

import io
import json
import os
import re
import html as htmllib
import urllib.parse

# ---------------------------------------------------------------
# Step 1. Find the emails that have no edition yet.
# ---------------------------------------------------------------
# Git doesn't keep an empty folder, so either of these can be missing in a fresh
# checkout or after the last email has been pruned.
for folder in ["tools/inbox", "tools/editions"]:
    if not os.path.isdir(folder):
        os.makedirs(folder)

waiting = []
for name in sorted(os.listdir("tools/inbox")):
    if not name.endswith(".html"):
        continue
    date = name[:-5]
    if not os.path.exists("tools/editions/" + date + ".json"):
        waiting.append(date)

if not waiting:
    print("Nothing new to convert.")

# ---------------------------------------------------------------
# Step 2. Convert each one.
# ---------------------------------------------------------------
for date in waiting:
    raw = io.open("tools/inbox/" + date + ".html", encoding="utf-8").read()
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")

    # --- the masthead line: "Morning Briefing · Friday, December 4, 2026 · 5-min read"
    masthead = re.search(r"Morning Briefing\s*&middot;|Morning Briefing\s*·", raw)
    line = re.search(r">\s*Morning Briefing[^<]*<", raw).group(0)
    parts = re.split(r"\s*·\s*", line.strip("><").strip())
    shown = parts[1].strip()
    read = parts[2].strip() if len(parts) > 2 else "5-min read"

    # "Friday, December 4, 2026" -> "Friday, 4 December", for the archive and the tile
    bits = re.match(r"(\w+),\s*(\w+)\s+(\d+),\s*(\d+)", shown)
    short = bits.group(1) + ", " + bits.group(3) + " " + bits.group(2)

    # --- links: Gmail wraps every href in a redirect, so unwrap it, and open in a new tab
    def plain_link(match):
        url = match.group(1)
        if "google.com/url?" in url:
            query = urllib.parse.urlparse(url.replace("&amp;", "&")).query
            url = urllib.parse.parse_qs(query).get("q", [url])[0]
        return '<a href="' + url + '" target="_blank" rel="noopener">'

    body = re.sub(r'<a href="([^"]+)"[^>]*>', plain_link, raw)

    # --- the blocks the template gives a style, each swapped for its class
    body = re.sub(r'<div style="border-left:4px solid #b3261e[^"]*">', '<div class="story">', body)
    body = re.sub(r'<div style="border:1px solid #e3e6ea[^"]*">', '<div class="piece">', body)
    body = re.sub(r'<p style="margin:0 0 8px;font-size:19px[^"]*"><b>(.*?)</b></p>', r'<p class="hl">\1</p>', body)
    body = re.sub(r'<p style="margin:0;font-size:13px;color:#666[^"]*">', '<p class="srcs">', body)
    body = re.sub(r'<span style="font-size:13px;color:#888[^"]*">', '<span class="meta">', body)
    body = re.sub(r'<p style="[^"]*text-transform:uppercase[^"]*">(Today|This week[^<]*)</p>', r'<p class="when">\1</p>', body)
    body = re.sub(r'<p style="margin:0;font-size:12px;color:#888[^"]*">', '<p class="sources">', body)

    # the title of a Worth Your Time piece is a link the template paints dark
    body = body.replace('<b><a href=', '<b><a class="t" href=')
    body = re.sub(r'<b><a class="t" ([^>]*)>(.*?)</a></b>', r'<a class="t" \1>\2</a>', body)

    # --- the two kinds of table, told apart by the heading above them
    pieces = re.split(r'(<h3[^>]*>[^<]*</h3>)', body)
    heading_now = ""
    for i, piece in enumerate(pieces):
        if piece.startswith("<h3"):
            heading_now = re.sub(r"<[^>]+>", "", piece).strip()
            continue
        if heading_now == "Coming Up":
            pieces[i] = re.sub(r"<table[^>]*>", '<table class="cal">', piece)
            pieces[i] = re.sub(r"<td([^>]*)><b>([^<]*)</b></td>", r"<td>\2</td>", pieces[i])
        elif heading_now == "Storylines":
            piece = re.sub(r"<table[^>]*>", '<table class="lines">', piece)
            piece = piece.replace('<td style="padding:5px 8px 5px 0;width:22px;color:#b3261e;vertical-align:top"><b>▲</b></td>', '<td class="up">▲</td>')
            piece = piece.replace('<td style="padding:5px 8px 5px 0;width:22px;color:#b3261e;vertical-align:top"><b>▼</b></td>', '<td class="down">▼</td>')
            piece = re.sub(r'<td style="padding:5px 8px 5px 0;color:#999[^"]*"><b>●</b></td>', '<td class="flat">●</td>', piece)
            pieces[i] = piece
    body = "".join(pieces)

    # --- every inline style that is left can go: the page's stylesheet does that work
    body = re.sub(r'\s*style="[^"]*"', "", body)
    body = re.sub(r"\s*(cellpadding|cellspacing|role)=\"[^\"]*\"", "", body)
    body = re.sub(r"<hr[^>]*>", "<hr>", body)

    # --- Latest News: a bold headline and the paragraph under it make one item
    body = re.sub(r"<p><b>(\d+\.\s[^<]*)</b></p>\n<p>(.*?)</p>",
                  r'<div class="item">\n    <p>\1</p>\n    <p>\2</p>\n  </div>', body, flags=re.S)

    # ---------------------------------------------------------------
    # Step 3. Cut the email at its headings and rebuild it as the page's
    # four groups: the story, the news, the reading, and what is ahead.
    # ---------------------------------------------------------------
    chunks = re.split(r"<h3[^>]*>([^<]*)</h3>", body)
    sections = {}
    order = []
    for i in range(1, len(chunks), 2):
        name = chunks[i].strip()
        sections[name] = chunks[i + 1]
        order.append(name)

    # If the email no longer carries the template's headings there is nothing to
    # rebuild, so say so plainly rather than falling over further down.
    if "The Story" not in sections:
        raise SystemExit("Refusing to publish " + date + ": the email has no section headings"
                         " the page knows (found: " + (", ".join(order) if order else "none") + ")."
                         "\nThe email in tools/inbox/" + date + ".html probably no longer follows"
                         " the template tools/convert.py expects.")

    # whatever follows the final <hr> is the sources line; it belongs at the foot
    last = sections[order[-1]]
    if "<hr>" in last:
        sections[order[-1]], tail = last.split("<hr>", 1)
    else:
        tail = ""
    tail = tail.replace("</div>", "").strip()

    # The page's groups. A section the briefing left out that day simply isn't
    # there, so its group and its place on the rail are left out with it. The
    # Story is the one section the briefing always writes.
    plan = [
        ("g-story", ["The Story"]),
        ("g-news", ["Latest News", "Canada Desk"]),
        ("g-worth", ["Worth Your Time", "Also Worth Knowing"]),
        ("g-coming", ["Coming Up", "Storylines"]),
    ]

    blocks = []
    rail = []
    for gid, names in plan:
        here = []
        for name in names:
            if name in sections:
                here.append(name)
        if not here:
            continue

        out = ['<section class="group" id="' + gid + '">']
        if gid == "g-coming":
            out.append('  <div class="forward">')
        for name in here:
            klass = ' class="lead"' if gid == "g-story" else ""
            out.append("  <h2" + klass + ">" + name + "</h2>")
            out.append(sections[name].strip())
        if gid == "g-coming":
            out.append("  </div>")
        out.append("</section>")

        blocks.append("\n".join(out))
        rail.append({"id": gid, "label": here[0]})

    # The sources line and the note on how the edition is made sit under
    # everything, whatever is above them.
    colophon = "\n".join([
        '<section class="colophon">',
        "  <hr>",
        "  " + tail,
        '  <p class="sources"><b>How this is made.</b> Each edition is compiled and written by Claude'
        ' from the sources listed above, and published without my review. It reports what those sources'
        ' reported; it is not my own analysis, and it is not investment advice.</p>',
        "</section>",
    ])

    page_body = "\n\n".join(blocks + [colophon])

    # ---------------------------------------------------------------
    # Step 5. Check it before it goes anywhere. The email follows a fixed
    # template; if that template ever changes, the conversion could come out
    # wrong while still looking like HTML. Rather than publish something odd,
    # stop here: the run fails, GitHub emails, and the site keeps the edition
    # it already has.
    # ---------------------------------------------------------------
    # the page's headline is the email's subject line, which the Apps Script writes
    # in as a comment; fall back to the story's own headline if it isn't there
    subject = re.search(r"<!--\s*subject:\s*(.*?)\s*-->", raw)
    if subject:
        headline = subject.group(1)
    else:
        found = re.search(r'<p class="hl">(.*?)</p>', page_body, flags=re.S)
        headline = found.group(1) if found else ""
    headline = htmllib.unescape(re.sub(r"<[^>]+>", "", headline)).strip()

    links = len(re.findall(r'<a [^>]*href="http', page_body))
    complaints = []
    if '<p class="hl">' not in page_body:
        complaints.append("no headline in The Story")
    if not headline:
        complaints.append("no headline from the subject line")
    if links < 3:
        complaints.append("only " + str(links) + " links, which is too few for an edition")
    if "style=" in page_body:
        complaints.append("the email's own styling is still in it")
    if 'id="g-story"' not in page_body:
        complaints.append("no story section")
    if "<hr>" not in page_body:
        complaints.append("no sources line")
    if '<h3' in page_body or 'class="group"' not in page_body:
        complaints.append("the sections did not come apart as expected")

    if complaints:
        raise SystemExit("Refusing to publish " + date + ": " + "; ".join(complaints)
                         + ".\nThe email in tools/inbox/" + date + ".html probably no longer"
                         " follows the template tools/convert.py expects.")

    # ---------------------------------------------------------------
    # Step 6. Save it, with the few facts the page and the tile need.
    # ---------------------------------------------------------------
    edition = {
        "date": date,
        "shown": htmllib.unescape(shown),
        "short": htmllib.unescape(short),
        "headline": headline,
        "read": read,
        "rail": rail,
        "body": page_body,
    }
    io.open("tools/editions/" + date + ".json", "w", encoding="utf-8").write(
        json.dumps(edition, indent=2, ensure_ascii=False) + "\n")

    print("converted " + date + ": " + str(links) + " links, "
          + str(len(rail)) + " sections, headline: " + headline[:55])
