"""Proyectos de prueba de la MPC Sample (.xpj) para MPC-Head.
Parten de la plantilla de un proyecto real de la MPC Sample que usa la SampledHead App (formato ACVS 1.3.0.12, guardada en
mpc_tpl.json) y añaden pistas, pads, secuencias y notas con los campos que lee Melodee (ellic-core shell/mpc_project.cpp).
Escribe en /tmp/mpc_test/: demo.zip (2 pistas de kit, 2 secuencias), demo/ (la carpeta), demo_xpj_suelto.xpj y
master.zip (Master Tempo encendido, multi-miembro gzip como los de fábrica)."""
import json, gzip, io, os, re, struct, math, zipfile, copy, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = '/tmp/mpc_test'
T = json.load(open(os.path.join(HERE, 'mpc_tpl.json')))
HEAD = 'ACVS\n1.3.0.12\nSerialisableProjectData\njson\nLinux\n'

def wav(frames, sr=44100, ch=1, bits=16, f=220.0, amp=0.5):
    nb = bits // 8
    data = bytearray()
    for i in range(frames):
        v = amp * math.sin(2 * math.pi * f * i / sr) * (1 - i / frames)
        for c in range(ch):
            x = int(max(-1, min(1, v * (1 if c == 0 else 0.5))) * (2 ** (bits - 1) - 1))
            data += x.to_bytes(nb, 'little', signed=True)
    hdr = b'RIFF' + struct.pack('<I', 36 + len(data)) + b'WAVE' + b'fmt ' + struct.pack('<IHHIIHH', 16, 1, ch, sr, sr * ch * nb, ch * nb, bits) + b'data' + struct.pack('<I', len(data))
    return hdr + bytes(data)

NOTE = json.loads('{"version": 2, "time": 0, "type": 3, "channel": 0, "selected": false, "muted": false, "invented": false, "note": {"version": 1, "note": 36, "velocity": 1.0, "length": 240, "probability": 100, "ratchet": 1}}')

def fix(s):   # los marcadores de la plantilla de la SampledHead App: floats y enteros de 64 bits tal cual
    return re.sub(r'"\\u0001F(-?\d+\.\d+)"', r'\1', re.sub(r'"\\u0001I(-?\d+)"', r'\1', s))

