/* MPC-Head — proyectos de la Akai MPC Sample (.xpj) → modelo de la app (el mismo de SP Live Head).
 *
 * Formato (ellic-core de Melodee, MIT: src/melodee/shell/mpc_project.cpp, y la plantilla de un proyecto real que usa la
 * SampledHead App): el .xpj es gzip (a veces varios miembros seguidos) de 5 líneas de cabecera («ACVS», versión,
 * «SerialisableProjectData», «json», plataforma) y un JSON cuyo «data» tiene:
 *   tracks[]  · cada pista: name, program{type (0 batería, 1 keygroup, 6 audio, 8 submix, 9 salidas), mixable, padNoteMap.noteForPad
 *               {valueN: nota del pad N}, drum.instruments[128] (un instrumento por pad, sus capas en layersv[])}
 *   sequences[] · {key: n.º de secuencia 0–127, value: {name, bpm, lengthBars | lengthPulses, timeSignatureTrack, trackClipMaps:
 *               [[{key: nombre de la pista, value: {eventList: {events: [{type: 3 = nota, time (960 por negra), note: {note,
 *               velocity 0–1, length}}]}}}]]}}
 *   masterTempoEnabled, masterTempo, currentSequence.
 * Las muestras están en «<nombre>_[ProjectData]/» al lado del .xpj.
 *
 * En la app: cada pista de batería ocupa tantos bancos A–J como bancos A–H de la MPC use (pads con muestra o con notas).
 * Con una sola pista los bancos se llaman igual que en la MPC; con varias, «KIT 2 · A»… (P.bankLabels). Cada secuencia n es el
 * patrón de la casilla n (secuencia 1 = A01, 17 = B01) con su tempo. P.mpc guarda de dónde sale cada cosa (para volver a escribir).
 */
