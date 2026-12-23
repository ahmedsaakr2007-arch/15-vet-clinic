/* PawsCare web app, part 1: helpers, the gate, the driver app shell and the operator console shell. */
(function () {
  'use strict';
  var h = K.h;
  var PC = window.PC = {P: {}, V: {}, A: {}};
  var I = K.registerIcon;
  I('grid', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z');
  I('swap', 'M7 4L3 8l4 4M3 8h14M17 20l4-4-4-4M21 16H7');
  I('alert', 'M12 3l10 18H2zM12 10v5M12 18h.01');
  I('bell', 'M6 17V11a6 6 0 0112 0v6l2 2H4zM10 21h4');
  I('clock', 'M12 21a9 9 0 100-18 9 9 0 000 18zM12 7v5l3 2');
  I('cog', 'M12 15a3 3 0 100-6 3 3 0 000 6zM19 12l2-1-2-4-2 1a7 7 0 00-2-1l-.5-2h-4L10 7a7 7 0 00-2 1L6 7 4 11l2 1a7 7 0 000 2l-2 1 2 4 2-1a7 7 0 002 1l.5 2h4l.5-2a7 7 0 002-1l2 1 2-4-2-1a7 7 0 000-2z');

  PC.user = function () { return parseInt(localStorage.getItem('pc_u') || '0', 10) || 0; };
  function qs(o) { return Object.keys(o).filter(function (k) { return o[k] !== '' && o[k] !== null && o[k] !== undefined && o[k] !== false; }).map(function (k) { return k + '=' + encodeURIComponent(o[k] === true ? 1 : o[k]); }).join('&'); }
  PC.get = function (path, params) { return K.api(path + '?' + qs(Object.assign({u: PC.user()}, params || {}))); };
  PC.post = function (path, body) { return K.api(path + '?' + qs({u: PC.user()}), body || {}); };
  PC.T = function (t) { return window.I18N && I18N.t ? I18N.t(t) : t; };
  PC.arg = function (i) { return decodeURIComponent((location.hash || '').replace(/^#\/?/, '').split('/')[i === undefined ? 2 : i] || ''); };
  PC.go = function (path) { location.hash = '#/' + path; };
  PC.done = function (msg) { if (msg) K.toast(msg); K.refresh(); };
  PC.me = null;
  function dd(s) { return new Date(String(s).length === 10 ? s + 'T00:00:00' : String(s).replace(' ', 'T').slice(0, 16)); }
  PC.stamp = function (s) { if (!s) return '-'; try { return dd(s).toLocaleString(K.locale(), {day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit'}); } catch (e) { return s; } };
  PC.day = function (s) { if (!s) return '-'; try { return dd(s).toLocaleDateString(K.locale(), {day: 'numeric', month: 'short', year: 'numeric'}); } catch (e) { return s; } };
  PC.time = function (s) { if (!s) return '-'; try { return dd(s).toLocaleTimeString(K.locale(), {hour: 'numeric', minute: '2-digit'}); } catch (e) { return s; } };
  PC.ago = function (s) {
    var m = Math.round((Date.now() - dd(s).getTime()) / 60000);
    if (isNaN(m)) return '';
    if (m < 1) return PC.T('just now');
    if (m < 60) return m + PC.T('m ago');
    if (m < 1440) return Math.round(m / 60) + PC.T('h ago');
    return Math.round(m / 1440) + PC.T('d ago');
  };
  PC.n = function (v, d) { return K.num(v === null || v === undefined ? 0 : v, {maximumFractionDigits: d === undefined ? 0 : d}); };
  PC.$ = function (v) { return K.money(v || 0); };
  PC.title = function (t, sub, right) { return h('div', {class: 'page-title'}, h('div', null, h('h2', null, t), sub ? h('p', null, sub) : null), right || null); };
  PC.kpi = function (label, value, note, color, cls) { return h('div', {class: 'kpi', style: {'--kc': color || 'var(--accent)'}}, h('small', null, label), h('b', null, value), note ? h('em', {class: cls || ''}, note) : null); };
  PC.empty = function (icon, title, text) { return h('div', {style: {textAlign: 'center', padding: '30px 16px'}}, h('div', {style: {color: 'var(--muted)'}}, K.icon(icon, 40)), h('h3', null, title), h('p', {class: 'muted'}, text || '')); };
  PC.tabs = function (items, value, onPick) {
    var box = h('div', {class: 'tabs'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: String(it[0]) === String(value) ? 'on' : '', onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  PC.chips = function (items, value, onPick) {
    var box = h('div', {class: 'chips'});
    items.forEach(function (it) { var b = h('button', {type: 'button', class: 'chip' + (String(it[0]) === String(value) ? ' on' : ''), onclick: function () { K.$$('button', box).forEach(function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(it[0]); }}, it[1]); box.appendChild(b); });
    return box;
  };
  PC.barRows = function (rows, color) {
    rows = rows.map(function (r) { return Array.isArray(r) ? {label: r[0], value: r[1]} : r; });
    var max = Math.max.apply(null, rows.map(function (r) { return r.value; }).concat([1]));
    return h('div', null, rows.map(function (r) { return h('div', {class: 'bar-row'}, h('span', {title: r.label}, r.label), h('div', {class: 'track'}, h('i', {style: {width: (100 * r.value / max) + '%', background: r.color || color || 'var(--accent)'}})), h('b', null, PC.n(r.value))); }));
  };
  PC.state = function (s) { return h('span', {class: 'st st-' + s}, PC.T(String(s).replace(/_/g, ' ').replace(/^./, function (c) { return c.toUpperCase(); }))); };
  PC.pct = function (v) { return v === null || v === undefined ? '-' : PC.n(v, 1) + '%'; };
  PC.sp = function (sp) { return {dog: '#1C49C2', cat: '#6504B5', rabbit: '#2E7D32', bird: '#C25E00', other: '#4D4751'}[sp] || '#1C49C2'; };
  PC.pic = function (p, size) {
    var el = h('div', {class: 'petpic', style: {'--pc': PC.sp(p.species)}}, K.icon('paw', size || 48));
    return el;
  };
  PC.phase = function (s) { return PC.state(s); };

  /* ------------------------------------------------ gate */
  var HOME = {p: 'p/home', v: 'v/today', a: 'a/dashboard'};
  PC.HOME = HOME;
  PC.gate = function (root) {
    K.clear(root); document.body.className = '';
    function pick(mode) {
      if (["v", "a"].indexOf(mode) >= 0 && sessionStorage.getItem('pc_auth') !== '1') {
        return PC.signin(root, function () { sessionStorage.setItem('pc_auth', '1'); pick(mode); });
      }
      PC.get('who').then(function (w) {
        var u = mode === 'p' ? w.owners[0] : mode === 'v' ? w.vets[0] : w.admins[0];
        localStorage.setItem('pc_u', u.id); localStorage.setItem('pc_mode', mode); PC.go(HOME[mode]);
      }).catch(K.fail);
    }
    var cols = ['#1C49C2', '#4DB8E3', '#5CB85C', '#6504B5'];
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in'},
      h('div', {class: 'brand'}, h('span', {class: 'logo'}, K.icon('paw', 22)), 'PawsCare'),
      h('div', {class: 'strip'}, cols.map(function (c) { return h('span', {style: {background: c}}); })),
      h('h1', null, 'Care for every pet. ', h('em', null, 'Find every pet a home.')),
      h('p', {class: 'lead'}, 'A veterinary clinic and pet adoption centre in one system: a resource calendar, SOAP records, vaccines, pharmacy, labs, boarding, billing, and an adoption pipeline with home checks and fosters.'),
      h('div', {class: 'faces'},
        h('button', {class: 'face f1', type: 'button', onclick: function () { pick('p'); }}, K.icon('heart', 30), h('h2', null, 'I am a pet parent'), h('p', null, 'My pets, vaccine cards, booking, refills, invoices, boarding and adoption browsing.'), h('span', {class: 'go'}, 'Open my pets', K.icon('chevr', 16))),
        h('button', {class: 'face f2', type: 'button', onclick: function () { pick('v'); }}, K.icon('pill', 30), h('h2', null, 'I work at the clinic'), h('p', null, 'Resource calendar, patient records, pharmacy, labs, boarding and billing.'), h('span', {class: 'go'}, 'Open today', K.icon('chevr', 16))),
        h('button', {class: 'face f3', type: 'button', onclick: function () { pick('a'); }}, K.icon('paw', 30), h('h2', null, 'Shelter and admin'), h('p', null, 'Adoption pipeline, listings, fosters, reports, people, price list and activity.'), h('span', {class: 'go'}, 'Open the dashboard', K.icon('chevr', 16)))),
      h('div', {class: 'tools'}, K.langPicker(), K.themeButton()),
      h('p', {class: 'demo-line', style: {margin: '14px 0 0', fontSize: '13px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'))));
    if (window.I18N) I18N.apply();
  };

  /* ------------------------------------------------------- demo sign-in */
  PC.signin = function (root, onOk) {
    var T = (PC.T || function (x) { return x; }), user = 'demo', pass = '', msg = h('div', {class: 'res', hidden: true});
    function submit() {
      K.api('signin', {user: user, pass: pass}).then(function () { onOk(); }).catch(function (e) {
        msg.hidden = false; msg.textContent = (e && e.message) || 'Wrong username or password.';
      });
    }
    var userIn = h('input', {class: 'input', value: user, 'aria-label': 'Username', oninput: function (e) { user = e.target.value; }});
    var passIn = h('input', {class: 'input', type: 'password', 'aria-label': 'Password', oninput: function (e) { pass = e.target.value; }, onkeydown: function (e) { if (e.key === 'Enter') submit(); }});
    K.clear(root);
    root.appendChild(h('div', {class: 'gate'}, h('div', {class: 'gate-in', style: {maxWidth: '420px'}},
      h('div', {class: 'brand'}, h('span', {class: 'logo'}, K.icon('paw', 20)), 'PawsCare'),
      h('h1', {style: {fontSize: '28px'}}, T('Sign in')),
      h('div', {class: 'stack'}, K.field(T('Username'), userIn), K.field(T('Password'), passIn),
        h('button', {class: 'btn primary', type: 'button', onclick: submit}, T('Sign in')), msg),
      h('p', {style: {margin: '14px 0 0', fontSize: '13px', color: 'var(--muted)'}}, 'Demo account: demo \u00b7 demo1234'),
      h('div', {class: 'row', style: {marginTop: '14px'}}, h('a', {class: 'btn ghost', href: '#/gate'}, T('Back'))))));
    if (window.I18N) I18N.apply();
    passIn.focus();
  };

  /* ------------------------------------------------ shell */
  var NAV = {
    p: [['home', 'home', 'Home'], ['pets', 'paw', 'My pets'], ['book', 'calendar', 'Book a visit'], ['appointments', 'clock', 'Appointments'], ['meds', 'pill', 'Medications'], ['boarding', 'bed', 'Boarding'], ['adopt', 'heart', 'Adopt a pet'], ['applications', 'file', 'My applications'], ['invoices', 'dollar', 'Invoices'], ['messages', 'phone', 'Messages'], ['alerts', 'bell', 'Alerts']],
    v: [['today', 'home', 'Today'], ['calendar', 'calendar', 'Calendar'], ['patients', 'paw', 'Patients'], ['pharmacy', 'pill', 'Pharmacy'], ['labs', 'scan', 'Lab'], ['boarding', 'bed', 'Boarding'], ['billing', 'dollar', 'Billing'], ['messages', 'phone', 'Messages'], ['alerts', 'bell', 'Alerts']],
    a: [['dashboard', 'chart', 'Dashboard'], ['shelter', 'paw', 'Shelter'], ['applications', 'file', 'Adoption pipeline'], ['fosters', 'heart', 'Fosters'], ['reports', 'list', 'Reports'], ['people', 'users', 'People'], ['services', 'dollar', 'Price list'], ['activity', 'clock', 'Activity']]
  };
  PC.shell = function (root, mode) {
    K.clear(root); document.body.className = 'm-' + mode;
    var sb = h('aside', {class: 'osb no-print', id: 'osb'});
    function closeSb() { sb.classList.remove('open'); }
    sb.appendChild(h('div', {class: 'brandrow'}, h('span', {class: 'logo'}, K.icon('paw', 20)), 'PawsCare'));
    sb.appendChild(h('button', {class: 'whoami', type: 'button', onclick: PC.switchUser}, K.avatar('?', 34), h('span', null, h('b', {id: 'sb-name'}, ''), h('small', {id: 'sb-role'}, ''))));
    var sbSearch = h('input', {type: 'search', class: 'sbsearch', placeholder: PC.T('Search pets and people'), 'aria-label': 'Search', onkeydown: function (e) { if (e.key === 'Enter' && sbSearch.value.trim()) PC.searchBox(sbSearch.value.trim()); }});
    sb.appendChild(h('div', {class: 'sbsearchbox'}, K.icon('search', 15), sbSearch));
    NAV[mode].forEach(function (n) { sb.appendChild(h('a', {class: 'nav', href: '#/' + mode + '/' + n[0], 'data-p': n[0], onclick: closeSb}, K.icon(n[1], 18), PC.T(n[2]), n[0] === 'alerts' ? h('span', {class: 'count', id: 'cnt-alerts', hidden: true}) : n[0] === 'messages' ? h('span', {class: 'count', id: 'cnt-msg', hidden: true}) : null)); });
    if (mode === 'a') { sb.appendChild(h('h6', null, PC.T('Clinic'))); sb.appendChild(h('a', {class: 'nav', href: '#/v/today', onclick: closeSb}, K.icon('pill', 18), PC.T('Clinic side'))); }
    sb.appendChild(h('div', {class: 'sp'}));
    sb.appendChild(h('div', {class: 'sbtools'}, K.langPicker(), K.themeButton(), h('a', {class: 'icon-btn', href: '#/gate', title: 'Switch side', 'aria-label': 'Switch side', onclick: function () { localStorage.removeItem('pc_mode'); }}, K.icon('swap', 18))));
    root.appendChild(h('div', {class: 'obar no-print'}, h('button', {class: 'icon-btn', 'aria-label': 'Menu', type: 'button', onclick: function () { sb.classList.toggle('open'); }}, K.icon('menu', 22)), h('b', null, 'PawsCare')));
    root.appendChild(h('div', {class: 'oapp'}, sb, h('main', {class: 'omain', id: 'content'})));
    PC.loadMe();
  };
  PC.isAdmin = function () { return !!(PC.me && PC.me.role === 'admin'); };
  PC.isVet = function () { return !!(PC.me && (PC.me.role === 'vet' || PC.me.role === 'admin')); };
  PC.staff = function () { return !!(PC.me && PC.me.role !== 'owner'); };
  var ROLE = {owner: 'Pet parent', vet: 'Veterinarian', reception: 'Front desk', admin: 'Administrator'};
  PC.loadMe = function () {
    return PC.get('who').then(function (w) {
      var all = w.admins.concat(w.vets, w.reception, w.owners), me = all.filter(function (u) { return u.id === PC.user(); })[0] || all[0];
      if (!me) return;
      PC.me = me; if (me.id !== PC.user()) localStorage.setItem('pc_u', me.id);
      var wn = document.getElementById('sb-name'); if (wn) { wn.textContent = me.name; document.getElementById('sb-role').textContent = PC.T(ROLE[me.role] || me.role) + (me.title ? ' - ' + me.title : ''); }
      var b = K.$('.whoami'); if (b && b.firstChild) b.replaceChild(K.avatar(me.name, 34), b.firstChild);
      PC.get('notifications').then(function (ns) { var c = ns.filter(function (x) { return !x.read; }).length; var el = document.getElementById('cnt-alerts'); if (el) { el.textContent = c; el.hidden = !c; } }).catch(function () {});
      if (me.role === 'owner') PC.get('owner/home').then(function (o) { var el = document.getElementById('cnt-msg'); if (el) { el.textContent = o.unread; el.hidden = !o.unread; } }).catch(function () {});
      else PC.get('inbox').then(function (r) { var c = r.reduce(function (a, x) { return a + x.unread; }, 0); var el = document.getElementById('cnt-msg'); if (el) { el.textContent = c; el.hidden = !c; } }).catch(function () {});
    }).catch(function () {});
  };
  PC.switchUser = function () {
    PC.get('who').then(function (w) {
      var mode = (location.hash.split('/')[1] || 'p'), list = mode === 'p' ? w.owners : mode === 'v' ? w.vets.concat(w.reception, w.admins) : w.admins;
      var m = K.modal(PC.T('Who is signed in?'), h('div', {class: 'list', style: {maxHeight: '60vh', overflow: 'auto'}}, list.map(function (c) {
        return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { localStorage.setItem('pc_u', c.id); m.close(); K.toast(PC.T('Switched person')); PC.cache = null; PC.loadMe(); K.refresh(); }},
          K.avatar(c.name, 34), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, PC.T(ROLE[c.role] || c.role))), c.id === PC.user() ? K.badge(PC.T('Active'), 'ok') : null); })));
    }).catch(K.fail);
  };
  PC.searchBox = function (q) {
    PC.get('search', {q: q}).then(function (r) {
      var rows = [];
      (r.pets || []).forEach(function (x) { rows.push({title: x.name, sub: PC.T(x.species) + (x.owner ? ' - ' + x.owner : ''), link: (PC.staff() ? 'v' : 'p') + '/pet/' + x.id}); });
      (r.people || []).forEach(function (x) { rows.push({title: x.name, sub: x.phone, link: 'v/messages/' + x.id}); });
      var m = K.modal(PC.T('Search') + ': ' + q, h('div', {class: 'list'}, rows.length ? rows.map(function (x) { return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { m.close(); PC.go(x.link); }}, h('div', {class: 'grow'}, h('b', null, x.title), h('small', null, x.sub))); }) : [PC.empty('search', PC.T('Nothing found'))]));
    }).catch(K.fail);
  };
  PC.mark = function (page) { K.$$('#osb a.nav').forEach(function (a) { a.classList.toggle('on', a.getAttribute('data-p') === page); }); };
  PC.lookups = function () { return PC.cache ? Promise.resolve(PC.cache) : PC.get('lookups').then(function (l) { PC.cache = l; return l; }); };
  PC.after = function () { if (window.I18N) I18N.apply(); };
  PC.form = function (title, fields, okLabel, onOk) {
    var inputs = {};
    var body = h('div', {class: 'grid', style: {gap: '10px'}}, fields.map(function (f) { inputs[f.key] = f.el; return K.field(PC.T(f.label), f.el, f.hint ? PC.T(f.hint) : null); }));
    var m = K.modal(PC.T(title), body, [h('button', {class: 'btn ghost', type: 'button', onclick: function () { m.close(); }}, PC.T('Cancel')), h('button', {class: 'btn primary', type: 'button', onclick: function () {
      var v = {}; Object.keys(inputs).forEach(function (k) { var e = inputs[k]; v[k] = e.type === 'checkbox' ? e.checked : e.value; });
      onOk(v, m);
    }}, PC.T(okLabel))]);
    if (window.I18N) I18N.apply();
    return m;
  };
  /* the confirmation after a booking, carrying what the pet is due for (E16) */
  PC.bookingDone = function (id) {
    PC.get('appointment/confirmation', {id: id}).then(function (c) {
      var mm = K.modal(PC.T('Appointment booked'), h('div', {class: 'stack'},
        h('div', {class: 'item'}, K.icon('calendar', 18), h('div', {class: 'grow'}, h('b', null, c.type_name + ' - ' + c.pet_name), h('small', null, PC.stamp(c.start_at) + ' - ' + c.resource_name))),
        c.reminder ? h('div', {class: 'alert info'}, K.icon('bell', 18), h('span', null, c.reminder)) : null),
        [K.btn(PC.T('Done'), 'primary', function () { mm.close(); PC.go(PC.staff() ? 'v/today' : 'p/appointments'); })]);
      PC.after();
    }).catch(K.fail);
  };

  /* a printable prescription for one medication (E15): a preview you can print */
  /* "once a day" reads like a prescription; "1 times a day" does not. */
  PC.perDay = function (n) {
    n = Number(n) || 0;
    if (n === 1) return PC.T('once a day');
    if (n === 2) return PC.T('twice a day');
    return n + ' ' + PC.T('times a day');
  };

  PC.printRx = function (petName, ownerName, r) {
    var sheet = h('div', {class: 'rxsheet'},
      h('h1', null, PC.T('Prescription')),
      h('div', {class: 'rxmeta'}, h('b', null, petName), h('span', null, ownerName ? PC.T('Owner') + ': ' + ownerName : ''), h('span', null, PC.day(new Date().toISOString()))),
      h('div', {class: 'rxline'}, h('b', null, r.med),
        h('div', null, r.dose_mg + ' mg, ' + PC.perDay(r.per_day) + ', ' + r.days + ' ' + PC.T('days') + ' - ' + r.quantity + ' ' + PC.T('to dispense')),
        r.notes ? h('div', {class: 'muted'}, r.notes) : null),
      h('div', {class: 'rxsig'}, PC.T('Veterinarian') + ': ______________________'));
    var mm = K.modal(PC.T('Prescription'), sheet, [K.btn(PC.T('Close'), 'ghost', function () { mm.close(); }),
      K.btn(PC.T('Print'), 'primary', function () {
        document.body.classList.add('rxmode');
        window.onafterprint = function () { document.body.classList.remove('rxmode'); window.onafterprint = null; };
        window.print();
        setTimeout(function () { document.body.classList.remove('rxmode'); }, 800);
      }, 'printer')], {wide: false});
    PC.after();
  };

  PC.petLink = function (p, v) { return (PC.staff() ? 'v' : 'p') + '/pet/' + (p.id || p.pet_id || p); };
})();
