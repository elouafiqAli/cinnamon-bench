// Keep links from the previous edition attached to the same record.
const home = new URL('./', location.href);
home.hash = location.hash || '#overview';
home.search = location.search;
location.replace(home);
