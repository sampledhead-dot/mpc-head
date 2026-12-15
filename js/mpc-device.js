/* MPC-Head — la MPC Sample conectada al ordenador o al móvil. Dos caminos:
 *  · Melodee (firmware alternativo) por USB-C: la MPC es una página web en http://192.168.155.1 con su tarjeta SD
 *    (GET /status · /list · /file · POST /upload · /mkdir; código de Melodee: src/melodee/web/web_app.cpp). La web de github.io
 *    no puede llamarla: lo hacen el programa de escritorio y la app de Android (sh-core 1.8.2: SH.melodee).
 *  · Firmware de Akai: en Project › SD Card Access la microSD aparece como un disco USB (guía de Akai de la MPC Sample).
 *    El programa de escritorio la encuentra sola (shDesktop.mpcCard, apps-v26.12.34: un disco con la carpeta «MPC-Sample»);
 *    en el navegador se abre con «Abrir carpeta del proyecto».
 * Carpetas de la tarjeta: MPC-Sample/Projects (proyectos .xpj y «<nombre>_[ProjectData]») y Melodee/Projects (.mldp).
 * Implementa la interfaz SPL.dev que usa la interfaz común (en la SP es la conexión USB; aquí lo de la SP es «no hay»).
 */
(function () {
  'use strict';
  var SPL = window.SPL, M = SPL.model;
  var V = SPL.dev = { st: null, info: null, kind: 'mpc', follow: { sound: false }, onFollow: null, onProjectChange: null, onTempoFromSp: null };
  var listeners = [], conn = null;      // conn = la fuente con la que se habló por última vez
  var H = function () { return window.SH && window.SH.melodee ? window.SH.melodee : null; };
  var DK = function () { return window.shDesktop && window.shDesktop.mpcCard ? window.shDesktop.mpcCard : null; };
  function emit() { listeners.forEach(function (f) { try { f(); } catch (e) { } }); }

  // ---- interfaz común (SPL.dev) ----
  V.available = function () { var h = H(); return !!(h && h.can()) || !!DK(); };
  V.connected = function () { return !!conn; };
  V.onChange = function (f) { listeners.push(f); };
  V.liveTarget = function () { return false; };
  V.badgeText = function () { return conn ? 'MPC conectada (' + conn.label + ')' : ''; };
  V.planSave = function () { return { write: [], remove: [], tempos: {} }; };
  ['liveTempo', 'liveTempoSel', 'livePad', 'liveClear', 'liveDuplicate', 'liveMove'].forEach(function (k) { V[k] = function () { return Promise.resolve(false); }; });
  V.sendPad = V.fetchPad = V.saveToSp = V.openProject = function () { return Promise.reject(new Error('Eso es de la SP-404MK2.')); };

  V.ROOTS = [
    { path: 'MPC-Sample/Projects', label: 'Proyectos de la MPC' },
    { path: 'Melodee/Projects', label: 'Proyectos de Melodee', melodee: true },
    { path: '', label: 'Toda la tarjeta' }
  ];

  /* ---------- fuentes ---------- */
  function melodeeSrc(st) {
    var h = H();
    return {
      kind: 'melodee', label: 'Melodee ' + ((st && st.version) || ''), info: st,
      list: async function (p) { var e = await h.list(p); if (!e) throw new Error('No se pudo leer la carpeta «' + (p || '/') + '» de la tarjeta'); return e; },
      get: function (p) { return h.get(p); },
      freeName: function (folder, base) { return h.freeName(folder, base, ['.xpj', '_[ProjectData]']); },
      send: function (folder, files, prog) { return h.send(folder, files.map(function (f) { return { name: f[0], data: f[1] }; }), prog); },
      /* Melodee no tiene «renombrar» en su web (0.18: /list, /file, /upload, /mkdir, /delete): se copia con el nombre nuevo y,
         si todo se ha copiado, se borra lo de antes (POST /delete?path=, borra carpetas enteras) */
      rename: async function (from, to, prog) {
        var dir = to.split('/').slice(0, -1).join('/'), name = to.split('/').pop(), n = 0;
        async function copy(a, bDir, bName) {
          var ents = null; try { ents = await h.list(a); } catch (e) { ents = null; }
          var isDir = !!ents && !/\.[a-z0-9]{2,5}$/i.test(a);
          if (!isDir) {
            n++; if (prog) prog('Copiando ' + n + ' · ' + bName);
            var got = await h.upload(bDir, bName, await h.get(a));
            if (got !== bName) throw new Error('Melodee lo guardó como «' + got + '» (ya había uno con ese nombre)');
            return;
          }
          var made = await h.mkdirs(bDir + '/' + bName);
          for (var i = 0; i < ents.length; i++) await copy(a + '/' + ents[i].name, made, ents[i].name);
        }
        await copy(from, dir, name);
        var r = await h.req('POST', '/delete', { path: from });
        if (r.status !== 200) throw new Error('Copiado como «' + name + '», pero no se pudo borrar «' + from.split('/').pop() + '» (' + r.status + ')');
      }
    };
  }
  function cardSrc(c) {
    var D = DK();
    return {
      kind: 'card', label: 'tarjeta «' + c.name + '» (SD Card Access)', info: c,
      list: function (p) { return D.list(c.root, p); },
      get: async function (p) { var b = await D.read(c.root, p); return b instanceof Uint8Array ? b : new Uint8Array(b); },
      freeName: async function (folder, base) {
        for (var k = 1; k < 500; k++) { var n = k === 1 ? base : base + ' ' + k; if (!(await D.exists(c.root, folder + '/' + n + '.xpj')) && !(await D.exists(c.root, folder + '/' + n + '_[ProjectData]'))) return n; }
        return base + ' ' + Date.now();
      },
      send: async function (folder, files, prog) {
        for (var i = 0; i < files.length; i++) { if (prog) prog(i, files.length, files[i][0]); await D.write(c.root, folder + '/' + files[i][0], files[i][1]); }
        if (prog) prog(files.length, files.length, '');
      },
      rename: async function (from, to) {
        if (!D.rename) throw new Error('Para cambiar el nombre en la tarjeta hace falta el programa SampledHead nuevo (26.12.53 o posterior): descárgalo e instálalo.');
        await D.rename(c.root, from, to);
      }
    };
  }
  /* Busca la MPC: Melodee por USB-C y, en el programa de escritorio, la tarjeta en SD Card Access */
  V.find = async function () {
    var out = [], h = H(), D = DK();
    if (h && h.can()) { try { out.push(melodeeSrc(await h.status())); } catch (e) { } }
    if (D) { try { (await D.find()).forEach(function (c) { out.push(cardSrc(c)); }); } catch (e) { } }
    conn = out[0] || null; emit();
    return out;
  };

  /* Abre un .xpj de la MPC: baja el .xpj y, a medida que se necesitan, las muestras de «<nombre>_[ProjectData]» */
  V.openXpj = async function (src, folder, file, prog) {
    var stem = file.replace(/\.xpj$/i, ''), data = (folder ? folder + '/' : '') + stem + '_[ProjectData]';
    var n = 0, have = [];
    try { have = (await src.list(data)) || []; } catch (e) { have = []; }
    var names = {}; have.forEach(function (x) { if (!x.dir) names[String(x.name).toLowerCase()] = x.name; });
    var P = await SPL.mpc.decode({
      name: stem, where: 'MPC',
      xpj: function () { if (prog) prog('Bajando ' + file + '…'); return src.get((folder ? folder + '/' : '') + file); },
      getSample: async function (p) {
        var b = String(p).replace(/\\/g, '/').split('/').pop(), real = names[b.toLowerCase()];
        if (!real) return null;
        n++; if (prog) prog('Bajando muestras de la MPC: ' + n + ' · ' + real);
        return await src.get(data + '/' + real);
      }
    }, { name: stem });
    SPL.model.fitMachine(P);
    P.fromDevice = { kind: src.kind, folder: folder, file: file };
    return P;
  };

  /* Abre un proyecto de Melodee (.mldp) de la tarjeta: cada muestra por su ruta en la tarjeta (o en «<nombre> Samples») */
  V.openMldp = async function (src, folder, file, prog) {
    var stem = file.replace(/\.mldp$/i, ''), n = 0, dir = folder ? folder + '/' : '';
    var P = await SPL.melodee.decode({
      name: stem, where: 'MPC',
      mldp: function () { if (prog) prog('Bajando ' + file + '…'); return src.get(dir + file); },
      getSample: async function (cardPath) {
        var b = String(cardPath).split('/').pop(), tries = [cardPath, dir + stem + ' Samples/' + b], got = null;
        for (var i = 0; i < tries.length && !got; i++) { try { got = await src.get(tries[i]); } catch (e) { got = null; } }
        if (got) { n++; if (prog) prog('Bajando muestras de la MPC: ' + n + ' · ' + b); }
        return got && got.length ? got : null;
      }
    }, { name: stem });
    SPL.model.fitMachine(P);
    P.fromDevice = { kind: src.kind, folder: folder, file: file };
    return P;
  };

  /* Cambia el nombre de un proyecto de la tarjeta, como lo hacen la MPC y Melodee:
     .xpj (firmware de Akai): «X.xpj» y su carpeta «X_[ProjectData]» (las muestras se nombran sin la carpeta: siguen valiendo).
     .mldp (Melodee 0.18, ProjectStore::rename + carry_loops): «X.mldp» y sus carpetas «X Loops», «X Prints», «X Audio» y «X Samples»;
     el archivo sigue nombrando las muestras en «X Samples» y Melodee (y la app) las busca en la carpeta nueva al abrirlo.
     Nunca sustituye: si ya hay un proyecto con ese nombre, no hace nada. */
  V.cleanProjectName = function (s) { return String(s || '').replace(/[\\\/:*?"<>|\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().replace(/^\.+/, '').slice(0, 40); };
  V.renameProject = async function (src, folder, file, newName, prog) {
    var dir = folder ? folder + '/' : '', mld = /\.mldp$/i.test(file), ext = mld ? '.mldp' : '.xpj', stem = file.slice(0, -ext.length);
    var to = V.cleanProjectName(newName);
    if (!to) throw new Error('Escribe un nombre.');
    if (to === stem) return { name: stem, moved: [] };
    var tails = mld ? [ext, ' Loops', ' Prints', ' Audio', ' Samples'] : [ext, '_[ProjectData]'];
    var have = {}; ((await src.list(folder)) || []).forEach(function (e) { have[String(e.name).toLowerCase()] = e.name; });
    var sameish = to.toLowerCase() === stem.toLowerCase();
    if (!sameish) tails.forEach(function (t) { if (have[(to + t).toLowerCase()]) throw new Error('Ya hay un proyecto con el nombre «' + to + '» (o una carpeta «' + to + t + '»). Elige otro.'); });
    var moved = [];
    for (var i = 0; i < tails.length; i++) {
      var a = have[(stem + tails[i]).toLowerCase()]; if (!a) continue;
      if (prog) prog('Cambiando el nombre: ' + a + ' → ' + to + tails[i]);
      await src.rename(dir + a, dir + to + tails[i], prog);
      moved.push(a + ' → ' + to + tails[i]);
    }
    return { name: to, moved: moved };
  };

  /* Envía el proyecto abierto a la MPC (MPC-Sample/Projects), con un nombre libre: nunca sustituye */
  V.sendProject = async function (src, P, prog) {
    var folder = 'MPC-Sample/Projects';
    var name = await src.freeName(folder, (SPL.mpc.fileSafe ? SPL.mpc.fileSafe(P.name) : P.name) || 'Proyecto');
    var r = await SPL.mpc.build(P, { name: name });
    await src.send(folder, r.files, prog);
    return r;
  };

  /* ---------- ventanas ---------- */
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function howTo(w, U, m) {
    var box = el('div', 'mpc-how');
    box.appendChild(el('p', 'warn', 'No encuentro la MPC Sample.'));
    box.appendChild(el('p', null, 'Con el firmware de Akai: en la MPC, Project › SD Card Access (la tarjeta aparece en el ordenador como un disco USB). ' +
      (DK() ? 'Este programa la encuentra solo: pulsa «Buscar otra vez».' : 'Luego, aquí, «Abrir carpeta del proyecto» y elige la carpeta del proyecto en la tarjeta (dentro de MPC-Sample/Projects). Al acabar, expulsa el disco y pulsa B1 en la MPC.')));
    box.appendChild(el('p', null, 'Con Melodee: conecta la MPC por USB-C con Melodee en marcha.' + (H() && !H().can() ? ' ' + (H().howTo || 'Desde el navegador no se puede: usa el programa SampledHead (Windows/Mac) o la app de Android.') : '')));
    var b = el('button', 'big', '🗂 Abrir carpeta del proyecto…'); b.onclick = function () { m.close(); var f = document.getElementById('btn-folder'); if (f) f.click(); };
    box.appendChild(b);
    w.appendChild(box);
  }
  function sourceTabs(srcs, onPick) {
    var seg = el('div', 'seg mpc-src');
    srcs.forEach(function (s, i) { var b = el('button', i ? '' : 'on', s.kind === 'melodee' ? '🔌 ' + s.label : '💾 ' + s.label); b.onclick = function () { Array.prototype.forEach.call(seg.children, function (x) { x.classList.remove('on'); }); b.classList.add('on'); onPick(s); }; seg.appendChild(b); });
    return seg;
  }

  V.dialog = function (U) {
    var w = el('div', 'mpc-dev'), head = el('p', 'note', 'Buscando la MPC…'), body = el('div');
    w.appendChild(head); w.appendChild(body);
    var m = U.modal('MPC Sample', w, [{ label: 'Buscar otra vez', onClick: function () { setTimeout(function () { V.dialog(U); }, 0); } }, { label: 'Cerrar' }]);
    V.find().then(function (srcs) {
      if (!srcs.length) { head.hidden = true; howTo(body, U, m); return; }
      var roots = el('div', 'seg'), crumb = el('p', 'hint'), list = el('div', 'mpc-list'), src = srcs[0], cur = V.ROOTS[0].path;
      if (srcs.length > 1) body.appendChild(sourceTabs(srcs, function (s) { src = s; setHead(); show(V.ROOTS[0].path); }));
      body.appendChild(roots); body.appendChild(crumb); body.appendChild(list);
      body.appendChild(el('p', 'hint', 'Se abre una copia: el proyecto de la MPC no cambia. También se abren los proyectos de Melodee (.mldp).'));
      function setHead() { head.textContent = 'MPC conectada · ' + src.label + (src.kind === 'melodee' && src.info && src.info.card === false ? ' · ¡sin tarjeta SD!' : ''); }
      setHead();
      V.ROOTS.forEach(function (r) {
        var b = el('button', r.path === cur ? 'on' : '', r.label);
        b.onclick = function () { Array.prototype.forEach.call(roots.children, function (x) { x.classList.remove('on'); }); b.classList.add('on'); show(r.path); };
        roots.appendChild(b);
      });
      async function show(path) {
        cur = path; crumb.textContent = '/' + path; list.innerHTML = ''; list.appendChild(el('p', 'note', 'Leyendo…'));
        var e;
        try { e = await src.list(path); }
        catch (err) { list.innerHTML = ''; list.appendChild(el('p', 'warn', (err && err.message) || String(err))); return; }
        list.innerHTML = '';
        if (path) { var up = el('button', 'mpc-row', '⬑ Subir'); up.onclick = function () { show(path.split('/').slice(0, -1).join('/')); }; list.appendChild(up); }
        var dirs = e.filter(function (x) { return x.dir && !/_\[ProjectData\]$/i.test(x.name); }), xpj = e.filter(function (x) { return !x.dir && /\.xpj$/i.test(x.name); }),
          mldp = e.filter(function (x) { return !x.dir && /\.mldp$/i.test(x.name); });
        dirs.sort(function (a, b) { return String(a.name).localeCompare(b.name); }).forEach(function (x) {
          var b = el('button', 'mpc-row', '📁 ' + x.name); b.onclick = function () { show((path ? path + '/' : '') + x.name); }; list.appendChild(b);
        });
        // cada proyecto con «✎»: cambiar su nombre en la tarjeta (como en la MPC o en Melodee)
        function lineWith(b, fname) {
          var ln = el('div', 'mpc-line'); ln.style.display = 'flex'; ln.style.gap = '6px'; b.style.flex = '1';
          var rn = el('button', 'small mpc-ren', '✎'); rn.title = 'Cambiar el nombre de este proyecto en la tarjeta';
          if (!src.rename) rn.disabled = true;
          rn.onclick = async function () {
            var ext = /\.mldp$/i.test(fname) ? '.mldp' : '.xpj', stem = fname.slice(0, -ext.length);
            var nn = await U.ask('Nuevo nombre de «' + stem + '» en la tarjeta', stem);
            if (nn == null) return;
            rn.disabled = b.disabled = true;
            try {
              var r = await V.renameProject(src, path, fname, nn, function (t) { head.textContent = t; });
              var Pc = SPL.state && SPL.state.P;
              if (Pc && Pc.fromDevice && Pc.fromDevice.file === fname && (Pc.fromDevice.folder || '') === (path || '')) {
                Pc.fromDevice.file = r.name + ext;
                if (Pc.name === stem) { Pc.name = r.name; if (U.refreshTitle) U.refreshTitle(); }
              }
              SPL.step('MPC: nombre cambiado: ' + (r.moved.join(' · ') || 'sin cambios'));
              SPL.toast(r.moved.length ? 'Ahora se llama «' + r.name + '»' + (ext === '.mldp' ? ' (con sus carpetas de muestras y loops)' : ' (con su carpeta de muestras)') : 'Ya se llamaba así', 'ok');
              setHead(); show(path);
            } catch (err) { rn.disabled = b.disabled = false; SPL.fail(err, 'cambiar el nombre de un proyecto de la MPC'); head.textContent = err.message || String(err); }
          };
          ln.appendChild(b); ln.appendChild(rn); return ln;
        }
        xpj.sort(function (a, b) { return String(a.name).localeCompare(b.name); }).forEach(function (x) {
          var b = el('button', 'mpc-row xpj', '🥁 ' + x.name.replace(/\.xpj$/i, ''));
          b.title = 'Abrir este proyecto de la MPC en la app';
          b.onclick = async function () {
            if (!U.confirmDiscard()) return;
            b.disabled = true;
            try {
              var P = await V.openXpj(src, path, x.name, function (t) { U.status(t); head.textContent = t; });
              m.close(); await U.loadProject(P);
              U.status('Abierto de la MPC: ' + P.name + ' (' + P.pads.length + ' pads, ' + P.patterns.length + ' secuencias)');
            } catch (err) { b.disabled = false; SPL.fail(err, 'abrir un proyecto de la MPC'); head.textContent = err.message || String(err); }
          };
          list.appendChild(lineWith(b, x.name));
        });
        mldp.forEach(function (x) {
          var b = el('button', 'mpc-row mldp', '🎛 ' + x.name.replace(/\.mldp$/i, '') + ' · Melodee');
          b.title = 'Abrir este proyecto de Melodee en la app';
          b.onclick = async function () {
            if (!U.confirmDiscard()) return;
            b.disabled = true;
            try {
              var P = await V.openMldp(src, path, x.name, function (t) { U.status(t); head.textContent = t; });
              m.close(); await U.loadProject(P);
              U.status('Abierto de la MPC (Melodee): ' + P.name + ' (' + P.pads.length + ' pads, ' + P.patterns.length + ' patrones)');
            } catch (err) { b.disabled = false; SPL.fail(err, 'abrir un proyecto de Melodee'); head.textContent = err.message || String(err); }
          };
          list.appendChild(lineWith(b, x.name));
        });
        if (!dirs.length && !xpj.length && !mldp.length) list.appendChild(el('p', 'note', 'No hay proyectos en esta carpeta.'));
      }
      show(cur);
    });
  };

  /* «Enviar el proyecto a la MPC Sample»: a MPC-Sample/Projects por Melodee o a la tarjeta en SD Card Access */
  V.sendDialog = function (U) {
    var P = SPL.state && SPL.state.P; if (!P) return;
    var w = el('div', 'mpc-dev'), head = el('p', 'note', 'Buscando la MPC…'), body = el('div');
    w.appendChild(head); w.appendChild(body);
    var m = U.modal('Enviar a la MPC Sample', w, [{ label: 'Cerrar' }]);
    V.find().then(function (srcs) {
      if (!srcs.length) {
        head.hidden = true; howTo(body, U, m);
        body.appendChild(el('p', 'note', 'También puedes usar ☰ › Exportar › «Exportar como proyecto de la MPC Sample (.zip)» y copiar la carpeta del zip a MPC-Sample/Projects de la tarjeta.'));
        return;
      }
      var src = srcs[0];
      head.textContent = 'Se guarda como un proyecto nuevo en MPC-Sample/Projects (nunca sustituye otro).';
      if (srcs.length > 1) body.appendChild(sourceTabs(srcs, function (s) { src = s; }));
      else body.appendChild(el('p', null, 'Destino: ' + src.label));
      var go = el('button', 'big primary', '⬆ Enviar «' + P.name + '»'), out = el('div');
      body.appendChild(go); body.appendChild(out);
      go.onclick = async function () {
        go.disabled = true; out.innerHTML = '';
        try {
          var r = await V.sendProject(src, P, function (i, n, f) { head.textContent = 'Enviando ' + i + ' de ' + n + (f ? ' · ' + f : ''); });
          head.textContent = 'Enviado: «' + r.name + '» (' + r.pads + ' pads, ' + r.sequences + ' secuencias). En la MPC: Project › Load.' + (src.kind === 'card' ? ' Expulsa el disco antes de salir de SD Card Access (B1).' : '');
          r.warnings.forEach(function (t) { out.appendChild(el('p', 'note', '• ' + t)); });
          SPL.step('Enviado a la MPC (' + src.kind + '): ' + r.name);
        } catch (err) { go.disabled = false; head.textContent = (err && err.message) || String(err); SPL.fail(err, 'enviar el proyecto a la MPC'); }
      };
    });
  };
})();
