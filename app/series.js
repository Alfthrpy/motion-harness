'use strict';
// Series studio (SPEC-019)
async function showSeriesList() { main.replaceChildren(h('div', { class: 'lebar' }, h('h1', {}, 'Seri'))); }
PAGES.push([/^\/seri$/, showSeriesList]);