(function () {
  'use strict';
  var SPL = window.SPL, M = SPL.model;
  var X = SPL.mpc = {};
  var PPQ = 960, NOTE = 3;
  var MPC_BANKS = 'ABCDEFGH';

  function num(o, k, d) { var v = o ? o[k] : undefined; if (v === undefined || v === null || v === '') return d; var n = Number(v); return isFinite(n) ? n : d; }
  function flag(o, k, d) { var v = o ? o[k] : undefined; return v === undefined || v === null ? d : !!v; }
  function val0(o, d) { return num(o, 'value0', d); }

  /* ---------- el archivo ---------- */
  async function gunzipOne(u8) {
    var s = new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'));
    return new Uint8Array(await new Response(s).arrayBuffer());
  }
  /* Uno o varios miembros gzip seguidos (los kits y demos de fábrica: la cabecera en uno y el JSON en otro); o texto sin comprimir */
  X.fileText = async function (u8) {
    if (!(u8[0] === 0x1f && u8[1] === 0x8b)) return new TextDecoder('utf-8').decode(u8);
    var parts = [], start = 0, guard = 0;
    while (start + 18 <= u8.length && guard++ < 16) {
      var next = 0;
      for (var k = start + 18; k + 2 < u8.length; k++) if (u8[k] === 0x1f && u8[k + 1] === 0x8b && u8[k + 2] === 8) {
        // un miembro acaba con su tamaño (4 bytes): solo es un corte si el siguiente empieza justo después
        try { await gunzipOne(u8.subarray(start, k)); next = k; break; } catch (e) { }
      }
      var member = await gunzipOne(next ? u8.subarray(start, next) : u8.subarray(start));
      parts.push(member);
      if (!next) break;
      start = next;
    }
    var n = 0; parts.forEach(function (p) { n += p.length; });
    var all = new Uint8Array(n), o = 0; parts.forEach(function (p) { all.set(p, o); o += p.length; });
    return new TextDecoder('utf-8').decode(all);
  };
  X.readDoc = async function (u8) {
    var text = await X.fileText(u8), lines = [], at = 0;
    for (var i = 0; i < 5; i++) { var e = text.indexOf('\n', at); if (e < 0) throw new Error('No es un proyecto de la MPC (.xpj): falta la cabecera'); lines.push(text.slice(at, e).replace(/\r$/, '')); at = e + 1; }
    if (lines[0] !== 'ACVS' || lines[2].indexOf('Serialisable') !== 0 || lines[3] !== 'json') throw new Error('No es un proyecto de la MPC (.xpj): cabecera «' + lines[0] + ' · ' + lines[2] + '»');
    var j = JSON.parse(text.slice(at));
    if (!j || !j.data) throw new Error('El proyecto de la MPC no tiene datos');
    return { head: lines, data: j.data, json: j };
  };
  X.isMelodee = function (u8) { return u8 && u8.length > 8 && String.fromCharCode.apply(null, u8.subarray(0, 8)) === 'MELODEE1'; };

  /* ---------- fuentes: zip, carpeta, archivos sueltos, la MPC (Melodee) ----------
     src = { name, xpj: Uint8Array, getSample: async (rutaEnProjectData) → Uint8Array | null, where } */
  function base(p) { return String(p || '').replace(/\\/g, '/').split('/').pop(); }
  function lower(p) { return String(p || '').toLowerCase(); }
  X.sourceFromZip = function (zip) {
    var names = Object.keys(zip.files).filter(function (n) { return !zip.files[n].dir; });
    var xpjs = names.filter(function (n) { return /\.xpj$/i.test(n) && !/\/\._/.test('/' + n); });
    if (!xpjs.length) {
      if (names.some(function (n) { return /\.mldp$/i.test(n); })) return { melodee: names.filter(function (n) { return /\.mldp$/i.test(n); })[0] };
      return null;
    }
    var xp = xpjs.sort(function (a, b) { return a.split('/').length - b.split('/').length; })[0];
    var stem = base(xp).replace(/\.xpj$/i, ''), dir = xp.slice(0, xp.length - base(xp).length);
    var dataDir = lower(dir + stem + '_[ProjectData]/');
    var byPath = {}, byName = {};
    names.forEach(function (n) { var l = lower(n); if (l.indexOf(dataDir) === 0) byPath[l.slice(dataDir.length)] = n; if (!byName[lower(base(n))]) byName[lower(base(n))] = n; });
    return {
      name: stem, where: 'zip',
      xpj: function () { return zip.file(xp).async('uint8array'); },
      getSample: async function (p) {
        var k = byPath[lower(String(p).replace(/\\/g, '/'))] || byPath[lower(base(p))] || byName[lower(base(p))];
        return k ? await zip.file(k).async('uint8array') : null;
      }
    };
  };
  X.sourceFromFiles = function (items) {
    items = Array.prototype.slice.call(items);
    var path = function (f) { return f.webkitRelativePath || f._path || f.name || ''; };
    var xpjs = items.filter(function (f) { return /\.xpj$/i.test(f.name || ''); });
    if (!xpjs.length) {
      var ml = items.filter(function (f) { return /\.mldp$/i.test(f.name || ''); })[0];
      return ml ? { melodee: ml.name } : null;
    }
    var xf = xpjs.sort(function (a, b) { return path(a).split('/').length - path(b).split('/').length; })[0];
    var stem = xf.name.replace(/\.xpj$/i, ''), byName = {}, inData = {};
    items.forEach(function (f) {
      var p = lower(path(f)), b = lower(f.name || base(p));
      if (p.indexOf(lower(stem + '_[projectdata]/')) >= 0) inData[b] = f;
      if (!byName[b]) byName[b] = f;
    });
    return {
      name: stem, where: 'carpeta',
      xpj: async function () { return new Uint8Array(await xf.arrayBuffer()); },
      getSample: async function (p) { var f = inData[lower(base(p))] || byName[lower(base(p))]; return f ? new Uint8Array(await f.arrayBuffer()) : null; }
    };
  };

  /* ---------- nivel, tono y envolvente de la MPC ---------- */
  // volumen de la MPC (0–1; dB = 40·log10 v + 6; 0,7079 = 0 dB) → nivel de la MPC 0–127 (100 = 0 dB), como Melodee
  X.levelOfVolume = function (v) {
    if (!(v > 0)) return 0;
    var db = 40 * Math.log10(v) + 6;
    if (db >= 0) return Math.max(100, Math.min(127, Math.round(100 + db / 6 * 27)));
    return Math.max(1, Math.min(100, Math.round(100 * Math.pow(10, db / 37))));
  };
  X.volumeOfLevel = function (lv) {
    if (!lv) return 0;
    var db = lv >= 100 ? (lv - 100) / 27 * 6 : 37 * Math.log10(lv / 100);
    return Math.pow(10, (db - 6) / 40);
  };

  function soundingLayer(inst) {
    var L = inst && inst.layersv;
    if (L) for (var i = 0; i < L.length; i++) { var l = L[i]; if (flag(l, 'active', true) && l.sampleFile && !/[\/\\]$/.test(String(l.sampleFile))) return { layer: l, index: i }; }
    return null;
  }
  function clipOf(seq, trackName) {
    var maps = seq && seq.trackClipMaps;
    if (maps) for (var i = 0; i < maps.length; i++) {
      var arr = maps[i]; if (!Array.isArray(arr)) arr = [arr];
      for (var j = 0; j < arr.length; j++) if (arr[j] && String(arr[j].key) === String(trackName)) return arr[j].value;
    }
    return null;
  }
  function noteEvents(clip) {
    var ev = clip && clip.eventList && clip.eventList.events, out = [];
    if (!ev) return out;
    ev.forEach(function (e) {
      if (num(e, 'type', -1) !== NOTE || flag(e, 'muted', false)) return;
      var n = e.note || {}, key = num(n, 'note', -1);
      if (key < 0 || key > 127) return;
      out.push({ time: Math.max(0, num(e, 'time', 0)), key: key, vel: Math.max(1, Math.min(127, Math.round(num(n, 'velocity', 1) * 127))), len: Math.max(1, num(n, 'length', 240)) });
    });
    return out;
  }
  function seqLength(seq) {
    var ts = seq.timeSignatureTrack && seq.timeSignatureTrack.timeSignatures && seq.timeSignatureTrack.timeSignatures[0];
    var bpb = ts ? num(ts, 'beatsPerBar', 4) : 4, bl = ts ? num(ts, 'beatLength', PPQ) : PPQ;
    var pulses = num(seq, 'lengthPulses', 0);
    if (!pulses) pulses = num(seq, 'lengthBars', 2) * bpb * bl;
    var den = Math.round(4 * PPQ / bl); if ([2, 4, 8, 16].indexOf(den) < 0) den = 4;
    return { pulses: Math.max(PPQ / 4, pulses), tsNum: Math.max(1, Math.min(16, Math.round(bpb))), tsDen: den };
  }

  /* WAV de la tarjeta → pad (se decodifica a su frecuencia y se guarda en WAV de 16 bits) */
  async function setSample(pad, bytes, name) {
    var ab = await M.decode(bytes);
    M.setPadAudio(pad, ab, name);
  }

  /* ---------- el proyecto ---------- */
  X.decode = async function (src, opts) {
    opts = opts || {};
    if (src.melodee) throw new Error('Es un proyecto de Melodee (.mldp): MPC-Head aún no lee este formato. Manda uno de prueba para añadirlo; mientras tanto, en Melodee guárdalo también como proyecto de MPC (.xpj) si puedes, o abre el .xpj original.');
    SPL.step('MPC: leyendo ' + (src.name || 'proyecto') + '.xpj');
    var doc = await X.readDoc(await src.xpj()), d = doc.data;
    var tracks = d.tracks || [];
    var P = { v: 2, name: opts.name || src.name || 'Proyecto de la MPC', origin: 'MPC Sample', pads: [], padById: {}, patterns: [], tracks: [], warnings: [] };
    P.mpc = { version: doc.head[1], file: (src.name || '') + '.xpj', banks: {}, pads: {}, tracks: [] };

    // secuencias por número
    var seqs = [];
    (d.sequences || []).forEach(function (s, at) { var k = num(s, 'key', -1); if (k >= 0 && k < 160 && s.value) seqs.push({ n: k, v: s.value, at: at }); });
    seqs.sort(function (a, b) { return a.n - b.n; });

    // pistas de batería (y keygroup) con algo dentro
    var kits = [], audioTracks = 0, other = 0;
    tracks.forEach(function (t, ti) {
      var prog = t.program || {}, type = num(prog, 'type', 0), insts = prog.drum && prog.drum.instruments;
      if (type === 6) { if (seqs.some(function (s) { var c = clipOf(s.v, t.name); return c && c.eventList && (c.eventList.events || []).some(function (e) { return num(e, 'type', -1) === 4; }); })) audioTracks++; return; }
      if (!insts || !insts.length) return;                    // submixes y salidas
      var notes = seqs.some(function (s) { return noteEvents(clipOf(s.v, t.name)).length; });
      var sounds = insts.some(function (x) { return !!soundingLayer(x); });
      if (!notes && !sounds) return;
      kits.push({ t: t, ti: ti, type: type, insts: insts, prog: prog });
    });
    if (audioTracks) P.warnings.push(audioTracks + ' pista(s) de audio de la MPC no se han cargado (la app trabaja con pads).');
    if (!kits.length) P.warnings.push('El proyecto no tiene pistas de batería con sonidos o notas.');

    // bancos: cada pista ocupa los bancos de la MPC que usa; una sola pista = los mismos nombres
    var next = 0, many = kits.filter(function (k) { return k.type !== 1; }).length > 1;
    var appBank = {};                // 'ti:mpcBank' → letra de la app
    var lost = 0;
    kits.forEach(function (K, kn) {
      var noteOfPad = [], padOfNote = {};
      var nfp = K.prog.padNoteMap && K.prog.padNoteMap.noteForPad;
      for (var p = 127; p >= 0; p--) { var nt = nfp && nfp['value' + p] !== undefined ? num(nfp, 'value' + p, 36 + p) : 36 + p; noteOfPad[p] = nt; if (nt >= 0 && nt < 128) padOfNote[nt] = p; }
      K.padOfNote = padOfNote; K.noteOfPad = noteOfPad;
      if (K.type === 1) return;      // keygroup: más abajo, como pad cromático
      var used = {};
      K.insts.forEach(function (x, p) { if (p < 128 && soundingLayer(x)) used[p >> 4] = 1; });
      seqs.forEach(function (s) { noteEvents(clipOf(s.v, K.t.name)).forEach(function (e) { var p = padOfNote[e.key]; if (p != null) used[p >> 4] = 1; }); });
      Object.keys(used).map(Number).sort(function (a, b) { return a - b; }).forEach(function (mb) {
        var letter;
        if (!many) letter = M.BANKS[mb];
        else letter = next < M.BANKS.length ? M.BANKS[next] : null;
        next++;
        if (!letter) { lost++; return; }
        appBank[K.ti + ':' + mb] = letter;
        P.mpc.banks[letter] = { track: K.ti, bank: mb };
        if (many) (P.bankLabels = P.bankLabels || {})[letter] = (K.t.name || ('Pista ' + (kn + 1))) + ' · ' + MPC_BANKS[mb];
      });
    });
    if (lost) P.warnings.push(lost + ' banco(s) de la MPC no caben en los 10 bancos de la app y no se han cargado.');

    // pads
    var missing = [], decodeErr = [];
    for (var kn = 0; kn < kits.length; kn++) {
      var K = kits[kn], name = K.t.name;
      P.mpc.tracks.push({ json: K.ti, name: name, type: K.type });
      if (K.type === 1) {             // keygroup: su primer instrumento con muestra, como pad cromático en un banco libre
        var first = null; for (var q = 0; q < K.insts.length && !first; q++) if (soundingLayer(K.insts[q])) first = q;
        if (first == null) continue;
        var freeB = M.BANKS.filter(function (b) { return !P.mpc.banks[b]; })[0];
        if (!freeB) { lost++; continue; }
        P.mpc.banks[freeB] = { track: K.ti, keygroup: true }; (P.bankLabels = P.bankLabels || {})[freeB] = name + ' (keygroup)';
        K.kgPad = freeB + '01';
        await readPad(P, K, first, freeB + '01', src, missing, decodeErr);
        if (P.padById[K.kgPad]) { P.padById[K.kgPad].chromatic = true; P.padById[K.kgPad].gate = true; }
        continue;
      }
      for (var pi = 0; pi < Math.min(128, K.insts.length); pi++) {
        if (!soundingLayer(K.insts[pi])) continue;
        var L = appBank[K.ti + ':' + (pi >> 4)]; if (!L) continue;
        await readPad(P, K, pi, M.padLabel(L, pi & 15), src, missing, decodeErr);
      }
    }
    if (missing.length) P.warnings.push('Faltan ' + missing.length + ' muestra(s) en la carpeta «' + (src.name || '') + '_[ProjectData]»: ' + missing.slice(0, 8).join(', ') + (missing.length > 8 ? '…' : '') + '. Abre la carpeta del proyecto entera o su zip (el .xpj y su carpeta [ProjectData]).');
    if (decodeErr.length) P.warnings.push('No se pudieron leer: ' + decodeErr.join(', '));

    // secuencias → patrones
    var master = flag(d, 'masterTempoEnabled', false), mt = num(d, 'masterTempo', 120);
    var orphan = 0;
    seqs.forEach(function (s) {
      if (s.n >= M.BANKS.length * 16) return;
      var len = seqLength(s.v), id = M.padLabel(M.BANKS[s.n >> 4], s.n & 15);
      var pat = { id: id, bpm: Math.round(SPL.clamp(num(s.v, 'bpm', mt), 20, 300) * 100) / 100, tsNum: len.tsNum, tsDen: len.tsDen, beats: len.pulses / PPQ, clips: {} };
      if (s.v.name && !/^Sequence \d+$/i.test(s.v.name)) pat.name = String(s.v.name).slice(0, 32);
      pat.mpc = { at: s.at, n: s.n };
      kits.forEach(function (K) {
        noteEvents(clipOf(s.v, K.t.name)).forEach(function (e) {
          var t = (e.time % len.pulses) / PPQ, dd = e.len / PPQ;
          if (K.type === 1) {
            if (!K.kgPad || !P.padById[K.kgPad]) { orphan++; return; }
            var root = K.kgRoot != null ? K.kgRoot : 60;
            (pat.clips[K.kgPad] = pat.clips[K.kgPad] || []).push({ t: t, d: dd, v: e.vel, k: SPL.clamp(60 + e.key - root, 0, 127) });
            return;
          }
          var p = K.padOfNote[e.key]; if (p == null) { orphan++; return; }
          var L = appBank[K.ti + ':' + (p >> 4)]; if (!L) { orphan++; return; }
          var pad = P.padById[M.padLabel(L, p & 15)];
          if (pad && pad.chromatic) { (pat.clips[pad.id] = pat.clips[pad.id] || []).push({ t: t, d: dd, v: e.vel, k: 60 }); return; }
          (pat.clips[L] = pat.clips[L] || []).push({ t: t, d: dd, v: e.vel, k: M.padNote(p & 15) });
        });
      });
      Object.keys(pat.clips).forEach(function (k) { pat.clips[k].sort(function (a, b) { return a.t - b.t || a.k - b.k; }); });
      P.patterns.push(pat);
    });
    if (orphan) P.warnings.push(orphan + ' nota(s) de pads que no se han cargado se han quitado.');
    P.patterns.sort(function (a, b) { return M.cmpId(a.id, b.id); });
    P.tempo = { banks: [mt, mt, mt, mt, mt, mt, mt, mt, mt, mt], project: Math.round(mt * 100) / 100, sel: master ? 'project' : 'bank', pats: {} };
    P.patterns.forEach(function (pt) { P.tempo.pats[pt.id] = pt.bpm; if (master) pt.bpm = P.tempo.project; });
    if (!P.patterns.length) { M.newPattern(P, 'A01', { bpm: mt, tsNum: 4, tsDen: 4 }); P.warnings.push('El proyecto no tiene secuencias: se ha creado A01 vacía.'); }
    var cur = num(d, 'currentSequence', 0);
    P.mpc.current = M.padLabel(M.BANKS[Math.min(9, cur >> 4)], cur & 15);
    M.tracks(P);
    SPL.step('MPC: ' + kits.length + ' pista(s), ' + P.pads.length + ' pad(s), ' + P.patterns.length + ' secuencia(s)');
    return P;
  };

  async function readPad(P, K, pi, id, src, missing, decodeErr) {
    var inst = K.insts[pi], sl = soundingLayer(inst), layer = sl.layer, slice = layer.sliceInfo || {};
    var syn = inst.synthSection || {}, amp = syn.ampEnvelope || {}, mix = inst.mixable || {};
    var file = String(layer.sampleFile || '').replace(/\\/g, '/');
    var bytes = null;
    try { bytes = await src.getSample(file.replace(/^\.\.\//, '')); } catch (e) { bytes = null; }
    var nm = String(layer.sampleName || base(file).replace(/\.[^.]+$/, '') || id);
    if (!bytes) { missing.push(base(file)); return; }
    var pad = M.newPad(P, id);
    try { await setSample(pad, bytes, nm); }
    catch (e) { decodeErr.push(base(file) + ' (' + (e.message || e) + ')'); M.removePad(P, id); return; }
    var fr = pad.frames;
    var s = Math.round(num(slice, 'Start', 0)), e = Math.round(num(slice, 'End', 0)), ls = Math.round(num(slice, 'LoopStart', 0));
    pad.start = SPL.clamp(s, 0, Math.max(0, fr - 1));
    pad.end = e > pad.start ? Math.min(fr, e + (e < fr ? 1 : 0)) : fr;           // End de la MPC = último fotograma que suena
    pad.loopTop = SPL.clamp(ls, pad.start, Math.max(pad.start, pad.end - 1));
    var noteOn = num(inst, 'triggerMode', 1) === 2 || !flag(amp.OneShot, 'value0', true);
    var loopMode = flag(layer, 'layerLoopModeOverridesSliceLoopMode', true) ? num(layer, 'loopMode', 0) : num(slice, 'LoopMode', 0);
    pad.gate = noteOn; pad.loop = loopMode !== 0;
    pad.reverse = num(layer, 'direction', 0) === 1;
    pad.level = X.levelOfVolume(num(mix, 'volume', 0.7079));
    pad.pan = SPL.clamp(Math.round((num(mix, 'pan', 0.5) - 0.5) * 100), -50, 50);
    pad.pitch = SPL.clamp(num(inst, 'coarseTune', 0) + num(layer, 'coarseTune', 0), -48, 48);
    pad.fine = SPL.clamp(num(inst, 'fineTune', 0) + num(layer, 'fineTune', 0), -99, 99);
    pad.mute = SPL.clamp(num(inst, 'whichMuteGroup', 0), 0, 16);
    // envolvente de la MPC (0–1): ATTACK y RELEASE a la escala de la app (127 = 3 s, aproximado); DECAY y SUSTAIN se guardan
    var A = val0(amp.Attack, 0), D = val0(amp.Decay, 0), Sus = val0(amp.Sustain, 1), R = val0(amp.Release, 0);
    pad.attack = SPL.clamp(Math.round(A * 127), 0, 127); pad.release = SPL.clamp(Math.round(R * 127), 0, 127); pad.hold = 100;
    pad.mpcEnv = { attack: A, decay: D, sustain: Sus, release: R, decayFromEnd: flag(amp.DecayFromEnd, 'value0', true) };
    pad.mpc = { track: K.ti, inst: pi, layer: sl.index, file: file };
    pad.vinyl = true;
    if (K.type === 1) K.kgRoot = num(layer, 'rootNote', 61) - 1;
  }

  /* Importador de la máquina para la interfaz común (ui.js) */
  SPL.machineIO = {
    single: /\.xpj$/i,
    fromZip: async function (zip, name) {
      var src = X.sourceFromZip(zip); if (!src) return null;
      SPL.step('Proyecto de la MPC Sample');
      return await X.decode(src, { name: src.name || String(name || '').replace(/\.zip$/i, '') });
    },
    fromFiles: async function (items, name) {
      var src = X.sourceFromFiles(items);
      if (!src) throw new Error('No encuentro el proyecto de la MPC (.xpj) en lo que has elegido: abre la carpeta que contiene el .xpj y su carpeta «…_[ProjectData]», o su .zip.');
      return await X.decode(src, { name: src.name });
    }
  };
})();
