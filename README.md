# Briefing

A morning briefing on the world economy and Canada: the day's main story, the news behind it, a Canada desk, a few
pieces worth reading, what's coming up, and the storylines being tracked from one day to the next.

Published at [panahovf.github.io/briefing](https://panahovf.github.io/briefing/), and one of the pages on
[Monitor](https://panahovf.github.io/monitor/), part of [Farhad Panahov's website](https://panahovf.github.io).

Each edition is compiled and written by Claude from the newsletters and research listed at the foot of it, and published
without review. It reports what those sources reported. It is not investment advice.

## What's here

- `tools/editions/`: one file per edition, named by its date, holding that morning's four sections as HTML.
- `tools/build_pages.py`: wraps every edition in the page, writes the newest as the site's front page and the rest under
  their own dates, and writes `site/brief.json`. The list of editions it carries is at the top of the file; an edition
  dropped from that list is deleted from the site on the next run.
- `site/`: the published pages.
  - `index.html`: the latest edition.
  - `YYYY-MM-DD/index.html`: the earlier editions kept in the archive (three or four days).
  - `brief.json`: the headline and date the Monitor's front page shows on its briefing line.
  - `assets/monitor.css`: the look shared with the other Monitor pages. `assets/briefing.css`: this page's own.
- `.github/workflows/publish.yml`: publishes `site/` on every push.

## Posting an edition

Add the edition's HTML to `tools/editions/`, put it at the top of the list in `tools/build_pages.py`, drop the oldest,
then from this folder:

```bash
python3 tools/build_pages.py
```

Commit and push; the workflow publishes. To look at it first, serve `site/` and open it
(`python3 -m http.server` from `site/`); its links to `/monitor/` work only online.
