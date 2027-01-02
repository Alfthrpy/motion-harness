'use strict';
// Asset studio (SPEC-018)
async function showAssets() { main.replaceChildren(h('div', { class: 'lebar' }, h('h1', {}, 'Aset'))); }
PAGES.push([/^\/aset$/, showAssets]);
