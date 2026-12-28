/* Light YouTube Embeds by @labnol */
/* Web: http://labnol.org/?p=27941 */

document.addEventListener("DOMContentLoaded",
    function() {
        var div, n,
            v = document.getElementsByClassName("youtube-player");
        for (n = 0; n < v.length; n++) {
            div = document.createElement("div");
            div.setAttribute("data-id", v[n].dataset.id);
            div.setAttribute("data-start", v[n].dataset.start);
            div.innerHTML = labnolThumb(v[n].dataset.id);
            div.onclick = labnolIframe;
            v[n].appendChild(div);
        }
    });

function labnolThumb(id) {
    var thumb = '<img data-src="https://i.ytimg.com/vi/ID/hqdefault.jpg" alt="thumbnail" class="lazyload">',
        play = '<div class="play"></div>';
    return thumb.replace("ID", id) + play;
}

function labnolIframe() {
    var iframe = document.createElement("iframe");
    var embed = "https://www.youtube.com/embed/ID?autoplay=1";
    if (this.dataset.start) {
      embed += "&start=" + this.dataset.start;
    }
    iframe.setAttribute("src", embed.replace("ID", this.dataset.id));
    iframe.setAttribute("frameborder", "0");
    iframe.setAttribute("allowfullscreen", "1");
    iframe.setAttribute("allow", "autoplay");
    this.parentNode.replaceChild(iframe, this);
}

function HideContent(d) {
  document.getElementById(d).style.display = "none";
}

function ShowContent(d) {
  document.getElementById(d).style.display = "block";
}

function ReverseDisplay(d) {
    if (document.getElementById(d).style.display == "none") {
      document.getElementById(d).style.display = "block";
    } else {
      document.getElementById(d).style.display = "none";
    }
  }

// Night mode toggle
function toggleDarkLight() {
  // Check if localstorage works; if it doesn't then use a cookie
  try {
    var newMode = localStorage.getItem('mode') == "dark" ? "" : "dark";
    localStorage.setItem("mode", newMode);
  } catch (ex) {
    var newMode = document.cookie.split(";")[0].split("=")[1] == "dark" ? "" : "dark";
    var date = new Date();
    date.setTime(date.getTime()+(365*24*60*60*1000));
    document.cookie = "mode=" + newMode + ";expires=" + date.toGMTString();
  }

  applyDarkLightMode();
}

function applyDarkLightMode() {
  // Check if localstorage works; if it doesn't then use a cookie
  var currentClass;
  try {
    currentClass = localStorage.getItem('mode');
  } catch (ex) {
    currentClass = document.cookie.split(";")[0].split("=")[1];
  }

  var styleEl = document.getElementById("mystyle");
  if (!styleEl) return;

  var curHref = styleEl.getAttribute("href") || "";
  var queryIdx = curHref.indexOf("?");
  var querySuffix = queryIdx !== -1 ? curHref.slice(queryIdx) : "";

  if (currentClass == "dark") {
    if (curHref.indexOf("/css/style.css") === 0) {
      styleEl.setAttribute("href", "/css/dark.css" + querySuffix);
    }
    // only important for setting state on initial page load for pages with a toggle button
    const toggle = document.querySelector('.toggle-input');
    if (toggle) {
      toggle.checked = true;
    }
  } else {
    if (curHref.indexOf("/css/dark.css") === 0) {
      styleEl.setAttribute("href", "/css/style.css" + querySuffix);
    }
  }
}

const toggle = document.querySelector('.toggle-input');
if (toggle) {
  toggle.addEventListener('change', function() {
    toggleDarkLight();
  });
}
applyDarkLightMode();

/* Resource-page navigation.
   List pages either ship a pre-rendered static .page-layout + .section-rail +
   .page-sticky-bar (zero CLS, crawlable anchor links) or have them built here
   dynamically when fewer/new pages omit static markup. Either way, this wires
   up the mobile toggle, IntersectionObserver scroll-spy, smooth anchor jumps,
   and back-to-top button. */
