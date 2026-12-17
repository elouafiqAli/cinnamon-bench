(() => {
  'use strict';

  // Pair each image with a visible model name. See MARKS.md for sources and usage.
  const files = new Map([
    ['haiku', 'claude-spark.svg'],
    ['luna', 'luna.png'],
    ['tinker-mini', 'inkling-tinker.svg'],
    ['tinker-small', 'inkling-tinker.svg'],
    ['gemini-31', 'gemini-spark.png'],
    ['gemini-35', 'gemini-spark.png']
  ]);

  window.modelMark = key => {
    const file = files.get(key);
    if (!file) return null;
    const image = document.createElement('img');
    image.className = 'model-mark';
    image.alt = '';
    image.width = image.height = 24;
    image.src = 'assets/marks/' + file;
    return image;
  };
})();
