"""MPC-Head · abrir proyectos de la MPC Sample (.xpj) y exportarlos.
Proyectos de prueba de tests/make_xpj.py (plantilla de un proyecto real de la MPC Sample + pistas, pads y secuencias con los
campos que lee Melodee). Comprueba: zip, carpeta, .xpj suelto, gzip de varios miembros (Master Tempo), la MPC por USB-C con
Melodee (simulada), los pads (bancos, modos, tono, nivel, envolvente), las secuencias (tempo, compás, notas), la rejilla con el
pad 1 abajo, el editor, el tempo por secuencia, el .mpchead, Ableton Live 12 (validador) y MIDI."""
import os, io, re, gzip, base64, zipfile, tempfile, subprocess, json, glob
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "index.html"))
OUT = "/tmp/mpc_test"
VALID = "/home/claude/scripts/als_validate.py"
subprocess.run(["python3", os.path.join(HERE, "make_xpj.py")], check=True, capture_output=True)
fails = []
def check(c, m): print(("  OK   " if c else "  FALLA ") + m); (None if c else fails.append(m))

def blob(pg, expr):
    b64 = pg.evaluate("""async () => { const r = await (%s); const b = r.blob || r; const a = new Uint8Array(await b.arrayBuffer());
      let s = ''; for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode.apply(null, a.subarray(i, i + 0x8000)); return btoa(s); }""" % expr)
    return base64.b64decode(b64)
SUMMARY = """(() => { const P = SPL.state.P; return {
  name: P.name, origin: P.origin, labels: P.bankLabels || null, warnings: P.warnings,
  pads: Object.fromEntries(P.pads.map(p => [p.id, { name: p.name, frames: p.frames, sr: p.sr, ch: p.ch, start: p.start, end: p.end, loopTop: p.loopTop,
     gate: p.gate, loop: p.loop, reverse: p.reverse, level: p.level, pan: p.pan, pitch: p.pitch, fine: p.fine, mute: p.mute, attack: p.attack, release: p.release, chromatic: !!p.chromatic }])),
  pats: P.patterns.map(q => ({ id: q.id, name: q.name || '', bpm: q.bpm, ts: q.tsNum + '/' + q.tsDen, beats: q.beats,
     clips: Object.fromEntries(Object.keys(q.clips).map(k => [k, q.clips[k].map(n => [Math.round(n.t * 1000) / 1000, Math.round(n.d * 1000) / 1000, n.v, n.k])])) })),
  tempo: P.tempo }; })()"""

def expect_demo(S, tag):
    p = S["pads"]
    check(sorted(p) == ["A01", "A02", "A05", "B03", "C01"], tag + ": pads A01 A02 A05 B03 C01: %s" % sorted(p))
    check(S["labels"] == {"A": "KIT · A", "B": "KIT · B", "C": "Bajos · A"}, tag + ": bancos con nombre de pista: %s" % S["labels"])
    a1, a2, a5, b3, c1 = p["A01"], p["A02"], p["A05"], p["B03"], p["C01"]
    check(a1["name"] == "kick" and a1["frames"] == 8000 and a1["sr"] == 44100 and a1["start"] == 0 and a1["end"] == 8000, tag + ": A01 bombo entero (End = último fotograma)")
    check(not a1["gate"] and not a1["loop"] and a1["level"] == 100 and a1["pan"] == 0, tag + ": A01 ONE SHOT, nivel 100 (0 dB), centro")
    check(a2["gate"] and a2["attack"] == 32 and a2["release"] == 64, tag + ": A02 NOTE ON, ataque 0,25 → 32, release 0,5 → 64")
    check(a5["reverse"] and a5["sr"] == 48000 and a5["ch"] == 2 and a5["start"] == 100 and a5["end"] == 4000, tag + ": A05 24 bit estéreo 48 kHz, al revés, 100–4000")
    check(b3["loop"] and b3["loopTop"] == 5000 and b3["pitch"] == -5 and b3["fine"] == 20 and b3["mute"] == 3 and b3["level"] == 127 and b3["pan"] == 25,
          tag + ": B03 loop desde 5000, −5 +20 c, grupo 3, +6 dB (127), pan R25: %s" % {k: b3[k] for k in ("loop", "loopTop", "pitch", "fine", "mute", "level", "pan")})
    check(c1["name"] == "bass" and c1["gate"], tag + ": C01 (Bajos · A) bajo en NOTE ON")
    pats = {q["id"]: q for q in S["pats"]}
    check(sorted(pats) == ["A01", "B01"], tag + ": secuencias 1 y 17 → A01 y B01")
    i, s17 = pats["A01"], pats["B01"]
    check(i["name"] == "Intro" and i["bpm"] == 92 and i["ts"] == "4/4" and i["beats"] == 8, tag + ": A01 «Intro» 92 BPM, 4/4, 2 compases")
    check(s17["bpm"] == 120 and s17["ts"] == "3/4" and s17["beats"] == 3 and s17["name"] == "", tag + ": B01 120 BPM, 3/4, 1 compás (nombre por defecto vacío)")
    check(i["clips"].get("A") == [[0, 0.25, 127, 36], [0.5, 0.125, 76, 40], [1, 0.25, 64, 37], [2, 0.25, 127, 36], [3, 0.25, 95, 37]],
          tag + ": A01 banco A: notas, velocidades y duraciones (nota silenciada fuera): %s" % i["clips"].get("A"))
    check(i["clips"].get("B") == [[0, 4, 127, 38]], tag + ": A01 banco B: B03 (nota 54) 4 negras: %s" % i["clips"].get("B"))
    check(i["clips"].get("C") == [[0, 1.875, 114, 36], [5, 1, 114, 36]], tag + ": A01 Bajos: %s" % i["clips"].get("C"))
    check(s17["clips"].get("A") == [[0, 0.25, 127, 36], [1, 0.25, 127, 37], [2, 0.25, 38, 37]], tag + ": B01: %s" % s17["clips"].get("A"))
    check(S["tempo"]["sel"] == "bank" and S["tempo"]["pats"] == {"A01": 92, "B01": 120}, tag + ": cada secuencia con su tempo")

