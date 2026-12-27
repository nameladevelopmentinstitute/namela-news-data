# Namela News & Updates data

Verified, summarised news for the **News & Updates** section on [namela.org](https://namela.org/) and the news page at [namela.org/news/](https://namela.org/news/). A free service of Namela Development Institute, a registered South African non-profit (NPO 262-335).

Namela selects and summarises news from other publishers. Readers should check the original source for full details, and confirm requirements and deadlines before they apply.

## Public data

The website and any future Namela platform read these files directly:

| File | Contents |
| --- | --- |
| `https://raw.githubusercontent.com/nameladevelopmentinstitute/namela-news-data/main/data/latest.json` | Current news, newest first |
| `https://raw.githubusercontent.com/nameladevelopmentinstitute/namela-news-data/main/data/archive/index.json` | Archive months and item counts |
| `https://raw.githubusercontent.com/nameladevelopmentinstitute/namela-news-data/main/data/archive/YYYY-MM.json` | Every item published in that month, including corrected and withdrawn records |

To show one category on another site, filter `latest.json` by `categories` (for example `bursaries` for study.namela.org). Category IDs: `ngo`, `education`, `youth`, `bursaries`, `funding`, `careers`, `digital`.

## How it updates

1. **06:17 SAST daily:** the "Collect news candidates" GitHub Action reads the RSS feeds in `data/sources.json` and saves recent, relevant headlines to `data/candidates.json`. Feed health goes to `data/feed-status.json`. It publishes nothing.
2. **Mondays, 07:34 SAST:** the scheduled Claude task "Namela weekly website update" publishes the week's news as part of its run. It follows [`NEWS-RESEARCH.md`](NEWS-RESEARCH.md): checks each original article, writes original summaries, re-checks current items, updates the archive, validates and pushes.
3. **On every push:** the "Validate news data" Action runs `tools/validate.py` again. If it fails, GitHub emails the account owner.
4. **Website:** loads `latest.json`, keeps the last good copy in the visitor's browser, and shows a notice if the data is more than 8 days old.

Every change is a Git commit, so the history of the repository is the audit trail. `data/runs.json` records each curator run.

## Common tasks

**Run now.** Ask Claude: "Publish the Namela news now, following NEWS-RESEARCH.md, force." To add one urgent article, give Claude the link and ask it to add it under `NEWS-RESEARCH.md`.

**Add a source.** Add an entry to `data/sources.json` with a new lowercase `id`, the organisation's name and website, `type`, `tier` (1 official, 2 established newsroom, 3 specialist), `method` (`rss` with a `feed` URL, or `page`), `geo`, `categories` and `"status": "active"`. Run `python3 tools/validate.py`, then commit. Setting `"status": "inactive"` pauses a source without deleting it.

**Add a category.** Add it to `CATEGORIES` in `tools/validate.py` and `KEYWORDS` in `tools/collect.py`, to the table in `NEWS-RESEARCH.md`, and to the `CATS` list in the website's `news.js`.

**Correct or remove an item.** Email admin@namela.org or ask Claude. Corrections set `status` to `corrected` with a one-line note. Removals set `status` to `withdrawn`; withdrawn items are never shown. Legal or privacy removals also replace the archived summary (see `NEWS-RESEARCH.md`, section 9).

**Recover from a bad update.** The website only ever sees what is on `main`. Revert the bad commit (`git revert <sha>`, never a force-push) and run the validator. Each visitor's browser also keeps the last good copy.

**Pause everything.** Disable the "Collect news candidates" workflow in the Actions tab, and remove the news section from the "Namela weekly website update" scheduled task in Claude. The website keeps showing the last published data, with a freshness notice after 8 days.

## Costs

R0 a month. GitHub Actions minutes for a public repository are free, the data is served free by GitHub, and the curator runs within the existing Claude subscription. No paid news API, database or hosting is used.
