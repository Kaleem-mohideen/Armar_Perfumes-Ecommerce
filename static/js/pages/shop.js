/* Shop: AJAX filtering with history support, filter drawer, dual price slider */
(() => {
  'use strict';
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const form = $('[data-filter-form]');
  const results = $('[data-results]');
  if (!form || !results) return;

  const config = JSON.parse($('#js-config')?.textContent || '{}');
  const t = (k) => (config.i18n || {})[k] || k;
  const panel = $('[data-filters]');
  const backdrop = $('.filters-backdrop');
  const range = $('[data-range]', form);
  const applyBtn = $('[data-filters-apply]', form);
  const isDrawer = () => window.matchMedia('(max-width: 1024px)').matches;

  /* Drawer ------------------------------------------------------------------ */
  const openDrawer = () => {
    panel.classList.add('is-open');
    backdrop?.classList.add('is-open');
    document.documentElement.classList.add('is-locked');
    $('.filters__close', panel)?.focus();
  };
  const closeDrawer = () => {
    panel.classList.remove('is-open');
    backdrop?.classList.remove('is-open');
    document.documentElement.classList.remove('is-locked');
  };
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-filters-open]')) openDrawer();
    if (e.target.closest('[data-filters-close]')) closeDrawer();
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && panel.classList.contains('is-open')) closeDrawer(); });

  /* Price range ------------------------------------------------------------- */
  const paintRange = (e) => {
    if (!range) return;
    const minInput = $('[data-range-min]', range);
    const maxInput = $('[data-range-max]', range);
    const lo = Number(range.dataset.min);
    const hi = Number(range.dataset.max);
    let a = Number(minInput.value);
    let b = Number(maxInput.value);
    if (a > b) {
      if (e && e.target === minInput) { a = b; minInput.value = a; } else { b = a; maxInput.value = b; }
    }
    const pct = (v) => (hi > lo ? ((v - lo) / (hi - lo)) * 100 : 0);
    const fill = $('[data-range-fill]', range);
    fill.style.insetInlineStart = `${pct(a)}%`;
    fill.style.insetInlineEnd = `${100 - pct(b)}%`;
    minInput.style.zIndex = a >= hi - 20 ? 3 : '';
    $('[data-range-out-min]', range).textContent = a.toLocaleString();
    $('[data-range-out-max]', range).textContent = b.toLocaleString();
  };
  if (range) {
    $$('input[type=range]', range).forEach((input) => input.addEventListener('input', paintRange));
    paintRange();
  }

  /* Query building ------------------------------------------------------------ */
  const buildUrl = () => {
    const params = new URLSearchParams();
    for (const [key, value] of new FormData(form)) {
      if (!value) continue;
      if (range && key === 'price_min' && Number(value) <= Number(range.dataset.min)) continue;
      if (range && key === 'price_max' && Number(value) >= Number(range.dataset.max)) continue;
      if (key === 'sort' && value === 'featured') continue;
      params.append(key, value);
    }
    const qs = params.toString();
    return location.pathname + (qs ? `?${qs}` : '');
  };

  const syncForm = (url) => {
    const params = new URL(url, location.origin).searchParams;
    $$('input[type=checkbox]', form).forEach((cb) => { cb.checked = params.getAll(cb.name).includes(cb.value); });
    const q = form.elements.namedItem('q');
    if (q) q.value = params.get('q') || '';
    const sort = $('select[name="sort"]');
    if (sort) sort.value = params.get('sort') || 'featured';
    if (range) {
      $('[data-range-min]', range).value = params.get('price_min') || range.dataset.min;
      $('[data-range-max]', range).value = params.get('price_max') || range.dataset.max;
      paintRange();
    }
  };

  /* Loading results ------------------------------------------------------------ */
  let controller;
  const load = async (url, { push = true, scroll = false } = {}) => {
    controller?.abort();
    controller = new AbortController();
    results.classList.add('is-loading');
    try {
      const { data } = await window.AF.request(url, { signal: controller.signal });
      results.innerHTML = data;
      const meta = $('[data-results-meta]', results);
      if (meta) {
        const count = $('[data-result-count]');
        if (count) count.textContent = meta.dataset.countLabel;
        const badge = $('[data-filter-count]');
        if (badge) { badge.textContent = meta.dataset.active; badge.hidden = meta.dataset.active === '0'; }
        if (applyBtn) {
          const n = Number(meta.dataset.count);
          applyBtn.textContent = n === 1 ? t('showResult') : t('showResults').replace('%s', n);
        }
      }
      if (push) history.pushState({ shop: true }, '', url);
      window.AF.observeReveal?.(results);
      if (scroll) {
        const top = results.getBoundingClientRect().top + window.scrollY - 160;
        window.scrollTo({ top, behavior: 'smooth' });
      }
    } catch (err) {
      if (err.name !== 'AbortError') window.location.href = url; // graceful fallback
    } finally {
      results.classList.remove('is-loading');
    }
  };

  const apply = () => load(buildUrl());
  const applyDebounced = (() => { let id; return () => { clearTimeout(id); id = setTimeout(apply, 450); }; })();

  document.addEventListener('change', (e) => {
    if (!e.target.matches('[data-filter-input]')) return;
    if (e.target.type === 'search') return;
    apply();
  });
  form.addEventListener('input', (e) => { if (e.target.matches('[data-debounce]')) applyDebounced(); });

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (isDrawer()) closeDrawer();
    apply();
  });

  // Chips, "clear all" and pagination links inside the results
  results.addEventListener('click', (e) => {
    const link = e.target.closest('a[data-results-link], .pagination a');
    if (!link) return;
    e.preventDefault();
    const url = new URL(link.href, location.origin);
    const target = location.pathname + url.search;
    syncForm(target);
    load(target, { scroll: !!link.closest('.pagination') });
  });
  $('[data-filters-clear]', form)?.addEventListener('click', (e) => {
    e.preventDefault();
    syncForm(location.pathname);
    load(location.pathname);
  });

  window.addEventListener('popstate', () => {
    syncForm(location.href);
    load(location.pathname + location.search, { push: false });
  });
})();
