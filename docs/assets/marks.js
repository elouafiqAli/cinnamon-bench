(() => {
  'use strict';

  // One family palette across all charts. Use the same color for prompt and effort
  // variants, and keep their setup names visible to distinguish them.
  // Only use authorized local artwork here. See MARKS.md for sources and usage.
  const approved = {openai: null, muse: null};
  const claude = ['#a44725', 'claude-spark.svg'];
  const muse = ['#164cbd', approved.muse];
  const families = new Map([
    ['haiku', claude],
    ['sonnet', claude],
    ['luna', ['#17181a', approved.openai || 'luna.png']],
    ['terra', ['#17181a', approved.openai || 'terra.png']],
    ['meta', muse],
    ['ember', muse],
    ['gemini', ['#6943b3', 'gemini-spark.png']],
    ['tinker', ['#a2224f', 'inkling-tinker.svg']],
    ['lightning', ['#4a7106', null]]
  ]);
  const family = key => families.get(String(key).split('-')[0]) || ['#585858', null];

  window.brandColor = key => family(key)[0];
  window.applyBrandColors = host => {
    host.querySelectorAll('[data-brand]').forEach(el => {
      el.style.setProperty('--color', window.brandColor(el.dataset.brand));
    });
  };

  // Each mark appears beside its model name, so the image is decorative.
  window.modelMark = key => {
    const file = family(key)[1];
    if (!file) return null;
    const image = document.createElement('img');
    image.className = 'model-mark';
    image.alt = '';
    image.width = image.height = 24;
    image.src = 'assets/marks/' + file;
    return image;
  };
})();
