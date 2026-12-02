/* Scent Finder quiz: step-by-step questions, progress, AJAX results */
(() => {
  'use strict';
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => Array.from(c.querySelectorAll(s));
  const form = $('[data-finder-form]');
  if (!form) return;

  const steps = $$('[data-finder-step]', form);
  const progress = $('[data-finder-progress]', form);
  const counter = $('[data-finder-current]', form);
  const back = $('[data-finder-back]', form);
  const nav = $('.finder__nav', form);
  const resultsSection = $('[data-finder-results]');
  const resultsBody = $('[data-finder-results-body]');
  let current = 0;

  const show = (index) => {
    current = Math.max(0, Math.min(steps.length - 1, index));
    steps.forEach((step, i) => step.classList.toggle('is-active', i === current));
    progress.style.width = `${((current + 1) / steps.length) * 100}%`;
    counter.textContent = current + 1;
    back.disabled = current === 0;
    nav.classList.toggle('is-last', current === steps.length - 1 && !!$('input:checked', steps[current]));
  };

  const answered = (index) => !!$('input:checked', steps[index]);

  // Pointer users advance automatically after choosing; keyboard users press Enter.
  form.addEventListener('click', (e) => {
    const option = e.target.closest('.finder-option');
    if (!option || e.detail === 0) return;
    setTimeout(() => {
      if (current < steps.length - 1) show(current + 1);
      else show(current);
    }, 380);
  });
  form.addEventListener('change', () => show(current));
  back.addEventListener('click', () => show(current - 1));

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!answered(current)) { $('input', steps[current])?.focus(); return; }
    if (current < steps.length - 1) { show(current + 1); $('input', steps[current])?.focus(); return; }
    const btn = $('[data-finder-submit]', form);
    btn.classList.add('is-loading');
    try {
      const params = new URLSearchParams(new FormData(form));
      const { data } = await window.AF.request(`${form.action}?${params}`);
      resultsBody.innerHTML = data;
      resultsSection.hidden = false;
      window.AF.observeReveal?.(resultsBody);
      resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (err) {
      form.submit();
    } finally {
      btn.classList.remove('is-loading');
    }
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('[data-finder-restart]')) return;
    form.reset();
    show(0);
    resultsSection.hidden = true;
    form.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });

  show(0);
})();
