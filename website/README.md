# Website files for namela.org

Source of the News & Updates section and the /news/ page. namela.org is hosted on cPanel, so these files are uploaded by hand; this folder is the master copy.

| File here | Upload to on namela.org (cPanel File Manager, public_html) |
| --- | --- |
| `assets/css/news.css` | `assets/css/news.css` |
| `assets/js/news.js` | `assets/js/news.js` |
| `news/index.html` | `news/index.html` (create the `news` folder) |
| `news/data.php` | `news/data.php` |
| `homepage-news-section.html` | Paste into `index.html`, on the line just above `<!-- ================= CONTACT ================= -->` |

The section reads `data/latest.json` from this repository, so news updates never need a new upload. Re-upload only when these files change.

`news/index.html` copies the site header and footer as they were on 9 December 2026. If the site's menu or footer changes, make the same change here.

## Why there is a `news/data.php`

namela.org sends a Content Security Policy that lets pages load data only from namela.org itself (plus a few named services). A browser on namela.org therefore cannot read the news straight from GitHub. `news/data.php` fetches the data from GitHub on the server, checks it, keeps the last good copy in `news/cache/`, and serves it from namela.org. `news.js` tries it first and falls back to GitHub, which works only if `https://raw.githubusercontent.com` is ever added to the policy's `connect-src`.
