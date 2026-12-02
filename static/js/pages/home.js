/* Home & Scent Finder: golden-dust particles, hero parallax, scent family explorer */
(() => {
  'use strict';
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* Golden dust particles ------------------------------------------------ */
  $$('[data-particles]').forEach((canvas) => {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    let particles = [];
    let width = 0;
    let height = 0;
    let running = false;
    let frame;

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = canvas.offsetWidth;
      height = canvas.offsetHeight;
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.min(90, Math.round((width * height) / 14000));
      particles = Array.from({ length: count }, () => spawn(true));
    };
    const spawn = (anywhere = false) => ({
      x: Math.random() * width,
      y: anywhere ? Math.random() * height : height + 10,
      r: Math.random() * 1.6 + 0.3,
      vy: -(Math.random() * 0.35 + 0.08),
      drift: Math.random() * Math.PI * 2,
      alpha: Math.random() * 0.6 + 0.2,
      twinkle: Math.random() * 0.02 + 0.005,
    });
    const draw = () => {
      ctx.clearRect(0, 0, width, height);
      for (const p of particles) {
        p.y += p.vy;
        p.drift += 0.01;
        p.x += Math.sin(p.drift) * 0.15;
        p.alpha += p.twinkle;
        if (p.alpha > 0.85 || p.alpha < 0.15) p.twinkle *= -1;
        if (p.y < -10) Object.assign(p, spawn());
        const glow = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 4);
        glow.addColorStop(0, `rgba(243, 226, 179, ${p.alpha})`);
        glow.addColorStop(1, 'rgba(197, 160, 89, 0)');
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r * 4, 0, Math.PI * 2);
        ctx.fill();
      }
      if (running) frame = requestAnimationFrame(draw);
    };
    const start = () => { if (!running && !reduceMotion) { running = true; frame = requestAnimationFrame(draw); } };
    const stop = () => { running = false; cancelAnimationFrame(frame); };

    resize();
    if (reduceMotion) draw();
    window.addEventListener('resize', () => { resize(); if (!running) draw(); }, { passive: true });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([entry]) => (entry.isIntersecting ? start() : stop())).observe(canvas);
    } else start();
    document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  });

  /* Hero slider ------------------------------------------------------------ */
  const slider = document.querySelector('[data-hero-slider]');
  if (slider) {
    const slides = $$('[data-slide]', slider);
    const dots = $$('[data-slide-to]', slider);
    const pauseBtn = slider.querySelector('[data-slide-pause]');
    const INTERVAL = 7000;
    let index = 0;
    let timer = null;
    let paused = reduceMotion;
    let hover = false;
    slider.style.setProperty('--hero-interval', `${INTERVAL}ms`);

    const setTheme = () => { slider.dataset.theme = slides[index].classList.contains('hero-slide--dark') ? 'dark' : 'light'; };
    const go = (next) => {
      next = (next + slides.length) % slides.length;
      if (next === index) return;
      slides[index].classList.remove('is-active');
      slides[index].setAttribute('aria-hidden', 'true');
      $$('a', slides[index]).forEach((a) => { a.tabIndex = -1; });
      index = next;
      slides[index].classList.add('is-active');
      slides[index].removeAttribute('aria-hidden');
      $$('a', slides[index]).forEach((a) => a.removeAttribute('tabindex'));
      dots.forEach((d, i) => {
        d.classList.toggle('is-active', i === index);
        d.classList.toggle('is-done', i < index);
        d.setAttribute('aria-selected', String(i === index));
        const bar = d.querySelector('.hero-dot__bar span');
        if (bar) { bar.style.animation = 'none'; void bar.offsetWidth; bar.style.animation = ''; }
      });
      setTheme();
      schedule();
    };
    const schedule = () => {
      clearTimeout(timer);
      if (paused || hover || document.hidden || slides.length < 2) return;
      timer = setTimeout(() => go(index + 1), INTERVAL);
    };
    const setPaused = (value) => {
      paused = value;
      slider.classList.toggle('is-paused', paused || hover);
      slider.classList.toggle('is-user-paused', paused);
      pauseBtn?.setAttribute('aria-pressed', String(paused));
      schedule();
    };

    slider.querySelector('[data-slide-next]')?.addEventListener('click', () => go(index + 1));
    slider.querySelector('[data-slide-prev]')?.addEventListener('click', () => go(index - 1));
    pauseBtn?.addEventListener('click', () => setPaused(!paused));
    dots.forEach((d) => d.addEventListener('click', () => go(Number(d.dataset.slideTo))));
    if (window.matchMedia('(hover: hover)').matches) {
      slider.addEventListener('mouseenter', () => { hover = true; slider.classList.add('is-paused'); clearTimeout(timer); });
      slider.addEventListener('mouseleave', () => { hover = false; slider.classList.toggle('is-paused', paused); schedule(); });
    }
    slider.addEventListener('focusin', () => { hover = true; slider.classList.add('is-paused'); clearTimeout(timer); });
    slider.addEventListener('focusout', (e) => { if (!slider.contains(e.relatedTarget)) { hover = false; slider.classList.toggle('is-paused', paused); schedule(); } });
    slider.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') go(index + (document.dir === 'rtl' ? -1 : 1));
      if (e.key === 'ArrowLeft') go(index + (document.dir === 'rtl' ? 1 : -1));
    });
    document.addEventListener('visibilitychange', schedule);

    // Swipe
    let x0 = null, y0 = null;
    slider.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse') { x0 = e.clientX; y0 = e.clientY; } });
    slider.addEventListener('pointerup', (e) => {
      if (x0 === null) return;
      const dx = e.clientX - x0, dy = e.clientY - y0;
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(index + (dx < 0 ? 1 : -1) * (document.dir === 'rtl' ? -1 : 1));
      x0 = y0 = null;
    });

    setTheme();
    slider.classList.toggle('is-paused', paused);
    slider.classList.toggle('is-user-paused', paused);
    schedule();
  }

  /* Scent family explorer ------------------------------------------------- */
  const families = document.querySelector('[data-families]');
  if (families) {
    const items = $$('[data-family]', families);
    const activate = (item) => items.forEach((i) => i.classList.toggle('is-active', i === item));
    const hoverable = window.matchMedia('(hover: hover)').matches;
    items.forEach((item) => {
      if (hoverable) item.addEventListener('mouseenter', () => activate(item));
      item.addEventListener('focus', () => activate(item));
      item.addEventListener('click', (e) => {
        // On touch screens the first tap expands the panel, the second follows the link.
        if (!item.classList.contains('is-active')) { e.preventDefault(); activate(item); }
      });
    });
  }
})();
