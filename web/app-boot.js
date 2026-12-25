/* PawsCare web app, last part: the router for the gate and the three faces. */
(function () {
  'use strict';
  function foot(mount) {
    var f = document.createElement('footer');
    f.className = 'appfoot no-print';
    var a = document.createElement('a');
    a.href = '/';
    a.textContent = 'PawsCare';
    f.appendChild(a);
    f.appendChild(document.createTextNode(' \u00B7 ' + new Date().getFullYear()));
    mount.appendChild(f);
    if (window.MutationObserver) {
      new MutationObserver(function () {
        if (f.parentNode === mount && mount.lastChild !== f) mount.appendChild(f);
      }).observe(mount, {childList: true});
    }
  }

  var PC = window.PC, shellMode = '', timer = 0;
  function root() { return document.getElementById('root'); }
  function parts() { return (location.hash || '').replace(/^#\/?/, '').split('/'); }
  function route() {
    var p = parts(), r = root();
    clearInterval(timer);
    if (p[0] === 'gate' || (!p[0] && !localStorage.getItem('pc_mode')) || !PC.user()) { shellMode = ''; PC.gate(r); return; }
    if (!p[0]) { location.hash = '#/' + (PC.HOME[localStorage.getItem('pc_mode')] || 'p/home'); return; }
    var mode = p[0] === 'v' ? 'v' : p[0] === 'a' ? 'a' : 'p';
    if (shellMode !== mode) { shellMode = mode; PC.shell(r, mode); }
    var mount = document.getElementById('content');
    if (!mount) return;
    K.clear(mount); mount.classList.remove('enter'); void mount.offsetWidth; mount.classList.add('enter');
    var table = PC[mode.toUpperCase()], dflt = {p: 'home', v: 'today', a: 'dashboard'}[mode], name = p[1] || dflt;
    var fn = table[name] || table[dflt];
    if (name === 'adopt' && p[2]) fn = PC.pages.adoptPet;
    PC.lookups().then(function () { try { fn(mount); } catch (e) { K.fail(e); } foot(mount); if (window.I18N) I18N.apply(); }).catch(K.fail);
    var cur = table[name] ? name : dflt;
    PC.mark(cur);
    window.scrollTo(0, 0);
    if (window.I18N) I18N.apply();
  }
  window.addEventListener('hashchange', route);
  K.refresh = route;
  function start() { route(); if (window.I18N) I18N.apply(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
