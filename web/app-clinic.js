/* PawsCare web app, part 3: clinic pages (today board, resource calendar, patients, SOAP visit, pharmacy, lab). */
(function () {
  'use strict';
  var h = K.h, PC = window.PC, V = PC.V, P = PC.P, T = PC.T, after = PC.after;
  function lightText(c) { return c === '#F39C12' || c === '#FFD25A'; }

  V.today = function (m) {
    PC.get('today').then(function (d) {
      var vet = PC.isVet();
      m.appendChild(h('div', {class: 'hero'}, h('span', {class: 'paw'}, K.icon('paw', 150)), h('h2', null, T('Today') + ' - ' + PC.day(d.date)), h('p', null, d.appointments.length + ' ' + T('appointments') + ' - ' + d.waiting.length + ' ' + T('waiting in the lobby') + ' - ' + d.unsigned.length + ' ' + T('notes to sign')),
        h('div', {class: 'row'}, K.btn(T('Open calendar'), 'primary', function () { PC.go('v/calendar'); }, 'calendar'), K.btn(T('Patients'), 'primary', function () { PC.go('v/patients'); }, 'paw'))));
      m.appendChild(h('div', {class: 'kpis', style: {marginTop: '16px'}}, PC.kpi(T('Appointments'), PC.n(d.appointments.length), '', '#0482B4'), PC.kpi(T('Waiting'), PC.n(d.waiting.length), T('checked in'), '#D89E00'), PC.kpi(T('Refill requests'), PC.n(d.refills.length), '', '#7A3FB5'), PC.kpi(T('Lab to result'), PC.n(d.labs.length), '', '#17A2B8'), PC.kpi(T('Low stock'), PC.n(d.low_stock.length), '', '#D63031'), PC.kpi(T('Overdue vaccines'), PC.n(d.overdue_vacc), T('pets'), '#E84393')));
      var list = d.appointments.length ? h('div', {class: 'list'}, d.appointments.map(function (a) {
        var acts = [];
        if (a.status === 'booked') acts.push(K.btn(T('Check in'), 'ghost', function () { PC.post('appointment/status', {id: a.id, status: 'checked_in'}).then(function () { PC.done(T('Checked in')); }).catch(K.fail); }));
        if (vet && (a.status === 'booked' || a.status === 'checked_in' || a.status === 'in_progress')) acts.push(K.btn(a.status === 'in_progress' ? T('Open record') : T('Start visit'), 'primary', function () { PC.post('visit/open', {appointment: a.id}).then(function (id) { PC.go('v/visit/' + id); }).catch(K.fail); }));
        return h('div', {class: 'item'}, h('span', {style: {width: '6px', alignSelf: 'stretch', borderRadius: '4px', background: a.color}}), h('div', {style: {minWidth: '56px', fontWeight: 800}}, PC.time(a.start_at)), h('div', {class: 'grow'}, h('b', {style: {cursor: 'pointer'}, onclick: function () { PC.go('v/pet/' + a.pet_id); }}, a.pet_name + ' (' + T(a.species) + ')'), h('small', null, a.type_name + ' - ' + a.owner_name + ' - ' + a.resource + (a.reason ? ' - ' + a.reason : '')), a.allergies ? h('small', {style: {color: 'var(--bad)', fontWeight: 800, display: 'block', marginTop: '2px'}}, T('Allergy') + ': ' + a.allergies) : null), PC.state(a.status), h('div', {class: 'row'}, acts)); })) : PC.empty('calendar', T('No appointments today'));
      m.appendChild(h('div', {class: 'grid cols-2 todaygrid'}, K.card(T('Schedule'), list),
        h('div', {class: 'grid'}, K.card(T('Vaccines due'), (d.vacc_due && d.vacc_due.length) ? h('div', {class: 'list'}, d.vacc_due.slice(0, 6).map(function (v) { return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { PC.go('v/pet/' + v.pet_id); }}, K.icon('bell', 16), h('div', {class: 'grow'}, h('b', null, v.pet_name + ' - ' + v.vaccine), h('small', null, PC.day(v.next_due) + (v.owner_name ? ' - ' + v.owner_name : ''))), PC.state(v.next_due < d.date ? 'overdue' : 'soon')); }).concat(d.vacc_due.length > 6 ? [h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { PC.go('v/patients'); }}, K.icon('chevr', 16), h('div', {class: 'grow'}, h('b', null, T('All') + ' ' + d.vacc_due.length + ' - ' + T('Patients')), h('small', null, (d.vacc_due.length - 6) + ' ' + T('Vaccines'))))] : [])) : PC.empty('bell', T('Nothing due in the next 30 days'))), K.card(T('To do'), h('div', {class: 'list'}, d.unsigned.slice(0, 5).map(function (u) { return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { PC.go('v/visit/' + u.id); }}, K.icon('edit', 16), h('div', {class: 'grow'}, h('b', null, u.pet_name), h('small', null, T('Sign note') + ' - ' + u.vet + ' - ' + PC.day(u.on_date)))); }).concat(d.refills.map(function (r) { return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { PC.go('v/pharmacy'); }}, K.icon('pill', 16), h('div', {class: 'grow'}, h('b', null, r.pet_name), h('small', null, T('Refill') + ': ' + r.med))); })))),
          K.card(T('Boarding today'), d.boarding_in.length ? h('div', {class: 'list'}, d.boarding_in.map(function (s) { return h('div', {class: 'item'}, K.icon('bed', 16), h('div', {class: 'grow'}, h('b', null, s.pet_name + ' - ' + s.code), h('small', null, PC.day(s.check_in) + ' - ' + PC.day(s.check_out))), PC.state(s.status)); })) : PC.empty('bed', T('Kennels empty'))))));
      after();
    }).catch(K.fail);
  };

  /* ------------------------------------------------ resource calendar (ezyVet style) */
  V.calendar = function (m) {
    var d0 = new Date(), first = K.today();
    if (d0.getHours() >= 17) first = K.addDays(first, 1);
    if (new Date(first + 'T00:00:00').getDay() === 0) first = K.addDays(first, 1);
    var st = {day: sessionStorage.getItem('pc_day') || first}, box = h('div');
    function load() {
      sessionStorage.setItem('pc_day', st.day);
      PC.get('calendar', {day: st.day}).then(function (d) {
        K.clear(box);
        if (d.closed) box.appendChild(h('div', {class: 'alert warn'}, K.icon('alert', 16), T('The clinic is closed on Sundays.')));
        var n = d.resources.length, hours = d.close - d.open, PX = 60;
        var grid = h('div', {class: 'cal', style: {gridTemplateColumns: '64px repeat(' + n + ', minmax(150px, 1fr))'}});
        grid.appendChild(h('div', {class: 'hd', style: {borderInlineStart: 0}}, ''));
        d.resources.forEach(function (r) { grid.appendChild(h('div', {class: 'hd'}, r.name, h('i', {style: {background: r.color}}))); });
        var tm = h('div'); for (var i = 0; i < hours; i++) tm.appendChild(h('div', {class: 'tm'}, (d.open + i) + ':00'));
        grid.appendChild(tm);
        d.resources.forEach(function (r) {
          var col = h('div', {class: 'col', style: {height: hours * PX + 'px'}});
          col.addEventListener('dblclick', function (e) { var y = e.offsetY; var mins = Math.floor(y / PX * 4) * 15; var t = String(d.open + Math.floor(mins / 60)).padStart(2, '0') + ':' + String(mins % 60).padStart(2, '0'); PC.quickBook(st.day, t, r); });
          d.appointments.filter(function (a) { return a.resource_id === r.id; }).forEach(function (a) {
            var s = new Date(a.start_at.replace(' ', 'T')), e2 = new Date(a.end_at.replace(' ', 'T'));
            var top = ((s.getHours() - d.open) * 60 + s.getMinutes()) / 60 * PX, ht = Math.max(22, (e2 - s) / 3600000 * PX - 2);
            col.appendChild(h('button', {type: 'button', class: 'appt' + (a.status === 'completed' || a.status === 'no_show' ? ' done' : '') + (a.status === 'checked_in' ? ' cin' : '') + (lightText(a.color) ? ' light' : ''), style: {top: top + 'px', height: ht + 'px', '--tc': a.color}, onclick: function () { PC.apptModal(a); }},
              h('b', null, a.pet_name), PC.time(a.start_at) + ' ' + a.type_name + (a.status === 'checked_in' ? ' \u2022 ' + T('waiting') : '')));
          });
          if (st.day === K.today()) { var now = new Date(), nt = ((now.getHours() - d.open) * 60 + now.getMinutes()) / 60 * PX; if (nt > 0 && nt < hours * PX) col.appendChild(h('div', {class: 'nowline', style: {top: nt + 'px'}})); }
          grid.appendChild(col);
        });
        box.appendChild(grid);
        PC.lookups().then(function (l) { box.appendChild(h('div', {class: 'legendrow', style: {marginTop: '10px'}}, l.types.map(function (t) { return h('span', null, h('i', {style: {background: t.color}}), t.name); }))); after(); });
        after();
      }).catch(K.fail);
    }
    var dayIn = K.input({type: 'date', value: st.day, onchange: function (e) { st.day = e.target.value; load(); }});
    m.appendChild(PC.title(T('Calendar'), T('One column per vet or room. Double-click an empty time to book. Click a visit for actions.'), h('div', {class: 'row'}, K.btn('<', 'ghost', function () { st.day = K.addDays(st.day, -1); dayIn.value = st.day; load(); }), dayIn, K.btn('>', 'ghost', function () { st.day = K.addDays(st.day, 1); dayIn.value = st.day; load(); }), K.btn(T('Today'), 'ghost', function () { st.day = K.today(); dayIn.value = st.day; load(); }))));
    m.appendChild(box); load();
  };
  PC.apptModal = function (a) {
    var vet = PC.isVet(), acts = [];
    function mv(s) { return function () { PC.post('appointment/status', {id: a.id, status: s}).then(function () { mm.close(); PC.done(T('Updated')); }).catch(K.fail); }; }
    if (a.status === 'booked') { acts.push(K.btn(T('Check in'), 'primary', mv('checked_in'))); acts.push(K.btn(T('No show'), 'ghost', mv('no_show'))); }
    if (vet && ['booked', 'checked_in', 'in_progress'].indexOf(a.status) >= 0) acts.push(K.btn(a.status === 'in_progress' ? T('Open record') : T('Start visit'), 'primary', function () { PC.post('visit/open', {appointment: a.id}).then(function (id) { mm.close(); PC.go('v/visit/' + id); }).catch(K.fail); }));
    if (['booked', 'checked_in'].indexOf(a.status) >= 0) acts.push(K.btn(T('Cancel visit'), 'ghost', mv('cancelled')));
    acts.push(K.btn(T('Patient record'), 'ghost', function () { mm.close(); PC.go('v/pet/' + a.pet_id); }));
    var mm = K.modal(a.pet_name + ' - ' + a.type_name, h('div', {class: 'grid', style: {gap: '8px'}}, h('div', null, PC.stamp(a.start_at) + ' - ' + PC.time(a.end_at)), h('div', null, T('Owner') + ': ' + (a.owner_name || '-')), a.reason ? h('div', null, T('Reason') + ': ' + a.reason) : null, h('div', null, PC.state(a.status))), [h('div', {class: 'row'}, acts)]);
    after();
  };
  PC.quickBook = function (day, time, res) {
    PC.get('patients').then(function (pets) { PC.lookups().then(function (l) {
      PC.form(T('Book') + ' ' + day + ' ' + time + ' - ' + res.name, [{key: 'pet', label: 'Pet', el: K.select(pets.map(function (p) { return [p.id, p.name + ' (' + (p.owner_name || '') + ')']; }), '')}, {key: 'type', label: 'Visit type', el: K.select(l.types.map(function (t) { return [t.id, t.name + ' - ' + t.minutes + ' ' + T('min')]; }), '')}, {key: 'reason', label: 'Reason', el: K.input({})}], 'Book', function (v, mm) { PC.post('book', {pet: v.pet, type: v.type, resource: res.id, start: day + ' ' + time, reason: v.reason}).then(function (r) { mm.close(); PC.bookingDone(r); }).catch(K.fail); });
    }); }).catch(K.fail);
  };

  /* ------------------------------------------------ patients */
  V.patients = function (m) {
    var f = {q: '', species: ''}, box = h('div');
    function load() {
      PC.get('patients', f).then(function (list) {
        K.clear(box);
        box.appendChild(K.card('', K.table({pageSize: 14, rows: list, onRow: function (p) { PC.go('v/pet/' + p.id); }, cols: [{key: 'name', label: T('Patient'), render: function (p) { return h('div', {class: 'cell'}, h('span', {style: {width: '34px', height: '34px', borderRadius: '10px', display: 'grid', placeItems: 'center', background: PC.sp(p.species), color: '#FFFFFF'}}, K.icon('paw', 18)), h('div', null, h('b', null, p.name), h('small', null, p.breed))); }}, {key: 'species', label: T('Species'), render: function (p) { return T(p.species); }}, {key: 'age', label: T('Age')}, {key: 'owner_name', label: T('Owner')}, {key: 'owner_phone', label: T('Phone')},
          {key: 'vacc_overdue', label: T('Vaccines'), render: function (p) { return p.vacc_overdue ? PC.state('overdue') : p.vacc_soon ? PC.state('due_soon') : PC.state('current'); }}, {key: 'allergies', label: T('Allergies'), render: function (p) { return p.allergies ? h('span', {class: 'tag r'}, p.allergies) : ''; }}]})));
        after();
      }).catch(K.fail);
    }
    m.appendChild(PC.title(T('Patients'), T('Every pet in the clinic with owner, vaccines and allergies.'), K.btn(T('New patient'), 'primary', function () { PC.petForm(null); }, 'plus')));
    m.appendChild(h('div', {class: 'row', style: {marginBottom: '12px'}}, K.input({type: 'search', placeholder: T('Search name, owner or microchip'), oninput: function (e) { f.q = e.target.value; load(); }}), K.select([['', T('All species')], ['dog', T('Dogs')], ['cat', T('Cats')], ['rabbit', T('Rabbits')], ['bird', T('Birds')]], '', {onchange: function (e) { f.species = e.target.value; load(); }})));
    m.appendChild(box); load();
  };

  /* ------------------------------------------------ SOAP visit */
  function visitPage(m) {
    PC.get('visit', {id: PC.arg(2)}).then(function (v) {
      var staff = PC.isVet(), locked = !!v.signed || !staff, p = v.pet;
      m.appendChild(h('div', {class: 'pethead'}, h('div', {class: 'petpic', style: {'--pc': PC.sp(p.species)}}, K.icon('paw', 40)), h('div', null, h('h2', null, p.name + ' - ' + PC.day(v.on_date)), h('div', {class: 'muted'}, T('Vet') + ': ' + v.vet_name)), h('div', {class: 'row'}, K.btn(T('Patient record'), 'ghost', function () { PC.go((PC.staff() ? 'v' : 'p') + '/pet/' + p.id); }))));
      if (p.allergies) m.appendChild(h('div', {class: 'alertbar'}, K.icon('alert', 18), T('Allergies') + ': ' + p.allergies));
      var f = {};
      function ta(key) { var e = h('textarea', {rows: 4, disabled: locked}); e.value = v[key] || ''; f[key] = e; return e; }
      function num(key, ph) { var e = K.input({type: 'number', step: '0.1', disabled: locked, placeholder: ph}); e.value = v[key] === null ? '' : v[key]; f[key] = e; return e; }
      m.appendChild(h('div', {class: 'card', style: {marginTop: '16px'}}, h('div', {class: 'vitals'}, K.field(T('Weight') + ' (kg)', num('weight_kg', 'kg')), K.field(T('Temperature') + ' (C)', num('temp_c', 'C')), K.field(T('Heart rate'), num('heart_rate', 'bpm')))));
      var SC = {subjective: ['S', 'Subjective: history from the owner', '#0482B4'], objective: ['O', 'Objective: exam findings', '#2E7D32'], assessment: ['A', 'Assessment: diagnosis', '#C25E00'], plan: ['P', 'Plan: treatment and follow-up', '#7A3FB5']};
      m.appendChild(h('div', {class: 'soap', style: {marginTop: '16px'}}, Object.keys(SC).map(function (k) { return h('div', {class: 'sp', style: {'--sc': SC[k][2]}}, h('h4', null, h('span', {class: 'letter'}, SC[k][0]), T(SC[k][1])), ta(k)); })));
      function save() { var body = {id: v.id}; Object.keys(f).forEach(function (k) { body[k] = f[k].value; }); return PC.post('visit/save', body); }
      if (v.signed) m.appendChild(h('div', {class: 'signed', style: {marginTop: '16px'}}, K.icon('check', 18), T('Signed') + ' ' + PC.stamp(v.signed_at) + ' - ' + T('This note is locked.')));
      if (!locked) m.appendChild(h('div', {class: 'row', style: {marginTop: '14px'}}, K.btn(T('Save draft'), 'ghost', function () { save().then(function () { K.toast(T('Saved')); }).catch(K.fail); }, 'check'), K.btn(T('Sign and lock'), 'primary', function () { save().then(function () { return PC.post('visit/sign', {id: v.id}); }).then(function () { PC.done(T('Signed')); }).catch(K.fail); }, 'edit')));
      m.appendChild(h('div', {class: 'grid cols-2', style: {marginTop: '16px'}},
        K.card(T('Diagnoses'), h('div', null, v.diagnoses.map(function (d) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, d.name)), d.chronic ? K.badge(T('Chronic'), 'warn') : null); }), !locked ? K.btn(T('Add diagnosis'), 'ghost', function () { PC.form('Add diagnosis', [{key: 'name', label: 'Diagnosis', el: K.input({})}, {key: 'chronic', label: 'Chronic', el: K.input({type: 'checkbox'})}], 'Add', function (x, mm) { PC.post('visit/diagnosis', {id: v.id, name: x.name, chronic: x.chronic}).then(function () { mm.close(); PC.done(); }).catch(K.fail); }); }, 'plus') : null)),
        K.card(T('Prescriptions'), h('div', null, v.prescriptions.map(function (r) { return h('div', {class: 'item'}, K.icon('pill', 16), h('div', {class: 'grow'}, h('b', null, r.med), h('small', null, r.dose_mg + ' mg x ' + r.per_day + ' - ' + r.days + ' ' + T('days'))), K.btn(T('Print'), 'ghost', function () { PC.printRx(p.name, p.owner ? p.owner.name : '', r); }, 'print')); }), staff ? K.btn(T('Prescribe'), 'ghost', function () { PC.get('pet', {id: p.id}).then(function (pp) { PC.rxForm(pp, v.id); }); }, 'plus') : null)),
        K.card(T('Lab tests'), h('div', null, v.labs.map(function (o) { return h('div', {class: 'item'}, K.icon('scan', 16), h('div', {class: 'grow'}, h('b', null, o.name), h('small', null, o.value === null ? T('Waiting for result') : o.value + ' ' + o.unit + ' (' + o.low + '-' + o.high + ')')), o.status === 'ordered' ? PC.state('ordered') : PC.state(o.flag)); }), staff ? K.btn(T('Order a test'), 'ghost', function () { PC.lookups().then(function (l) { PC.form('Order a lab test', [{key: 'test', label: 'Test', el: K.select(l.tests.map(function (t) { return [t.id, t.name]; }), '')}], 'Order', function (x, mm) { PC.post('lab/order', {pet: p.id, test: x.test, visit: v.id}).then(function () { mm.close(); PC.done(T('Ordered')); }).catch(K.fail); }); }); }, 'plus') : null)),
        PC.staff() && v.signed ? K.card(T('Billing'), h('div', null, h('p', {class: 'muted'}, T('Create the invoice from this visit: visit type, medications and lab tests.')), K.btn(T('Create invoice'), 'primary', function () { PC.post('visit/invoice', {id: v.id}).then(function (id) { PC.go('v/invoice/' + id); }).catch(K.fail); }, 'dollar'))) : null));
      after();
    }).catch(K.fail);
  }
  V.visit = visitPage; P.visit = visitPage;

  /* ------------------------------------------------ pharmacy */
  V.pharmacy = function (m) {
    PC.get('pharmacy').then(function (d) {
      var vet = PC.isVet();
      m.appendChild(PC.title(T('Pharmacy'), T('Stock, controlled medication and refill requests.')));
      m.appendChild(h('div', {class: 'kpis'}, PC.kpi(T('Medications'), PC.n(d.meds.length), '', '#0482B4'), PC.kpi(T('Low stock'), PC.n(d.meds.filter(function (x) { return x.low; }).length), T('at or under reorder level'), '#D63031'), PC.kpi(T('Pending refills'), PC.n(d.refills.filter(function (x) { return x.status === 'pending'; }).length), '', '#7A3FB5')));
      m.appendChild(K.card(T('Stock'), K.table({pageSize: 12, rows: d.meds, cols: [{key: 'name', label: T('Medication'), render: function (x) { return h('span', null, h('b', null, x.name), x.controlled ? ' ' : '', x.controlled ? K.badge(T('Controlled'), 'warn') : null); }}, {key: 'form', label: T('Form'), render: function (x) { return T(x.form); }}, {key: 'dose_mg_per_kg', label: 'mg/kg', align: 'end'}, {key: 'stock', label: T('In stock'), align: 'end', render: function (x) { return h('span', null, PC.n(x.stock), ' ', x.low ? PC.state('overdue') : null); }}, {key: 'price', label: T('Price'), align: 'end', render: function (x) { return PC.$(x.price); }},
          {key: 'id', label: '', noSort: true, render: function (x) { return K.btn(T('Restock'), 'ghost', function () { PC.form(T('Restock') + ' ' + x.name, [{key: 'delta', label: 'Units received', el: K.input({type: 'number', value: 50, min: 1})}], 'Add stock', function (v, mm) { PC.post('pharmacy/stock', {med: x.id, delta: v.delta, reason: 'restock'}).then(function () { mm.close(); PC.done(T('Stock updated')); }).catch(K.fail); }); }); }}]})));
      m.appendChild(h('div', {class: 'grid cols-2', style: {marginTop: '16px'}}, K.card(T('Refill requests'), d.refills.length ? h('div', {class: 'list'}, d.refills.map(function (r) { return h('div', {class: 'item'}, K.icon('pill', 16), h('div', {class: 'grow'}, h('b', null, r.pet_name + ' - ' + r.med), h('small', null, PC.stamp(r.requested_at) + ' - ' + r.refills_used + '/' + r.refills_allowed)), r.status === 'pending' ? (vet ? h('div', {class: 'row'}, K.btn(T('Approve'), 'primary', function () { PC.post('refill/answer', {id: r.id, approve: true}).then(function () { PC.done(T('Approved')); }).catch(K.fail); }), K.btn(T('Decline'), 'ghost', function () { PC.post('refill/answer', {id: r.id, approve: false, note: 'Please book a recheck.'}).then(function () { PC.done(T('Declined')); }).catch(K.fail); })) : PC.state('pending')) : PC.state(r.status)); })) : PC.empty('check', T('No requests'))),
        K.card(T('Stock movements'), h('div', {class: 'list'}, d.moves.slice(0, 10).map(function (x) { return h('div', {class: 'item'}, h('b', {style: {color: x.delta < 0 ? 'var(--bad)' : 'var(--ok)', minWidth: '44px'}}, (x.delta > 0 ? '+' : '') + x.delta), h('div', {class: 'grow'}, h('b', null, x.name), h('small', null, x.reason + ' - ' + PC.ago(x.at)))); })))));
      after();
    }).catch(K.fail);
  };

  /* ------------------------------------------------ lab */
  V.labs = function (m) {
    PC.get('labs').then(function (list) {
      m.appendChild(PC.title(T('Lab'), T('Enter a value and the system flags it against the reference range.')));
      m.appendChild(K.card('', K.table({pageSize: 12, rows: list, cols: [{key: 'pet_name', label: T('Patient')}, {key: 'name', label: T('Test')}, {key: 'ordered_at', label: T('Ordered'), render: function (o) { return PC.stamp(o.ordered_at); }}, {key: 'low', label: T('Range'), render: function (o) { return o.low + ' - ' + o.high + ' ' + o.unit; }}, {key: 'value', label: T('Value'), render: function (o) { return o.value === null ? '-' : o.value; }},
        {key: 'flag', label: T('Result'), render: function (o) { return o.status === 'ordered' ? K.btn(T('Enter result'), 'primary', function () { PC.form(T('Result') + ': ' + o.name, [{key: 'value', label: 'Value (' + o.unit + ')', el: K.input({type: 'number', step: '0.1'})}], 'Save result', function (v, mm) { PC.post('lab/result', {id: o.id, value: v.value}).then(function (r) { mm.close(); PC.done(T('Flag') + ': ' + T(r.flag)); }).catch(K.fail); }); }) : PC.state(o.flag); }}]})));
      after();
    }).catch(K.fail);
  };
})();
