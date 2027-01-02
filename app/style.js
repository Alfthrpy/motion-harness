'use strict';
// Style studio (SPEC-020)
async function showStyles() { main.replaceChildren(h('div', { class: 'lebar' }, h('h1', {}, 'Gaya'))); }
async function chooseStyle(id, current, onDone) { toast('Segera hadir'); } // dialog that changes the style of one video
PAGES.push([/^\/gaya$/, showStyles]);
