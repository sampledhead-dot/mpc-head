"""26.12.51 · Proyectos de Melodee (.mldp) en MPC-Head y SP Live Head (petición del usuario, con su «Project 10»).
- El proyecto real del usuario (/tmp/mld/a.zip: «Project 10.mldp» + «Project 10 Samples/», 20 pads, 3 patrones): zip,
  carpeta y el .mldp suelto (sin muestras: avisa).
- Uno de prueba (tests/make_mldp.py): dos pistas de kit, banco E por KITX, pista MIDI (aviso), TPQN 96, tempo y compás por
  patrón, nota larga, nota silenciada, tono por nota (cromático), cortes de Chop (pads nuevos), loop de PAD4.
- La tarjeta en SD Card Access (simulada): «Melodee/Projects» lista el .mldp y lo abre con sus muestras.
- Después: Ableton Live (validador), proyecto de la MPC (.xpj) y de la SP-404MK2, que se vuelven a abrir."""
import os, io, re, gzip, json, base64, zipfile, tempfile, subprocess, glob, shutil
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
MPC = os.path.abspath(os.path.join(HERE, "..", "index.html"))
SP = os.path.abspath(os.path.join(HERE, "..", "..", "sp-live-head", "index.html"))
VALID = "/home/claude/scripts/als_validate.py"
REAL = "/tmp/mld/a.zip"
subprocess.run(["python3", os.path.join(HERE, "make_mldp.py")], check=True, capture_output=True)
SYN = "/tmp/mld_test/synth.zip"
fails = []
def fl(i):     # pad de la MPC ⇄ pad de la SP en el mismo sitio de la rejilla
    n = int(i[1:]) - 1; return i[0] + "%02d" % ((3 - n // 4) * 4 + n % 4 + 1)
def check(c, m): print(("  OK   " if c else "  FALLA ") + m); (None if c else fails.append(m))
def blob(pg, expr):
    b64 = pg.evaluate("""async () => { const r = await (%s); const b = r.blob || r; const a = new Uint8Array(await b.arrayBuffer());
      let s = ''; for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode.apply(null, a.subarray(i, i + 0x8000)); return btoa(s); }""" % expr)
    return base64.b64decode(b64)
SUM = """(() => { const P = SPL.state.P; return { name: P.name, pads: Object.fromEntries(P.pads.map(p => [p.id, { name: p.name, frames: p.frames, start: p.start, end: p.end,
  level: p.level, pan: p.pan, pitch: p.pitch, fine: p.fine, mute: p.mute, gate: p.gate, loop: p.loop, loopTop: p.loopTop, reverse: p.reverse, chromatic: !!p.chromatic }])),
  pats: Object.fromEntries(P.patterns.map(q => [q.id, { bpm: q.bpm, ts: q.tsNum + '/' + q.tsDen, beats: q.beats, clips: q.clips }])), labels: P.bankLabels || {}, warnings: P.warnings }; })()"""
errs = []
def page(ctx, url):
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept()); pg.goto("file://" + url); return pg
def openf(pg, sel, f):
    pg.set_input_files(sel, f); pg.wait_for_function("SPL.state.P && SPL.state.pat", timeout=90000); return pg.evaluate(SUM)

with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = br.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)

    print("== «Project 10» del usuario en MPC-Head (zip) ==")
    m1 = page(ctx, MPC); S = openf(m1, "#file", REAL)
    ids = sorted(S["pads"])
    check(S["name"] == "Project 10" and len(ids) == 20, "20 pads: %s" % " ".join(ids))
    check(ids[:4] == ["A01", "A02", "A03", "A04"] and "A09" in ids and "B08" in ids, "pads en su sitio (A01–A04, A09–A16, B01–B08)")
    a = S["pads"]
    check(a["A01"]["frames"] == 25498 and a["A01"]["end"] == 25498 and a["A02"]["start"] == 323, "inicio y fin (A02 empieza en 323; fin = último fotograma + 1)")
    check(a["B01"]["start"] == 30275 and a["B01"]["end"] == 57585, "B01: región 30275–57585 de su muestra")
    check(a["A01"]["level"] == 127 and a["A02"]["level"] == 105 and a["A04"]["level"] == 86, "niveles de la MPC (127, 105, 86)")
    check(a["A09"]["pitch"] == -3 and a["A03"]["mute"] == 3 and a["A09"]["mute"] == 1 and a["B01"]["mute"] == 2, "tono −3 y grupos 3, 1, 2")
    check(not any(p["gate"] for p in a.values()), "todos ONE SHOT")
    pa = S["pats"]
    check(sorted(pa) == ["A01", "A02", "A03"] and pa["A01"]["bpm"] == 82.9 and pa["A01"]["beats"] == 8 and pa["A01"]["ts"] == "4/4", "3 patrones de 2 compases a 82,9 BPM")
    notes = pa["A01"]["clips"].get("A", [])
    check(len(notes) == 32 and sorted(set(n["k"] for n in notes)) == [36, 37, 38, 39], "A01: 32 notas en los pads 1–4: %s" % sorted(set(n["k"] for n in notes)))
    check(notes[0]["t"] == 0 and abs(notes[0]["d"] - 73 / 960) < 1e-6 and notes[0]["v"] == 127, "primera nota: pulso 0, 73/960, velocidad 127")
    check(not S["warnings"], "sin avisos: %s" % S["warnings"])

    print("== carpeta y .mldp suelto ==")
    d = tempfile.mkdtemp(); zipfile.ZipFile(REAL).extractall(d); shutil.rmtree(d + "/__MACOSX", ignore_errors=True)
    m2 = page(ctx, MPC)
    m2.evaluate("""() => { const i = document.getElementById('folder'); if (i) i.removeAttribute('webkitdirectory'); }""")
    files = [d + "/Project 10.mldp"] + sorted(glob.glob(d + "/Project 10 Samples/*.wav"))
    S2 = openf(m2, "#folder", files)
    check(len(S2["pads"]) == 20 and len(S2["pats"]["A01"]["clips"]["A"]) == 32, "la carpeta (el .mldp y sus muestras) se abre igual")
    m3 = page(ctx, MPC); S3 = openf(m3, "#file", "/tmp/mld/p10.mldp")
    check(len(S3["pads"]) == 0 and any("Faltan 20 muestra" in w for w in S3["warnings"]), "el .mldp suelto avisa de que faltan las muestras")

    print("== proyecto de prueba (todas las secciones) ==")
    m4 = page(ctx, MPC); S4 = openf(m4, "#file", SYN)
    p4 = S4["pads"]
    check(sorted(p4) == ["A01", "A02", "A03", "A04", "A05", "B01", "C01"], "pads: kit uno en A (+2 cortes), kit dos en B y C: %s" % sorted(p4))
    check(S4["labels"] == {"A": "Kit uno · A", "B": "Kit dos · A", "C": "Kit dos · E"}, "bancos con nombre (KITX: banco E): %s" % S4["labels"])
    check(p4["A01"]["end"] == 4410 and p4["A01"]["loop"] and p4["A01"]["loopTop"] == 1000, "PAD4: loop con su punto (1000)")
    check(p4["A02"]["pitch"] == 2 and p4["A02"]["fine"] == 10 and p4["A02"]["pan"] == -20 and p4["A02"]["mute"] == 3 and p4["A02"]["level"] == 127, "tono, fino, pan, grupo y nivel")
    check(p4["A03"]["gate"] and p4["A03"]["reverse"] and p4["A03"]["level"] == 50, "NOTE ON y REVERSE")
    check((p4["A04"]["start"], p4["A04"]["end"], p4["A05"]["start"], p4["A05"]["end"]) == (0, 2000, 2000, 5000), "cortes del WAV en pads nuevos (0–2000, 2000–5000)")
    q = S4["pats"]["A01"]; cl = q["clips"]
    check(q["bpm"] == 95 and q["beats"] == 4, "A01: 95 BPM, 1 compás (TPQN 96 → 960)")
    kick = [n for n in cl["A"] if n["k"] == 36]
    check(len(kick) == 3 and abs(kick[-1]["d"] - 70000 / 96) < 0.01, "bombo: la silenciada fuera y la larga (ELEN) larga: %s" % [round(n["d"], 2) for n in kick])
    check(p4["A02"]["chromatic"] and sorted(n["k"] for n in cl["A02"]) == [53, 60, 65], "tono por nota: A02 cromático con 0, +5 y −7: %s" % sorted(n["k"] for n in cl["A02"]))
    keys = sorted(n["k"] for n in cl["A"] if n["k"] != 36)
    check(keys == [38, 39, 39, 40], "golpes: A03 entero, corte 1 dos veces (A04) y corte 2 (A05): %s" % keys)
    b = S4["pats"]["B01"]
    check(b["bpm"] == 120 and b["ts"] == "3/4" and b["beats"] == 3, "B01: su tempo (120) y su compás (3/4)")
    check(len(b["clips"].get("A", [])) == 1 and len(b["clips"].get("B", [])) == 1 and len(b["clips"].get("C", [])) == 1, "B01: notas de las dos pistas de kit (la MIDI no)")
    check(any("Bajo MIDI (MIDI)" in w for w in S4["warnings"]) and any("corte(s) de Chop" in w for w in S4["warnings"]) and any("16 Levels Tune" in w for w in S4["warnings"]), "avisos: pista MIDI, cortes y tono por nota")

    print("== exportar: Ableton Live, MPC (.xpj) y SP-404MK2 ==")
    raw = blob(m1, "SPL.live.exportZip(SPL.state.P, { buses: false })")
    dd = tempfile.mkdtemp(); zipfile.ZipFile(io.BytesIO(raw)).extractall(dd)
    als = glob.glob(dd + "/**/*.als", recursive=True)[0]
    r = subprocess.run(["python3", "-I", VALID, als], capture_output=True, text=True)
    check(r.returncode == 0 and "RESULTADO: OK" in r.stdout, "Live: el .als pasa el validador")
    check(len([n for n in zipfile.ZipFile(io.BytesIO(raw)).namelist() if n.lower().endswith(".wav")]) == 20, "Live: 20 muestras")
    xz = blob(m1, "SPL.mpc.exportZip(SPL.state.P)"); open("/tmp/mld_test/p10_mpc.zip", "wb").write(xz)
    m5 = page(ctx, MPC); S5 = openf(m5, "#file", "/tmp/mld_test/p10_mpc.zip")
    check(len(S5["pads"]) == 20 and len(S5["pats"]["A01"]["clips"]["A"]) == 32 and S5["pads"]["A02"]["level"] == 105, "como proyecto de la MPC (.xpj): se vuelve a abrir igual")
    sz = blob(m1, "SPL.spfile.exportZip(SPL.state.P)"); open("/tmp/mld_test/p10_sp.zip", "wb").write(sz)
    s1 = page(ctx, SP); S6 = openf(s1, "#file", "/tmp/mld_test/p10_sp.zip")
    check(len(S6["pads"]) == 20 and len(S6["pats"]["A01"]["clips"]["A"]) == 32 and S6["pats"]["A01"]["bpm"] == 82.9, "como proyecto de la SP-404MK2: SP Live Head lo abre (20 pads, 32 notas, 82,9)")

    print("== SP Live Head abre el .mldp ==")
    s2 = page(ctx, SP); S7 = openf(s2, "#file", REAL)
    check(len(S7["pads"]) == 20 and len(S7["pats"]["A01"]["clips"]["A"]) == 32 and S7["pads"]["A01"]["level"] == 127 and S7["pads"]["A02"]["level"] == 127,
          "20 pads y 32 notas; niveles pasados a la SP (105 de la MPC = +1 dB → 127)")
    s3 = page(ctx, SP); S8 = openf(s3, "#file", SYN)
    check(sorted(S8["pads"]) == sorted(fl(k) for k in p4) and S8["pats"]["B01"]["bpm"] == 120, "el de prueba también (cada pad en su sitio: pad 1 de la MPC = pad 13 de la SP; tempo de B en la SP = el de B01)")

    print("== la tarjeta en SD Card Access: Melodee/Projects ==")
    card = "/tmp/mld_test/card"
    m6 = ctx.new_page(); m6.on("pageerror", lambda e: errs.append(str(e))); m6.on("dialog", lambda d: d.accept())
    m6.expose_function("__cardList", lambda rel: [{"name": n, "dir": os.path.isdir(os.path.join(card, rel, n))} for n in sorted(os.listdir(os.path.join(card, rel)))])
    def _read(rel):
        p = os.path.join(card, rel)
        if not os.path.isfile(p): raise Exception("no está " + rel)
        return base64.b64encode(open(p, "rb").read()).decode()
    m6.expose_function("__cardRead", _read)
    m6.add_init_script("""window.shDesktop = { platform: 'mac', mpcCard: {
        find: async () => [{ root: '/Volumes/MPC', name: 'MPC', free: 1e9 }],
        list: (r, rel) => window.__cardList(rel || ''),
        read: async (r, rel) => Uint8Array.from(atob(await window.__cardRead(rel)), c => c.charCodeAt(0)),
        write: async () => true, exists: async () => false } };""")
    m6.goto("file://" + MPC)
    m6.click("#btn-usb2"); m6.wait_for_selector(".mpc-dev .seg button", timeout=10000)
    m6.click(".mpc-dev .seg button:nth-child(2)"); m6.wait_for_selector(".mpc-row.mldp", timeout=10000)
    m6.click(".mpc-row.mldp"); m6.wait_for_function("SPL.state.P && SPL.state.P.name === 'Prueba Melodee'", timeout=60000)
    S9 = m6.evaluate(SUM)
    check(sorted(S9["pads"]) == sorted(p4) and S9["pats"]["A01"]["clips"] == cl, "abre el .mldp de la tarjeta con sus muestras (igual que el zip)")

    print("== colores de los pads (Project 10_2 del usuario) ==")
    import struct
    shutil.rmtree("/tmp/mld_test/col", ignore_errors=True); os.makedirs("/tmp/mld_test/col")
    with zipfile.ZipFile(REAL) as zr, zipfile.ZipFile("/tmp/mld_test/col/p10_2.zip", "w") as zw:
        for n in zr.namelist():
            if n.startswith("__MACOSX") or n.endswith(".mldp") or n.endswith("/"): continue
            zw.writestr(n, zr.read(n))
        zw.write("/tmp/mld/p10c.mldp", "Project 10_2.mldp")
    c1 = page(ctx, MPC); C = openf(c1, "#file", "/tmp/mld_test/col/p10_2.zip")
    cols = c1.evaluate("Object.fromEntries(SPL.state.P.pads.map(p => [p.id, SPL.model.colorHex(p.color)]))")
    check(cols["A01"] == "#6f8cff" and cols["B01"] == "#f06fd8" and cols["B05"] == "#ffc145" and cols["B16"] == "#5fd97a" and len(cols) == 20,
          "colores de Melodee: A lavanda, B01–B04 rosa, B05–B08 amarillo, B09–B16 verde")
    check(c1.evaluate("document.querySelectorAll('#pad-grid .pad.colored').length") == 4, "los pads del banco A se ven con su color")
    c1.click("#pad-grid .pad.colored"); c1.wait_for_selector(".ed-color .sw", timeout=5000)
    c1.click(".ed-color .sw:nth-of-type(1)")
    check(c1.evaluate("SPL.model.colorHex(SPL.state.P.padById[SPL.state.padId].color)") == "#ff3636", "el editor del pad cambia el color")
    c1.click(".ed-color button.small")
    check(c1.evaluate("SPL.state.P.padById[SPL.state.padId].color") is None, "«Sin color» lo quita")
    c1.evaluate("(() => { const p = SPL.state.P.padById[SPL.state.padId]; p.color = 0x6F8CFF; })()")
    raw = blob(c1, "SPL.live.exportZip(SPL.state.P, { buses: false })")
    dd = tempfile.mkdtemp(); zipfile.ZipFile(io.BytesIO(raw)).extractall(dd)
    als = glob.glob(dd + "/**/*.als", recursive=True)[0]
    r = subprocess.run(["python3", "-I", VALID, als], capture_output=True, text=True)
    check(r.returncode == 0 and "RESULTADO: OK" in r.stdout, "Live con colores: el .als pasa el validador")
    x = gzip.decompress(open(als, "rb").read()).decode()
    pal = c1.evaluate("SPL.live.PALETTE"); near = lambda h: c1.evaluate("SPL.live.liveColor(%d)" % int(h, 16))
    trk = {re.search(r'<EffectiveName Value="([^"]*)"', t).group(1): t for t in re.findall(r'<MidiTrack Id="\d+"[\s\S]*?</MidiTrack>', x)}
    brc = {}
    for t in trk.values():
        for bname, bc in re.findall(r'<DrumBranch Id="\d+">[\s\S]*?<EffectiveName Value="([A-H]\d\d)[^"]*"[\s\S]*?<Color Value="(\d+)"', t): brc[bname] = int(bc)
    check(brc.get("A01") == near("6F8CFF") and brc.get("B01") == near("F06FD8") and brc.get("B05") == near("FFC145") and brc.get("B09") == near("5FD97A"),
          "cadenas del Drum Rack con el color de Live más parecido: %s" % {k: brc.get(k) for k in ("A01", "B01", "B05", "B09")})
    tA = re.search(r'<Color Value="(\d+)"', trk["Banco A"][trk["Banco A"].find("</Name>"):]).group(1)
    check(int(tA) == near("6F8CFF"), "la pista «Banco A» (todos sus pads del mismo color) toma ese color: %s" % tA)
    back = c1.evaluate("""async (b) => { const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)); const P = await SPL.live.importZip(u.buffer, 'x.zip');
       return Object.fromEntries(P.pads.map(p => [p.id, p.color])); }""", base64.b64encode(raw).decode())
    check(back.get("A01") == 0x6F8CFF and back.get("B01") == 0xF06FD8 and back.get("B09") == 0x5FD97A, "el zip de Live vuelve a la app con los colores exactos (nota de la cadena): %s" % list(back.items())[:3])
    sv = blob(c1, "SPL.model.saveZip(SPL.state.P)")
    rt = c1.evaluate("""async (b) => { const u = Uint8Array.from(atob(b), c => c.charCodeAt(0)); const Q = await SPL.model.fromZip(await JSZip.loadAsync(u));
       return SPL.model.colorHex(Q.padById.B05.color); }""", base64.b64encode(sv).decode())
    check(rt == "#ffc145", "el color exacto se guarda en el proyecto de la app (.mpchead)")
    # .xpj de la MPC con colores (program.programPads, como la MPC)
    zr = zipfile.ZipFile("/tmp/mpc_test/demo.zip"); xn = [n for n in zr.namelist() if n.endswith(".xpj")][0]
    head, js = gzip.decompress(zr.read(xn)).decode().split("\n", 5)[:5], gzip.decompress(zr.read(xn)).decode().split("\n", 5)[5]
    doc = json.loads(js); doc["data"]["tracks"][0]["program"]["programPads"] = {"Universal": {"value0": False}, "PadsFollowTrackColour": {"value0": False},
        "universalPad": 8947848, "pads": dict(("value%d" % n, 0xE553A0 if n == 0 else 0) for n in range(128))}
    with zipfile.ZipFile("/tmp/mld_test/col/demo_col.zip", "w") as zw:
        for n in zr.namelist():
            zw.writestr(n, gzip.compress(("\n".join(head) + "\n" + json.dumps(doc)).encode()) if n == xn else zr.read(n))
    c2 = page(ctx, MPC); openf(c2, "#file", "/tmp/mld_test/col/demo_col.zip")
    check(c2.evaluate("SPL.model.colorHex(SPL.state.P.padById.A01.color) + ' ' + SPL.state.P.padById.A02.color") == "#e553a0 undefined",
          "un .xpj con colores (programPads): A01 rosa, A02 sin color")

    print("== cambiar el nombre de proyectos de la tarjeta (SD Card Access y Melodee por USB-C) ==")
    card2 = "/tmp/mld_test/card2"; shutil.rmtree(card2, ignore_errors=True)
    shutil.copytree("/tmp/mld_test/card", card2)
    os.makedirs(card2 + "/Melodee/Projects/Prueba Melodee Loops"); open(card2 + "/Melodee/Projects/Prueba Melodee Loops/l1.wav", "wb").write(b"RIFF")
    os.makedirs(card2 + "/MPC-Sample/Projects"); shutil.copytree("/tmp/mpc_test/demo", card2 + "/MPC-Sample/Projects", dirs_exist_ok=True)
    r1 = ctx.new_page(); r1.on("pageerror", lambda e: errs.append(str(e))); r1.on("dialog", lambda d: d.accept())
    r1.expose_function("__cardList", lambda rel: [{"name": n, "dir": os.path.isdir(os.path.join(card2, rel, n))} for n in sorted(os.listdir(os.path.join(card2, rel)))])
    r1.expose_function("__cardRead", lambda rel: base64.b64encode(open(os.path.join(card2, rel), "rb").read()).decode())
    def _ren(a, b):
        A, B = os.path.join(card2, a), os.path.join(card2, b)
        if os.path.exists(B): raise Exception("Ya existe")
        os.rename(A, B); return True
    r1.expose_function("__cardRen", _ren)
    r1.add_init_script("""window.shDesktop = { platform: 'mac', mpcCard: {
        find: async () => [{ root: '/Volumes/MPC', name: 'MPC', free: 1e9 }],
        list: (r, rel) => window.__cardList(rel || ''),
        read: async (r, rel) => Uint8Array.from(atob(await window.__cardRead(rel)), c => c.charCodeAt(0)),
        write: async () => true, exists: async () => false, rename: (r, a, b) => window.__cardRen(a, b) } };""")
    r1.goto("file://" + MPC)
    r1.click("#btn-usb2"); r1.wait_for_selector(".mpc-dev .seg button", timeout=10000)
    r1.click(".mpc-dev .seg button:nth-child(2)"); r1.wait_for_selector(".mpc-row.mldp", timeout=10000)
    r1.click(".mpc-line .mpc-ren"); r1.wait_for_selector("#ask-ok", timeout=5000)
    r1.fill(".modal.ask input", "Mi beat"); r1.click("#ask-ok")
    r1.wait_for_function("[...document.querySelectorAll('.mpc-row.mldp')].some(b => /Mi beat/.test(b.textContent))", timeout=10000)
    ls = sorted(os.listdir(card2 + "/Melodee/Projects"))
    check(ls == ["Mi beat Loops", "Mi beat Samples", "Mi beat.mldp"], "Melodee: el .mldp y sus carpetas «Samples» y «Loops» cambian de nombre: %s" % ls)
    r1.click(".mpc-row.mldp"); r1.wait_for_function("SPL.state.P && SPL.state.P.name === 'Mi beat'", timeout=60000)
    check(len(r1.evaluate("SPL.state.P.pads")) == 7, "el proyecto renombrado se abre con sus muestras (están en «Mi beat Samples»)")
    r1.click("#btn-usb"); r1.wait_for_selector(".mpc-dev .seg button", timeout=10000)
    r1.click(".mpc-dev .seg button:nth-child(1)"); r1.wait_for_selector(".mpc-row.xpj", timeout=10000)
    r1.click(".mpc-line .mpc-ren"); r1.wait_for_selector("#ask-ok", timeout=5000)
    r1.fill(".modal.ask input", "demo"); r1.click("#ask-ok"); r1.wait_for_timeout(400)
    r1.click(".mpc-line .mpc-ren"); r1.wait_for_selector("#ask-ok", timeout=5000)
    r1.fill(".modal.ask input", "Mi demo"); r1.click("#ask-ok")
    r1.wait_for_function("[...document.querySelectorAll('.mpc-row.xpj')].some(b => /Mi demo/.test(b.textContent))", timeout=10000)
    ls2 = sorted(os.listdir(card2 + "/MPC-Sample/Projects"))
    check(ls2 == ["Mi demo.xpj", "Mi demo_[ProjectData]"], "MPC: el .xpj y su carpeta «_[ProjectData]» cambian de nombre: %s" % ls2)
    r1.click(".mpc-row.xpj"); r1.wait_for_function("SPL.state.P && SPL.state.P.name === 'Mi demo'", timeout=60000)
    check(len(r1.evaluate("SPL.state.P.pads")) == 5, "y se abre con sus 5 muestras")
    shutil.copytree("/tmp/mpc_test/demo", card2 + "/MPC-Sample/Projects", dirs_exist_ok=True)
    r1.click("#btn-usb"); r1.wait_for_selector(".mpc-dev .seg button", timeout=10000)
    r1.click(".mpc-dev .seg button:nth-child(1)"); r1.wait_for_selector(".mpc-row.xpj", timeout=10000)
    rows = r1.evaluate("[...document.querySelectorAll('.mpc-line')].map(l => l.textContent)")
    i = [k for k, t in enumerate(rows) if "demo" in t and "Mi" not in t][0]
    r1.click(".mpc-line:nth-of-type(%d) .mpc-ren" % (i + 1) if False else "xpath=(//div[contains(@class,'mpc-line')])[%d]//button[contains(@class,'mpc-ren')]" % (i + 1))
    r1.wait_for_selector("#ask-ok", timeout=5000); r1.fill(".modal.ask input", "Mi demo"); r1.click("#ask-ok"); r1.wait_for_timeout(500)
    check(sorted(os.listdir(card2 + "/MPC-Sample/Projects")) == ["Mi demo.xpj", "Mi demo_[ProjectData]", "demo.xpj", "demo_[ProjectData]"] and "Ya hay un proyecto" in r1.evaluate("document.querySelector('.mpc-dev').textContent"),
          "con un nombre que ya existe no cambia nada y lo dice")

    print("== cambiar el nombre por USB-C con Melodee (copiar y borrar) ==")
    mf = {}
    for root, _, fs in os.walk("/tmp/mld_test/card"):
        for f in fs: mf[os.path.relpath(os.path.join(root, f), "/tmp/mld_test/card")] = base64.b64encode(open(os.path.join(root, f), "rb").read()).decode()
    r2 = ctx.new_page(); r2.on("pageerror", lambda e: errs.append(str(e))); r2.on("dialog", lambda d: d.accept())
    r2.add_init_script("""window.__mf = {}; window.__del = [];
      document.addEventListener('DOMContentLoaded', () => {
        const F = () => window.__mf;
        Object.assign(SH.melodee, {
          can: () => true, status: async () => ({ version: '0.18.0', card: true }),
          list: async (p) => { const pre = p ? p + '/' : '', out = {}; let any = false; Object.keys(F()).forEach(k => { if (k.indexOf(pre) !== 0) return; any = true; const rest = k.slice(pre.length), i = rest.indexOf('/');
              if (i < 0) out[rest] = { name: rest, dir: false }; else out[rest.slice(0, i)] = { name: rest.slice(0, i), dir: true }; }); return any ? Object.values(out) : null; },
          get: async (p) => { const b = F()[p]; if (!b) throw new Error('no está ' + p); return Uint8Array.from(atob(b), c => c.charCodeAt(0)); },
          mkdirs: async (p) => p,
          upload: async (folder, name, data) => { let s = ''; for (let i = 0; i < data.length; i += 0x8000) s += String.fromCharCode.apply(null, data.subarray(i, i + 0x8000)); F()[folder + '/' + name] = btoa(s); return name; },
          req: async (m, path, q) => { if (path === '/delete') { window.__del.push(q.path); Object.keys(F()).forEach(k => { if (k === q.path || k.indexOf(q.path + '/') === 0) delete F()[k]; }); return { status: 200 }; } return { status: 404 }; }
        });
      });""")
    r2.goto("file://" + MPC); r2.evaluate("(f) => { window.__mf = f; }", mf)
    r2.click("#btn-usb2"); r2.wait_for_selector(".mpc-dev .seg button", timeout=10000)
    r2.click(".mpc-dev .seg button:nth-child(2)"); r2.wait_for_selector(".mpc-row.mldp", timeout=10000)
    r2.click(".mpc-line .mpc-ren"); r2.wait_for_selector("#ask-ok", timeout=5000)
    r2.fill(".modal.ask input", "Huu"); r2.click("#ask-ok")
    r2.wait_for_function("[...document.querySelectorAll('.mpc-row.mldp')].some(b => /Huu/.test(b.textContent))", timeout=20000)
    keys = sorted(r2.evaluate("Object.keys(window.__mf)"))
    check(keys == ["Melodee/Projects/Huu Samples/" + n for n in ("chops.wav", "kick.wav", "otro.wav", "tono.wav")] + ["Melodee/Projects/Huu.mldp"] and
          sorted(r2.evaluate("window.__del")) == ["Melodee/Projects/Prueba Melodee Samples", "Melodee/Projects/Prueba Melodee.mldp"],
          "Melodee: copiado con el nombre nuevo y borrado lo de antes: %s" % keys[-1:])

    check(not errs, "sin errores de página %s" % errs[:3])
    br.close()
print("\nRESULTADO:", "TODO OK" if not fails else "%d FALLOS" % len(fails))
