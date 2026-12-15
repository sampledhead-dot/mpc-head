"""Crea proyectos de prueba de Melodee (.mldp) para tests/melodee_open.py: el formato es el de ellic-core (MIT,
src/melodee/model/project_file.cpp); se escribe solo lo que la app lee y alguna sección que debe saltar.
/tmp/mld_test/synth.zip: dos pistas de kit (la 2.ª con un pad en el banco E por KITX), una pista MIDI con notas (aviso),
TPQN 96 (los tiempos se pasan a 960), tempo por patrón (TIM2) y compás 3/4 en un patrón (PSIG), nota larga (ELEN),
nota silenciada, notas con tono (PTCH: pad cromático) y golpes de corte (SLCE, cortes en el bloque «atem» del WAV)."""
import struct, os, zipfile, json, math
OUT = "/tmp/mld_test"; os.makedirs(OUT, exist_ok=True)
def sec(tag, body): return tag.encode() + struct.pack('<I', len(body)) + body
def txt(s): b = s.encode(); return bytes([len(b)]) + b
def u8(v): return struct.pack('<B', v)
def u16(v): return struct.pack('<H', v)
def i16(v): return struct.pack('<h', v)
def u32(v): return struct.pack('<I', v)
def wav(frames, freq, slices=None):
    data = b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * freq * i / 44100))) for i in range(frames))
    chunks = b'fmt ' + u32(16) + u16(1) + u16(1) + u32(44100) + u32(88200) + u16(2) + u16(16)
    if slices:
        v0 = {"defaultSlice": {"Start": 0, "End": frames - 1}, "Num slices": len(slices)}
        for k, (a, b) in enumerate(slices): v0["Slice %d" % k] = {"Start": a, "End": b, "LoopStart": a, "LoopMode": 0}
        j = json.dumps({"version": 1, "value0": v0}).encode()
        if len(j) & 1: j += b' '
        chunks += b'atem' + u32(len(j)) + j
    chunks += b'data' + u32(len(data)) + data
    return b'RIFF' + u32(4 + len(chunks)) + b'WAVE' + chunks
def pad(n, sample, start=0, end=0, pitch=0, fine=0, level=100, pan=0, oneshot=1, rev=0, group=0):
    return u8(n) + u16(sample) + u32(start) + u32(end) + i16(pitch) + i16(fine) + u8(level) + i16(pan) + u8(oneshot) + u8(rev) + u8(group) + u8(0) + u8(50) + u8(100) + u8(20) + u16(0)
def trak(t, engine, name, pads):
    b = u8(t) + u8(engine) + u16(0) + txt(name) + u8(3) + i16(0) * 3
    b += u8(100) + i16(0) + u8(0) + u8(0) + u8(0) + u8(0) + u8(0) + u8(0) + i16(0) + u8(60)
    b += u8(1) + u8(1) + u8(2) + i16(10)                  # una ruta de modulación
    b += u8(6) + u8(1) + u8(5) + u8(0) + b''.join(i16(k) for k in range(6))  # cadena con un efecto
    b += u8(0) + u8(0) + u8(0) + u8(0) + u8(0)
    b += u8(len(pads)) + b''.join(pads)
    return sec('TRAK', b)
def evnt(t, p, length, evs):  # evs: (tick, len, key, vel, flags) en pulsos de 96 por negra
    b = u8(t) + u8(p) + u32(length) + u8(4) + u32(len(evs))
    for e in evs: b += u32(e[0]) + u16(min(e[1], 0xffff)) + u8(e[2]) + u8(e[3]) + u8(100) + u8(e[4])
    return sec('EVNT', b)
def per_note(tag, t, p, items, fmt):
    return sec(tag, u8(t) + u8(p) + u32(len(items)) + b''.join(u32(i) + fmt(v) for i, v in items))
