/* PawsCare web app, part 4: shelter and admin pages (dashboard, shelter, adoption pipeline, fosters, reports, people, price list, activity). */
(function () {
  'use strict';
  var h = K.h, PC = window.PC, A = PC.A, T = PC.T, after = PC.after;
  var PAL = ['#6504B5', '#0482B4', '#5CB85C', '#C25E00', '#D63031', '#4D4751'];
  function sp(x) { return T(String(x).charAt(0).toUpperCase() + String(x).slice(1)); }

  A.dashboard = function (m) {
    Promise.all([PC.get('reports'), PC.get('shelter'), PC.get('applications')]).then(function (r) {
      var d = r[0], s = r[1], apps = r[2];
      var avail = s.pets.filter(function (x) { return x.shelter_status === 'available'; }).length;
      m.appendChild(h('div', {class: 'hero'}, h('span', {class: 'paw'}, K.icon('paw', 150)), h('h2', null, T('Shelter and clinic overview')), h('p', null, avail + ' ' + T('pets waiting for a home') + ' - ' + apps.filter(function (a) { return ['submitted', 'screening', 'home_check'].indexOf(a.stage) >= 0; }).length + ' ' + T('applications in progress')), h('div', {class: 'row'}, K.btn(T('Adoption pipeline'), 'primary', function () { PC.go('a/applications'); }, 'file'))));
      m.appendChild(h('div', {class: 'kpis', style: {marginTop: '16px'}}, PC.kpi(T('Pets in care'), PC.n(d.pets), d.clients + ' ' + T('pet parents'), '#6504B5'), PC.kpi(T('Adoptions'), PC.n(d.adoptions), T('completed'), '#5CB85C'), PC.kpi(T('Revenue paid'), PC.$(d.paid_total), PC.$(d.open_total) + ' ' + T('open'), '#0482B4'), PC.kpi(T('No shows'), PC.n(d.no_shows), d.late_cancels + ' ' + T('late cancels'), '#D63031')));
      m.appendChild(h('div', {class: 'grid cols-2'}, K.card(T('Revenue, last 30 days'), d.revenue.length ? K.line(d.revenue.map(function (x) { return {label: x.day.slice(5), value: x.total}; })) : PC.empty('chart', T('No payments yet'))),
        K.card(T('Visits by type'), PC.barRows(d.by_type.map(function (x) { return {label: x.name, value: x.n, color: x.color}; })))));
      m.appendChild(h('div', {class: 'grid cols-2', style: {marginTop: '16px'}}, K.card(T('Adoption funnel'), PC.barRows(d.funnel.map(function (x, i) { return {label: T(x.stage.replace('_', ' ')), value: x.n, color: PAL[i % 6]}; }))), K.card(T('Patients by species'), K.donut(d.by_species.map(function (x, i) { return {label: sp(x.species), value: x.n, color: PAL[i % 6]}; })))));
      after();
    }).catch(K.fail);
  };

  A.shelter = function (m) {
    PC.get('shelter').then(function (d) {
      m.appendChild(PC.title(T('Shelter'), T('Intake, listings, medical holds and fosters.'), K.btn(T('New shelter pet'), 'primary', function () { PC.shelterPetForm(); }, 'plus')));
      var groups = ['available', 'pending', 'fostered', 'intake', 'medical_hold', 'adopted'];
      m.appendChild(h('div', {class: 'kpis'}, groups.map(function (g, i) { return PC.kpi(T(g.replace('_', ' ')), PC.n(d.pets.filter(function (p) { return p.shelter_status === g; }).length), '', PAL[i % 6]); })));
      m.appendChild(K.card('', K.table({pageSize: 12, search: true, rows: d.pets, cols: [{key: 'name', label: T('Pet'), render: function (p) { return h('div', {class: 'cell'}, h('span', {style: {width: '34px', height: '34px', borderRadius: '10px', display: 'grid', placeItems: 'center', background: PC.sp(p.species), color: '#FFFFFF'}}, K.icon('paw', 18)), h('div', null, h('b', null, p.name), h('small', null, p.breed + ' - ' + p.age))); }}, {key: 'shelter_status', label: T('Status'), render: function (p) { return PC.state(p.shelter_status); }}, {key: 'fee', label: T('Base fee'), align: 'end', render: function (p) { return p.fee === null ? '-' : PC.$(p.fee); }},
        {key: 'core_missing', label: T('Core vaccines'), render: function (p) { return p.core_missing.length ? h('span', {class: 'tag r'}, p.core_missing.join(', ')) : h('span', {class: 'tag g'}, T('Complete')); }},
        {key: 'id', label: '', noSort: true, render: function (p) { var open = ['intake', 'available', 'medical_hold'].indexOf(p.shelter_status) >= 0; return h('div', {class: 'row'}, K.btn(T('Listing'), 'ghost', function () { PC.listingForm(p); }), open ? K.btn(T('Foster'), 'ghost', function () { PC.fosterForm(p); }) : null, open ? K.select([['', T('Set status')], ['intake', T('Intake')], ['available', T('Available')], ['medical_hold', T('Medical hold')]], '', {onchange: function (e) { if (e.target.value) PC.post('shelter/status', {id: p.id, status: e.target.value}).then(function () { PC.done(T('Updated')); }).catch(K.fail); }}) : null, K.btn(T('Record'), 'ghost', function () { PC.go('v/pet/' + p.id); })); }}]})));
      after();
    }).catch(K.fail);
  };
  PC.shelterPetForm = function () {
    PC.form('New shelter pet', [{key: 'name', label: 'Name', el: K.input({})}, {key: 'species', label: 'Species', el: K.select([['dog', sp('dog')], ['cat', sp('cat')], ['rabbit', sp('rabbit')]], 'dog')}, {key: 'breed', label: 'Breed', el: K.input({})}, {key: 'birth_date', label: 'Birth date', el: K.input({type: 'date', max: K.today()})}, {key: 'size', label: 'Size', el: K.select([['small', T('Small')], ['medium', T('Medium')], ['large', T('Large')]], 'medium')}], 'Save', function (v, mm) {
      v.owner_id = 0; PC.post('pet/save', v).then(function (id) { mm.close(); PC.done(T('Saved')); PC.go('v/pet/' + id); }).catch(K.fail);
    });
  };
  PC.listingForm = function (p) {
    var f = {headline: K.input({value: ''}), story: h('textarea', {rows: 3}), energy: K.select([['low', T('Low')], ['medium', T('Medium')], ['high', T('High')]], 'medium'), fee: K.input({type: 'number', value: p.fee || 200, min: 0}), kids: K.input({type: 'checkbox', checked: true}), dogs: K.input({type: 'checkbox', checked: true}), cats: K.input({type: 'checkbox', checked: true}), yard: K.input({type: 'checkbox'}), feat: K.input({type: 'checkbox'})};
    var mm = K.modal(T('Listing') + ': ' + p.name, h('div', {class: 'grid', style: {gap: '10px'}}, K.field(T('Headline'), f.headline), K.field(T('Story'), f.story), K.field(T('Energy'), f.energy), K.field(T('Base fee'), f.fee), h('label', {class: 'row'}, f.kids, T('Good with kids')), h('label', {class: 'row'}, f.dogs, T('Good with dogs')), h('label', {class: 'row'}, f.cats, T('Good with cats')), h('label', {class: 'row'}, f.yard, T('Needs a yard')), h('label', {class: 'row'}, f.feat, T('Featured'))),
      [h('button', {class: 'btn ghost', type: 'button', onclick: function () { mm.close(); }}, T('Cancel')), h('button', {class: 'btn primary', type: 'button', onclick: function () { PC.post('listing/save', {pet: p.id, headline: f.headline.value, story: f.story.value, energy: f.energy.value, fee: f.fee.value, good_kids: f.kids.checked, good_dogs: f.dogs.checked, good_cats: f.cats.checked, needs_yard: f.yard.checked, featured: f.feat.checked}).then(function () { mm.close(); PC.done(T('Listing saved')); }).catch(K.fail); }}, T('Save'))]);
    after();
  };
  PC.fosterForm = function (p) {
    PC.get('people').then(function (list) {
      var owners = list.filter(function (x) { return x.role === 'owner'; });
      PC.form(T('Foster') + ': ' + p.name, [{key: 'foster', label: 'Foster home', el: K.select(owners.map(function (x) { return [x.id, x.name + ' (' + x.home_type + ')']; }), '')}, {key: 'note', label: 'Note', el: K.input({})}], 'Place with foster', function (v, mm) { PC.post('foster/start', {pet: p.id, foster: v.foster, note: v.note}).then(function () { mm.close(); PC.done(T('Foster placement started')); }).catch(K.fail); });
    }).catch(K.fail);
  };

  /* ------------------------------------------------ adoption pipeline */
  A.applications = function (m) {
    PC.get('applications').then(function (list) {
      var cols = [['submitted', '#6504B5'], ['screening', '#0482B4'], ['home_check', '#C25E00'], ['approved', '#2E7D32']];
      m.appendChild(PC.title(T('Adoption pipeline'), T('Submitted, screening, home check, approved, then payment and handover.')));
      m.appendChild(h('div', {class: 'pipe', style: {gridTemplateColumns: 'repeat(4, minmax(240px, 1fr))'}}, cols.map(function (c) {
        var items = list.filter(function (a) { return a.stage === c[0]; });
        return h('div', {class: 'pcol', style: {'--sc': c[1]}}, h('h4', null, T(c[0].replace('_', ' ')), h('span', {class: 'pill'}, items.length)), items.map(function (a) {
          var acts = [];
          if (a.stage === 'submitted') acts.push(K.btn(T('Start screening'), 'primary', function () { adv(a.id, 'screening'); }));
          if (a.stage === 'screening') acts.push(K.btn(T('Plan home check'), 'primary', function () { PC.form('Home check date', [{key: 'when', label: 'Date', el: K.input({type: 'date', value: K.addDays(K.today(), 2), min: K.today()})}], 'Schedule', function (v, mm) { mm.close(); adv(a.id, 'home_check', v.when); }); }));
          if (a.stage === 'home_check') { acts.push(K.btn(T('Pass and approve'), 'primary', function () { adv(a.id, 'approved', '', true); })); }
          if (a.stage === 'approved') { acts.push(a.invoice_id ? K.btn(T('Invoice'), 'ghost', function () { PC.go('v/invoice/' + a.invoice_id); }) : K.btn(T('Create fee invoice'), 'ghost', function () { PC.post('application/invoice', {id: a.id}).then(function () { PC.done(T('Invoice created')); }).catch(K.fail); })); acts.push(K.btn(T('Hand over'), 'primary', function () { PC.post('application/complete', {id: a.id}).then(function () { PC.done(T('Adoption completed')); }).catch(K.fail); })); }
          acts.push(K.btn(T('Decline'), 'ghost', function () { PC.form('Decline application', [{key: 'note', label: 'Reason', el: K.input({})}], 'Decline', function (v, mm) { mm.close(); adv(a.id, 'declined', '', null, v.note); }); }));
          return h('div', {class: 'acard'}, h('div', {class: 'row between'}, h('b', null, a.pet_name), h('span', {class: 'fit'}, a.score + '%')), h('small', {class: 'muted'}, a.applicant + ' - ' + PC.day(a.submitted_on)), a.warnings ? h('div', {class: 'alert warn', style: {margin: 0}}, K.icon('alert', 14), a.warnings) : null, a.home_check_on ? h('small', null, T('Home check') + ': ' + PC.day(a.home_check_on)) : null, h('div', {class: 'row'}, acts));
        }));
      })));
      var rest = list.filter(function (a) { return ['on_hold', 'declined', 'withdrawn', 'completed'].indexOf(a.stage) >= 0; });
      m.appendChild(K.card(T('Closed and on hold'), K.table({pageSize: 8, rows: rest, empty: T('Nothing here'), cols: [{key: 'pet_name', label: T('Pet')}, {key: 'applicant', label: T('Applicant')}, {key: 'submitted_on', label: T('Sent'), render: function (a) { return PC.day(a.submitted_on); }}, {key: 'stage', label: T('Stage'), render: function (a) { return PC.state(a.stage); }}, {key: 'decision_note', label: T('Note')}]}), null, ''));
      after();
    }).catch(K.fail);
    function adv(id, stage, when, ok, note) { PC.post('application/advance', {id: id, stage: stage, when: when || '', ok: ok === undefined ? null : ok, note: note || ''}).then(function () { PC.done(T('Moved to') + ' ' + T(stage.replace('_', ' '))); }).catch(K.fail); }
  };

  A.fosters = function (m) {
    PC.get('shelter').then(function (d) {
      m.appendChild(PC.title(T('Fosters'), T('A foster home takes at most 2 pets at a time.')));
      m.appendChild(K.card('', K.table({pageSize: 10, rows: d.fosters, empty: T('No fosters'), cols: [{key: 'pet_name', label: T('Pet')}, {key: 'foster_name', label: T('Foster')}, {key: 'start_on', label: T('Since'), render: function (f) { return PC.day(f.start_on); }}, {key: 'note', label: T('Note')}, {key: 'status', label: T('Status'), render: function (f) { return PC.state(f.status); }},
        {key: 'id', label: '', noSort: true, render: function (f) { return f.status === 'active' ? K.btn(T('End foster'), 'ghost', function () { PC.post('foster/end', {id: f.id}).then(function () { PC.done(T('Foster ended, pet is available')); }).catch(K.fail); }) : null; }}]})));
      after();
    }).catch(K.fail);
  };

  A.reports = function (m) {
    PC.get('reports').then(function (d) {
      m.appendChild(PC.title(T('Reports'), T('Money, visits, medications and adoption results.'), K.btn(T('Export revenue'), 'ghost', function () { K.csv('revenue', ['Day', 'Total'], d.revenue.map(function (x) { return [x.day, x.total]; })); }, 'download')));
      m.appendChild(h('div', {class: 'kpis'}, PC.kpi(T('Paid'), PC.$(d.paid_total), '', '#5CB85C'), PC.kpi(T('Open'), PC.$(d.open_total), '', '#D89E00'), PC.kpi(T('Adoptions'), PC.n(d.adoptions), '', '#6504B5'), PC.kpi(T('Late cancels'), PC.n(d.late_cancels), '', '#D63031')));
      m.appendChild(h('div', {class: 'grid cols-2'}, K.card(T('Revenue by type'), PC.barRows(d.by_kind.map(function (x, i) { return {label: T(x.kind) + ' (' + x.n + ')', value: x.total, color: PAL[i % 6]}; }))), K.card(T('Most prescribed'), PC.barRows(d.top_meds.map(function (x) { return {label: x.name, value: x.n, color: '#0482B4'}; }))),
        K.card(T('Visits by type'), K.donut(d.by_type.map(function (x) { return {label: x.name, value: x.n, color: x.color}; }))), K.card(T('Adoption funnel'), PC.barRows(d.funnel.map(function (x, i) { return {label: T(x.stage.replace('_', ' ')), value: x.n, color: PAL[i % 6]}; })))));
      after();
    }).catch(K.fail);
  };

  A.people = function (m) {
    PC.get('people').then(function (list) {
      var role = '', box = h('div');
      function draw() {
        K.clear(box);
        box.appendChild(K.card('', K.table({search: true, pageSize: 12, rows: list.filter(function (p) { return !role || p.role === role; }), cols: [{key: 'name', label: T('Person'), render: function (p) { return h('div', {class: 'cell'}, K.avatar(p.name, 30), h('div', null, h('b', null, p.name), h('small', null, p.email))); }}, {key: 'role', label: T('Role'), render: function (p) { return T({owner: 'Pet parent', vet: 'Veterinarian', reception: 'Front desk', admin: 'Administrator'}[p.role]); }}, {key: 'phone', label: T('Phone')}, {key: 'pets', label: T('Pets'), align: 'end'}, {key: 'home_type', label: T('Home'), render: function (p) { return p.role === 'owner' ? T(p.home_type) + (p.yard ? ' + ' + T('yard') : '') : ''; }}, {key: 'owed', label: T('Owes'), align: 'end', render: function (p) { return p.owed ? PC.$(p.owed) : ''; }}, {key: 'id', label: '', noSort: true, render: function (p) { return p.role === 'owner' ? K.btn(T('Message'), 'ghost', function () { PC.go('v/messages/' + p.id); }) : null; }}]})));
        after();
      }
      m.appendChild(PC.title(T('People'), T('Staff and pet parents.')));
      m.appendChild(PC.chips([['', T('Everyone')], ['owner', T('Pet parents')], ['vet', T('Vets')], ['reception', T('Front desk')], ['admin', T('Admins')]], '', function (v) { role = v; draw(); }));
      m.appendChild(box); draw();
    }).catch(K.fail);
  };

  A.services = function (m) {
    PC.get('services').then(function (list) {
      m.appendChild(PC.title(T('Price list'), T('Extra services you can add to an invoice.'), K.btn(T('Add or edit a service'), 'primary', function () { PC.form('Service', [{key: 'name', label: 'Name', el: K.input({})}, {key: 'category', label: 'Category', el: K.input({value: 'procedure'})}, {key: 'price', label: 'Price', el: K.input({type: 'number', min: 0})}], 'Save', function (v, mm) { PC.post('service/save', v).then(function () { mm.close(); PC.done(T('Saved')); }).catch(K.fail); }); }, 'plus')));
      PC.lookups().then(function (l) {
        m.appendChild(K.card(T('Visit types'), K.table({rows: l.types, pageSize: 10, cols: [{key: 'name', label: T('Visit'), render: function (t) { return h('span', null, h('i', {style: {display: 'inline-block', width: '12px', height: '12px', borderRadius: '4px', background: t.color, marginInlineEnd: '8px'}}), t.name); }}, {key: 'minutes', label: T('Minutes'), align: 'end'}, {key: 'price', label: T('Price'), align: 'end', render: function (t) { return PC.$(t.price); }}]})));
        m.appendChild(h('div', {style: {height: '16px'}}));
        m.appendChild(K.card(T('Services'), K.table({rows: list, pageSize: 10, cols: [{key: 'name', label: T('Service')}, {key: 'category', label: T('Category'), render: function (s) { return T(s.category); }}, {key: 'price', label: T('Price'), align: 'end', render: function (s) { return PC.$(s.price); }}]})));
        after();
      });
    }).catch(K.fail);
  };

  A.activity = function (m) {
    PC.get('activity').then(function (list) {
      m.appendChild(PC.title(T('Activity'), T('The latest actions by staff and pet parents.')));
      m.appendChild(K.card('', h('div', {class: 'timeline'}, list.map(function (x) { return h('div', {class: 'ev'}, h('i'), h('div', null, h('b', null, T(x.action)), ' ', x.subject, h('small', {class: 'muted', style: {display: 'block'}}, (x.who || T('System')) + ' - ' + PC.ago(x.at) + (x.detail ? ' - ' + x.detail : '')))); }))));
      after();
    }).catch(K.fail);
  };
})();