with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto("file://" + ROOT)
    check(pg.evaluate("SPL.app") == "MPC-Head" and pg.title() == "MPC-Head", "la app es MPC-Head")

    print("== zip ==")
    pg.set_input_files("#file", OUT + "/demo.zip"); pg.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    S = pg.evaluate(SUMMARY); expect_demo(S, "zip")
    check(S["origin"] == "MPC Sample" and S["name"] == "demo", "origen y nombre")

    print("== rejilla, editor y tempo ==")
    order = pg.evaluate("[...document.querySelectorAll('#pad-grid .pad .pn')].map(e => e.textContent).join(' ')")
    check(order == "13 14 15 16 9 10 11 12 5 6 7 8 1 2 3 4", "pad 1 abajo a la izquierda, como en la MPC: " + order)
    pg.click("#pad-grid .pad[data-id='A02']")
    seg = pg.evaluate("[...document.querySelectorAll('.seg button')].map(b => b.textContent + (b.classList.contains('on') ? '*' : '')).join(' ')")
    check("NOTE ON*" in seg, "el editor dice NOTE ON (encendido en A02): " + seg)
    check(not pg.evaluate("!!document.querySelector('select.ed-bus') && !!document.querySelector('select.ed-bus').offsetParent"), "sin BUS FX (es de la SP)")
    mg = pg.evaluate("[...document.querySelectorAll('select')].map(s => s.options.length).filter(n => n === 17).length")
    check(mg >= 1, "MUTE GROUP con 16 grupos")
    lv = pg.evaluate("[...document.querySelectorAll('output')].map(o => o.textContent).filter(t => /dB/.test(t))")
    check(any("0,0 dB" in t for t in lv), "LEVEL en dB de la MPC: %s" % lv[:2])
    pg.evaluate("SPL.ui.selectPattern(SPL.model.patternById(SPL.state.P, 'B01'))")
    check(pg.input_value("#bpm") == "120" and pg.evaluate("document.getElementById('bpm-scope').textContent") == "B01", "el tempo enseña el de la secuencia B01 (120)")
    pg.fill("#bpm", "100"); pg.dispatch_event("#bpm", "change")
    t = pg.evaluate("[SPL.state.P.patterns.map(p => p.id + ':' + p.bpm).join(' '), SPL.model.tempoOf(SPL.state.P, 'A01')]")
    check(t[0] == "A01:92 B01:100" and t[1] == 92, "cambiar el tempo de B01 no cambia A01: %s" % t)
    pg.select_option("#tempo-sel", "project")
    check(pg.evaluate("SPL.state.P.patterns.map(p => p.bpm).join(' ')") == "100 100", "Master Tempo: todas al del proyecto (100)")
    pg.select_option("#tempo-sel", "bank")
    check(pg.evaluate("SPL.state.P.patterns.map(p => p.bpm).join(' ')") == "92 100", "sin Master Tempo: cada una vuelve a la suya")

    print("== Ableton Live 12, MIDI, audio y .mpchead ==")
    raw = blob(pg, "SPL.live.exportZip(SPL.state.P, { buses: false })")
    d = tempfile.mkdtemp(); zipfile.ZipFile(io.BytesIO(raw)).extractall(d)
    als = glob.glob(d + "/**/*.als", recursive=True)[0]
    r = subprocess.run(["python3", "-I", VALID, als], capture_output=True, text=True)
    check(r.returncode == 0 and "RESULTADO: OK" in r.stdout, "el .als pasa el validador " + r.stdout.strip().split("\n")[-1])
    x = gzip.decompress(open(als, "rb").read()).decode()
    names = [re.search(r'<EffectiveName Value="([^"]*)"', b).group(1) for b in re.findall(r'<MidiTrack Id="\d+"[\s\S]*?</MidiTrack>', x)]
    check(names == ["Banco A", "Banco B", "Banco C"], "pistas de Live: %s" % names)
    rn = sorted(set(int(v) for v in re.findall(r'<ReceivingNote Value="(\d+)"', x)))
    check(rn == sorted({128 - 36, 128 - 37, 128 - 40, 128 - 38}), "Drum Rack: notas 36 (pad 1), 37, 40 (pad 5) y 38 (pad 3 de B): %s" % rn)
    wavs = [n for n in zipfile.ZipFile(io.BytesIO(raw)).namelist() if n.lower().endswith(".wav")]
    check(len(wavs) == 5, "5 muestras en el zip de Live")
    back = pg.evaluate("""async (b) => { const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)); const P = await SPL.live.importZip(u.buffer, 'x.zip');
       return P.patterns.map(q => q.id + ':' + Object.values(q.clips).reduce((a, l) => a + l.length, 0)).join(' '); }""", base64.b64encode(raw).decode())
    check(back == "A01:8 B01:3", "el zip de Live vuelve a la app con sus notas: " + back)
    mid = pg.evaluate("(() => { const P = SPL.state.P; const r = SPL.live.patternToMidi(P, SPL.model.patternById(P, 'A01')); return (r.bytes || r).length; })()")
    check(mid > 60, "MIDI de A01 (%d bytes)" % mid)
    sp = blob(pg, "SPL.model.saveZip(SPL.state.P)")
    rt = pg.evaluate("""async (b) => { const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)); const z = await JSZip.loadAsync(u); const Q = await SPL.model.fromZip(z);
       return [Q.pads.length, JSON.stringify(Q.bankLabels), Q.tempo.pats && Q.tempo.pats.B01, Q.patterns.map(p => p.bpm).join(' '), JSON.parse(await z.file('project.json').async('string')).app]; }""", base64.b64encode(sp).decode())
    check(rt[0] == 5 and "Bajos · A" in rt[1] and rt[2] == 100 and rt[3] == "92 100" and rt[4] == "MPC-Head", ".mpchead: pads, nombres de banco y tempos por secuencia: %s" % rt)
    au = pg.evaluate("(async () => { const ab = await SPL.audio.renderPattern(SPL.state.P, SPL.model.patternById(SPL.state.P, 'A01'), 1, 0); let m = 0; const c = ab.getChannelData(0); for (let i = 0; i < c.length; i++) m = Math.max(m, Math.abs(c[i])); return [ab.duration, m]; })()")
    check(au[0] >= 8 * 60 / 92 - 0.05 and au[1] > 0.05, "A01 suena: %.2f s, pico %.2f" % tuple(au))

    print("== carpeta, .xpj suelto y gzip de varios miembros ==")
    pg2 = ctx.new_page(); pg2.on("pageerror", lambda e: errs.append(str(e))); pg2.on("dialog", lambda d: d.accept()); pg2.goto("file://" + ROOT)
    pg2.set_input_files("#folder", OUT + "/demo"); pg2.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    expect_demo(pg2.evaluate(SUMMARY), "carpeta")
    pg3 = ctx.new_page(); pg3.on("pageerror", lambda e: errs.append(str(e))); pg3.on("dialog", lambda d: d.accept()); pg3.goto("file://" + ROOT)
    pg3.set_input_files("#file", OUT + "/demo_xpj_suelto.xpj"); pg3.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    S3 = pg3.evaluate(SUMMARY)
    check(len(S3["pads"]) == 0 and any("Faltan 5 muestra" in w for w in S3["warnings"]) and len(S3["pats"]) == 2, ".xpj suelto: secuencias sí, sin muestras y avisa")
    pg4 = ctx.new_page(); pg4.on("pageerror", lambda e: errs.append(str(e))); pg4.on("dialog", lambda d: d.accept()); pg4.goto("file://" + ROOT)
    pg4.set_input_files("#file", OUT + "/master.zip"); pg4.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    S4 = pg4.evaluate(SUMMARY)
    check(S4["tempo"]["sel"] == "project" and S4["tempo"]["project"] == 100 and [q["bpm"] for q in S4["pats"]] == [100, 100] and len(S4["pads"]) == 5,
          "gzip de dos miembros (como los de fábrica) y Master Tempo a 100: %s" % [q["bpm"] for q in S4["pats"]])

    print("== la MPC por USB-C (Melodee simulada) ==")
    files = {}
    for root, _, fs in os.walk(OUT + "/demo"):
        for f in fs:
            rel = os.path.relpath(os.path.join(root, f), OUT + "/demo")
            files["MPC-Sample/Projects/" + rel] = base64.b64encode(open(os.path.join(root, f), "rb").read()).decode()
    subprocess.run(["python3", os.path.join(HERE, "make_mldp.py")], check=True, capture_output=True)
    for root, _, fs in os.walk("/tmp/mld_test/card"):
        for f in fs:
            files[os.path.relpath(os.path.join(root, f), "/tmp/mld_test/card")] = base64.b64encode(open(os.path.join(root, f), "rb").read()).decode()
    pg5 = ctx.new_page(); pg5.on("pageerror", lambda e: errs.append(str(e))); pg5.on("dialog", lambda d: d.accept())
    pg5.add_init_script("""window.__mf = null; window.__gets = [];
      document.addEventListener('DOMContentLoaded', () => {
        const F = () => window.__mf || {};
        Object.assign(SH.melodee, {
          can: () => true,
          status: async () => ({ version: '0.12.0', card: true }),
          list: async (p) => { const pre = p ? p + '/' : '', out = {}; Object.keys(F()).forEach(k => { if (k.indexOf(pre) !== 0) return; const rest = k.slice(pre.length), i = rest.indexOf('/');
              if (i < 0) out[rest] = { name: rest, dir: false }; else out[rest.slice(0, i)] = { name: rest.slice(0, i), dir: true }; });
              return Object.values(out); },
          get: async (p) => { window.__gets.push(p); const b = F()[p]; if (!b) throw new Error('no está ' + p); return Uint8Array.from(atob(b), c => c.charCodeAt(0)); }
        });
      });""")
    pg5.goto("file://" + ROOT)
    pg5.evaluate("(f) => { window.__mf = f; }", files)
    pg5.click("#btn-usb2")
    pg5.wait_for_selector(".mpc-row.xpj", timeout=10000)
    head = pg5.evaluate("document.querySelector('.mpc-dev .note, .mpc-dev p').textContent")
    check("Melodee 0.12.0" in head, "ventana de la MPC: " + head)
    pg5.click(".mpc-row.xpj")
    pg5.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    S5 = pg5.evaluate(SUMMARY); expect_demo(S5, "MPC")
    gets = pg5.evaluate("window.__gets")
    check(gets[0] == "MPC-Sample/Projects/demo.xpj" and len(gets) == 6 and all("demo_[ProjectData]/" in g for g in gets[1:]), "bajó el .xpj y sus 5 muestras: %s" % gets)
    check(pg5.evaluate("!!SPL.state.P.fromDevice && SPL.state.P.fromDevice.file") == "demo.xpj", "el proyecto sabe que viene de la MPC")
    pg5.click("#btn-usb"); pg5.wait_for_selector(".mpc-dev .seg button", timeout=5000)
    pg5.click(".mpc-dev .seg button:nth-child(2)"); pg5.wait_for_selector(".mpc-row.mldp", timeout=5000)
    pg5.click(".mpc-row.mldp"); pg5.wait_for_function("SPL.state.P && SPL.state.P.name === 'Prueba Melodee'", timeout=60000)
    ml = pg5.evaluate("SPL.state.P.pads.length + ' pads · ' + SPL.state.P.patterns.length + ' patrones'")
    g2 = pg5.evaluate("window.__gets.slice(6)")
    check(ml == "7 pads · 2 patrones" and g2[0] == "Melodee/Projects/Prueba Melodee.mldp" and len(g2) == 5,
          "un .mldp de Melodee se abre (bajó el .mldp y sus 4 muestras por su ruta en la tarjeta): %s · %s" % (ml, g2[:2]))

    print("== firmware de Akai: la tarjeta en SD Card Access (programa de escritorio simulado) ==")
    import shutil
    card = "/tmp/mpc_card"; shutil.rmtree(card, ignore_errors=True); os.makedirs(card + "/MPC-Sample/Projects")
    shutil.copytree(OUT + "/demo", card + "/MPC-Sample/Projects", dirs_exist_ok=True)
    pg7 = ctx.new_page(); pg7.on("pageerror", lambda e: errs.append(str(e))); pg7.on("dialog", lambda d: d.accept())
    pg7.expose_function("__cardList", lambda rel: [{"name": n, "dir": os.path.isdir(os.path.join(card, rel, n))} for n in sorted(os.listdir(os.path.join(card, rel)))])
    pg7.expose_function("__cardRead", lambda rel: base64.b64encode(open(os.path.join(card, rel), "rb").read()).decode())
    def _w(rel, b64):
        p = os.path.join(card, rel)
        if os.path.exists(p): raise Exception("Ya existe")
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(base64.b64decode(b64)); return True
    pg7.expose_function("__cardWrite", _w)
    pg7.expose_function("__cardExists", lambda rel: os.path.exists(os.path.join(card, rel)))
    pg7.add_init_script("""window.shDesktop = { platform: 'mac', mpcCard: {
        find: async () => [{ root: '/Volumes/MPC', name: 'MPC', free: 1e9 }],
        list: (r, rel) => window.__cardList(rel || ''),
        read: async (r, rel) => Uint8Array.from(atob(await window.__cardRead(rel)), c => c.charCodeAt(0)),
        write: (r, rel, b) => { let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return window.__cardWrite(rel, btoa(s)); },
        exists: (r, rel) => window.__cardExists(rel) } };""")
    pg7.goto("file://" + ROOT)
    pg7.click("#btn-usb2"); pg7.wait_for_selector(".mpc-row.xpj", timeout=10000)
    check("SD Card Access" in pg7.evaluate("document.querySelector('.mpc-dev').textContent"), "la ventana encuentra la tarjeta en SD Card Access")
    pg7.click(".mpc-row.xpj"); pg7.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    expect_demo(pg7.evaluate(SUMMARY), "tarjeta")
    pg7.evaluate("SPL.dev.sendDialog(SPL.ui)"); pg7.wait_for_selector(".mpc-dev button.big", timeout=10000)
    pg7.click(".mpc-dev button.big"); pg7.wait_for_function("/Enviado/.test(document.querySelector('.mpc-dev').textContent)", timeout=60000)
    sent = sorted(os.listdir(card + "/MPC-Sample/Projects"))
    check("demo 2.xpj" in sent and "demo 2_[ProjectData]" in sent and len(os.listdir(card + "/MPC-Sample/Projects/demo 2_[ProjectData]")) == 5,
          "enviar a la tarjeta: proyecto nuevo «demo 2» (no sustituye «demo») con sus 5 muestras: %s" % sent)
    pg8 = ctx.new_page(); pg8.on("pageerror", lambda e: errs.append(str(e))); pg8.on("dialog", lambda d: d.accept()); pg8.goto("file://" + ROOT)
    pg8.set_input_files("#folder", card + "/MPC-Sample/Projects"); pg8.wait_for_function("SPL.state.P && SPL.state.pat", timeout=60000)
    S8 = pg8.evaluate(SUMMARY)
    check(sorted(S8["pads"]) == ["A01", "A02", "A05", "B03", "C01"] and [len(sum(q["clips"].values(), [])) for q in S8["pats"]] == [8, 3], "el proyecto enviado se abre igual")

    print("== navegador sin conexión directa ==")
    pg6 = ctx.new_page(); pg6.on("pageerror", lambda e: errs.append(str(e))); pg6.goto("file://" + ROOT)
    pg6.click("#btn-usb2"); pg6.wait_for_timeout(300)
    t6 = pg6.evaluate("document.querySelector('.mpc-dev').textContent")
    check("navegador" in t6 and "SD Card Access" in t6 and "Abrir carpeta del proyecto" in t6, "sin conexión explica SD Card Access, Melodee y abrir la carpeta")
    check(not errs, "sin errores de página %s" % errs[:3])
    br.close()
print("\nRESULTADO:", "TODO OK" if not fails else "%d FALLOS" % len(fails))