F = b'MELODEE1'
F += sec('PROJ', txt('Prueba Melodee') + u16(950) + u8(50) + u8(0) + u8(0))
F += sec('PVER', u8(1)) + sec('TPQN', u16(96)) + sec('ZZZZ', b'\x01\x02\x03')       # sección desconocida: se salta
F += trak(0, 6, 'Kit uno', [pad(0, 0, 0, 4409, level=100), pad(1, 1, 0, 0, pitch=2, fine=10, level=127, pan=-20, group=3), pad(2, 2, 0, 0, oneshot=0, rev=1, level=50)])
F += trak(1, 6, 'Kit dos', [pad(0, 3, 0, 0, level=90)])
F += sec('KITX', u8(1) + u8(1) + pad(64, 1, 0, 0))                                 # pista 2, pad 65 = banco E pad 1
F += trak(2, 7, 'Bajo MIDI', [])
for t in range(3, 16): F += trak(t, 0, '', [])
# patrón 1 (A01) de la pista 1: 4 negras de bombo, una silenciada, una larga (ELEN), el pad 2 con tono (PTCH) y golpes de corte en el pad 3 (SLCE)
ev = [(0, 24, 36, 127, 0), (96, 24, 36, 100, 0), (192, 24, 36, 90, 8), (288, 24, 36, 80, 0), (0, 24, 37, 100, 0), (96, 24, 37, 100, 0), (192, 24, 37, 100, 0),
      (0, 24, 38, 110, 0), (96, 24, 38, 110, 0), (192, 24, 38, 110, 0), (288, 24, 38, 110, 0)]
F += evnt(0, 0, 384, ev)
F += per_note('ELEN', 0, 0, [(3, 70000)], u32)
F += per_note('PTCH', 0, 0, [(5, 5), (6, 256 - 7)], u8)                             # +5 y −7 semitonos
F += per_note('SLCE', 0, 0, [(8, 1), (9, 2), (10, 1)], u8)                         # cortes 0 y 1 (+1)
# patrón 17 (B01): pista 1 y pista 2 (y la MIDI, que no se carga)
F += evnt(0, 16, 288, [(0, 24, 36, 100, 0)])
F += evnt(1, 16, 288, [(48, 24, 36, 100, 0), (96, 24, 36 + 64, 100, 0)])
F += evnt(2, 16, 288, [(0, 96, 48, 100, 0)])
F += sec('TIME', u8(3) + u8(1) + u16(950) + b''.join(u16(0) for _ in range(15)))
tim = [0] * 17; tim[0] = 950; tim[16] = 1200
F += sec('TIM2', u8(17) + b''.join(u16(v) for v in tim))
sig = [0] * 17; sig[16] = 2 + 1                                                     # B01 en 3/4 (índice 2, + 1)
F += sec('PSIG', u8(17) + b''.join(u8(v) for v in sig))
F += sec('PAD4', u8(0) + u8(1) + u8(0) + u8(1 | 4) + u32(1000) + u8(0) * 3 + u8(0) + u8(100) + u8(0) + u8(0) * 5 + u8(0) + u8(0) + i16(0))
samples = ['kick.wav', 'tono.wav', 'chops.wav', 'otro.wav']
for k, s in enumerate(samples):
    F += sec('SMPL', u8(k) + txt('/media/MPC SAMPLE/Melodee/Projects/Prueba Melodee Samples/' + s) + txt(s[:-4]) + u8(0) + u8(0))
W = {'kick.wav': wav(8820, 60), 'tono.wav': wav(8820, 440), 'chops.wav': wav(8820, 220, [(0, 2000), (2000, 5000)]), 'otro.wav': wav(4410, 880)}
with zipfile.ZipFile(OUT + '/synth.zip', 'w') as z:
    z.writestr('Prueba Melodee.mldp', F)
    for n, b in W.items(): z.writestr('Prueba Melodee Samples/' + n, b)
os.makedirs(OUT + '/card/Melodee/Projects/Prueba Melodee Samples', exist_ok=True)
open(OUT + '/card/Melodee/Projects/Prueba Melodee.mldp', 'wb').write(F)
for n, b in W.items(): open(OUT + '/card/Melodee/Projects/Prueba Melodee Samples/' + n, 'wb').write(b)
print('ok', len(F))
