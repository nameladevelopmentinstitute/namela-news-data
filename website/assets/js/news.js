/* Namela News & Updates
   Reads verified news from the public data repository and renders it in
   <div data-news="home"> (homepage section) or <div data-news="page"> (/news/).
   Data text is always inserted as plain text, never as HTML, and only https
   links are used. The last good copy is kept in the visitor's browser so the
   section still works if the data cannot be downloaded. */
(function () {
  'use strict';

  // Same-site relay first (namela.org's security policy blocks other hosts),
  // then GitHub directly for any site whose policy allows it.
  var SOURCES = [
    function (f) { return '/news/data.php?f=' + f; },
    function (f) { return 'https://raw.githubusercontent.com/nameladevelopmentinstitute/namela-news-data/main/data/' + f; }
  ];
  var CACHE_KEY = 'namelaNews.latest.v1';
  var STALE_HOURS = 96;
  var PAGE_SIZE = 12;
  var SHOWN = { active: true, corrected: true };
  var CATS = [
    { id: 'education', label: 'Education', tag: 'tag-gold' },
    { id: 'youth', label: 'Children, Youth & Learners', tag: 'tag-terra' },
    { id: 'bursaries', label: 'Bursaries & Scholarships', tag: 'tag-olive' },
    { id: 'careers', label: 'Careers & Skills', tag: 'tag-gold' },
    { id: 'ngo', label: 'NGO & Community Development', tag: 'tag-terra' },
    { id: 'funding', label: 'Funding & Grants', tag: 'tag-olive' },
    { id: 'digital', label: 'Digital Inclusion & Technology', tag: 'tag-gold' }
  ];
  var GEO = { 'ZA': 'South Africa', 'ZA-FS': 'Free State', 'SADC': 'Southern Africa (SADC)', 'Africa': 'Africa', 'International': 'International' };
  var NOTICE = 'Namela selects and summarises news from other publishers. Check the original source for full details, and confirm requirements and deadlines before you apply.';

  function catById(id) {
    for (var i = 0; i < CATS.length; i++) { if (CATS[i].id === id) return CATS[i]; }
    return null;
  }

  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== null && attrs[k] !== undefined) {
          if (k === 'className') n.className = attrs[k];
          else n.setAttribute(k, attrs[k]);
        }
      }
    }
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }

  function safeUrl(u) {
    return typeof u === 'string' && /^https:\/\/[^\s<>"]+$/.test(u) ? u : null;
  }

  function parseDay(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || '');
    return m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 10)) : null;
  }

  function fmtDay(s) {
    var d = parseDay(s);
    if (!d) return '';
    try {
      return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Africa/Johannesburg' });
    } catch (e) { return s; }
  }

  function fmtStamp(s) {
    var d = new Date(s);
    if (isNaN(d.getTime())) return '';
    try {
      return d.toLocaleString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Africa/Johannesburg' }).replace(' at ', ', ');
    } catch (e) { return s; }
  }

  function getData(f) {
    var i = 0;
    function next() {
      var url = SOURCES[i++](f);
      return fetchJSON(url).catch(function (e) { if (i < SOURCES.length) return next(); throw e; });
    }
    return next();
  }

  function fetchJSON(url) {
    return new Promise(function (resolve, reject) {
      var done = false;
      var timer = setTimeout(function () { if (!done) { done = true; reject(new Error('timeout')); } }, 10000);
      fetch(url, { cache: 'no-cache', credentials: 'omit' })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(function (j) { if (!done) { done = true; clearTimeout(timer); resolve(j); } })
        .catch(function (e) { if (!done) { done = true; clearTimeout(timer); reject(e); } });
    });
  }

  function validLatest(d) {
    return d && d.schema === 1 && typeof d.updated === 'string' && Array.isArray(d.items) && d.items.length > 0;
  }

  function readCache() {
    try { var d = JSON.parse(window.localStorage.getItem(CACHE_KEY)); return validLatest(d) ? d : null; } catch (e) { return null; }
  }

  function writeCache(d) {
    try { window.localStorage.setItem(CACHE_KEY, JSON.stringify(d)); } catch (e) { /* storage unavailable */ }
  }

  function loadLatest() {
    return getData('latest.json').then(function (d) {
      if (!validLatest(d)) throw new Error('invalid data');
      writeCache(d);
      return d;
    }).catch(function () {
      var c = readCache();
      if (c) return c;
      throw new Error('no news available');
    });
  }

  function visible(items) {
    var out = [];
    for (var i = 0; i < (items || []).length; i++) {
      var it = items[i];
      if (it && SHOWN[it.status] && typeof it.headline === 'string' && safeUrl(it.url)) out.push(it);
    }
    return out;
  }

  function inCat(it, id) {
    return Array.isArray(it.categories) ? it.categories.indexOf(id) !== -1 : it.category === id;
  }

  function isStale(updated) {
    var t = new Date(updated).getTime();
    return !isNaN(t) && (Date.now() - t) > STALE_HOURS * 3600 * 1000;
  }

  function card(it, compact) {
    var c = catById(it.category) || CATS[0];
    var a = el('article', { className: 'card news-card' });
    a.appendChild(el('span', { className: 'card-tag ' + c.tag }, c.label));
    var h = el('h3');
    h.appendChild(el('a', { href: safeUrl(it.url), target: '_blank', rel: 'noopener' }, it.headline));
    a.appendChild(h);
    var meta = el('p', { className: 'news-meta' }, (it.publisher || '') + (it.published ? ' · ' + fmtDay(it.published) : ''));
    if (it.status === 'corrected') meta.appendChild(el('span', { className: 'news-flag', title: it.correction || '' }, 'Corrected'));
    a.appendChild(meta);
    a.appendChild(el('p', null, it.summary || ''));
    if (it.status === 'corrected' && it.correction) a.appendChild(el('p', { className: 'news-meta' }, 'Correction: ' + it.correction));
    if (it.deadline) a.appendChild(el('p', { className: 'news-meta' }, 'Deadline stated by the publisher: ' + fmtDay(it.deadline) + '. Confirm it on the original page.'));
    if (it.action && !compact) {
      var act = el('p', { className: 'news-action' });
      act.appendChild(el('strong', null, 'What you can do: '));
      act.appendChild(document.createTextNode(it.action));
      a.appendChild(act);
    }
    var links = el('div', { className: 'news-links' });
    links.appendChild(el('a', { className: 'card-link', href: safeUrl(it.url), target: '_blank', rel: 'noopener' }, 'Read the original at ' + (it.publisher || 'the source') + ' ↗'));
    if (it.radar && /^[a-z0-9-]+$/.test(it.radar)) {
      links.appendChild(el('a', { className: 'card-link news-radar', href: 'https://opportunities.namela.org/o/' + it.radar + '/' }, 'See this opportunity on the Radar'));
    }
    a.appendChild(links);
    return a;
  }

  function staleNote(updated) {
    return el('p', { className: 'news-stale', role: 'status' }, 'These updates were last refreshed on ' + fmtStamp(updated) + '. Newer news may be missing while we check our sources.');
  }

  /* ---------- Homepage section ---------- */
  function renderHome(root, data) {
    var items = visible(data.items);
    var cats = CATS.filter(function (c) { return items.some(function (it) { return inCat(it, c.id); }); });
    var section = root.closest('section');
    if (!cats.length) { if (section) section.hidden = true; return; }
    root.textContent = '';
    if (isStale(data.updated)) root.appendChild(staleNote(data.updated));

    var list = el('div', { className: 'news-tabs', role: 'tablist', 'aria-label': 'News categories' });
    var panel = el('div', { className: 'news-grid', role: 'tabpanel', id: 'news-panel', tabindex: '0' });
    var more = el('a', { className: 'btn btn-ghost', href: '/news/' }, 'View all news');
    var tabs = [];

    function select(i, focus) {
      tabs.forEach(function (t, j) {
        t.setAttribute('aria-selected', i === j ? 'true' : 'false');
        t.tabIndex = i === j ? 0 : -1;
      });
      var c = cats[i];
      panel.setAttribute('aria-labelledby', tabs[i].id);
      panel.textContent = '';
      items.filter(function (it) { return inCat(it, c.id); }).slice(0, 2).forEach(function (it) { panel.appendChild(card(it, true)); });
      more.setAttribute('href', '/news/?cat=' + c.id);
      if (focus) { tabs[i].focus(); tabs[i].scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
    }

    cats.forEach(function (c, i) {
      var t = el('button', { type: 'button', className: 'news-tab', role: 'tab', id: 'news-tab-' + c.id, 'aria-controls': 'news-panel' }, c.label);
      t.addEventListener('click', function () { select(i, false); });
      t.addEventListener('keydown', function (e) {
        var k = e.key, n = null;
        if (k === 'ArrowRight') n = (i + 1) % cats.length;
        else if (k === 'ArrowLeft') n = (i - 1 + cats.length) % cats.length;
        else if (k === 'Home') n = 0;
        else if (k === 'End') n = cats.length - 1;
        if (n !== null) { e.preventDefault(); select(n, true); }
      });
      tabs.push(t);
      list.appendChild(t);
    });
    root.appendChild(list);
    root.appendChild(panel);

    var foot = el('div', { className: 'news-foot' });
    foot.appendChild(el('p', { className: 'news-updated' }, 'Last updated ' + fmtStamp(data.updated)));
    foot.appendChild(more);
    root.appendChild(foot);
    root.appendChild(el('p', { className: 'news-notice' }, NOTICE));
    select(0, false);
  }

  /* ---------- News page ---------- */
  function renderPage(root, data) {
    var params = new URLSearchParams(window.location.search);
    var latest = visible(data.items);
    var archive = {};
    var shown = PAGE_SIZE;
    var state = {
      cat: catById(params.get('cat')) ? params.get('cat') : '',
      q: (params.get('q') || '').slice(0, 80),
      geo: '', source: '', period: 'latest'
    };
    root.textContent = '';
    if (isStale(data.updated)) root.appendChild(staleNote(data.updated));

    var form = el('form', { className: 'news-filters', role: 'search', 'aria-label': 'Filter news' });
    form.addEventListener('submit', function (e) { e.preventDefault(); });

    function field(label, control) {
      var w = el('div');
      w.appendChild(el('label', { for: control.id }, label));
      w.appendChild(control);
      form.appendChild(w);
      return control;
    }
    function select(id, options, value) {
      var s = el('select', { id: id });
      options.forEach(function (o) {
        var op = el('option', { value: o[0] }, o[1]);
        if (o[0] === value) op.selected = true;
        s.appendChild(op);
      });
      return s;
    }

    var q = field('Search', el('input', { id: 'news-q', type: 'search', placeholder: 'For example NSFAS, matric, SETA', autocomplete: 'off', value: state.q }));
    var cat = field('Category', select('news-cat', [['', 'All categories']].concat(CATS.map(function (c) { return [c.id, c.label]; })), state.cat));
    var geo = field('Area', select('news-geo', [['', 'All areas']].concat(Object.keys(GEO).map(function (k) { return [k, GEO[k]]; })), ''));
    var src = field('Source', select('news-src', [['', 'All sources']], ''));
    var period = field('Period', select('news-period', [['latest', 'Latest news']], 'latest'));
    root.appendChild(form);

    var count = el('p', { className: 'news-count', role: 'status', 'aria-live': 'polite' });
    var grid = el('div', { className: 'news-grid' });
    var moreWrap = el('div', { className: 'news-more' });
    var moreBtn = el('button', { type: 'button', className: 'btn btn-ghost' }, 'Show more');
    moreWrap.appendChild(moreBtn);
    root.appendChild(count);
    root.appendChild(grid);
    root.appendChild(moreWrap);
    root.appendChild(el('p', { className: 'news-updated' }, 'Last updated ' + fmtStamp(data.updated)));
    root.appendChild(el('p', { className: 'news-notice' }, NOTICE));

    function fillSources(items) {
      var names = {};
      items.forEach(function (it) { if (it.publisher) names[it.publisher] = true; });
      var keep = src.value;
      while (src.options.length > 1) src.remove(1);
      Object.keys(names).sort().forEach(function (n) { src.appendChild(el('option', { value: n }, n)); });
      src.value = names[keep] ? keep : '';
    }

    function current() {
      return state.period === 'latest' ? latest : (archive[state.period] || []);
    }

    function render() {
      var words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
      var list = current().filter(function (it) {
        if (state.cat && !inCat(it, state.cat)) return false;
        if (state.geo && it.geo !== state.geo) return false;
        if (state.source && it.publisher !== state.source) return false;
        if (words.length) {
          var hay = [it.headline, it.summary, it.publisher, it.action || ''].join(' ').toLowerCase();
          for (var i = 0; i < words.length; i++) { if (hay.indexOf(words[i]) === -1) return false; }
        }
        return true;
      });
      grid.textContent = '';
      if (!list.length) {
        grid.appendChild(el('p', { className: 'news-empty' }, 'No news matches these filters. Try another category or period.'));
      }
      list.slice(0, shown).forEach(function (it) { grid.appendChild(card(it)); });
      var where = state.period === 'latest' ? 'in the latest news' : 'from ' + period.options[period.selectedIndex].text;
      count.textContent = list.length + (list.length === 1 ? ' item ' : ' items ') + where;
      moreWrap.hidden = list.length <= shown;
    }

    function reset() { shown = PAGE_SIZE; render(); }

    q.addEventListener('input', function () { state.q = q.value.slice(0, 80); reset(); });
    cat.addEventListener('change', function () { state.cat = cat.value; reset(); });
    geo.addEventListener('change', function () { state.geo = geo.value; reset(); });
    src.addEventListener('change', function () { state.source = src.value; reset(); });
    moreBtn.addEventListener('click', function () { shown += PAGE_SIZE; render(); });
    period.addEventListener('change', function () {
      var m = period.value;
      state.period = m;
      if (m === 'latest' || archive[m]) { fillSources(current()); reset(); return; }
      count.textContent = 'Loading ' + period.options[period.selectedIndex].text + '…';
      grid.textContent = '';
      getData('archive/' + m + '.json').then(function (d) {
        archive[m] = visible(d && d.items).sort(function (a, b) { return a.published < b.published ? 1 : -1; });
      }).catch(function () {
        archive[m] = [];
        count.textContent = 'That month could not be loaded. Please try again later.';
      }).then(function () { if (state.period === m) { fillSources(current()); reset(); } });
    });

    fillSources(latest);
    render();

    getData('archive/index.json').then(function (idx) {
      (idx && idx.months || []).forEach(function (mo) {
        if (!/^\d{4}-\d{2}$/.test(mo.month)) return;
        var d = new Date(Date.UTC(+mo.month.slice(0, 4), +mo.month.slice(5) - 1, 15));
        var label = d.toLocaleDateString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });
        period.appendChild(el('option', { value: mo.month }, 'Archive: ' + label));
      });
    }).catch(function () { /* archive list unavailable: latest news still works */ });
  }

  function start() {
    var home = document.querySelector('[data-news="home"]');
    var page = document.querySelector('[data-news="page"]');
    if (!home && !page) return;
    loadLatest().then(function (data) {
      if (home) renderHome(home, data);
      if (page) renderPage(page, data);
    }).catch(function () {
      if (home) { var s = home.closest('section'); if (s) s.hidden = true; }
      if (page) {
        page.textContent = '';
        page.appendChild(el('p', { className: 'news-empty' }, 'News could not be loaded right now. Please try again later.'));
      }
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
