# MPC-Head — Hoja de proyecto

Familia de apps de **Sampled Head**. **Versión actual:** 26.12.33 (05-12-2026, versión común de todas las apps) ·
**Web:** https://sampledhead-dot.github.io/mpc-head/ (cuando el repo sea público con GitHub Pages) · **Repo:** sampledhead-dot/mpc-head ·
**Windows / Mac / Android:** en SH-apps (app suelta «MPC-Head», id `mpchead`, y dentro de la plataforma SampledHead y de la app única de Android).

## Descripción
La SP Live Head de la **Akai MPC Sample** (petición del usuario, 05-12-2026: «convierta los proyectos de la MPC Sample a Ableton 12,
con las mismas funciones de la versión de la SP, la misma edición, trabajo de samples y bancos»):
- **Abrir** proyectos de la MPC Sample (**.xpj** del firmware de Akai con su carpeta `<nombre>_[ProjectData]`): el .zip, la carpeta
  que los contiene, el .xpj suelto (sin muestras, con aviso) y **la MPC por USB-C con Melodee** en marcha (programa de Windows/Mac y
  app de Android): carpetas `MPC-Sample/Projects`, `Melodee/Projects` o toda la tarjeta; se baja el .xpj y sus muestras; el proyecto
  de la MPC no cambia. También abre los proyectos de la app (`.mpchead`, el mismo formato que `.splive`) y los zip de Ableton que genera.
- **Editar como en SP Live Head**: bancos de pads A–J, editor de muestra (inicio, fin, bucle, ONE SHOT · NOTE ON · LOOP, REVERSE, nivel
  en dB de la MPC, pan, tono ±24, fino, grupo de silencio 0–16, envolvente ATTACK/RELEASE sobre la onda), cargar varios audios,
  recortar, normalizar, copiar/mover pads, CHROMATIC y 16 VELOCITY, secuencias en el piano roll, tempo por secuencia o Master Tempo,
  cuantizar, swing, deshacer, grabar tocando (pantalla o MIDI de la MPC).
- **Exportar** a Ableton Live 12 (un Drum Rack por banco, canales, sin buses de la SP), a MIDI y a WAV/MP3; guardar en «Mis proyectos».
- **Otras apps** (sh-core 1.8.2): menú ☰, «Enviar a…» y «Recibido» (id `mpchead`), copia de datos.

## Arquitectura — misma base que SP Live Head
Los archivos comunes se editan **solo en sp-live-head** y se copian aquí con `node tools/share.js` (desde sp-live-head; `--check`
dice si difieren): `js/core.js, template.js, model.js, als.js, live.js, audio.js, midi.js, library.js, export.js, edit.js, roll.js,
sampleed.js, ui.js`, `css/app.css`, `vendor/` y `tools/build-standalone.js`. Lo que cambia entre máquinas está en `js/machine.js`
(`SPL.MACHINE`) y en los archivos propios:
| Archivo | Qué hace |
|---|---|
| `js/machine.js` | La MPC Sample: pad 1 abajo a la izquierda (nota 36 + pad), grupos 0–16, tempo por secuencia, nivel de la MPC (100 = 0 dB), NOTE ON, sin BUS FX / PING-PONG / HOLD, MIDI (nota 36 + pad), textos |
| `js/mpc.js` | `.xpj` → modelo (`SPL.mpc`, `SPL.machineIO`): zip, carpeta, archivos sueltos y la MPC |
| `js/mpc-device.js` | `SPL.dev` de la MPC: ventana «MPC Sample por USB-C (Melodee)» y la interfaz común (lo de escribir aún no) |
| `index.html`, `sw.js`, `manifest.webmanifest`, iconos | Propios de MPC-Head |
| `tests/make_xpj.py`, `tests/mpc_tpl.json`, `tests/mpc_open.py` | Proyectos de prueba y pruebas |

## Formato .xpj (MPC Sample)
Fuentes: código de **ellic-core** (Melodee, licencia **MIT**: `src/melodee/shell/mpc_project.cpp`, `mpc_project_save.cpp`,
`model/sampler.h`) y la plantilla de un proyecto real de la MPC Sample que usa la SampledHead App (formato ACVS 1.3.0.12).
- Archivo: gzip (a veces dos miembros seguidos, como los kits y demos de fábrica) de 5 líneas (`ACVS`, versión,
  `SerialisableProjectData`, `json`, plataforma) + JSON; se usa su `data`. Muestras en `<nombre>_[ProjectData]/`.
- `data.tracks[]`: `program.type` 0 batería, 1 keygroup, 6 audio, 8 submix, 9 salidas. Batería: `program.drum.instruments[128]`
  (pad n = instrumento n; banco = n ÷ 16, A–H), `program.padNoteMap.noteForPad.valueN` (por defecto 36 + n; si dos pads tienen la
  misma nota gana el más bajo).
- Pad: la primera capa activa con `sampleFile` (`layersv[]`): `sliceInfo.Start / End / LoopStart` en fotogramas (End = último que
  suena: en la app `end = End + 1`), `loopMode` (o `sliceInfo.LoopMode` si `layerLoopModeOverridesSliceLoopMode` = false),
  `direction` 1 = al revés, `coarseTune/fineTune` (instrumento + capa), `whichMuteGroup`, `triggerMode` 2 = Note On (o
  `ampEnvelope.OneShot` falso en firmwares antes de 1.4), `mixable.volume` (dB = 40·log10 v + 6; 0,7079 = 0 dB → nivel de la MPC
  0–127, 100 = 0 dB, 127 = +6 dB), `mixable.pan` (0–1, 0,5 centro), `synthSection.ampEnvelope.{Attack, Decay, Sustain, Release}.value0` (0–1).
