'use strict';

const archiveSections = new Set([
  'overview', 'lab', 'effort', 'trial', 'errands', 'shops', 'performance',
  'control', 'results', 'conversations', 'data', 'methods',
]);

function openArchivedSection() {
  const section = location.hash.slice(1).split('/')[0];
  if (archiveSections.has(section)) {
    const archive = new URL('benchmark.html', location.href);
    archive.hash = location.hash;
    location.replace(archive);
  }
}

window.addEventListener('hashchange', openArchivedSection);
openArchivedSection();
