/* ==========================================================================
   Attar & Fragrance — storefront interactions
   Vanilla JS, no dependencies. Everything is progressive enhancement:
   every form and link still works without JavaScript.
   ========================================================================== */
(() => {
  'use strict';

  /* ---------------------------------------------------------------- helpers */
  const $ = (sel, ctx = document) => ctx.querySelector(sel);
  const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));
  const config = (() => { try { return JSON.parse($('#js-config').textContent); } catch { return {}; } })();
  const t = (key) => (config.i18n && config.i18n[key]) || key;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isRTL = document.documentElement.dir === 'rtl';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const debounce = (fn, ms = 300) => { let id; return (...args) => { clearTimeout(id); id = setTimeout(() => fn(...args), ms); }; };

  const csrfToken = () => {
    const cookie = document.cookie.split('; ').find((row) => row.startsWith('csrftoken='));
    if (cookie) return decodeURIComponent(cookie.split('=')[1]);
    const input = $('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
  };

  /** fetch() wrapper: sends the AJAX + CSRF headers and parses JSON or HTML. */
  async function request(url, { method = 'GET', body = null, signal } = {}) {
    const res = await fetch(url, {
      method, body, signal, credentials: 'same-origin',
      headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': csrfToken() },
    });
    const isJSON = (res.headers.get('content-type') || '').includes('application/json');
    const data = isJSON ? await res.json() : await res.text();
    if (!res.ok && !(isJSON && data && data.message)) throw new Error(t('error'));
    return { ok: res.ok, status: res.status, data };
  }

  const bump = (el, cls = 'is-bumped') => { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); };

  /* ------------------------------------------------------------ toasts */
  // Toasts live in the top-most open <dialog> (if any) so they are never hidden behind a modal.
  const placeToasts = () => {
    const host = $('[data-toasts]');
    if (!host) return null;
    const top = $$('dialog[open]').pop() || document.body;
    if (host.parentElement !== top) top.append(host);
    return host;
  };
  const Toast = {
    icons: { success: 'check-circle', error: 'x-circle', warning: 'alert', info: 'info' },
    durations: { success: 4500, info: 5000, warning: 7000, error: 9000 },
    titles: { success: 'titleSuccess', error: 'titleError', warning: 'titleWarning', info: 'titleInfo' },
    /**
     * Toast.show(message, type, { title, duration, action: {href, label, onClick} })
     * duration 0 = stays until dismissed. Identical visible toasts are merged (×2) instead of stacked.
     */
    show(message, type = 'info', { duration, action = null, title } = {}) {
      const host = placeToasts();
      const tpl = $('#toast-template');
      if (!host || !tpl || !message) return null;
      const wait = duration ?? this.durations[type] ?? 4500;
      const key = `${type}|${message}`;
      const existing = $$('.toast', host).find((el) => el.dataset.key === key && !el.classList.contains('is-leaving'));
      if (existing) {
        const count = $('.toast__count', existing);
        count.textContent = `×${Number(count.textContent.slice(1) || 1) + 1}`;
        count.hidden = false;
        bump(existing);
        existing.restart?.();
        return existing;
      }
      const el = tpl.content.firstElementChild.cloneNode(true);
      el.dataset.key = key;
      el.classList.add(`toast--${type}`);
      if (type === 'error' || type === 'warning') el.setAttribute('role', 'alert');
      $('use', el).setAttribute('href', `#i-${this.icons[type] || 'info'}`);
      const heading = title === undefined ? t(this.titles[type]) : title;
      const titleEl = $('.toast__title', el);
      if (heading && heading !== this.titles[type]) { titleEl.textContent = heading; titleEl.hidden = false; }
      const msg = $('.toast__msg', el);
      msg.textContent = message;
      if (action) {
        const link = document.createElement('a');
        link.href = action.href;
        link.textContent = action.label;
        link.addEventListener('click', (e) => { action.onClick?.(e); close(); });
        msg.append(' ', link);
      }
      const timerBar = $('.toast__timer', el);
      if (wait) el.style.setProperty('--toast-duration', `${wait}ms`); else timerBar.remove();
      const close = () => {
        if (el.classList.contains('is-leaving')) return;
        el.classList.add('is-leaving');
        setTimeout(() => el.remove(), 350);
      };
      let timer = wait ? setTimeout(close, wait) : null;
      el.restart = () => {
        if (!wait) return;
        clearTimeout(timer);
        timer = setTimeout(close, wait);
        if (timerBar) { timerBar.style.animation = 'none'; void timerBar.offsetWidth; timerBar.style.animation = ''; }
      };
      el.close = close;
      if (wait) {
        el.addEventListener('mouseenter', () => clearTimeout(timer));
        el.addEventListener('mouseleave', () => { timer = setTimeout(close, 2500); });
      }
      $('.toast__close', el).addEventListener('click', close);
      host.append(el);
      while (host.children.length > 4) host.firstElementChild.remove();
      return el;
    },
  };
  window.AF = { Toast, request, t, esc }; // shared with page scripts

  // Django messages -> toasts
  $$('[data-django-messages] li').forEach((li, i) => {
    const level = ({ debug: 'info' })[li.dataset.level] || li.dataset.level || 'info';
    setTimeout(() => Toast.show(li.textContent.trim(), level), 300 + i * 180);
  });
  // Messages handed over from an AJAX action that reloaded the page (see flashNext)
  try {
    const flash = JSON.parse(sessionStorage.getItem('af-flash') || 'null');
    if (flash) { sessionStorage.removeItem('af-flash'); setTimeout(() => Toast.show(flash.message, flash.type || 'success'), 350); }
  } catch { /* storage unavailable */ }
  const flashNext = (message, type = 'success') => {
    try { sessionStorage.setItem('af-flash', JSON.stringify({ message, type })); } catch { /* ignore */ }
  };
  window.AF.flashNext = flashNext;

  // Connectivity: a sticky warning while offline, a short note when it's back.
  let offlineToast = null;
  window.addEventListener('offline', () => {
    offlineToast = Toast.show(t('offline'), 'warning', { duration: 0, title: t('offlineTitle') });
    document.documentElement.classList.add('is-offline');
  });
  window.addEventListener('online', () => {
    offlineToast?.close?.();
    offlineToast = null;
    document.documentElement.classList.remove('is-offline');
    Toast.show(t('online'), 'success', { duration: 3000 });
  });

  /* ---------------------------------------------------------- overlays (<dialog>) */
  const Overlay = {
    open(id, trigger) {
      const dlg = document.getElementById(id);
      if (!dlg || typeof dlg.showModal !== 'function') return null;
      if (dlg.open) return dlg;
      $$('dialog[data-overlay][open]').forEach((d) => this.close(d, true));
      dlg.showModal();
      placeToasts();
      document.documentElement.classList.add('is-locked');
      requestAnimationFrame(() => requestAnimationFrame(() => dlg.classList.add('is-open')));
      $$(`[aria-controls="${id}"]`).forEach((b) => b.setAttribute('aria-expanded', 'true'));
      dlg.dispatchEvent(new CustomEvent('overlay:open', { detail: { trigger } }));
      return dlg;
    },
    close(dlg, immediate = false) {
      if (typeof dlg === 'string') dlg = document.getElementById(dlg);
      if (!dlg || !dlg.open) return;
      dlg.classList.remove('is-open');
      $$(`[aria-controls="${dlg.id}"]`).forEach((b) => b.setAttribute('aria-expanded', 'false'));
      const finish = () => {
        if (dlg.open) dlg.close();
        placeToasts();
        if (!$('dialog[data-overlay][open]')) document.documentElement.classList.remove('is-locked');
      };
      if (immediate || reduceMotion) finish(); else setTimeout(finish, 380);
    },
  };
  window.AF.Overlay = Overlay;

  document.addEventListener('click', (e) => {
    const opener = e.target.closest('[data-overlay-open]');
    if (opener) {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return; // let "open in new tab" work
      e.preventDefault();
      Overlay.open(opener.dataset.overlayOpen, opener);
      return;
    }
    const closer = e.target.closest('[data-overlay-close]');
    if (closer) Overlay.close(closer.closest('dialog'));
  });
  $$('dialog[data-overlay]').forEach((dlg) => {
    dlg.addEventListener('cancel', (e) => { e.preventDefault(); Overlay.close(dlg); });
  });
  // Escape inside <input type=search> clears the field instead of firing "cancel" — handle it ourselves.
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    const open = $$('dialog[data-overlay][open]').pop();
    if (open) { e.preventDefault(); Overlay.close(open); }
  });

  // Press "/" anywhere to search
  document.addEventListener('keydown', (e) => {
    if (e.key !== '/' || e.metaKey || e.ctrlKey) return;
    if (e.target.closest('input, textarea, select, [contenteditable]')) return;
    e.preventDefault();
    Overlay.open('search-overlay');
  });

  /* ----------------------------------------------------------- header & scroll */
  const header = $('[data-header]');
  const toTop = $('[data-to-top]');
  let lastY = window.scrollY;
  let ticking = false;
  const onScroll = () => {
    const y = window.scrollY;
    header?.classList.toggle('is-scrolled', y > 40);
    if (Math.abs(y - lastY) > 8) {
      const hide = y > lastY && y > 420;
      header?.classList.toggle('is-hidden', hide);
      document.body.classList.toggle('header-hidden', hide);
      document.body.classList.toggle('nav-hidden', hide && y > 600);
      lastY = y;
    }
    toTop?.classList.toggle('is-visible', y > 900);
    ticking = false;
  };
  window.addEventListener('scroll', () => { if (!ticking) { requestAnimationFrame(onScroll); ticking = true; } }, { passive: true });
  onScroll();
  toTop?.addEventListener('click', () => window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' }));

  /* ------------------------------------------------------ slide-out site menu */
  const siteMenu = $('[data-site-menu]');
  if (siteMenu) {
    const views = $$('[data-menu-view]', siteMenu);
    const history = [];
    const show = (name, back = false) => {
      const current = views.find((v) => v.classList.contains('is-active'));
      const next = views.find((v) => v.dataset.menuView === name);
      if (!next || next === current) return;
      current.classList.remove('is-active');
      current.classList.add(back ? 'is-right' : 'is-left');
      current.inert = true;
      next.classList.remove('is-left', 'is-right');
      next.classList.add('is-active');
      next.inert = false;
      next.scrollTop = 0;
      loadMenuView(next);
      setTimeout(() => (next.querySelector(back ? `[data-menu-go="${current.dataset.menuView}"]` : '[data-menu-back]') || next.querySelector('a, button'))?.focus({ preventScroll: true }), 60);
    };
    // Sub-panels with [data-src] content (e.g. the wishlist) are fetched when first shown, and again if stale.
    const loadMenuView = (view) => {
      const box = $('[data-src]', view);
      if (!box || box.dataset.loaded) return;
      box.dataset.loaded = '1';
      request(box.dataset.src).then(({ data }) => {
        box.innerHTML = data;
        observeReveal(box);
      }).catch(() => {
        delete box.dataset.loaded;
        box.innerHTML = `<p class="muted">${esc(t('error'))}</p>`;
      });
    };
    siteMenu.addEventListener('click', (e) => {
      const go = e.target.closest('[data-menu-go]');
      if (go) {
        if (go.tagName === 'A') {
          if (e.metaKey || e.ctrlKey || e.shiftKey) return; // new tab → the full page
          e.preventDefault();
        }
        const active = views.find((v) => v.classList.contains('is-active'));
        if (active.dataset.menuView === go.dataset.menuGo) return;
        history.push(active.dataset.menuView);
        show(go.dataset.menuGo);
        return;
      }
      if (e.target.closest('[data-menu-back]')) show(history.pop() || 'main', true);
    });
    // Always reopen on the main panel
    siteMenu.addEventListener('close', () => {
      history.length = 0;
      views.forEach((v) => {
        const main = v.dataset.menuView === 'main';
        v.classList.toggle('is-active', main);
        v.classList.toggle('is-right', !main);
        v.classList.remove('is-left');
        v.inert = !main;
      });
    });
    // Swipe the panel towards its edge to close it (touch)
    let startX = null;
    const panel = $('.sidebar', siteMenu);
    panel.addEventListener('touchstart', (e) => { startX = e.touches[0].clientX; }, { passive: true });
    panel.addEventListener('touchend', (e) => {
      if (startX === null) return;
      const dx = (e.changedTouches[0].clientX - startX) * (isRTL ? -1 : 1);
      if (dx < -70) Overlay.close(siteMenu);
      startX = null;
    });
  }

  /* ------------------------------------------------------ announcement rotator */
  $$('[data-rotator]').forEach((rotator) => {
    const items = $$('.announcement__item', rotator);
    if (items.length < 2 || reduceMotion) return;
    let index = 0;
    setInterval(() => {
      if (document.hidden) return;
      const current = items[index];
      current.classList.remove('is-active');
      current.classList.add('is-leaving');
      index = (index + 1) % items.length;
      items[index].classList.remove('is-leaving');
      items[index].classList.add('is-active');
      setTimeout(() => current.classList.remove('is-leaving'), 700);
    }, 4500);
  });

  /* ------------------------------------------------------------- live search */
  const searchDlg = $('#search-overlay');
  if (searchDlg) {
    const input = $('[data-search-input]', searchDlg);
    const results = $('[data-search-results]', searchDlg);
    const defaults = $('[data-search-default]', searchDlg);
    let controller;
    const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const highlight = (text, q) => {
      const parts = String(text).split(new RegExp(`(${escRe(q)})`, 'ig'));
      return parts.map((part, i) => (i % 2 ? `<mark>${esc(part)}</mark>` : esc(part))).join('');
    };
    const render = (data, q) => {
      if (!data.results.length && !data.categories.length) {
        results.innerHTML = `<p class="search-empty">${esc(t('noResults'))} “${esc(q)}”</p>`;
        return;
      }
      let html = '';
      if (data.results.length) {
        html += `<div><p class="search-results__group-title">${esc(t('products'))}</p><div class="search-results__list">`;
        html += data.results.map((r) => `
          <a class="search-hit" href="${esc(r.url)}">
            <span class="search-hit__swatch" style="--swatch:${esc(r.color)}">${r.image ? `<img src="${esc(r.image)}" alt="">` : ''}</span>
            <span><span class="search-hit__name">${highlight(r.name, q)}</span>
            <span class="search-hit__meta">${esc(r.category)}${r.notes ? ` · ${highlight(r.notes, q)}` : ''}</span>
            ${(r.note_icons || []).length ? `<span class="search-hit__notes">${r.note_icons.map((u) => `<img src="${esc(u)}" alt="" width="18" height="18">`).join('')}</span>` : ''}</span>
            <span class="search-hit__price">${esc(r.price)}</span>
          </a>`).join('');
        html += '</div></div>';
      }
      if (data.categories.length) {
        html += `<div><p class="search-results__group-title">${esc(t('categories'))}</p><div class="chip-row">`;
        html += data.categories.map((c) => `<a class="chip chip--outline" href="${esc(c.url)}">${esc(c.name)}</a>`).join('');
        html += '</div></div>';
      }
      html += `<a class="link-arrow" href="${esc(config.shopUrl)}?q=${encodeURIComponent(q)}">${esc(t('viewAll'))} <svg class="icon flip-rtl" width="16" height="16"><use href="#i-arrow-right"></use></svg></a>`;
      results.innerHTML = html;
    };
    const search = debounce(async (q) => {
      controller?.abort();
      controller = new AbortController();
      try {
        const { data } = await request(`${config.searchUrl}?q=${encodeURIComponent(q)}`, { signal: controller.signal });
        defaults.hidden = true;
        render(data, q);
      } catch (err) {
        if (err.name !== 'AbortError') results.innerHTML = '';
      }
    }, 220);
    input.addEventListener('input', () => {
      const q = input.value.trim();
      if (q.length < 2) { controller?.abort(); results.innerHTML = ''; defaults.hidden = false; return; }
      search(q);
    });
    searchDlg.addEventListener('overlay:open', () => setTimeout(() => { input.focus(); input.select(); }, 80));
    searchDlg.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      const hits = $$('.search-hit', results);
      if (!hits.length) return;
      e.preventDefault();
      let i = hits.indexOf(document.activeElement);
      i = e.key === 'ArrowDown' ? Math.min(i + 1, hits.length - 1) : i - 1;
      (i < 0 ? input : hits[i]).focus();
    });
    $$('[data-search-term]', searchDlg).forEach((chip) => chip.addEventListener('click', (e) => {
      e.preventDefault();
      input.value = chip.dataset.searchTerm;
      input.dispatchEvent(new Event('input'));
      input.focus();
    }));
  }

  /* -------------------------------------------------------- quantity steppers */
  const syncQty = (wrap) => {
    const input = $('.qty__input', wrap);
    if (!input) return;
    const min = Number(input.min || 1);
    const max = Number(input.max || 99);
    const value = Number(input.value);
    $('[data-qty-step="-1"]', wrap).disabled = value <= min;
    $('[data-qty-step="1"]', wrap).disabled = value >= max;
  };
  const initQty = (root = document) => $$('[data-qty]', root).forEach(syncQty);
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-qty-step]');
    if (!btn) return;
    const wrap = btn.closest('[data-qty]');
    const input = $('.qty__input', wrap);
    const min = Number(input.min || 1);
    const max = Number(input.max || 99);
    const next = Math.min(max, Math.max(min, (Number(input.value) || min) + Number(btn.dataset.qtyStep)));
    if (next !== Number(input.value)) {
      input.value = next;
      input.dispatchEvent(new Event('change', { bubbles: true }));
    }
    syncQty(wrap);
  });
  document.addEventListener('change', (e) => {
    const input = e.target.closest('.qty__input');
    if (!input) return;
    const min = Number(input.min || 1);
    const max = Number(input.max || 99);
    input.value = Math.min(max, Math.max(min, Math.round(Number(input.value) || min)));
    syncQty(input.closest('[data-qty]'));
  });
  initQty();

  /* ------------------------------------------------------------------- cart */
  const Cart = {
    update(data) {
      if (!data || !data.cart) return;
      $$('[data-cart-count]').forEach((badge) => { badge.textContent = data.cart.count; badge.hidden = !data.cart.count; bump(badge); });
      $$('[data-cart-count-label]').forEach((label) => { label.textContent = `(${data.cart.count})`; });
      const drawer = $('[data-cart-drawer-body]');
      if (drawer && typeof data.drawer_html === 'string') { drawer.innerHTML = data.drawer_html; drawer.dataset.loaded = '1'; }
      const page = $('[data-cart-page]');
      if (page && typeof data.page_html === 'string') page.innerHTML = data.page_html;
      initQty();
    },
  };
  window.AF.Cart = Cart;

  const submitLineForm = async (form) => {
    const line = form.closest('[data-line]');
    line?.classList.add('is-updating');
    try {
      const { data } = await request(form.action, { method: 'POST', body: withContext(form) });
      Cart.update(data);
      if (form.matches('[data-cart-remove]') || /adjusted|available/i.test(data.message || '')) Toast.show(data.message, 'info');
    } catch (err) {
      line?.classList.remove('is-updating');
      Toast.show(err.message || t('error'), 'error');
    }
  };
  const debouncedLineUpdate = debounce(submitLineForm, 450);
  document.addEventListener('change', (e) => {
    const form = e.target.closest('[data-cart-update]');
    if (form && e.target.matches('.qty__input')) debouncedLineUpdate(form);
    const swap = e.target.closest('[data-cart-swap]');
    if (swap) submitLineForm(swap);
  });

  // Product cards: choosing a size updates the card price and what "Add" puts in the bag
  document.addEventListener('change', (e) => {
    const opt = e.target.closest('[data-size-option]');
    if (!opt) return;
    const card = opt.closest('[data-product-card]');
    const d = opt.dataset;
    const price = $('[data-card-price]', card);
    if (price) {
      price.textContent = d.price;
      if (!reduceMotion && price.animate) price.animate([{ opacity: 0.2, transform: 'translateY(3px)' }, { opacity: 1, transform: 'none' }], { duration: 300 });
    }
    const compare = $('[data-card-compare]', card);
    if (compare) { compare.textContent = d.compare; compare.hidden = !d.compare; }
    $$('[data-card-add-label]', card).forEach((el) => { el.textContent = d.label; });
  });

  // The bag drawer is fetched (GET) only when it is opened for the first time.
  $('#cart-drawer')?.addEventListener('overlay:open', () => {
    const body = $('[data-cart-drawer-body]');
    if (!body || body.dataset.loaded) return;
    request(body.dataset.src).then(({ data }) => Cart.update(data)).catch(() => Toast.show(t('error'), 'error'));
  });

  // Forms on the full cart page ask the server for the page body too (context=page).
  const withContext = (form) => {
    const body = new FormData(form);
    if ($('[data-cart-page]')) body.append('context', 'page');
    return body;
  };

  // Keep counts fresh when returning with the back button (bfcache)
  window.addEventListener('pageshow', (e) => {
    if (!e.persisted || !config.cartDrawerUrl) return;
    const url = `${config.cartDrawerUrl}${$('[data-cart-page]') ? '?context=page' : ''}`;
    request(url).then(({ data }) => Cart.update(data)).catch(() => {});
  });

  /* ------------------------------------------------------- delegated submits */
  document.addEventListener('submit', async (e) => {
    const form = e.target;

    // Confirmation prompts (styled dialog; the form is re-submitted once confirmed)
    if (form.matches('[data-confirm]') && !form.dataset.confirmed) {
      e.preventDefault();
      Confirm.ask(form.dataset.confirm, {
        title: form.dataset.confirmTitle, ok: form.dataset.confirmOk, danger: form.hasAttribute('data-confirm-danger'),
      }).then((yes) => {
        if (!yes) return;
        form.dataset.confirmed = '1';
        if (form.requestSubmit) form.requestSubmit(e.submitter && e.submitter.form === form ? e.submitter : undefined); else form.submit();
        setTimeout(() => delete form.dataset.confirmed, 0);
      });
      return;
    }

    // Add to bag
    if (form.matches('[data-cart-form]')) {
      if (e.submitter && e.submitter.hasAttribute('data-buy-now')) return; // normal POST -> checkout
      e.preventDefault();
      const btn = e.submitter || $('[type="submit"]', form);
      btn?.classList.add('is-loading');
      try {
        const { data } = await request(form.action, { method: 'POST', body: withContext(form) });
        Cart.update(data);
        if (data.ok) {
          btn?.classList.add('is-success');
          setTimeout(() => btn?.classList.remove('is-success'), 1500);
          if (form.matches('[data-cart-stay]')) {
            // e.g. from the wishlist inside the menu: keep the visitor where they are
            Toast.show(data.message, 'success', {
              action: { href: config.cartUrl, label: t('viewBag'), onClick: (ev) => { ev.preventDefault(); Overlay.open('cart-drawer'); } },
            });
          } else if (document.body.classList.contains('page-cart')) {
            Toast.show(data.message, 'success');
          } else {
            Overlay.open('cart-drawer');
            Toast.show(data.message, 'success', { duration: 3000 });
          }
        } else {
          Toast.show(data.message, 'warning');
        }
      } catch (err) {
        Toast.show(err.message || t('error'), 'error');
      } finally {
        btn?.classList.remove('is-loading');
      }
      return;
    }

    // Update / remove bag lines
    if (form.matches('[data-cart-update], [data-cart-remove], [data-cart-swap]')) {
      e.preventDefault();
      submitLineForm(form);
      return;
    }

    // Wishlist heart
    if (form.matches('[data-wishlist-form]')) {
      e.preventDefault();
      try {
        const { data } = await request(form.action, { method: 'POST', body: new FormData(form) });
        const id = form.dataset.productId;
        $$(`[data-wishlist-form][data-product-id="${id}"] .wish-btn`).forEach((b) => {
          b.classList.toggle('is-active', data.saved);
          b.setAttribute('aria-pressed', String(data.saved));
          if (data.saved) bump(b, 'is-popping');
        });
        $$('[data-wishlist-count]').forEach((c) => { c.textContent = data.count; c.hidden = !data.count; bump(c); });
        // Keep the menu's wishlist panel in sync
        const menuWish = $('[data-menu-wishlist]');
        const row = form.closest('[data-menu-wish-item]');
        if (row && !data.saved) {
          row.classList.add('is-removing');
          setTimeout(() => {
            row.remove();
            if (menuWish && !$('[data-menu-wish-item]', menuWish)) {
              request(menuWish.dataset.src).then(({ data: html }) => { menuWish.innerHTML = html; menuWish.dataset.loaded = '1'; }).catch(() => {});
            }
          }, 300);
        } else if (menuWish) {
          delete menuWish.dataset.loaded; // refetch next time the panel opens
        }
        Toast.show(data.message, data.saved ? 'success' : 'info',
          data.saved ? { action: { href: config.wishlistUrl, label: t('viewWishlist') } } : {});
        const wishlistPage = $('[data-wishlist-page]');
        if (wishlistPage && !data.saved) {
          const card = form.closest('[data-product-card]');
          if (card) {
            card.style.transition = 'opacity .35s, transform .35s';
            card.style.opacity = '0';
            card.style.transform = 'scale(.95)';
            setTimeout(() => {
              card.remove();
              if (!$('[data-product-card]', wishlistPage)) {
                $('.product-grid', wishlistPage)?.remove();
                $('.alert', wishlistPage)?.remove();
                const empty = $('[data-wishlist-empty]', wishlistPage);
                if (empty) empty.hidden = false;
              }
            }, 350);
          }
        }
      } catch (err) {
        Toast.show(err.message || t('error'), 'error');
      }
      return;
    }

    // Newsletter
    if (form.matches('[data-newsletter]')) {
      e.preventDefault();
      const btn = $('[type="submit"]', form);
      btn?.classList.add('is-loading');
      try {
        const { ok, data } = await request(form.action, { method: 'POST', body: new FormData(form) });
        Toast.show(data.message, ok ? 'success' : 'error');
        if (ok) { form.reset(); form.classList.add('is-done'); }
      } catch (err) {
        Toast.show(err.message || t('error'), 'error');
      } finally {
        btn?.classList.remove('is-loading');
      }
      return;
    }

    // Generic: show a spinner on the submit button of normal forms
    if (!e.defaultPrevented) {
      const btn = e.submitter?.matches('[data-loading-on-submit]') ? e.submitter : $('[data-loading-on-submit]', form);
      if (btn) setTimeout(() => btn.classList.add('is-loading'), 0);
    }
  });

  /* ------------------------------------------------------- styled confirm dialog */
  const Confirm = {
    dlg: null,
    build() {
      const dlg = document.createElement('dialog');
      dlg.className = 'overlay overlay--modal overlay--confirm';
      dlg.id = 'confirm-dialog';
      dlg.dataset.overlay = '';
      dlg.setAttribute('aria-labelledby', 'confirm-title');
      dlg.setAttribute('aria-describedby', 'confirm-msg');
      dlg.innerHTML = `
        <div class="overlay__backdrop" data-confirm-answer="no"></div>
        <div class="overlay__panel modal modal--compact confirm" role="alertdialog">
          <span class="confirm__icon"><svg class="icon" width="26" height="26" aria-hidden="true"><use href="#i-alert"></use></svg></span>
          <h2 class="confirm__title" id="confirm-title"></h2>
          <p class="confirm__msg" id="confirm-msg"></p>
          <div class="confirm__actions">
            <button type="button" class="btn btn--outline" data-confirm-answer="no"></button>
            <button type="button" class="btn btn--dark" data-confirm-answer="yes"></button>
          </div>
        </div>`;
      document.body.append(dlg);
      this.dlg = dlg;
      return dlg;
    },
    ask(message, { title, ok, danger = false } = {}) {
      const dlg = this.dlg || this.build();
      $('.confirm__title', dlg).textContent = title || t('confirmTitle');
      $('.confirm__msg', dlg).textContent = message || '';
      const yes = $('[data-confirm-answer="yes"]', dlg);
      yes.textContent = ok || t('confirmOk');
      yes.className = `btn ${danger ? 'btn--danger' : 'btn--dark'}`;
      $('.btn[data-confirm-answer="no"]', dlg).textContent = t('cancel');
      const opener = document.activeElement;
      return new Promise((resolve) => {
        let settled = false;
        const finish = (answer) => {
          if (settled) return;
          settled = true;
          dlg.removeEventListener('click', onClick);
          dlg.removeEventListener('close', onClose);
          dlg.classList.remove('is-open');
          setTimeout(() => { if (dlg.open) dlg.close(); placeToasts(); if (!$('dialog[data-overlay][open]')) document.documentElement.classList.remove('is-locked'); opener?.focus?.({ preventScroll: true }); }, reduceMotion ? 0 : 250);
          resolve(answer);
        };
        const onClick = (e) => { const b = e.target.closest('[data-confirm-answer]'); if (b) finish(b.dataset.confirmAnswer === 'yes'); };
        const onClose = () => finish(false); // Escape
        dlg.addEventListener('click', onClick);
        dlg.addEventListener('close', onClose);
        dlg.addEventListener('cancel', (e) => { e.preventDefault(); finish(false); }, { once: true });
        dlg.showModal(); // stacks above any open drawer
        document.documentElement.classList.add('is-locked');
        requestAnimationFrame(() => requestAnimationFrame(() => dlg.classList.add('is-open')));
        setTimeout(() => $('.btn[data-confirm-answer="no"]', dlg).focus(), 50);
      });
    },
  };
  window.AF.Confirm = Confirm;

  /* -------------------------------------------------------------- inline validation */
  // Friendly messages under each field before the form is sent; the server validates again.
  const PHONE_RE = /^\+?[0-9\s-]{7,20}$/;
  const Validate = {
    fieldOf: (el) => el.closest('.field') || el.closest('.field__control')?.parentElement,
    message(el) {
      const v = el.validity;
      if (v.customError) return el.validationMessage;
      if (v.valueMissing) return t('required');
      if (v.typeMismatch && el.type === 'email') return t('invalidEmail');
      if (v.tooShort) return t('tooShort').replace('%s', el.minLength);
      return el.validationMessage;
    },
    extraChecks(el) {
      if (!el.name || el.type === 'file') return;
      let msg = '';
      const value = (el.value || '').trim();
      if (value && /(^|_)phone(_number)?$/.test(el.name) && !PHONE_RE.test(value)) msg = t('invalidPhone');
      if (value && el.matches('[data-pin-lookup]') && !/^\d{6}$/.test(value)) msg = t('invalidPin');
      if (value && el.minLength > 0 && el.tagName === 'TEXTAREA' && value.length < el.minLength) msg = t('tooShort').replace('%s', el.minLength);
      const pair = { password2: 'password1', new_password2: 'new_password1' }[el.name];
      if (pair && value && el.form?.elements.namedItem(pair)?.value !== el.value) msg = t('passwordMismatch');
      el.setCustomValidity(msg);
    },
    show(field, message) {
      if (!field) return;
      field.classList.add('has-error');
      let err = $('.field__error', field);
      if (!err) {
        err = document.createElement('p');
        err.className = 'field__error';
        err.setAttribute('role', 'alert');
        field.append(err);
      }
      err.innerHTML = `<svg class="icon" width="14" height="14" aria-hidden="true"><use href="#i-alert"></use></svg> ${esc(message)}`;
      $$('input, select, textarea', field).forEach((i) => i.setAttribute('aria-invalid', 'true'));
    },
    clear(field) {
      if (!field || !field.classList.contains('has-error')) return;
      field.classList.remove('has-error');
      $$('.field__error', field).forEach((e) => e.remove());
      $$('[aria-invalid]', field).forEach((i) => i.removeAttribute('aria-invalid'));
    },
    check(el, { quiet = false } = {}) {
      if (!el.willValidate || el.closest('[hidden]')) return true;
      this.extraChecks(el);
      const ok = el.checkValidity();
      const field = this.fieldOf(el);
      if (ok) this.clear(field);
      else if (!quiet && field) this.show(field, this.message(el));
      else if (!quiet) Toast.show(this.message(el), 'warning', { title: '' });
      return ok;
    },
    form(form) {
      let first = null;
      const seen = new Set();
      Array.from(form.elements).forEach((el) => {
        if (el.type === 'radio' && seen.has(el.name)) return;
        if (el.type === 'radio') seen.add(el.name);
        if (!this.check(el) && !first) first = el;
      });
      if (first) this.focus(first);
      return !first;
    },
    focus(el) {
      const field = this.fieldOf(el) || el;
      field.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'center' });
      setTimeout(() => (el.type === 'radio' ? el : el).focus({ preventScroll: true }), reduceMotion ? 0 : 320);
    },
    /** Show server-side errors returned as JSON {field: [messages]}; returns how many were placed. */
    showErrors(form, errors) {
      let first = null;
      let placed = 0;
      Object.entries(errors || {}).forEach(([name, messages]) => {
        const el = form.elements.namedItem(name);
        const node = el instanceof RadioNodeList ? el[0] : el;
        const field = node ? this.fieldOf(node) : $(`[data-field="${name}"]`, form);
        if (!field) return;
        this.show(field, messages.join(' '));
        placed += 1;
        if (!first) first = node || field;
      });
      if (first) this.focus(first);
      return placed;
    },
  };
  window.AF.Validate = Validate;

  // Validate before any other submit handler runs (capture phase).
  document.addEventListener('submit', (e) => {
    const form = e.target;
    if (form.matches('[data-no-validate], [role="search"]') || e.submitter?.hasAttribute('formnovalidate')) return;
    if (!Validate.form(form)) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);
  // Re-check as the customer fixes things; validate filled fields when leaving them.
  document.addEventListener('input', (e) => {
    const el = e.target;
    if (!el.form || !el.willValidate) return;
    const field = Validate.fieldOf(el);
    if (field?.classList.contains('has-error')) Validate.check(el, { quiet: true });
  });
  document.addEventListener('change', (e) => {
    const el = e.target;
    if (el.form && el.willValidate && Validate.fieldOf(el)?.classList.contains('has-error')) Validate.check(el, { quiet: true });
  });
  document.addEventListener('focusout', (e) => {
    const el = e.target;
    if (!el.form || !el.willValidate || el.type === 'radio' || el.type === 'checkbox' || el.type === 'file') return;
    if ((el.value || '').trim()) Validate.check(el);
  });
  // After a server round-trip, bring the first field with an error into view.
  if (!location.hash) {
    const firstError = $$('.field.has-error').find((f) => !f.closest('[hidden]'));
    const input = firstError && $('input:not([type=hidden]), select, textarea', firstError);
    if (input) setTimeout(() => Validate.focus(input), 250);
  }

  /* -------------------------------------------------------------- notifications */
  const notifDrawer = $('#notifications-drawer');
  const setUnread = (n) => {
    $$('[data-notification-count]').forEach((b) => { b.textContent = n; b.hidden = !n; });
  };
  notifDrawer?.addEventListener('overlay:open', () => {
    const body = $('[data-notifications-body]', notifDrawer);
    request(body.dataset.src).then(({ data }) => { body.innerHTML = data; }).catch(() => {
      body.innerHTML = `<p class="muted">${esc(t('error'))}</p>`;
    });
  });
  document.addEventListener('submit', async (e) => {
    const form = e.target;
    if (!form.matches('[data-mark-read]')) return;
    e.preventDefault();
    try {
      await request(form.action, { method: 'POST', body: new FormData(form) });
      setUnread(0);
      $$('.notice.is-unread').forEach((n) => n.classList.remove('is-unread'));
      $$('.notice__dot').forEach((d) => d.remove());
      $$('.account-nav .count-badge--rose').forEach((b) => b.remove());
      Toast.show(t('allRead'), 'success', { duration: 2500 });
    } catch (err) {
      Toast.show(err.message || t('error'), 'error');
    }
  });

  /* --------------------------------------------------------------- quick view */
  const qvDialog = $('#quick-view');
  const qvBody = qvDialog && $('[data-quick-view-body]', qvDialog);
  const qvSkeleton = qvBody ? qvBody.innerHTML : '';
  document.addEventListener('click', async (e) => {
    const trigger = e.target.closest('[data-quick-view]');
    if (!trigger || !qvDialog) return;
    e.preventDefault();
    qvBody.innerHTML = qvSkeleton;
    Overlay.open('quick-view', trigger);
    try {
      const { data } = await request(trigger.dataset.quickView);
      qvBody.innerHTML = data;
      initQty(qvBody);
      observeReveal(qvBody);
    } catch (err) {
      qvBody.innerHTML = `<p class="search-empty">${esc(t('error'))}</p>`;
    }
  });

  /* ------------------------------------------------------------ variant picker */
  const updateVariant = (radio) => {
    const form = radio.closest('[data-product-form]');
    if (!form) return;
    const d = radio.dataset;
    const onProductPage = !!form.closest('[data-product-page]');
    const scope = onProductPage ? document : form; // product page also updates the sticky bar
    $$('[data-price-display]', scope).forEach((el) => {
      el.textContent = d.price;
      if (!reduceMotion && el.animate) el.animate([{ opacity: 0.2, transform: 'translateY(4px)' }, { opacity: 1, transform: 'none' }], { duration: 350, easing: 'ease-out' });
    });
    $$('[data-variant-label]', scope).forEach((el) => { el.textContent = d.label; });
    const compare = $('[data-compare-display]', form);
    const save = $('[data-save]', form);
    if (compare) { compare.textContent = d.compare; compare.hidden = !d.compare; }
    if (save) { save.hidden = !d.compare; $('[data-save-pct]', save).textContent = d.discount; }

    const stock = Number(d.stock);
    const low = Number(d.low || 5);
    const line = $('[data-stock-line]', form);
    if (line) {
      line.className = `stock-line${stock <= 0 ? ' stock-line--out' : stock <= low ? ' stock-line--low' : ''}`;
      line.textContent = stock <= 0 ? t('soldOut') : stock <= low ? t('lowStock').replace('%s', stock) : t('inStock');
    }
    const qty = $('.qty__input', form);
    if (qty) {
      qty.max = Math.max(1, Number(d.max) || 1);
      if (Number(qty.value) > Number(qty.max)) qty.value = qty.max;
      syncQty(qty.closest('[data-qty]'));
    }
    $$('[data-add-button], [data-buy-now]', form).forEach((b) => { b.disabled = stock <= 0; });
    const label = $('[data-add-label]', form);
    if (label) label.textContent = stock <= 0 ? t('soldOut') : t('addToBag');
    if (onProductPage) $$('[data-sticky-add]').forEach((b) => { b.disabled = stock <= 0; });
  };
  document.addEventListener('change', (e) => {
    const radio = e.target.closest('[data-variant-picker] input[type="radio"]');
    if (radio) updateVariant(radio);
  });

  /* --------------------------------------------------------------------- tabs */
  $$('[data-tabs]').forEach((tabs) => {
    const list = $('[role="tablist"]', tabs);
    const buttons = $$('[role="tab"]', list);
    const load = (panel) => {
      // Panels with data-src are fetched (GET) the first time they are shown.
      if (!panel?.dataset.src || panel.dataset.loaded) return;
      panel.dataset.loaded = '1';
      request(panel.dataset.src).then(({ data }) => {
        panel.innerHTML = data;
        $$('[data-carousel]', panel).forEach((c) => initCarousel(c));
        observeReveal(panel);
      }).catch(() => { delete panel.dataset.loaded; });
    };
    const select = (btn, focus = false) => {
      buttons.forEach((b) => {
        const selected = b === btn;
        b.setAttribute('aria-selected', String(selected));
        b.tabIndex = selected ? 0 : -1;
        const panel = document.getElementById(b.getAttribute('aria-controls'));
        if (panel) panel.hidden = !selected;
        if (selected) load(panel);
      });
      if (focus) btn.focus();
    };
    // Warm the next tab in the background when the visitor hovers it.
    buttons.forEach((b) => b.addEventListener('pointerenter', () => load(document.getElementById(b.getAttribute('aria-controls'))), { once: true }));
    buttons.forEach((b) => b.addEventListener('click', () => select(b)));
    list.addEventListener('keydown', (e) => {
      const i = buttons.indexOf(document.activeElement);
      if (i < 0) return;
      const forward = isRTL ? 'ArrowLeft' : 'ArrowRight';
      const back = isRTL ? 'ArrowRight' : 'ArrowLeft';
      if (e.key === forward) { e.preventDefault(); select(buttons[(i + 1) % buttons.length], true); }
      if (e.key === back) { e.preventDefault(); select(buttons[(i - 1 + buttons.length) % buttons.length], true); }
    });
  });

  /* ---------------------------------------------------------------- carousels */
  const initCarousel = (root) => {
    if (root.dataset.ready) return;
    root.dataset.ready = '1';
    const track = $('[data-carousel-track]', root);
    const prev = $('[data-carousel-prev]', root);
    const next = $('[data-carousel-next]', root);
    const bar = $('[data-carousel-progress]', root);
    if (!track) return;
    const update = () => {
      const max = track.scrollWidth - track.clientWidth;
      const pos = Math.abs(track.scrollLeft);
      if (prev) prev.disabled = pos <= 2;
      if (next) next.disabled = pos >= max - 2;
      if (bar && track.scrollWidth) {
        const ratio = track.clientWidth / track.scrollWidth;
        const progress = max > 0 ? pos / max : 0;
        bar.style.width = `${ratio * 100}%`;
        bar.style.transform = `translateX(${(isRTL ? -1 : 1) * progress * ((1 - ratio) / ratio) * 100}%)`;
      }
      root.classList.toggle('is-static', max <= 2);
    };
    const step = (dir) => track.scrollBy({ left: dir * track.clientWidth * 0.9 * (isRTL ? -1 : 1), behavior: reduceMotion ? 'auto' : 'smooth' });
    prev?.addEventListener('click', () => step(-1));
    next?.addEventListener('click', () => step(1));
    track.addEventListener('scroll', () => requestAnimationFrame(update), { passive: true });
    if ('ResizeObserver' in window) new ResizeObserver(update).observe(track);
    update();
  };
  window.AF.initCarousel = initCarousel;
  $$('[data-carousel]').forEach(initCarousel);

  /* ------------------------------------------------------ reveal on scroll */
  const io = 'IntersectionObserver' in window
    ? new IntersectionObserver((entries) => entries.forEach((entry) => {
      if (entry.isIntersecting) { entry.target.classList.add('is-visible'); io.unobserve(entry.target); }
    }), { rootMargin: '0px 0px -6% 0px', threshold: 0.06 })
    : null;
  const observeReveal = (root = document) => $$('.reveal:not(.is-visible)', root).forEach((el) => (io ? io.observe(el) : el.classList.add('is-visible')));
  window.AF.observeReveal = observeReveal;
  observeReveal();

  /* ------------------------------------------------------------ count-up numbers */
  const countIO = 'IntersectionObserver' in window ? new IntersectionObserver((entries) => entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    countIO.unobserve(entry.target);
    const el = entry.target;
    const target = Number(el.dataset.countTo);
    const suffix = el.dataset.suffix || '';
    if (reduceMotion) { el.textContent = target + suffix; return; }
    const start = performance.now();
    const duration = 1600;
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased) + suffix;
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }), { threshold: 0.5 }) : null;
  // Final values are rendered server-side; reset to 0 only when we can animate them.
  if (countIO && !reduceMotion) $$('[data-count-to]').forEach((el) => { el.textContent = `0${el.dataset.suffix || ''}`; countIO.observe(el); });

  /* ---------------------------------------------------------------- passwords */
  $$('input[type="password"]').forEach((input) => {
    const wrap = input.parentElement;
    wrap.classList.add('password-wrap');
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'password-toggle';
    btn.setAttribute('aria-label', t('show'));
    btn.innerHTML = '<svg class="icon" width="20" height="20" aria-hidden="true"><use href="#i-eye"></use></svg>';
    btn.addEventListener('click', () => {
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-label', show ? t('hide') : t('show'));
      $('use', btn).setAttribute('href', show ? '#i-eye-off' : '#i-eye');
      input.focus();
    });
    wrap.append(btn);

    if (input.hasAttribute('data-password-strength')) {
      const meter = document.createElement('div');
      meter.className = 'strength';
      meter.setAttribute('aria-live', 'polite');
      meter.innerHTML = '<span class="strength__bar"><span></span></span><span class="strength__label"></span>';
      wrap.after(meter);
      const labels = ['', t('weak'), t('fair'), t('good'), t('strong')];
      input.addEventListener('input', () => {
        const v = input.value;
        let score = 0;
        if (v.length >= 8) score++;
        if (v.length >= 12) score++;
        if (/[a-z]/.test(v) && /[A-Z]/.test(v)) score++;
        if (/\d/.test(v)) score++;
        if (/[^A-Za-z0-9]/.test(v)) score++;
        const level = v ? Math.max(1, Math.min(4, score)) : 0;
        meter.dataset.level = level;
        $('.strength__bar span', meter).style.width = `${level * 25}%`;
        $('.strength__label', meter).textContent = labels[level];
      });
    }
  });

  /* -------------------------------------------------------------- misc widgets */
  // Toggle visibility: <button data-toggle="#target">
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-toggle]');
    if (!btn) return;
    const target = $(btn.dataset.toggle);
    if (!target) return;
    target.hidden = !target.hidden;
    btn.setAttribute('aria-expanded', String(!target.hidden));
    if (!target.hidden) {
      target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'center' });
      setTimeout(() => $('input:not([type=hidden]), textarea', target)?.focus({ preventScroll: true }), 400);
    }
  });

  // Copy to clipboard
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-copy]');
    if (!btn) return;
    try { await navigator.clipboard.writeText(btn.dataset.copy); Toast.show(t('copied'), 'success', { duration: 2000 }); } catch { /* ignore */ }
  });

  // Auto-submit selects (language switcher)
  document.addEventListener('change', (e) => {
    const form = e.target.closest('form[data-autosubmit]');
    if (form) form.submit();
  });

  // Footer columns: accordions on mobile, always open on desktop
  const desktop = window.matchMedia('(min-width: 900px)');
  const syncFooter = () => $$('[data-footer-col]').forEach((d) => { d.open = desktop.matches; });
  syncFooter();
  desktop.addEventListener?.('change', syncFooter);

  // Checkout: fill from a saved address & gift message toggle
  document.addEventListener('click', (e) => {
    const card = e.target.closest('[data-fill-address]');
    if (!card) return;
    const form = card.closest('form');
    Object.entries(card.dataset).forEach(([key, value]) => {
      const field = form.elements.namedItem(key);
      if (field && 'value' in field) field.value = value;
    });
    $$('[data-fill-address]', form).forEach((c) => c.classList.toggle('is-selected', c === card));
  });
  document.addEventListener('change', (e) => {
    if (e.target.name === 'is_gift') {
      const box = $('[data-gift-message]');
      if (box) box.hidden = !e.target.checked;
    }
    if (e.target.matches('[data-create-account]')) {
      const box = $('[data-create-account-fields]');
      if (!box) return;
      box.hidden = !e.target.checked;
      if (e.target.checked) setTimeout(() => $('input', box)?.focus(), 50);
    }
  });

  // Email links: a chooser on desktop (mail app, Gmail, Outlook, Yahoo, copy) — phones open their mail app.
  const composer = $('#email-composer');
  document.addEventListener('click', (e) => {
    const link = e.target.closest('a[href^="mailto:"]');
    if (!link || !composer || link.closest('#email-composer')) return;
    if (window.matchMedia('(pointer: coarse)').matches || e.metaKey || e.ctrlKey) return;
    e.preventDefault();
    const url = new URL(link.href);
    const to = decodeURIComponent(url.pathname);
    const subject = url.searchParams.get('subject') || '';
    const body = url.searchParams.get('body') || '';
    const q = (params) => new URLSearchParams(params).toString();
    const web = {
      gmail: `https://mail.google.com/mail/?${q({ view: 'cm', fs: '1', to, su: subject, body })}`,
      outlook: `https://outlook.live.com/mail/0/deeplink/compose?${q({ to, subject, body })}`,
      yahoo: `https://compose.mail.yahoo.com/?${q({ to, subject, body })}`,
    };
    $('[data-email-to]', composer).textContent = to || subject;
    $('[data-email-app]', composer).href = link.href;
    $$('[data-email-web]', composer).forEach((a) => { a.href = web[a.dataset.emailWeb]; });
    const copy = $('[data-email-copy]', composer);
    copy.hidden = !to;
    copy.onclick = async () => {
      try { await navigator.clipboard.writeText(to); Toast.show(t('copied'), 'success', { duration: 2000 }); Overlay.close(composer); } catch { /* ignore */ }
    };
    $('[data-email-form]', composer).hidden = !to;
    Overlay.open('email-composer', link);
  });
  composer?.addEventListener('click', (e) => {
    if (e.target.closest('[data-email-app], [data-email-web], [data-email-form]')) setTimeout(() => Overlay.close(composer), 150);
  });

  // PIN code → state: pre-select the Indian state as soon as 6 digits are typed
  const pinMaps = new WeakMap();
  document.addEventListener('input', (e) => {
    const pin = e.target.closest('[data-pin-lookup]');
    if (!pin) return;
    const digits = pin.value.replace(/\D/g, '').slice(0, 6);
    if (digits !== pin.value) pin.value = digits;
    if (digits.length !== 6) return;
    if (!pinMaps.has(pin)) { try { pinMaps.set(pin, JSON.parse(pin.dataset.pinLookup)); } catch { pinMaps.set(pin, {}); } }
    const map = pinMaps.get(pin);
    const state = map[digits.slice(0, 4)] || map[digits.slice(0, 3)] || map[digits.slice(0, 2)];
    const select = pin.form?.querySelector('[data-state-select]');
    if (!state || !select || select.value === state) return;
    select.value = state;
    bump(select, 'is-autofilled');
    select.dispatchEvent(new Event('change', { bubbles: true }));
  });

  // Style guide demo toasts
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-demo-toast]');
    if (btn) Toast.show(`This is a ${btn.dataset.demoToast} notification.`, btn.dataset.demoToast);
  });
})();
