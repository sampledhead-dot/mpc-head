/* MPC-Head — la MPC Sample por USB-C, a través de Melodee (firmware alternativo de la MPC Sample).
 * Con Melodee en marcha y la MPC conectada por USB-C, la MPC es una página web en http://192.168.155.1 (o http://melodee.local)
 * con su tarjeta SD: GET /status · GET /list?path= ({entries:[{name, dir}]}) · GET /file?path= (el archivo) · POST /upload…
 * (código de Melodee: src/melodee/web/web_app.cpp). La web de github.io no puede llamarla (http sin cifrar y sin CORS): lo hacen
 * el programa de escritorio y la app de Android (sh-core 1.8.2: SH.melodee.list / get).
 * Carpetas de la tarjeta: MPC-Sample/Projects (proyectos del firmware de Akai: .xpj y «<nombre>_[ProjectData]») y
 * Melodee/Projects (proyectos de Melodee, .mldp).
 * Implementa la interfaz SPL.dev que usa la interfaz común (en la SP es la conexión USB; aquí casi todo es «no hay»).
 */
(function () {
  'use strict';
  var SPL = window.SPL, M = SPL.model;
  var V = SPL.dev = { st: null, info: null, kind: 'melodee', follow: { sound: false }, onFollow: null, onProjectChange: null, onTempoFromSp: null };
  var listeners = [], conn = false;
  var H = function () { return window.SH && window.SH.melodee ? window.SH.melodee : null; };
  function emit() { listeners.forEach(function (f) { try { f(); } catch (e) { } }); }

  // ---- interfaz común (SPL.dev) ----
  V.available = function () { var h = H(); return !!(h && h.can()); };
  V.connected = function () { return conn; };
  V.onChange = function (f) { listeners.push(f); };
  V.liveTarget = function () { return false; };
  V.badgeText = function () { return conn ? 'MPC conectada (Melodee ' + ((V.info && V.info.version) || '') + ')' : ''; };
  V.planSave = function () { return { write: [], remove: [], tempos: {} }; };
  ['liveTempo', 'liveTempoSel', 'livePad', 'liveClear', 'liveDuplicate', 'liveMove'].forEach(function (k) { V[k] = function () { return Promise.resolve(false); }; });
  V.sendPad = V.fetchPad = V.saveToSp = V.openProject = function () { return Promise.reject(new Error('Todavía no: MPC-Head abre proyectos de la MPC; escribir en ella llegará en otra versión.')); };

  V.ROOTS = [
    { path: 'MPC-Sample/Projects', label: 'Proyectos de la MPC (Akai)' },
    { path: 'Melodee/Projects', label: 'Proyectos de Melodee' },
    { path: '', label: 'Toda la tarjeta' }
  ];
  V.status = async function () {
    var h = H(); if (!h || !h.can()) throw new Error(h ? h.howTo : 'Falta sh-core');
    var st = await h.status(); V.info = st; conn = true; emit();
    return st;
  };
  V.list = async function (path) { var h = H(); var e = await h.list(path); if (!e) throw new Error('No se pudo leer la carpeta «' + (path || '/') + '» de la tarjeta'); return e; };

  /* Abre un .xpj de la tarjeta: baja el .xpj y, a medida que se necesitan, las muestras de «<nombre>_[ProjectData]» */
  V.openXpj = async function (folder, file, prog) {
    var h = H(), stem = file.replace(/\.xpj$/i, ''), data = (folder ? folder + '/' : '') + stem + '_[ProjectData]';
    var n = 0, have = null;
    try { have = (await h.list(data)) || []; } catch (e) { have = []; }
    var names = {}; have.forEach(function (x) { if (!x.dir) names[String(x.name).toLowerCase()] = x.name; });
    var src = {
      name: stem, where: 'MPC',
      xpj: function () { if (prog) prog('Bajando ' + file + '…'); return h.get((folder ? folder + '/' : '') + file); },
      getSample: async function (p) {
        var b = String(p).replace(/\\/g, '/').split('/').pop(), real = names[b.toLowerCase()];
        if (!real) return null;
        n++; if (prog) prog('Bajando muestras de la MPC: ' + n + ' · ' + real);
        return await h.get(data + '/' + real);
      }
    };
    var P = await SPL.mpc.decode(src, { name: stem });
    P.fromDevice = { kind: 'melodee', folder: folder, file: file };
    return P;
  };

  /* ---------- ventana «MPC Sample por USB-C» ---------- */
  V.dialog = function (U) {
    var el = function (tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
    var w = el('div', 'mpc-dev'), head = el('p', 'note', 'Buscando la MPC…'), roots = el('div', 'seg'), crumb = el('p', 'hint'), list = el('div', 'mpc-list');
    w.appendChild(head); w.appendChild(roots); w.appendChild(crumb); w.appendChild(list);
    w.appendChild(el('p', 'hint', 'Conecta la MPC Sample por USB-C con Melodee en marcha. Se abre una copia: el proyecto de la MPC no cambia. ' +
      'Los proyectos de Melodee (.mldp) aún no se pueden abrir: guarda una copia como proyecto de MPC (.xpj) o ábrelo en Akai.'));
    var m = U.modal('MPC Sample por USB-C (Melodee)', w, [{ label: 'Cerrar' }]);
    var cur = V.ROOTS[0].path;
    V.ROOTS.forEach(function (r) {
      var b = el('button', r.path === cur ? 'on' : '', r.label);
      b.onclick = function () { Array.prototype.forEach.call(roots.children, function (x) { x.classList.remove('on'); }); b.classList.add('on'); show(r.path); };
      roots.appendChild(b);
    });
    async function show(path) {
      cur = path; crumb.textContent = '/' + path; list.innerHTML = ''; list.appendChild(el('p', 'note', 'Leyendo…'));
      var e;
      try { e = await V.list(path); }
      catch (err) { list.innerHTML = ''; list.appendChild(el('p', 'warn', err.message || String(err))); return; }
      list.innerHTML = '';
      if (path) { var up = el('button', 'mpc-row', '⬑ Subir'); up.onclick = function () { show(path.split('/').slice(0, -1).join('/')); }; list.appendChild(up); }
      var dirs = e.filter(function (x) { return x.dir && !/_\[ProjectData\]$/i.test(x.name); }), xpj = e.filter(function (x) { return !x.dir && /\.xpj$/i.test(x.name); }),
        mldp = e.filter(function (x) { return !x.dir && /\.mldp$/i.test(x.name); });
      dirs.sort(function (a, b) { return String(a.name).localeCompare(b.name); }).forEach(function (x) {
        var b = el('button', 'mpc-row', '📁 ' + x.name); b.onclick = function () { show((path ? path + '/' : '') + x.name); }; list.appendChild(b);
      });
      xpj.sort(function (a, b) { return String(a.name).localeCompare(b.name); }).forEach(function (x) {
        var b = el('button', 'mpc-row xpj', '🥁 ' + x.name.replace(/\.xpj$/i, ''));
        b.title = 'Abrir este proyecto de la MPC en la app';
        b.onclick = async function () {
          if (!U.confirmDiscard()) return;
          b.disabled = true;
          try {
            var P = await V.openXpj(path, x.name, function (t) { U.status(t); head.textContent = t; });
            m.close(); await U.loadProject(P);
            U.status('Abierto de la MPC: ' + P.name + ' (' + P.pads.length + ' pads, ' + P.patterns.length + ' secuencias)');
          } catch (err) { b.disabled = false; SPL.fail(err, 'abrir un proyecto de la MPC'); head.textContent = err.message || String(err); }
        };
        list.appendChild(b);
      });
      mldp.forEach(function (x) {
        var b = el('button', 'mpc-row mldp', '🎛 ' + x.name.replace(/\.mldp$/i, '') + ' · Melodee');
        b.onclick = function () { SPL.toast('Los proyectos de Melodee (.mldp) aún no se pueden abrir en MPC-Head. Mándame uno de prueba para añadirlo.', 'warn'); };
        list.appendChild(b);
      });
      if (!dirs.length && !xpj.length && !mldp.length) list.appendChild(el('p', 'note', 'No hay proyectos en esta carpeta.'));
    }
    if (!V.available()) {
      head.textContent = (H() && H().howTo) || 'Desde el navegador no se puede conectar con la MPC.';
      head.className = 'warn';
      return;
    }
    V.status().then(function (st) {
      head.textContent = 'MPC conectada · Melodee ' + (st.version || '?') + (st.card === false ? ' · ¡sin tarjeta SD!' : '');
      show(cur);
    }).catch(function (err) { conn = false; emit(); head.textContent = err.message || String(err); head.className = 'warn'; });
  };
})();
