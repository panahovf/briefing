# Briefing

A morning briefing on the world economy and Canada: the day's main story, the news behind it, a Canada desk, a few
pieces worth reading, what's coming up, and the storylines being tracked from one day to the next.

Published at [panahovf.github.io/briefing](https://panahovf.github.io/briefing/), and one of the pages on
[Monitor](https://panahovf.github.io/monitor/), part of [Farhad Panahov's website](https://panahovf.github.io).

Each edition is compiled and written by Claude from the newsletters and research listed at the foot of it, and published
without review. It reports what those sources reported. It is not investment advice.

## How an edition gets here

Every weekday the briefing is written and mailed from its own Google account. The Apps Script that sends it also commits
the email's HTML to `tools/inbox/YYYY-MM-DD.html` through GitHub's API. That push starts
`.github/workflows/publish.yml`, which turns the email into an edition, rebuilds the site and publishes it. Nothing is on
a schedule and nothing runs on a laptop: the push is the trigger, so the page follows the email by a minute or two.

## What's here

- `tools/inbox/`: the emails as they were sent, one per day.
- `tools/convert.py`: turns an email into an edition. The email follows a fixed template, so each block is recognised by
  the style the template gives it and swapped for the page's class; every inline style left over is then dropped.
  Nothing is reworded and no link is lost. An email that already has an edition beside it is skipped.
- `tools/editions/`: one file per edition - the date, the headline from the subject line, and the body as the page shows
  it.
- `tools/build_pages.py`: wraps the newest four editions in the page, writes the newest as the site's front page and the
  rest under their own dates, and writes `site/brief.json`. Editions older than that are deleted from the site, from
  `tools/editions/` and from `tools/inbox/`.
- `site/`: the published pages.
  - `index.html`: the latest edition.
  - `YYYY-MM-DD/index.html`: the earlier editions kept in the archive.
  - `brief.json`: the headline and date the Monitor's front page shows on its briefing line.
  - `assets/monitor.css`: the look shared with the other Monitor pages. `assets/briefing.css`: this page's own.
- `tools/apps_script.gs`: the Apps Script that starts all of this, kept here as the copy of record. It lives in the
  briefing's Google account, sends the morning draft and then commits that same email to `tools/inbox/`. Setting it up
  is described at the top of the file: a fine-grained GitHub token with Contents write on this repository, kept in the
  script's properties.
- `.github/workflows/publish.yml`: converts, builds, commits and publishes on every push.

## Running it by hand

From this folder, with any new email dropped into `tools/inbox/`:

```bash
python3 tools/convert.py && python3 tools/build_pages.py
```

Commit and push; the workflow publishes. To look at it first, serve `site/` and open it
(`python3 -m http.server` from `site/`); its links to `/monitor/` work only online.