function initPageNav() {
  var contentSection = null;
  var sections = document.querySelectorAll('section');
  for (var s = 0; s < sections.length; s++) {
    if (sections[s].querySelector('h2[id]')) { contentSection = sections[s]; break; }
  }
  if (!contentSection) return;

  var existingLayout = contentSection.querySelector('.page-layout');
  var rail = existingLayout ? existingLayout.querySelector('.section-rail') : null;
  var toggleBtn = rail ? rail.querySelector('.rail-toggle') : null;
  var list = rail ? rail.querySelector('.rail-list') : null;
  var headings = contentSection.querySelectorAll('h2[id]');
  if (headings.length < 2) return;

  var railLinks = [];

  if (!existingLayout) {
    var row = contentSection.querySelector('.container > .row');
    if (!row) return;

    var label = function (h2) {
      return (h2.textContent || '').trim().replace(/[\s:\u2190-\u27BF]+$/, '');
    };

    rail = document.createElement('nav');
    rail.className = 'section-rail';
    rail.setAttribute('aria-label', 'Sections on this page');

    toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = 'rail-toggle';
    toggleBtn.setAttribute('aria-expanded', 'false');
    toggleBtn.textContent = 'On this page';
    rail.appendChild(toggleBtn);

    var railTitle = document.createElement('p');
    railTitle.className = 'rail-title';
    railTitle.textContent = 'On this page';
    rail.appendChild(railTitle);

    list = document.createElement('ul');
    list.className = 'rail-list';
    for (var i = 0; i < headings.length; i++) {
      var id = headings[i].id;
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.href = '#' + id;
      a.textContent = label(headings[i]);
      li.appendChild(a);
      list.appendChild(li);
      railLinks.push(a);
    }
    rail.appendChild(list);

    var layout = document.createElement('div');
    layout.className = 'page-layout';
    row.parentNode.insertBefore(layout, row);
    layout.appendChild(rail);
    row.classList.add('page-main');
    layout.appendChild(row);

    if (!document.querySelector('.page-sticky-bar')) {
      var h1 = document.querySelector('#main-background-section h1');
      var entryCount = row.querySelectorAll('h2 ~ ul li a[href]').length;
      var bar = document.createElement('div');
      bar.className = 'page-sticky-bar';
      var barInner = document.createElement('div');
      barInner.className = 'container';
      var barTitle = document.createElement('span');
      barTitle.className = 'bar-title';
      barTitle.textContent = h1 ? h1.textContent.trim() : document.title;
      barInner.appendChild(barTitle);
      var barMeta = document.createElement('span');
      barMeta.className = 'bar-meta';
      barMeta.textContent = entryCount
        ? entryCount + ' resources \u00B7 ' + headings.length + ' sections'
        : headings.length + ' sections';
      barInner.appendChild(barMeta);
      bar.appendChild(barInner);
      contentSection.parentNode.insertBefore(bar, contentSection);
    }
  } else if (list) {
    var staticLinks = list.querySelectorAll('a[href^="#"]');
    for (var k = 0; k < staticLinks.length; k++) railLinks.push(staticLinks[k]);
  }

  if (rail && toggleBtn && !toggleBtn.dataset.bound) {
    toggleBtn.dataset.bound = '1';
    toggleBtn.addEventListener('click', function () {
      var open = rail.classList.toggle('open');
      toggleBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // --- highlight the section currently in view ---
  var current = null;
  var setCurrent = function (a) {
    if (a === current) return;
    if (current) current.classList.remove('current');
    current = a;
    if (current) current.classList.add('current');
  };

  if ('IntersectionObserver' in window && railLinks.length) {
    var linkById = {};
    for (var m = 0; m < railLinks.length; m++) {
      linkById[railLinks[m].getAttribute('href').slice(1)] = railLinks[m];
    }
    var observer = new IntersectionObserver(function (entries) {
      for (var e = 0; e < entries.length; e++) {
        if (!entries[e].isIntersecting) continue;
        var matched = linkById[entries[e].target.id];
        if (matched) setCurrent(matched);
      }
    }, { rootMargin: '-56px 0px -70% 0px', threshold: 0 });
    for (var h = 0; h < headings.length; h++) observer.observe(headings[h]);
  }

  // --- back to top ---
  var top = document.querySelector('.back-to-top');
  if (!top) {
    top = document.createElement('button');
    top.type = 'button';
    top.className = 'back-to-top';
    top.setAttribute('aria-label', 'Back to top');
    top.textContent = '\u2191';
    document.body.appendChild(top);
  }

  var reduceMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!top.dataset.bound) {
    top.dataset.bound = '1';
    top.addEventListener('click', function () {
      if (reduceMotion) { window.scrollTo(0, 0); }
      else { window.scrollTo({ top: 0, behavior: 'smooth' }); }
    });

    var onScroll = function () {
      if (window.scrollY > 600) { top.classList.add('visible'); }
      else { top.classList.remove('visible'); }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // Smooth in-page jumps from the rail, except when motion is reduced.
  if (!reduceMotion && list && !list.dataset.bound) {
    list.dataset.bound = '1';
    list.addEventListener('click', function (ev) {
      var a = ev.target.closest ? ev.target.closest('a') : null;
      if (!a) return;
      var target = document.getElementById(a.getAttribute('href').slice(1));
      if (!target) return;
      ev.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (history.replaceState) history.replaceState(null, '', a.getAttribute('href'));
    });
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initPageNav);
} else {
  initPageNav();
}

/* Client-side archive search & filtering for articles, interviews, and presentations */
function initArchiveFilters() {
  var toolbars = document.querySelectorAll('.archive-toolbar');
  for (var t = 0; t < toolbars.length; t++) {
    (function (toolbar) {
      var targetSel = toolbar.getAttribute('data-archive-target');
      var grid = targetSel ? document.querySelector(targetSel) : null;
      if (!grid) return;

      var cards = [];
      for (var i = 0; i < grid.children.length; i++) {
        var el = grid.children[i];
        if (el.classList.contains('archive-empty')) continue;
        var text = (el.textContent || '').toLowerCase();
        var dateEl = el.querySelector('.date');
        var dateText = dateEl ? (dateEl.textContent || '') : '';
        var yearMatch = dateText.match(/\b(20\d{2})\b/) || text.match(/\b(20\d{2})\b/);
        var mediaType = el.classList.contains('vid') ? 'vid' : (el.classList.contains('audio') ? 'audio' : 'article');
        cards.push({
          el: el,
          text: text,
          year: yearMatch ? yearMatch[1] : '',
          type: mediaType
        });
      }

      var total = cards.length;
      var searchInput = toolbar.querySelector('.archive-search-input');
      var typeBtns = toolbar.querySelectorAll('.archive-filter-btn[data-filter-type]');
      var yearSelect = toolbar.querySelector('.archive-year-select');
      var countEl = toolbar.querySelector('.archive-count');
      var emptyEl = null;

      var activeType = 'all';
      var activeYear = yearSelect ? (yearSelect.value || 'all') : 'all';
      var query = searchInput ? (searchInput.value || '') : '';

      function applyFilters() {
        var visible = 0;
        var q = query.trim().toLowerCase();
        for (var c = 0; c < cards.length; c++) {
          var item = cards[c];
          var matchType = (activeType === 'all') || (item.type === activeType);
          var matchYear = (activeYear === 'all') || (item.year === activeYear);
          var matchQuery = !q || (item.text.indexOf(q) !== -1);

          if (matchType && matchYear && matchQuery) {
            item.el.style.display = '';
            visible++;
          } else {
            item.el.style.display = 'none';
          }
        }

        if (countEl) {
          countEl.textContent = 'Showing ' + visible + ' of ' + total;
        }

        if (visible === 0) {
          if (!emptyEl) {
            emptyEl = document.createElement('div');
            emptyEl.className = 'archive-empty';
            emptyEl.textContent = 'No matching entries found. Try clearing your search or filter.';
            grid.appendChild(emptyEl);
          }
          emptyEl.style.display = '';
        } else if (emptyEl) {
          emptyEl.style.display = 'none';
        }
      }

      if (searchInput) {
        var onSearchChange = function () {
          query = searchInput.value || '';
          applyFilters();
        };
        searchInput.addEventListener('input', onSearchChange);
        searchInput.addEventListener('search', onSearchChange);
        searchInput.addEventListener('keyup', onSearchChange);
      }

      for (var b = 0; b < typeBtns.length; b++) {
        (function (btn) {
          btn.addEventListener('click', function () {
            for (var k = 0; k < typeBtns.length; k++) {
              typeBtns[k].classList.remove('active');
            }
            btn.classList.add('active');
            activeType = btn.getAttribute('data-filter-type') || 'all';
            applyFilters();
          });
        })(typeBtns[b]);
      }

      if (yearSelect) {
        var onYearChange = function () {
          activeYear = yearSelect.value || 'all';
          applyFilters();
        };
        yearSelect.addEventListener('change', onYearChange);
        yearSelect.addEventListener('input', onYearChange);
      }

      if (query || activeYear !== 'all') {
        applyFilters();
      }
    })(toolbars[t]);
  }
}

/* 1-click Copy PGP Key button */
function initPgpCopy() {
  var btn = document.getElementById('copy-pgp-btn');
  if (!btn || btn.dataset.bound) return;
  btn.dataset.bound = '1';
  btn.addEventListener('click', function () {
    var targetSel = btn.getAttribute('data-copy-target');
    var target = targetSel ? document.querySelector(targetSel) : null;
    if (!target) return;
    var keyText = (target.textContent || '').trim();
    var originalLabel = btn.textContent;

    function showCopied() {
      btn.textContent = 'Copied to Clipboard!';
      setTimeout(function () {
        btn.textContent = originalLabel;
      }, 2200);
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(keyText).then(showCopied).catch(function () {
        fallbackCopy(keyText, showCopied);
      });
    } else {
      fallbackCopy(keyText, showCopied);
    }
  });

  function fallbackCopy(text, cb) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand('copy');
      if (cb) cb();
    } catch (e) {}
    document.body.removeChild(ta);
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', function () {
    initArchiveFilters();
    initPgpCopy();
  });
} else {
  initArchiveFilters();
  initPgpCopy();
}