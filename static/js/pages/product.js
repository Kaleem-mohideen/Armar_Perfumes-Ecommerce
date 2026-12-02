/* Product page: gallery + zoom, sticky add-to-bag, delivery estimate, recently viewed */
(() => {
  'use strict';
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const page = $('[data-product-page]');
  if (!page) return;
  const config = JSON.parse($('#js-config')?.textContent || '{}');

  /* Gallery thumbnails ------------------------------------------------------ */
  const gallery = $('[data-gallery]', page);
  gallery?.addEventListener('click', (e) => {
    const thumb = e.target.closest('[data-gallery-thumb]');
    if (!thumb) return;
    const index = thumb.dataset.galleryThumb;
    $$('[data-gallery-image]', gallery).forEach((img) => img.classList.toggle('is-active', img.dataset.galleryImage === index));
    $$('[data-gallery-thumb]', gallery).forEach((t) => t.classList.toggle('is-active', t === thumb));
  });

  /* Hover zoom (fine pointers) --------------------------------------------- */
  const stage = $('[data-zoom]', page);
  if (stage && window.matchMedia('(pointer: fine)').matches) {
    stage.addEventListener('pointermove', (e) => {
      const rect = stage.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * 100;
      const y = ((e.clientY - rect.top) / rect.height) * 100;
      const target = $('.pdp__image.is-active', stage) || $('.bottle-art', stage);
      if (target) target.style.transformOrigin = `${x}% ${y}%`;
      stage.classList.add('is-zooming');
    });
    stage.addEventListener('pointerleave', () => stage.classList.remove('is-zooming'));
  }

  /* Sticky add-to-bag bar --------------------------------------------------- */
  const bar = $('[data-sticky-buy]');
  const mainButton = $('.pdp [data-add-button]');
  if (bar && mainButton && 'IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      const show = !entry.isIntersecting && entry.boundingClientRect.top < 0;
      bar.classList.toggle('is-visible', show);
      bar.setAttribute('aria-hidden', String(!show));
      $('[data-sticky-add]', bar).tabIndex = show ? 0 : -1;
      document.body.classList.toggle('has-sticky-bar', show);
    }).observe(mainButton);
    $('[data-sticky-add]', bar).addEventListener('click', () => mainButton.click());
  }

  /* Delivery estimate (skips Sundays) --------------------------------------- */
  const estimate = $('[data-delivery-estimate]');
  if (estimate) {
    const addBusinessDays = (date, days) => {
      const d = new Date(date);
      while (days > 0) { d.setDate(d.getDate() + 1); if (d.getDay() !== 0) days -= 1; }
      return d;
    };
    const fmt = new Intl.DateTimeFormat(document.documentElement.lang || 'en', { weekday: 'short', day: 'numeric', month: 'short' });
    const from = addBusinessDays(new Date(), Number(estimate.dataset.minDays || 3));
    const to = addBusinessDays(new Date(), Number(estimate.dataset.maxDays || 6));
    $('[data-delivery-dates]', estimate).textContent = `${fmt.format(from)} – ${fmt.format(to)}`;
  }

  /* Share: native sheet on phones, small menu elsewhere */
  $$('[data-share]').forEach((share) => {
    const menu = $('[data-share-menu]', share);
    const toggle = $('[data-share-toggle]', share);
    const setOpen = (open) => { menu.hidden = !open; toggle.setAttribute('aria-expanded', String(open)); };
    toggle.addEventListener('click', async () => {
      if (navigator.share && window.matchMedia('(pointer: coarse)').matches) {
        try { await navigator.share({ title: share.dataset.title, url: share.dataset.url }); return; } catch { /* cancelled */ }
      }
      setOpen(menu.hidden);
    });
    document.addEventListener('click', (e) => { if (!share.contains(e.target)) setOpen(false); });
    menu.addEventListener('click', (e) => { if (e.target.closest('a, button')) setTimeout(() => setOpen(false), 100); });
  });

  /* Keep note tooltips inside the viewport (phones) */
  const placeTip = (card) => {
    const tip = card.querySelector('.note-card__tip');
    if (!tip) return;
    card.style.setProperty('--tip-dx', '0px');
    requestAnimationFrame(() => {
      const r = tip.getBoundingClientRect();
      const margin = 10;
      let dx = 0;
      if (r.left < margin) dx = margin - r.left;
      else if (r.right > window.innerWidth - margin) dx = window.innerWidth - margin - r.right;
      card.style.setProperty('--tip-dx', `${Math.round(dx)}px`);
    });
  };
  $$('[data-note]').forEach((card) => {
    card.addEventListener('pointerenter', () => placeTip(card));
    card.addEventListener('focus', () => placeTip(card));
  });

  /* Note cards: tooltips also work on touch (tap to toggle) ------------------ */
  document.addEventListener('click', (e) => {
    const card = e.target.closest('[data-note]');
    $$('[data-note][aria-expanded="true"]').forEach((c) => { if (c !== card) c.setAttribute('aria-expanded', 'false'); });
    if (card) { card.setAttribute('aria-expanded', String(card.getAttribute('aria-expanded') !== 'true')); placeTip(card); }
  });

  /* Selected size lives in the URL (?size=6-ml) — shareable & survives reloads */
  document.addEventListener('change', (e) => {
    const radio = e.target.closest('.pdp [data-variant-picker] input[type="radio"]');
    if (!radio) return;
    const url = new URL(location.href);
    url.searchParams.set('size', radio.dataset.label.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''));
    history.replaceState(history.state, '', url);
  });

  /* Reviews: sort & "load more" via GET (AJAX) ------------------------------ */
  const reviewList = $('[data-review-list]');
  if (reviewList) {
    const items = $('[data-review-items]', reviewList);
    let sort = 'recent';
    let withMedia = false;
    const query = (page) => `${reviewList.dataset.src}?sort=${sort}&page=${page}${withMedia ? '&media=1' : ''}`;
    const fetchPage = async (page, replace) => {
      const { data } = await window.AF.request(query(page));
      const tpl = document.createElement('template');
      tpl.innerHTML = data.trim();
      const wrap = tpl.content.firstElementChild;
      if (replace) items.innerHTML = '';
      items.append(...wrap.children);
      let more = $('[data-review-more]', reviewList);
      if (wrap.dataset.hasNext === '1') {
        if (!more) {
          more = document.createElement('a');
          more.className = 'btn btn--outline btn--block mt-3';
          more.dataset.reviewMore = '';
          more.textContent = reviewList.dataset.moreLabel || 'Load more reviews';
          reviewList.append(more);
        }
        more.dataset.page = wrap.dataset.nextPage;
        more.href = query(wrap.dataset.nextPage);
      } else if (more) {
        more.remove();
      }
    };
    reviewList.addEventListener('click', (e) => {
      const more = e.target.closest('[data-review-more]');
      if (!more) return;
      e.preventDefault();
      more.classList.add('is-loading');
      fetchPage(more.dataset.page, false).finally(() => more.classList.remove('is-loading'));
    });
    const moreBtn = $('[data-review-more]', reviewList);
    if (moreBtn) reviewList.dataset.moreLabel = moreBtn.textContent.trim();
    const refresh = () => {
      items.style.opacity = '.4';
      fetchPage(1, true).finally(() => { items.style.opacity = ''; });
    };
    $('[data-review-sort]')?.addEventListener('change', (e) => { sort = e.target.value; refresh(); });
    $('[data-review-media-filter]')?.addEventListener('change', (e) => {
      withMedia = e.target.checked;
      e.target.closest('.chip')?.classList.toggle('is-active', withMedia);
      refresh();
    });
  }

  /* Review form: live character count, photo/video dropzone, upload progress -- */
  const reviewForm = $('[data-review-form]');
  if (reviewForm) initReviewForm(reviewForm);

  function initReviewForm(form) {
    const { t, esc } = window.AF;
    const body = form.elements.namedItem('body');
    const counter = $('[data-char-count]', form);
    const MIN = Number(body?.getAttribute('minlength') || 20);
    const MAX = Number(body?.getAttribute('maxlength') || 2000);
    const syncCount = () => {
      if (!body || !counter) return;
      const n = body.value.trim().length;
      counter.textContent = n < MIN ? t('charsMore').replace('%s', MIN - n) : t('charsLeft').replace('%s', MAX - body.value.length);
      counter.classList.toggle('is-short', n > 0 && n < MIN);
    };
    body?.addEventListener('input', syncCount);
    syncCount();

    // ---- dropzone
    const zone = $('[data-dropzone]', form);
    const input = zone && $('input[type="file"]', zone);
    const previews = zone && $('[data-dropzone-previews]', zone);
    const limits = zone ? {
      files: Number(zone.dataset.maxFiles), videos: Number(zone.dataset.maxVideos),
      image: Number(zone.dataset.maxImage), video: Number(zone.dataset.maxVideo),
    } : {};
    const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
    const VIDEO_TYPES = ['video/mp4', 'video/quicktime', 'video/webm'];
    let files = [];
    const urls = new Map();
    const kept = () => $$('[data-remove-media]', form).filter((c) => !c.checked).map((c) => (c.closest('label').querySelector('video') ? 'video' : 'image'));
    const syncInput = () => {
      if (!input) return;
      try {
        const dt = new DataTransfer();
        files.forEach((f) => dt.items.add(f));
        input.files = dt.files;
      } catch { /* very old browsers: the input keeps its own selection */ }
    };
    const render = () => {
      if (!previews) return;
      previews.innerHTML = '';
      files.forEach((file, i) => {
        if (!urls.has(file)) urls.set(file, URL.createObjectURL(file));
        const isVideo = file.type.startsWith('video/');
        const li = document.createElement('li');
        li.className = 'dropzone__preview';
        li.innerHTML = `${isVideo ? `<video src="${urls.get(file)}#t=0.5" muted playsinline preload="metadata"></video><span class="media-thumb__play"><svg class="icon" width="14" height="14"><use href="#i-play"></use></svg></span>` : `<img src="${urls.get(file)}" alt="">`}
          <span class="dropzone__size">${(file.size / 1048576).toFixed(1)} MB</span>
          <button type="button" class="dropzone__remove" data-index="${i}" aria-label="${esc(t('remove'))} ${esc(file.name)}"><svg class="icon" width="14" height="14"><use href="#i-close"></use></svg></button>`;
        previews.append(li);
      });
      zone.classList.toggle('has-files', files.length > 0);
    };
    const addFiles = (list) => {
      const problems = [];
      Array.from(list).forEach((file) => {
        const isImage = IMAGE_TYPES.includes(file.type);
        const isVideo = VIDEO_TYPES.includes(file.type);
        if (!isImage && !isVideo) { problems.push(t('fileType').replace('%s', file.name)); return; }
        if (file.size > (isVideo ? limits.video : limits.image)) { problems.push(t('fileTooBig').replace('%s', file.name)); return; }
        const current = kept().length + files.length;
        if (current >= limits.files) { problems.push(t('tooManyFiles').replace('%s', limits.files)); return; }
        const videos = kept().filter((k) => k === 'video').length + files.filter((f) => f.type.startsWith('video/')).length;
        if (isVideo && videos >= limits.videos) { problems.push(t('oneVideo')); return; }
        if (files.some((f) => f.name === file.name && f.size === file.size)) return; // same file twice
        files.push(file);
      });
      [...new Set(problems)].forEach((p) => window.AF.Toast.show(p, 'warning'));
      syncInput();
      render();
      window.AF.Validate?.clear(zone);
    };
    if (zone && input) {
      input.addEventListener('change', () => { if (input.files.length) addFiles(input.files); });
      ['dragenter', 'dragover'].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add('is-dragging'); }));
      ['dragleave', 'drop'].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove('is-dragging'); }));
      zone.addEventListener('drop', (e) => { if (e.dataTransfer?.files.length) addFiles(e.dataTransfer.files); });
      previews.addEventListener('click', (e) => {
        const btn = e.target.closest('.dropzone__remove');
        if (!btn) return;
        const [removed] = files.splice(Number(btn.dataset.index), 1);
        if (removed && urls.has(removed)) { URL.revokeObjectURL(urls.get(removed)); urls.delete(removed); }
        syncInput();
        render();
      });
    }
    form.addEventListener('change', (e) => {
      if (e.target.matches('[data-remove-media]')) e.target.closest('li')?.classList.toggle('is-removed', e.target.checked);
    });

    // ---- submit with XHR so we can show upload progress
    const progress = $('[data-upload-progress]', form);
    const bar = progress && $('.upload-progress__bar span', progress);
    const label = progress && $('[data-upload-label]', progress);
    let sending = false;
    form.addEventListener('submit', (e) => {
      if (e.defaultPrevented || e.submitter?.form !== form && e.submitter) return;
      e.preventDefault();
      if (sending) return; // double-click / double-tap guard
      sending = true;
      const btn = $('button[type="submit"]:not([form])', form);
      btn?.classList.add('is-loading');
      btn && (btn.disabled = true);
      const data = new FormData(form);
      data.delete('media');
      files.forEach((f) => data.append('media', f));
      const hasUploads = files.length > 0;
      const xhr = new XMLHttpRequest();
      xhr.open('POST', form.action);
      xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');
      xhr.setRequestHeader('X-CSRFToken', data.get('csrfmiddlewaretoken') || '');
      xhr.responseType = 'json';
      if (hasUploads && progress) {
        progress.hidden = false;
        xhr.upload.addEventListener('progress', (ev) => {
          if (!ev.lengthComputable) return;
          const pct = Math.round((ev.loaded / ev.total) * 100);
          bar.style.width = `${pct}%`;
          label.textContent = pct < 100 ? t('uploading').replace('%s', pct) : t('processing');
        });
      }
      const done = () => {
        sending = false;
        btn?.classList.remove('is-loading');
        btn && (btn.disabled = false);
        if (progress) { progress.hidden = true; bar.style.width = '0'; }
      };
      xhr.addEventListener('load', () => {
        const res = xhr.response || {};
        if (xhr.status >= 200 && xhr.status < 300 && res.ok) {
          window.AF.flashNext(res.message, 'success');
          const target = new URL(res.redirect || location.href, location.href);
          if (target.pathname === location.pathname) { location.hash = 'reviews'; location.reload(); } else { location.assign(target); }
          return;
        }
        done();
        if (xhr.status === 401 || xhr.status === 302) { location.reload(); return; }
        const errors = res.errors || {};
        const shown = window.AF.Validate ? window.AF.Validate.showErrors(form, errors) : 0;
        window.AF.Toast.show(res.message || t('error'), 'error');
        if (!shown) form.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
      xhr.addEventListener('error', () => { done(); window.AF.Toast.show(navigator.onLine ? t('error') : t('offline'), 'error'); });
      xhr.send(data);
    });
  }

  /* Lightbox for customer photos & videos ------------------------------------ */
  const lightbox = $('#media-lightbox');
  if (lightbox) {
    const stage = $('[data-lightbox-stage]', lightbox);
    const caption = $('[data-lightbox-caption]', lightbox);
    const count = $('[data-lightbox-count]', lightbox);
    const prev = $('[data-lightbox-prev]', lightbox);
    const next = $('[data-lightbox-next]', lightbox);
    let group = [];
    let index = 0;
    const showItem = (i) => {
      index = (i + group.length) % group.length;
      const item = group[index].dataset;
      stage.innerHTML = item.kind === 'video'
        ? `<video src="${window.AF.esc(item.src)}" controls autoplay playsinline></video>`
        : `<img src="${window.AF.esc(item.src)}" alt="">`;
      caption.textContent = item.caption || '';
      count.textContent = group.length > 1 ? `${index + 1} / ${group.length}` : '';
      prev.hidden = next.hidden = group.length < 2;
    };
    document.addEventListener('click', (e) => {
      const thumb = e.target.closest('[data-lightbox]');
      if (!thumb) return;
      e.preventDefault();
      group = $$(`[data-lightbox="${CSS.escape(thumb.dataset.lightbox)}"]`);
      showItem(group.indexOf(thumb));
      window.AF.Overlay.open('media-lightbox', thumb);
    });
    prev.addEventListener('click', () => showItem(index - 1));
    next.addEventListener('click', () => showItem(index + 1));
    lightbox.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') showItem(index + (document.dir === 'rtl' ? -1 : 1));
      if (e.key === 'ArrowLeft') showItem(index - (document.dir === 'rtl' ? -1 : 1));
    });
    let startX = null;
    stage.addEventListener('touchstart', (e) => { startX = e.touches[0].clientX; }, { passive: true });
    stage.addEventListener('touchend', (e) => {
      if (startX === null) return;
      const dx = e.changedTouches[0].clientX - startX;
      if (Math.abs(dx) > 50) showItem(index + (dx < 0 ? 1 : -1));
      startX = null;
    });
    lightbox.addEventListener('close', () => { stage.innerHTML = ''; }); // stops video playback
  }

  /* Related products: fetched only when the section approaches the viewport */
  $$('[data-lazy-section]').forEach((section) => {
    const load = () => window.AF.request(section.dataset.src).then(({ data }) => {
      if (!data.trim()) { section.remove(); return; }
      $('[data-lazy-body]', section).innerHTML = data;
      $$('[data-carousel]', section).forEach((c) => window.AF.initCarousel(c));
    }).catch(() => section.remove());
    if (!('IntersectionObserver' in window)) { load(); return; }
    const io = new IntersectionObserver(([entry]) => { if (entry.isIntersecting) { io.disconnect(); load(); } }, { rootMargin: '600px 0px' });
    io.observe(section);
  });

  /* Recently viewed (localStorage) ------------------------------------------ */
  const KEY = 'af:recently-viewed';
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } };
  const id = page.dataset.productId;
  try { localStorage.setItem(KEY, JSON.stringify([id, ...read().filter((x) => x !== id)].slice(0, 12))); } catch { /* private mode */ }

  const section = $('[data-recently-viewed]');
  const ids = read().filter((x) => x !== section?.dataset.exclude).slice(0, 8);
  if (section && ids.length && config.recentUrl) {
    window.AF.request(`${config.recentUrl}?ids=${ids.join(',')}&exclude=${id}`).then(({ data }) => {
      if (!data.trim()) return;
      $('[data-recently-viewed-body]', section).innerHTML = data;
      section.hidden = false;
      $$('[data-carousel]', section).forEach((c) => window.AF.initCarousel(c));
    }).catch(() => {});
  }
})();
