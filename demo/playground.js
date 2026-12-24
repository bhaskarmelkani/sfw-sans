(() => {
  const samples = JSON.parse(document.getElementById('samples').textContent);
  const sample = document.getElementById('sample');
  const sheet = document.getElementById('sheet');
  const mild = document.getElementById('mild');
  const strict = document.getElementById('strict');
  const readout = document.getElementById('readout');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');

  function reveal(element) {
    if (!reduced.matches) {
      element.animate([{ opacity: .55, transform: 'translateY(3px)' }, { opacity: 1, transform: 'none' }],
        { duration: 230, easing: 'ease-out' });
    }
  }

  // Text stays intact. Only the OpenType settings change.
  const features = { bars: '"ss06"', underline: '"ss01"', symbols: '"ss03"', plain: '"ss05"' };
  function applyMode() {
    const mode = document.querySelector('input[name=mode]:checked').value;
    mild.disabled = strict.disabled = mode === 'plain';
    const settings = [features[mode]];
    if (mild.checked && !mild.disabled) settings.push('"ss02"');
    if (strict.checked && !strict.disabled) settings.push('"ss04"');
    const value = settings.filter(Boolean).join(', ') || 'normal';
    document.documentElement.style.setProperty('--ffs', value);
    readout.textContent = 'font-feature-settings: ' + value + ';';
  }
  document.querySelector('.toolbar').addEventListener('change', () => {
    applyMode();
    reveal(sheet);
  });
  applyMode();

  function loadSample() {
    sheet.value = samples[sample.value];
    sheet.lang = sample.value === 'es' ? 'es' : 'en';
    sheet.scrollTop = 0;
    reveal(sheet);
  }
  sample.addEventListener('change', loadSample);
  document.getElementById('reset').addEventListener('click', loadSample);

  const specimen = document.getElementById('specimen');
  function compare() {
    specimen.toggleAttribute('data-plain', document.querySelector('input[name=draw]:checked').value === 'off');
  }
  document.querySelector('.compare').addEventListener('change', compare);
  compare();

  const more = document.getElementById('more');
  const rows = document.getElementById('other-examples');
  rows.hidden = true;
  more.addEventListener('click', () => {
    rows.hidden = !rows.hidden;
    more.setAttribute('aria-expanded', String(!rows.hidden));
    more.textContent = rows.hidden ? 'Show all examples' : 'Show fewer examples';
    if (rows.hidden) more.scrollIntoView({ block: 'nearest' });
    else reveal(rows);
  });

  async function copy(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Local files and embedded previews may lack clipboard permission.
      const field = document.createElement('textarea');
      field.style.cssText = 'position:fixed;inset:0;opacity:0';
      field.value = text;
      document.body.append(field);
      field.select();
      try {
        return document.execCommand('copy');
      } finally {
        field.remove();
      }
    }
  }
  document.querySelectorAll('[data-copy]').forEach(button => {
    const label = button.querySelector('span');
    const initial = label.textContent;
    let timer;
    button.addEventListener('click', async () => {
      const code = document.getElementById(button.dataset.copy);
      const copied = await copy(code.textContent).catch(() => false);
      button.focus({ preventScroll: true });
      if (!copied) window.getSelection().selectAllChildren(code);
      label.textContent = copied ? 'Copied' : 'Select and copy';
      clearTimeout(timer);
      timer = setTimeout(() => { label.textContent = initial; }, 1800);
    });
  });
})();