- `data.sequences[]`: `{key: 0–127, value: {name, bpm, lengthPulses (o lengthBars), timeSignatureTrack.timeSignatures[0]
  {beatsPerBar, beatLength}, trackClipMaps: [[{key: nombre de la pista, value: clip}]]}}`; notas = `clip.eventList.events[]` con
  `type` 3, `time` (960 por negra), `note.{note, velocity 0–1, length}`, `muted`. `data.masterTempoEnabled`, `masterTempo`, `currentSequence`.

## Correspondencias en la app
- **Bancos**: cada pista de batería ocupa tantos bancos de la app como bancos A–H de la MPC use (pads con muestra o con notas). Con
  una sola pista, los mismos nombres (A = A); con varias, seguidos y con nombre (`P.bankLabels`: «KIT · A», «KIT · B», «Bajos · A»);
  hasta 10. En Ableton las pistas siguen llamándose «Banco A», «Banco B»… (para volver a abrir el zip).
- **Pads**: la rejilla de la app va como la MPC (pad 1 abajo a la izquierda); en Live, Drum Rack con nota 36 + pad (C1 = pad 1).
- **Secuencias**: la n es el patrón de la casilla n (1 = A01, 17 = B01), con su nombre si no es el de por defecto.
- **Tempo**: cada secuencia tiene el suyo (`P.tempo.pats`); «Tempo de: el proyecto (Master)» = Master Tempo.
- **Keygroup**: su primer instrumento con muestra, en un banco libre, como pad cromático (notas relativas a la nota raíz). Sin probar.
- **Pistas de audio** de la MPC: no se cargan (aviso).
- `P.mpc` y `pad.mpc` guardan de dónde sale cada cosa (pista, instrumento, capa, archivo), para escribir en la MPC más adelante.

## Reglas permanentes
1. **Misma base que SP Live Head** (decisión del usuario, 05-12-2026: app aparte con el mismo código): nada de copias que
   diverjan; lo común se edita en sp-live-head y se reparte con `tools/share.js`.
2. **Referencia de la MPC Sample**: fichas de Chuleta Beat («MPC Sample» y «MPC Sample · Melodee»), la guía de Melodee
   (keremimo/melodee-sample) y ellic-core para el formato.
3. Sin funciones que la MPC no tenga (sin efectos).
4. Base IndexedDB `mpchead` sin versión fija; claves de localStorage `mpchead.*`; sin `prompt()`.
5. Versión común AA.MM.N (`SH-apps/scripts/version.py`: `js/core.js` y `sw.js`).
6. Licencia GPL-3.0 (como SP Live Head). Lo sacado de ellic-core es MIT (se cita arriba).
7. Entrega: zip numerado + standalone (`node tools/build-standalone.js`) + informe .txt automático + esta hoja.

## Pruebas (`python3 tests/mpc_open.py`; crea los proyectos con `tests/make_xpj.py`)
- `mpc_open.py`: zip, carpeta, .xpj suelto, gzip de dos miembros con Master Tempo, la MPC por USB-C (Melodee simulada: lista,
  baja el .xpj y sus 5 muestras, .mldp avisa) y el navegador sin conexión directa; pads (bancos con nombre, End, NOTE ON, envolvente,
  24 bit estéreo 48 kHz, al revés, bucle, tono, grupo, +6 dB, pan), secuencias (orden del archivo distinto, tempo, 3/4, notas,
  velocidad, duración, nota silenciada fuera), rejilla con el pad 1 abajo, editor (NOTE ON, sin BUS FX, 16 grupos, dB), tempo
  por secuencia y Master Tempo, Ableton (validador, pistas, notas del Drum Rack, 5 WAV, vuelta a la app), MIDI, audio y `.mpchead`.
- La base común se prueba con las 23 pruebas de SP Live Head.

## Límites conocidos (26.12.33)
- **Proyectos de Melodee (.mldp)**: aún no se abren (formato binario «MELODEE1» con secciones; el lector de ellic-core
  `model/project_file.cpp`, MIT, se puede pasar a la app). Hace falta un proyecto de prueba del usuario.
- **Probado con proyectos hechos a partir de la plantilla de un proyecto real**, no con un .xpj guardado por la MPC del usuario.
- **USB-C con Melodee**: probado con una Melodee simulada que sigue su código (`web_app.cpp`), no con la MPC real. En el navegador
  (github.io) no se puede: hace falta el programa de Windows/Mac o la app de Android. En Android las muestras llegan en base64 (lento
  con proyectos grandes).
- **Escribir en la MPC** (guardar el .xpj, enviar proyectos o pads): aún no.
- **Envolvente**: ATTACK y RELEASE de la MPC (0–1) se pasan a la escala de la app (127 = 3 s) de forma aproximada; DECAY y SUSTAIN
  se guardan (`pad.mpcEnv`) pero no suenan.
- Filtro, capas (se usa la primera), Pad FX, efectos, Warp, Pad Link, chop guardado en el WAV y probabilidad de las notas: no se usan.
- **Repo privado** (esta sesión solo puede crear repos privados): para la web y para que el CI de SH-apps lo compile hay que
  hacerlo público (Settings › General › Danger Zone › Change visibility) y activar GitHub Pages (rama `main`, raíz).

## Historial de versiones
- **26.12.33** (05-12-2026) — **Primera versión.** Misma base que SP Live Head (archivos comunes + `js/machine.js`); abrir .xpj
  (zip, carpeta, suelto, la MPC por USB-C con Melodee); bancos por pista con nombre; secuencias con su tempo y compás; pad 1 abajo;
  NOTE ON; nivel en dB de la MPC; grupos 0–16; Ableton, MIDI, WAV/MP3 y `.mpchead`. Icono propio (la MPC Sample con la pegatina
  MPC-HEAD).