def build(name, master=False, multi=False):
    P = json.loads(T['shell'].replace('@KIT@', 'KIT'))
    d = P['data']
    empty = json.loads(T['empty']); one = json.loads(T['one'])
    kit = d['tracks'][0]
    kit2 = copy.deepcopy(kit); kit2['name'] = 'Bajos'
    samples = {}
    def pad(track, n, fname, frames, **k):
        x = copy.deepcopy(one); L = x['layersv'][0]
        L['sampleName'] = fname.rsplit('.', 1)[0]; L['sampleFile'] = fname
        L['sliceInfo']['Start'] = k.get('start', 0); L['sliceInfo']['End'] = k.get('end', frames - 1); L['sliceInfo']['LoopStart'] = k.get('loop_start', 0)
        if 'loop' in k: L['loopMode'] = 1 if k['loop'] else 0
        if 'reverse' in k: L['direction'] = 1 if k['reverse'] else 0
        if 'coarse' in k: x['coarseTune'] = k['coarse']
        if 'fine' in k: x['fineTune'] = k['fine']
        if 'mute' in k: x['whichMuteGroup'] = k['mute']
        if 'note_on' in k: x['triggerMode'] = 2 if k['note_on'] else 1
        x['mixable']['volume'] = k.get('volume', 0.7079457640647888)
        x['mixable']['pan'] = k.get('pan', 0.5)
        if 'attack' in k: x['synthSection']['ampEnvelope']['Attack']['value0'] = k['attack']
        if 'release' in k: x['synthSection']['ampEnvelope']['Release']['value0'] = k['release']
        track['program']['drum']['instruments'][n] = x
        return x
    for t in (kit, kit2):
        t['program']['drum']['instruments'] = [copy.deepcopy(empty) for _ in range(128)]
    # KIT: A01 bombo (pad 1, abajo a la izquierda), A02 caja con Note On, A05 charles 24 bit estéreo 48 kHz reverse,
    #      B03 (pad 19) loop con LoopStart, tono −5 +20 c, grupo 3, volumen +3 dB, pan derecha
    samples['kick.wav'] = wav(8000, 44100, 1, 16, 60); pad(kit, 0, 'kick.wav', 8000)
    samples['snare.wav'] = wav(6000, 44100, 1, 16, 200); pad(kit, 1, 'snare.wav', 6000, note_on=True, attack=0.25, release=0.5)
    samples['hat.wav'] = wav(4800, 48000, 2, 24, 900); pad(kit, 4, 'hat.wav', 4800, reverse=True, start=100, end=3999)
    samples['pad loop.wav'] = wav(20000, 44100, 1, 16, 330); pad(kit, 18, 'pad loop.wav', 20000, loop=True, loop_start=5000, coarse=-5, fine=20, mute=3, volume=1.0, pan=0.75)
    # Bajos: A01 bajo
    samples['bass.wav'] = wav(12000, 44100, 1, 16, 55); pad(kit2, 0, 'bass.wav', 12000, note_on=True)
    d['tracks'].insert(1, kit2)
    # secuencias: 1 (A01) a 92 BPM, 2 compases; 17 (B01) a 120 BPM, 1 compás de 3/4
    s0 = d['sequences'][0]
    def clip_for(seq, tname):
        for arr in seq['value']['trackClipMaps']:
            for c in arr:
                if c['key'] == tname: return c['value']
        base = copy.deepcopy(seq['value']['trackClipMaps'][0][0]); base['key'] = tname; base['value']['name'] = tname; base['value']['eventList']['events'] = []
        seq['value']['trackClipMaps'][0].insert(1, base); return base['value']
    def note(time, n, vel=1.0, length=240):
        e = copy.deepcopy(NOTE); e['time'] = time; e['note']['note'] = n; e['note']['velocity'] = vel; e['note']['length'] = length; return e
    sq1 = copy.deepcopy(s0); sq1['key'] = 0; v = sq1['value']; v['name'] = 'Intro'; v['bpm'] = 92.0; v['lengthBars'] = 2; v['loopEndBar'] = 2; v['lengthPulses'] = 2 * 4 * 960
    c = clip_for(sq1, 'KIT'); c['eventList']['events'] = [note(0, 36), note(960, 37, 0.5), note(1920, 36), note(2880, 37, 0.75), note(480, 40, 0.6, 120), note(0, 54, 1.0, 3840)]
    m = copy.deepcopy(note(3360, 36)); m['muted'] = True; c['eventList']['events'].append(m)
    c2 = clip_for(sq1, 'Bajos'); c2['eventList']['events'] = [note(0, 36, 0.9, 1800), note(3840 + 960, 36, 0.9, 960)]
    sq2 = copy.deepcopy(s0); sq2['key'] = 16; v = sq2['value']; v['name'] = 'Sequence 17'; v['bpm'] = 120.0; v['lengthBars'] = 1; v['loopEndBar'] = 1; v['lengthPulses'] = 3 * 960
    v['timeSignatureTrack']['timeSignatures'][0]['beatsPerBar'] = 3
    c = clip_for(sq2, 'KIT'); c['eventList']['events'] = [note(0, 36), note(960, 37), note(1920, 37, 0.3)]
    d['sequences'] = [sq2, sq1]       # el orden del archivo no es el de las secuencias
    d['masterTempoEnabled'] = master; d['masterTempo'] = 100.0; d['currentSequence'] = 0
    text = HEAD + fix(json.dumps(P))
    return text, samples

def write(name, master=False, multi=False):
    text, samples = build(name, master)
    raw = text.encode('utf-8')
    xpj = gzip.compress(raw) if not multi else gzip.compress(raw[:len(HEAD)]) + gzip.compress(raw[len(HEAD):])
    os.makedirs(OUT, exist_ok=True)
    z = zipfile.ZipFile(os.path.join(OUT, name + '.zip'), 'w', zipfile.ZIP_DEFLATED)
    z.writestr(name + '/' + name + '.xpj', xpj)
    for f, b in samples.items(): z.writestr(name + '/' + name + '_[ProjectData]/' + f, b)
    z.close()
    dd = os.path.join(OUT, name); shutil.rmtree(dd, ignore_errors=True); os.makedirs(os.path.join(dd, name + '_[ProjectData]'))
    open(os.path.join(dd, name + '.xpj'), 'wb').write(xpj)
    for f, b in samples.items(): open(os.path.join(dd, name + '_[ProjectData]', f), 'wb').write(b)
    return xpj, samples

if __name__ == '__main__':
    xpj, s = write('demo')
    open(os.path.join(OUT, 'demo_xpj_suelto.xpj'), 'wb').write(xpj)
    write('master', master=True, multi=True)
    print('escrito en', OUT, sorted(os.listdir(OUT)))
