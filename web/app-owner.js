/* PawsCare web app, part 2: pet parent pages and the pages shared by all faces (pet record, adoption browse, boarding, invoices, messages, alerts). */
(function () {
  'use strict';
  var h = K.h, PC = window.PC, P = PC.P, V = PC.V, A = PC.A, T = PC.T;
  var after = PC.after;
  function sp(x) { return T(String(x).charAt(0).toUpperCase() + String(x).slice(1)); }
  function plink(id) { return (PC.staff() ? 'v' : 'p') + '/pet/' + id; }
  function ptile(p, onclick, extra) {
    return h('button', {class: 'petcard', type: 'button', onclick: onclick}, h('div', {class: 'petpic', style: {'--pc': PC.sp(p.species)}}, K.icon('paw', 52), extra || null),
      h('div', {class: 'in'}, h('h3', null, p.name), h('small', {class: 'muted'}, sp(p.species) + (p.breed ? ' - ' + p.breed : '') + ' - ' + p.age),
        h('div', {class: 'tags'}, p.vacc_overdue ? h('span', {class: 'tag r'}, p.vacc_overdue + ' ' + T('vaccines overdue')) : h('span', {class: 'tag g'}, T('Vaccines up to date')), p.vacc_soon ? h('span', {class: 'tag w'}, p.vacc_soon + ' ' + T('due soon')) : null),
        p.next_appt ? h('small', null, K.icon('calendar', 13), ' ' + p.next_appt.name + ' - ' + PC.stamp(p.next_appt.start_at)) : h('small', {class: 'muted'}, T('No visit booked'))));
  }
  PC.ptile = ptile;

  /* ------------------------------------------------ home */
  P.home = function (m) {
    PC.get('owner/home').then(function (d) {
      m.appendChild(h('div', {class: 'hero'}, h('span', {class: 'paw'}, K.icon('paw', 150)), h('h2', null, T('Welcome back') + ', ' + (PC.me ? PC.me.name.split(' ')[0] : '')), h('p', null, d.pets.length + ' ' + T('pets') + ' - ' + d.upcoming.length + ' ' + T('upcoming visits') + ' - ' + d.open_invoices.length + ' ' + T('open invoices')),
        h('div', {class: 'row'}, K.btn(T('Book a visit'), 'primary', function () { PC.go('p/book'); }, 'calendar'), K.btn(T('Adopt a pet'), 'primary', function () { PC.go('p/adopt'); }, 'heart'))));
      m.appendChild(h('div', {class: 'kpis', style: {marginTop: '16px'}}, PC.kpi(T('My pets'), PC.n(d.pets.length), '', '#1C49C2'), PC.kpi(T('Next visit'), d.upcoming.length ? PC.day(d.upcoming[0].start_at) : '-', d.upcoming.length ? d.upcoming[0].pet_name : '', '#5CB85C'),
        PC.kpi(T('To pay'), PC.$(d.open_invoices.reduce(function (a, x) { return a + x.total; }, 0)), d.open_invoices.length + ' ' + T('invoices'), '#D89E00'), PC.kpi(T('Messages'), PC.n(d.unread), T('unread'), '#6504B5')));
      m.appendChild(h('div', {class: 'petcards'}, d.pets.map(function (p) { return ptile(p, function () { PC.go('p/pet/' + p.id); }); })));
      m.appendChild(h('div', {class: 'grid cols-2', style: {marginTop: '16px'}},
        K.card(T('Upcoming visits'), d.upcoming.length ? h('div', {class: 'list'}, d.upcoming.map(function (a) { return h('div', {class: 'item'}, h('span', {style: {width: '6px', alignSelf: 'stretch', borderRadius: '4px', background: a.color}}), h('div', {class: 'grow'}, h('b', null, a.pet_name + ' - ' + a.type_name), h('small', null, PC.stamp(a.start_at) + ' - ' + a.resource)), PC.state(a.status)); })) : PC.empty('calendar', T('Nothing booked'), T('Book a visit in two taps.'))),
        K.card(T('Reminders'), d.reminders.length ? h('div', {class: 'list'}, d.reminders.map(function (r) { return h('div', {class: 'item'}, K.icon('bell', 18), h('div', {class: 'grow'}, h('b', null, r.pet_name + ': ' + T(r.text)), h('small', null, PC.day(r.due_on))), (r.due_on < K.today() ? PC.state('overdue') : null)); })) : PC.empty('check', T('All caught up')))));
      if (d.apps.length) m.appendChild(K.card(T('My adoption applications'), h('div', {class: 'list'}, d.apps.slice(0, 4).map(function (a) { return h('div', {class: 'item'}, K.icon('heart', 18), h('div', {class: 'grow'}, h('b', null, a.pet_name), h('small', null, PC.day(a.submitted_on))), PC.state(a.stage)); })), K.btn(T('All applications'), 'ghost', function () { PC.go('p/applications'); }), ''));
      after();
    }).catch(K.fail);
  };

  P.pets = function (m) {
    PC.get('pets').then(function (list) {
      m.appendChild(PC.title(T('My pets'), T('Records, vaccines and visits for each pet.'), K.btn(T('Add a pet'), 'primary', function () { PC.petForm(null); }, 'plus')));
      m.appendChild(list.length ? h('div', {class: 'petcards'}, list.map(function (p) { return ptile(p, function () { PC.go('p/pet/' + p.id); }); })) : K.card('', PC.empty('paw', T('No pets yet'), T('Add one or adopt a friend.'))));
      after();
    }).catch(K.fail);
  };
  PC.petForm = function (p) {
    p = p || {};
    var f = [{key: 'name', label: 'Name', el: K.input({value: p.name || ''})}, {key: 'species', label: 'Species', el: K.select(['dog', 'cat', 'rabbit', 'bird', 'other'].map(function (x) { return [x, sp(x)]; }), p.species || 'dog')},
      {key: 'breed', label: 'Breed', el: K.input({value: p.breed || ''})}, {key: 'sex', label: 'Sex', el: K.select([['F', T('Female')], ['M', T('Male')]], p.sex || 'F')}, {key: 'birth_date', label: 'Birth date', el: K.input({type: 'date', value: p.birth_date || '', max: K.today()})},
      {key: 'size', label: 'Size', el: K.select([['small', T('Small')], ['medium', T('Medium')], ['large', T('Large')]], p.size || 'medium')}, {key: 'allergies', label: 'Allergies', el: K.input({value: p.allergies || '', placeholder: 'penicillin, chicken'}), hint: 'Separate with commas. A medication with this name is blocked.'},
      {key: 'microchip', label: 'Microchip', el: K.input({value: p.microchip || ''})}, {key: 'neutered', label: 'Neutered', el: K.input({type: 'checkbox', checked: !!p.neutered})}];
    if (PC.staff() && !p.id) f.splice(0, 0, {key: 'owner_id', label: 'Owner id', el: K.input({type: 'number', value: p.owner_id || ''})});
    PC.form(p.id ? 'Edit pet' : 'Add a pet', f, 'Save', function (v, mm) { v.id = p.id; PC.post('pet/save', v).then(function (id) { mm.close(); K.toast(T('Saved')); PC.go(plink(p.id || id)); K.refresh(); }).catch(K.fail); });
  };

  /* ------------------------------------------------ pet record (shared by pet parent and clinic) */
  function petPage(m) {
    PC.get('pet', {id: PC.arg(2)}).then(function (p) {
      var staff = PC.staff();
      m.appendChild(h('div', {class: 'pethead'}, h('div', {class: 'petpic', style: {'--pc': PC.sp(p.species)}}, K.icon('paw', 44)),
        h('div', null, h('h2', null, p.name), h('div', {class: 'muted'}, sp(p.species) + ' - ' + (p.breed || '') + ' - ' + (p.sex === 'M' ? T('Male') : T('Female')) + ' - ' + p.age + ' - ' + (p.weight ? p.weight + ' kg' : '')),
          h('div', {class: 'tags', style: {marginTop: '6px'}}, h('span', {class: 'tag'}, T(p.stage)), p.neutered ? h('span', {class: 'tag g'}, T('Neutered')) : null, p.microchip ? h('span', {class: 'tag'}, h('span', {class: 'code'}, p.microchip)) : null, p.owner && staff ? h('span', {class: 'tag'}, p.owner.name) : null)),
        h('div', {class: 'row'}, K.btn(T('Edit'), 'ghost', function () { PC.petForm(p); }, 'edit'), K.btn(T('Book'), 'primary', function () { PC.go((staff ? 'v/calendar' : 'p/book')); }, 'calendar'))));
      if (p.allergies) m.appendChild(h('div', {class: 'alertbar'}, K.icon('alert', 18), T('Allergies') + ': ' + p.allergies));
      var body = h('div', {style: {marginTop: '16px'}});
      var tabs = [['summary', T('Summary')], ['visits', T('Visits')], ['vaccines', T('Vaccines')], ['meds', T('Medications')], ['labs', T('Lab results')], ['weight', T('Weight')]];
      function show(t) {
        K.clear(body);
        if (t === 'summary') {
          body.appendChild(h('div', {class: 'grid cols-2'}, K.card(T('Appointments'), p.appointments.length ? h('div', {class: 'list'}, p.appointments.slice(0, 6).map(function (a) { return h('div', {class: 'item'}, h('span', {style: {width: '6px', alignSelf: 'stretch', borderRadius: '4px', background: a.color}}), h('div', {class: 'grow'}, h('b', null, a.type_name), h('small', null, PC.stamp(a.start_at) + ' - ' + a.resource)), PC.state(a.status)); })) : PC.empty('calendar', T('No appointments'))),
            K.card(T('Diagnoses'), p.diagnoses.length ? h('div', {class: 'list'}, p.diagnoses.slice(0, 8).map(function (d) { return h('div', {class: 'item'}, h('div', {class: 'grow'}, h('b', null, d.name), h('small', null, PC.day(d.on_date))), d.chronic ? K.badge(T('Chronic'), 'warn') : null); })) : PC.empty('check', T('No diagnoses'))),
            K.card(T('Reminders'), p.reminders.length ? h('div', {class: 'list'}, p.reminders.map(function (r) { return h('div', {class: 'item'}, K.icon('bell', 16), h('div', {class: 'grow'}, T(r.text)), h('small', null, PC.day(r.due_on))); })) : PC.empty('bell', T('No reminders'))),
            K.card(T('Boarding'), p.stays.length ? h('div', {class: 'list'}, p.stays.slice(0, 4).map(function (s) { return h('div', {class: 'item'}, K.icon('bed', 16), h('div', {class: 'grow'}, h('b', null, s.code), h('small', null, PC.day(s.check_in) + ' - ' + PC.day(s.check_out))), PC.state(s.status)); })) : PC.empty('bed', T('No stays')))));
        } else if (t === 'visits') {
          body.appendChild(K.card('', p.visits.length ? h('div', {class: 'list'}, p.visits.map(function (v) { return h('div', {class: 'item', style: {cursor: 'pointer'}, onclick: function () { PC.go((staff ? 'v' : 'p') + '/visit/' + v.id); }}, K.icon('file', 18), h('div', {class: 'grow'}, h('b', null, PC.day(v.on_date) + ' - ' + (v.assessment || T('Draft note'))), h('small', null, v.vet + (v.weight_kg ? ' - ' + v.weight_kg + ' kg' : ''))), v.signed ? PC.state('completed') : PC.state('draft')); })) : PC.empty('file', T('No visits yet'))));
        } else if (t === 'vaccines') {
          var vc = p.vaccines;
          body.appendChild(h('div', {class: 'grid cols-2'}, K.card(T('Vaccine card'), h('div', null, vc.schedule.map(function (r) { return h('div', {class: 'vcard'}, h('div', null, h('b', null, r.name), h('small', {class: 'muted', style: {display: 'block'}}, r.core ? T('Core') : T('Optional'))), h('span', null, r.next_due ? PC.day(r.next_due) : '-'), PC.state(r.status)); })),
            staff && PC.isVet() ? K.btn(T('Record a vaccine'), 'primary', function () { PC.vaccForm(p); }, 'plus') : null),
            K.card(T('Given'), h('div', {class: 'list'}, vc.given.map(function (g) { return h('div', {class: 'item'}, K.icon('check', 16), h('div', {class: 'grow'}, h('b', null, g.name), h('small', null, PC.day(g.given_on) + (g.batch ? ' - ' + g.batch : ''))), g.latest ? null : PC.state('history')); }))), ''));
        } else if (t === 'meds') {
          body.appendChild(K.card('', p.rx.length ? h('div', {class: 'list'}, p.rx.map(function (r) { return h('div', {class: 'item'}, K.icon('pill', 18), h('div', {class: 'grow'}, h('b', null, r.med + ' - ' + r.dose_mg + ' mg x ' + r.per_day + '/' + T('day')), h('small', null, r.days + ' ' + T('days') + ' - ' + r.quantity + ' ' + T('units') + ' - ' + PC.day(r.issued_on) + ' - ' + T('refills') + ' ' + r.refills_used + '/' + r.refills_allowed)), r.refill_status ? PC.state(r.refill_status) : null, r.controlled ? K.badge(T('Controlled'), 'warn') : null, h('div', {class: 'row'}, K.btn(T('Print'), 'ghost', function () { PC.printRx(p.name, p.owner ? p.owner.name : '', r); }, 'print'), staff ? null : K.btn(T('Refill'), 'ghost', function () { PC.refillAsk(r.id); }))); })) : PC.empty('pill', T('No medications'))));
          if (staff && PC.isVet()) body.appendChild(h('div', {style: {marginTop: '12px'}}, K.btn(T('New prescription'), 'primary', function () { PC.rxForm(p); }, 'plus')));
        } else if (t === 'labs') {
          body.appendChild(K.card('', p.labs.length ? K.table({pageSize: 10, rows: p.labs, cols: [{key: 'name', label: T('Test')}, {key: 'ordered_at', label: T('Ordered'), render: function (r) { return PC.stamp(r.ordered_at); }}, {key: 'value', label: T('Value'), render: function (r) { return r.value === null ? '-' : r.value + ' ' + r.unit; }}, {key: 'low', label: T('Range'), render: function (r) { return r.low + ' - ' + r.high; }}, {key: 'flag', label: T('Flag'), render: function (r) { return r.status === 'ordered' ? PC.state('ordered') : PC.state(r.flag); }}]}) : PC.empty('scan', T('No lab tests'))));
        } else {
          body.appendChild(K.card(T('Weight over time') + ' (kg)', p.weights.length > 1 ? K.line(p.weights.map(function (w) { return {label: w.on_date.slice(5), value: w.kg}; })) : PC.empty('chart', T('Not enough weights'))));
        }
        after();
      }
      m.appendChild(PC.tabs(tabs, 'summary', show)); m.appendChild(body); show('summary'); after();
    }).catch(K.fail);
  }
  P.pet = petPage; V.pet = petPage;
  PC.vaccForm = function (p) {
    PC.lookups().then(function (l) {
      PC.form(T('Record a vaccine') + ': ' + p.name, [{key: 'vaccine', label: 'Vaccine', el: K.select(l.vaccines.filter(function (v) { return v.species.split(',').indexOf(p.species) >= 0; }).map(function (v) { return [v.id, v.name]; }), '')}, {key: 'date', label: 'Given on', el: K.input({type: 'date', value: K.today(), max: K.today()})}, {key: 'batch', label: 'Batch', el: K.input({})}], 'Save', function (v, mm) { PC.post('vaccine/give', {pet: p.id, vaccine: v.vaccine, date: v.date, batch: v.batch}).then(function () { mm.close(); PC.done(T('Vaccine recorded')); }).catch(K.fail); });
    });
  };
  PC.rxForm = function (p, visit) {
    PC.lookups().then(function (l) {
      var info = h('small', {class: 'muted'}, T('The dose is calculated from the latest weight') + ': ' + (p.weight || '?') + ' kg');
      PC.form(T('New prescription') + ': ' + p.name, [{key: 'med', label: 'Medication', el: K.select(l.meds.filter(function (x) { return x.species.split(',').indexOf(p.species) >= 0; }).map(function (x) { return [x.id, x.name + (x.controlled ? ' (' + T('controlled') + ')' : '') + ' - ' + x.stock]; }), '')}, {key: 'per_day', label: 'Times per day', el: K.input({type: 'number', value: 2, min: 1, max: 4})}, {key: 'days', label: 'Days', el: K.input({type: 'number', value: 7, min: 1, max: 30})}, {key: 'refills', label: 'Refills', el: K.input({type: 'number', value: 0, min: 0, max: 3})}, {key: 'instructions', label: 'Instructions', el: K.input({value: 'Give with food.'})}], 'Prescribe', function (v, mm) {
        PC.post('rx', {pet: p.id, med: v.med, visit: visit || 0, per_day: v.per_day, days: v.days, refills: v.refills, instructions: v.instructions}).then(function (r) { mm.close(); PC.done(T('Prescribed') + ': ' + r.dose_mg + ' mg, ' + r.quantity + ' ' + T('units')); }).catch(K.fail);
      });
    });
  };
  PC.refillAsk = function (id) {
    PC.form('Ask for a refill', [{key: 'note', label: 'Note for the vet', el: K.input({})}], 'Send request', function (v, mm) { PC.post('refill/request', {id: id, note: v.note}).then(function () { mm.close(); PC.done(T('Request sent')); }).catch(K.fail); });
  };

  /* ------------------------------------------------ booking */
  P.book = function (m) {
    Promise.all([PC.get('pets'), PC.lookups()]).then(function (r) {
      var pets = r[0], l = r[1], st = {pet: pets[0] ? pets[0].id : 0, type: l.types[0].id, resource: l.resources[0].id, day: K.addDays(K.today(), 1), time: ''};
      m.appendChild(PC.title(T('Book a visit'), T('Pick a pet, a visit type, a vet and a free time.')));
      if (!pets.length) { m.appendChild(K.card('', PC.empty('paw', T('Add a pet first')))); return; }
      var slots = h('div', {class: 'chips'}), box = h('div');
      function load() {
        K.clear(slots); st.time = '';
        PC.get('slots', {resource: st.resource, type: st.type, day: st.day}).then(function (s) {
          if (!s.length) slots.appendChild(h('p', {class: 'muted'}, T('No free times this day. Sundays are closed.')));
          s.forEach(function (t) { slots.appendChild(h('button', {type: 'button', class: 'chip', onclick: function (e) { K.$$('.chip', slots).forEach(function (x) { x.classList.remove('on'); }); e.currentTarget.classList.add('on'); st.time = t; }}, t)); });
          after();
        }).catch(K.fail);
      }
      var tsel = K.select(l.types.map(function (t) { return [t.id, t.name + ' - ' + t.minutes + ' ' + T('min') + ' - ' + PC.$(t.price)]; }), st.type, {onchange: function (e) { st.type = +e.target.value; load(); }});
      var rsel = K.select(l.resources.filter(function (x) { return x.kind === 'vet'; }).map(function (x) { return [x.id, x.name]; }), st.resource, {onchange: function (e) { st.resource = +e.target.value; load(); }});
      var reason = K.input({placeholder: T('What is going on?')});
      box.appendChild(K.card('', h('div', {class: 'grid cols-2', style: {gap: '12px'}},
        K.field(T('Pet'), K.select(pets.map(function (p) { return [p.id, p.name]; }), st.pet, {onchange: function (e) { st.pet = +e.target.value; }})), K.field(T('Visit type'), tsel), K.field(T('Vet'), rsel),
        K.field(T('Day'), K.input({type: 'date', value: st.day, min: K.today(), onchange: function (e) { st.day = e.target.value; load(); }})), K.field(T('Reason'), reason)), ''));
      box.appendChild(K.card(T('Free times'), slots));
      box.appendChild(h('div', {style: {marginTop: '14px'}}, K.btn(T('Book this time'), 'primary', function () {
        if (!st.time) { K.toast(T('Pick a time first'), 'error'); return; }
        PC.post('book', {pet: st.pet, type: st.type, resource: st.resource, start: st.day + ' ' + st.time, reason: reason.value}).then(function (r) { PC.bookingDone(r); }).catch(K.fail);
      }, 'check')));
      m.appendChild(box); load(); after();
    }).catch(K.fail);
  };

  P.appointments = function (m) {
    PC.get('appointments').then(function (list) {
      m.appendChild(PC.title(T('Appointments'), T('Cancelling less than 4 hours before the start counts as a late cancel.')));
      m.appendChild(K.card('', K.table({pageSize: 12, rows: list, cols: [{key: 'start_at', label: T('When'), render: function (a) { return PC.stamp(a.start_at); }}, {key: 'pet_name', label: T('Pet')}, {key: 'type_name', label: T('Visit'), render: function (a) { return h('span', null, h('i', {style: {display: 'inline-block', width: '10px', height: '10px', borderRadius: '3px', background: a.color, marginInlineEnd: '6px'}}), a.type_name); }}, {key: 'resource', label: T('With')},
        {key: 'status', label: T('Status'), render: function (a) { return h('span', null, PC.state(a.status), a.late_cancel ? ' ' : '', a.late_cancel ? K.badge(T('Late cancel'), 'warn') : null); }},
        {key: 'id', label: '', noSort: true, render: function (a) { return (a.status === 'booked' || a.status === 'checked_in') ? K.btn(T('Cancel'), 'ghost', function () { K.confirm(T('Cancel this visit?'), a.pet_name + ' - ' + PC.stamp(a.start_at), T('Cancel visit'), function () { PC.post('appointment/status', {id: a.id, status: 'cancelled'}).then(function (r) { PC.done(r.late_cancel ? T('Cancelled (late)') : T('Cancelled')); }).catch(K.fail); }, true); }) : null; }}]})));
      after();
    }).catch(K.fail);
  };

  P.meds = function (m) {
    PC.get('meds').then(function (list) {
      m.appendChild(PC.title(T('Medications'), T('Refills open after 80% of the days. Controlled medication needs a new visit.')));
      m.appendChild(K.card('', list.length ? h('div', {class: 'list'}, list.map(function (r) { var used = Math.min(100, Math.round(100 * (Date.now() - new Date(r.issued_on + 'T00:00:00').getTime()) / 86400000 / r.days));
        return h('div', {class: 'item'}, K.icon('pill', 20), h('div', {class: 'grow'}, h('b', null, r.med + ' - ' + r.pet_name), h('small', null, r.dose_mg + ' mg x ' + r.per_day + '/' + T('day') + ' - ' + r.days + ' ' + T('days')), h('div', {class: 'meter', style: {marginTop: '6px', maxWidth: '260px'}}, h('i', {style: {width: used + '%'}}))), r.refill_status ? PC.state(r.refill_status) : null, K.badge(r.refills_used + '/' + r.refills_allowed, ''), r.controlled ? K.badge(T('Controlled'), 'warn') : K.btn(T('Ask for refill'), 'ghost', function () { PC.refillAsk(r.id); })); })) : PC.empty('pill', T('No medications'))));
      after();
    }).catch(K.fail);
  };

  /* ------------------------------------------------ boarding (owner and clinic) */
  function boardingPage(m) {
    PC.get('boarding').then(function (d) {
      var staff = PC.staff();
      m.appendChild(PC.title(T('Boarding'), T('Core vaccines must be current. The kennel must be free and big enough.'), K.btn(T('Book a stay'), 'primary', function () { PC.stayForm(); }, 'plus')));
      var today = K.today();
      var busy = {}; d.stays.forEach(function (s) { if ((s.status === 'in' || s.status === 'booked') && s.check_in <= today && s.check_out > today) busy[s.code] = s; });
      if (staff) m.appendChild(K.card(T('Kennels today'), h('div', {class: 'kgrid'}, d.kennels.map(function (k) { var s = busy[k.code]; return h('div', {class: 'kennel' + (s ? ' busy' : '')}, h('b', null, k.code), h('small', null, T(k.size) + ' - ' + PC.$(k.rate) + '/' + T('night')), h('span', null, s ? s.pet_name : T('Free'))); }))));
      m.appendChild(K.card(T('Stays'), K.table({pageSize: 10, rows: d.stays, empty: T('No stays'), cols: [{key: 'pet_name', label: T('Pet')}, {key: 'code', label: T('Kennel')}, {key: 'check_in', label: T('In'), render: function (s) { return PC.day(s.check_in); }}, {key: 'check_out', label: T('Out'), render: function (s) { return PC.day(s.check_out); }}, {key: 'status', label: T('Status'), render: function (s) { return PC.state(s.status); }},
        {key: 'id', label: '', noSort: true, render: function (s) { var b = []; if (s.status === 'booked') { if (staff) b.push(K.btn(T('Check in'), 'primary', function () { stepStay(s.id, 'in'); })); b.push(K.btn(T('Cancel'), 'ghost', function () { stepStay(s.id, 'cancel'); })); } if (s.status === 'in' && staff) b.push(K.btn(T('Check out and bill'), 'primary', function () { stepStay(s.id, 'out'); })); return h('div', {class: 'row'}, b); }}]})));
      after();
    }).catch(K.fail);
  }
  function stepStay(id, a) { PC.post('boarding/step', {id: id, action: a}).then(function () { PC.done(T('Done')); }).catch(K.fail); }
  P.boarding = boardingPage; V.boarding = boardingPage;
  PC.stayForm = function () {
    (PC.staff() ? PC.get('patients') : PC.get('pets')).then(function (pets) {
      var pet = K.select(pets.filter(function (p) { return ['dog', 'cat', 'rabbit'].indexOf(p.species) >= 0; }).map(function (p) { return [p.id, p.name + (p.owner_name ? ' (' + p.owner_name + ')' : '')]; }), '');
      var a = K.input({type: 'date', value: K.addDays(K.today(), 1), min: K.today()}), b = K.input({type: 'date', value: K.addDays(K.today(), 4), min: K.today()}), kennels = h('select'), info = h('small', {class: 'muted'});
      function load() { PC.get('boarding/free', {pet: pet.value, 'in': a.value, out: b.value}).then(function (ks) { K.clear(kennels); ks.forEach(function (k) { kennels.appendChild(h('option', {value: k.id}, k.code + ' - ' + T(k.size) + ' - ' + PC.$(k.rate) + '/' + T('night'))); }); info.textContent = ks.length ? '' : T('No kennel is free on these dates.'); }).catch(K.fail); }
      pet.onchange = load; a.onchange = load; b.onchange = load;
      var notes = K.input({});
      var mm = K.modal(T('Book a stay'), h('div', {class: 'grid', style: {gap: '10px'}}, K.field(T('Pet'), pet), K.field(T('Check-in'), a), K.field(T('Check-out'), b), K.field(T('Kennel'), kennels, null), info, K.field(T('Care notes'), notes)),
        [h('button', {class: 'btn ghost', type: 'button', onclick: function () { mm.close(); }}, T('Cancel')), h('button', {class: 'btn primary', type: 'button', onclick: function () { PC.post('boarding/book', {pet: pet.value, kennel: kennels.value, check_in: a.value, check_out: b.value, notes: notes.value}).then(function () { mm.close(); PC.done(T('Stay booked')); }).catch(K.fail); }}, T('Book'))]);
      load(); after();
    }).catch(K.fail);
  };

  /* ------------------------------------------------ adoption browse (Petfinder style) */
  function adopt(m) {
    var f = {species: '', size: '', energy: '', q: '', kids: ''}, grid = h('div', {class: 'petcards'});
    var owner = !PC.staff();
    m.appendChild(PC.title(T('Adopt a pet'), T('Browse the pets waiting for a home. The match score compares each pet with your household.')));
    function load() {
      PC.get('adopt', f).then(function (list) {
        K.clear(grid);
        if (!list.length) grid.appendChild(PC.empty('search', T('No pets match these filters')));
        list.forEach(function (p) {
          var heart = h('button', {class: 'heart' + (p.fav ? ' on' : ''), type: 'button', 'aria-label': 'Favourite', onclick: function (e) { e.stopPropagation(); PC.post('adopt/fav', {id: p.id}).then(function (r) { heart.classList.toggle('on', r.fav); }).catch(K.fail); }}, K.icon('heart', 18));
          var pic = h('div', {class: 'petpic', style: {'--pc': PC.sp(p.species)}}, K.icon('paw', 56), h('span', {class: 'badge2'}, p.shelter_status === 'pending' ? T('Adoption pending') : T(p.stage)), owner ? heart : null);
          grid.appendChild(h('button', {class: 'petcard', type: 'button', onclick: function () { PC.go((PC.staff() ? (location.hash.split('/')[1]) : 'p') + '/adopt/' + p.id); }}, pic,
            h('div', {class: 'in'}, h('div', {class: 'row between'}, h('h3', null, p.name), p.fit !== null ? h('span', {class: 'fit'}, p.fit + '% ' + T('match')) : null), h('small', {class: 'muted'}, sp(p.species) + ' - ' + p.breed + ' - ' + p.age + ' - ' + T(p.size)), h('p', {style: {margin: 0}}, p.headline),
              h('div', {class: 'tags'}, h('span', {class: 'tag'}, T('Energy') + ': ' + T(p.energy)), p.good_kids ? h('span', {class: 'tag g'}, T('Kids ok')) : h('span', {class: 'tag w'}, T('No young kids')), h('span', {class: 'tag'}, PC.$(p.fee_total))))));
        });
        after();
      }).catch(K.fail);
    }
    m.appendChild(h('div', {class: 'card', style: {marginBottom: '14px'}}, h('div', {class: 'row', style: {gap: '10px', padding: '4px'}},
      K.input({type: 'search', placeholder: T('Search by name or breed'), oninput: function (e) { f.q = e.target.value; load(); }}),
      K.select([['', T('All species')], ['dog', T('Dogs')], ['cat', T('Cats')], ['rabbit', T('Rabbits')]], '', {onchange: function (e) { f.species = e.target.value; load(); }}),
      K.select([['', T('Any size')], ['small', T('Small')], ['medium', T('Medium')], ['large', T('Large')]], '', {onchange: function (e) { f.size = e.target.value; load(); }}),
      K.select([['', T('Any energy')], ['low', T('Low')], ['medium', T('Medium')], ['high', T('High')]], '', {onchange: function (e) { f.energy = e.target.value; load(); }}),
      h('label', {class: 'row'}, K.input({type: 'checkbox', onchange: function (e) { f.kids = e.target.checked ? '1' : ''; load(); }}), T('Good with kids')))));
    m.appendChild(grid); load();
  }
  P.adopt = adopt; V.adopt = adopt;
  function adoptPet(m) {
    PC.get('adopt/pet', {id: PC.arg(2)}).then(function (l) {
      var p = l.pet, owner = PC.me && PC.me.role === 'owner';
      m.appendChild(h('div', {class: 'hero', style: {background: PC.sp(p.species)}}, h('h2', null, p.name), h('p', null, l.headline), h('div', {class: 'row'}, owner && p.shelter_status === 'available' && !l.mine ? K.btn(T('Start an application'), 'primary', function () { PC.applyForm(p); }, 'heart') : null, l.mine ? PC.state(l.mine.stage) : null)));
      m.appendChild(h('div', {class: 'grid cols-2', style: {marginTop: '16px'}},
        K.card(T('About') + ' ' + p.name, h('div', null, h('p', null, l.story), h('div', {class: 'tags'}, h('span', {class: 'tag'}, sp(p.species)), h('span', {class: 'tag'}, p.breed), h('span', {class: 'tag'}, l.age), h('span', {class: 'tag'}, T(p.size)), h('span', {class: 'tag'}, T('Energy') + ': ' + T(l.energy)), p.neutered ? h('span', {class: 'tag g'}, T('Neutered')) : h('span', {class: 'tag w'}, T('Not neutered yet'))),
          h('div', {class: 'sumrow'}, h('span', null, T('Adoption fee')), h('b', null, PC.$(l.fee_total))), h('small', {class: 'muted'}, T('The fee depends on age and neutering. Paid before pick-up.')))),
        K.card(T('Household match'), h('div', null, h('div', {class: 'fitbar'}, h('b', null, l.fit + '%'), h('div', {class: 'meter'}, h('i', {style: {width: l.fit + '%'}}))), l.warnings.length ? l.warnings.map(function (w) { return h('div', {class: 'alert warn'}, K.icon('alert', 16), T(w)); }) : h('div', {class: 'alert ok'}, K.icon('check', 16), T('Looks like a great match.'))))));
      m.appendChild(K.card(T('Health and vaccines'), h('div', null, l.vaccines.map(function (r) { return h('div', {class: 'vcard'}, h('b', null, r.name), h('span', null, r.next_due ? PC.day(r.next_due) : '-'), PC.state(r.status)); }))));
      after();
    }).catch(K.fail);
  }
  P.adopt_ = adoptPet;
  PC.applyForm = function (p) {
    PC.form(T('Adopt') + ' ' + p.name, [{key: 'why', label: 'Why do you want to adopt?', el: h('textarea', {rows: 4, placeholder: T('At least 15 characters')})}, {key: 'experience', label: 'Pet experience', el: K.input({})}], 'Send application', function (v, mm) { PC.post('adopt/apply', {pet: p.id, why: v.why, experience: v.experience}).then(function () { mm.close(); K.toast(T('Application sent')); PC.go('p/applications'); }).catch(K.fail); });
  };
  P.applications = function (m) {
    PC.get('applications').then(function (list) {
      m.appendChild(PC.title(T('My applications'), T('Each application goes through screening, a home check and an approval.')));
      var order = ['submitted', 'screening', 'home_check', 'approved', 'completed'];
      m.appendChild(list.length ? h('div', {class: 'grid'}, list.map(function (a) { var idx = order.indexOf(a.stage);
        return K.card(a.pet_name, h('div', {class: 'grid', style: {gap: '10px'}}, h('div', {class: 'steps'}, order.map(function (s, i) { return h('span', {class: i === idx ? 'on' : (i < idx ? 'past' : '')}, T(s.replace('_', ' '))); })), h('div', {class: 'muted'}, T('Sent') + ' ' + PC.day(a.submitted_on) + (a.home_check_on ? ' - ' + T('Home check') + ' ' + PC.day(a.home_check_on) : '')), a.warnings ? h('div', {class: 'alert warn'}, K.icon('alert', 16), a.warnings) : null, a.decision_note ? h('div', {class: 'alert info'}, a.decision_note) : null,
          h('div', {class: 'row'}, PC.state(a.stage), a.invoice_id ? K.btn(T('Adoption invoice'), 'primary', function () { PC.go('p/invoice/' + a.invoice_id); }) : null, ['submitted', 'screening', 'home_check', 'approved', 'on_hold'].indexOf(a.stage) >= 0 ? K.btn(T('Withdraw'), 'ghost', function () { K.confirm(T('Withdraw this application?'), a.pet_name, T('Withdraw'), function () { PC.post('application/withdraw', {id: a.id}).then(function () { PC.done(T('Withdrawn')); }).catch(K.fail); }, true); }) : null))); })) : K.card('', PC.empty('heart', T('No applications yet'), T('Browse the adoptable pets to start.'))));
      after();
    }).catch(K.fail);
  };

  /* ------------------------------------------------ invoices */
  function invoices(m) {
    var st = '', box = h('div');
    function load() {
      PC.get('invoices', {status: st}).then(function (list) {
        K.clear(box);
        var open = list.filter(function (i) { return i.status === 'open'; });
        box.appendChild(h('div', {class: 'kpis'}, PC.kpi(T('Open'), PC.$(open.reduce(function (a, x) { return a + x.total; }, 0)), open.length + ' ' + T('invoices'), '#D89E00'), PC.kpi(T('Paid'), PC.$(list.filter(function (i) { return i.status === 'paid'; }).reduce(function (a, x) { return a + x.total; }, 0)), '', '#2E7D32')));
        box.appendChild(K.card('', K.table({pageSize: 12, rows: list, search: true, onRow: function (i) { PC.go((PC.staff() ? 'v' : 'p') + '/invoice/' + i.id); }, cols: [{key: 'number', label: T('Number'), render: function (i) { return h('span', {class: 'code'}, i.number); }}, {key: 'issued_on', label: T('Date'), render: function (i) { return PC.day(i.issued_on); }}, {key: 'owner_name', label: T('Owner')}, {key: 'pet_name', label: T('Pet')}, {key: 'kind', label: T('Type'), render: function (i) { return T(i.kind); }}, {key: 'total', label: T('Total'), align: 'end', render: function (i) { return PC.$(i.total); }}, {key: 'status', label: T('Status'), render: function (i) { return PC.state(i.status); }}]})));
        after();
      }).catch(K.fail);
    }
    m.appendChild(PC.title(T('Invoices'), T('Tax is 14%. A paid invoice is locked.')));
    m.appendChild(PC.chips([['', T('All')], ['open', T('Open')], ['paid', T('Paid')], ['void', T('Void')]], '', function (v) { st = v; load(); }));
    m.appendChild(box); load();
  }
  P.invoices = invoices; V.billing = invoices;
  function invoicePage(m) {
    PC.get('invoice', {id: PC.arg(2)}).then(function (i) {
      m.appendChild(PC.title(T('Invoice') + ' ' + i.number, '', h('div', {class: 'row no-print'}, K.btn(T('Print'), 'ghost', function () { window.print(); }, 'printer'), i.status === 'open' ? K.btn(T('Pay now'), 'primary', function () {
        var sel = K.select([['card', T('Card')], ['cash', T('Cash')], ['transfer', T('Bank transfer')], ['insurance', T('Insurance')]], 'card');
        PC.form('Pay invoice', [{key: 'method', label: 'Method', el: sel}], 'Pay ' + PC.$(i.total), function (v, mm) { PC.post('invoice/pay', {id: i.id, method: v.method}).then(function () { mm.close(); PC.done(T('Paid, thank you')); }).catch(K.fail); }); }, 'dollar') : null, i.status === 'open' && PC.isAdmin() ? K.btn(T('Void'), 'ghost', function () { PC.post('invoice/void', {id: i.id}).then(function () { PC.done(T('Voided')); }).catch(K.fail); }) : null)));
      m.appendChild(h('div', {class: 'paper'}, h('div', {class: 'row between'}, h('h2', null, 'PawsCare Veterinary Clinic'), h('b', null, i.number)), h('div', null, i.owner_name + (i.pet_name ? ' - ' + i.pet_name : '') + ' - ' + PC.day(i.issued_on)),
        h('table', null, h('thead', null, h('tr', null, h('th', null, T('Item')), h('th', null, T('Qty')), h('th', null, T('Price')), h('th', null, T('Amount')))), h('tbody', null, i.lines.map(function (l) { return h('tr', null, h('td', null, l.description), h('td', null, PC.n(l.qty, 1)), h('td', null, PC.$(l.unit_price)), h('td', null, PC.$(l.amount))); }))),
        h('div', {class: 'sumrow'}, h('span', null, T('Subtotal')), h('b', null, PC.$(i.subtotal))), h('div', {class: 'sumrow'}, h('span', null, T('Tax 14%')), h('b', null, PC.$(i.tax))), h('div', {class: 'sumrow'}, h('b', null, T('Total')), h('b', null, PC.$(i.total))), h('div', null, PC.state(i.status), i.paid_on ? ' ' + PC.day(i.paid_on) + ' - ' + T(i.method) : '')));
      after();
    }).catch(K.fail);
  }
  P.invoice = invoicePage; V.invoice = invoicePage;

  /* ------------------------------------------------ messages and alerts */
  function messages(m) {
    var staff = PC.staff(), owner = staff ? PC.arg(2) : '';
    function thread(oid) {
      var box = h('div');
      PC.get('thread', {owner: oid}).then(function (list) {
        var chat = h('div', {class: 'chat'}, list.map(function (x) { return h('div', {class: 'bub' + (x.sender_id === PC.user() ? ' me' : '')}, h('small', null, x.sender + ' - ' + PC.ago(x.at)), x.body); }));
        var inp = K.input({placeholder: T('Write a message'), onkeydown: function (e) { if (e.key === 'Enter') send(); }});
        function send() { if (!inp.value.trim()) return; PC.post('message', {owner: oid, body: inp.value}).then(function () { K.refresh(); }).catch(K.fail); }
        box.appendChild(chat); box.appendChild(h('div', {class: 'row', style: {marginTop: '10px'}}, inp, K.btn(T('Send'), 'primary', send, 'check'))); chat.scrollTop = 99999; after();
      }).catch(K.fail);
      return box;
    }
    m.appendChild(PC.title(T('Messages'), staff ? T('Conversations with pet parents.') : T('Write to the clinic team.')));
    if (!staff) { m.appendChild(K.card('', thread(''))); return; }
    PC.get('inbox').then(function (list) {
      m.appendChild(h('div', {class: 'grid cols-2', style: {gridTemplateColumns: 'minmax(220px,300px) 1fr'}}, K.card(T('Inbox'), h('div', {class: 'list'}, list.map(function (c) { return h('div', {class: 'item', style: {cursor: 'pointer', outline: String(c.id) === owner ? '2px solid var(--accent)' : 'none'}, onclick: function () { PC.go('v/messages/' + c.id); }}, K.avatar(c.name, 32), h('div', {class: 'grow'}, h('b', null, c.name), h('small', null, (c.last || '').slice(0, 40))), c.unread ? K.badge(c.unread, 'bad') : null); }))),
        K.card(owner ? '' : T('Pick a conversation'), owner ? thread(owner) : PC.empty('phone', T('Pick a conversation')))));
      after();
    }).catch(K.fail);
  }
  P.messages = messages; V.messages = messages;
  function alerts(m) {
    PC.get('notifications').then(function (ns) {
      m.appendChild(PC.title(T('Alerts'), '', K.btn(T('Mark all as read'), 'ghost', function () { PC.post('notifications/read').then(function () { PC.done(); PC.loadMe(); }).catch(K.fail); })));
      m.appendChild(K.card('', ns.length ? h('div', {class: 'list'}, ns.map(function (n) { return h('div', {class: 'item', style: {opacity: n.read ? .65 : 1, cursor: n.link ? 'pointer' : 'default'}, onclick: function () { if (n.link) PC.go((PC.staff() ? 'v' : 'p') + '/' + n.link); }}, K.icon('bell', 18), h('div', {class: 'grow'}, h('b', null, T(n.title)), h('small', null, n.body)), h('small', null, PC.ago(n.created))); })) : PC.empty('bell', T('No alerts'))));
      after();
    }).catch(K.fail);
  }
  P.alerts = alerts; V.alerts = alerts;
  PC.pages = {adoptPet: adoptPet};
})();
