# MPC-Head — Hoja de proyecto

Familia de apps de **Sampled Head**. **Versión actual:** 26.12.34 (08-12-2026, versión común de todas las apps) ·
**Web:** https://sampledhead-dot.github.io/mpc-head/ · **Repo:** sampledhead-dot/mpc-head ·
**Windows / Mac / Android:** en SH-apps (app suelta «MPC-Head», id `mpchead`, y dentro de la plataforma SampledHead y de la app única de Android).

## Descripción
La SP Live Head de la **Akai MPC Sample** (petición del usuario, 05-12-2026: «convierta los proyectos de la MPC Sample a Ableton 12,
con las mismas funciones de la versión de la SP, la misma edición, trabajo de samples y bancos»):
- **Abrir** proyectos de la MPC Sample (**.xpj** del firmware de Akai con su carpeta `<nombre>_[ProjectData]`): el .zip, la carpeta
  que los contiene, el .xpj suelto (sin muestras, con aviso) y **la MPC directamente** (programa de Windows/Mac; con Melodee también la
  app de Android): con el **firmware de Akai**, la tarjeta en **Project › SD Card Access** (la MPC la monta como disco USB; el programa
  de escritorio la encuentra sola: cualquier disco con la carpeta `MPC-Sample`); con **Melodee**, por su web USB-C. Carpetas
  `MPC-Sample/Projects`, `Melodee/Projects` o toda la tarjeta; se baja el .xpj y sus muestras. Sin programa: instrucciones + «Abrir carpeta del proyecto».
  También abre **proyectos de la SP-404MK2** (zip o carpeta `PROJECT_xx`), los de la app (`.mpchead` / `.splive`) y los zip de Ableton que genera.
- **Editar como en SP Live Head**: bancos de pads **A–H** (como la MPC: 128 pads, 128 secuencias A–H), editor de muestra (inicio, fin, bucle, ONE SHOT · NOTE ON · LOOP, REVERSE, nivel
  en dB de la MPC, pan, tono ±24, fino, grupo de silencio 0–16, envolvente ATTACK/RELEASE sobre la onda), cargar varios audios,
  recortar, normalizar, copiar/mover pads, CHROMATIC y 16 VELOCITY, secuencias en el piano roll, tempo por secuencia o Master Tempo,
  cuantizar, swing, deshacer, grabar tocando (pantalla o MIDI de la MPC).
- **Exportar** a Ableton Live 12 (un Drum Rack por banco, canales, sin buses de la SP), a MIDI y a WAV/MP3; guardar en «Mis proyectos».
- **Convertir** (26.12.34, petición del usuario): «Exportar como proyecto de la MPC Sample (.zip)» (.xpj + `_[ProjectData]`) y
  «Exportar como proyecto de la SP-404MK2 (.zip)» (`PROJECT_01`); **«Enviar el proyecto a la MPC Sample…»**: a la tarjeta (SD Card
  Access) o a Melodee, siempre como proyecto nuevo en `MPC-Sample/Projects` («nombre 2» si ya existe; nunca sustituye).
- **Otras apps** (sh-core 1.8.2): menú ☰, «Enviar a…» y «Recibido» (id `mpchead`), copia de datos.

## Arquitectura — misma base que SP Live Head
Los archivos comunes se editan **solo en sp-live-head** y se copian aquí con `node tools/share.js` (desde sp-live-head; `--check`
dice si difieren): `js/core.js, template.js, model.js, als.js, live.js, audio.js, midi.js, library.js, export.js, edit.js, roll.js,
sampleed.js, ui.js`, `css/app.css`, `vendor/` y `tools/build-standalone.js`. Lo que cambia entre máquinas está en `js/machine.js`
(`SPL.MACHINE`) y en los archivos propios:
| Archivo | Qué hace |
|---|---|
| `js/machine.js` | La MPC Sample: pad 1 abajo a la izquierda (nota 36 + pad), grupos 0–16, tempo por secuencia, nivel de la MPC (100 = 0 dB), NOTE ON, sin BUS FX / PING-PONG / HOLD, MIDI (nota 36 + pad), textos |
| `js/mpc.js` (común) | `.xpj` ⇄ modelo (`SPL.mpc`: `decode`, `build`, `exportZip`; registra `SPL.formats.mpc`) |
| `js/sp404.js`, `js/spfile.js` (comunes) | Proyecto de la SP-404MK2 ⇄ modelo (`SPL.formats.sp`, `SPL.spfile.exportZip`) |
| `js/mpc-device.js` | `SPL.dev` de la MPC: ventana «Abrir de la MPC» (tarjeta en SD Card Access con `shDesktop.mpcCard`, o Melodee) y «Enviar el proyecto a la MPC Sample» |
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
- **Bancos**: solo A–H (`MACHINE.banks`). Cada pista de batería ocupa tantos bancos como bancos A–H de la MPC use. Con
  una sola pista, los mismos nombres (A = A); con varias, seguidos y con nombre (`P.bankLabels`: «KIT · A», «Bajos · A»); hasta 8 (el resto, con aviso).
  Al abrir un proyecto de la SP, los bancos I–J pasan a bancos libres A–H (o se pierden, con aviso): `model.fitMachine`.
- **Compás**: uno para todo el proyecto (`MACHINE.tsGlobal`): cambiarlo en una secuencia lo cambia en todas. En Ableton las pistas siguen llamándose «Banco A», «Banco B»… (para volver a abrir el zip).
- **Pads**: la rejilla de la app va como la MPC (pad 1 abajo a la izquierda); en Live, Drum Rack con nota 36 + pad (C1 = pad 1).
- **Secuencias**: la n es el patrón de la casilla n (1 = A01, 17 = B01), con su nombre si no es el de por defecto.
- **Tempo**: cada secuencia tiene el suyo (`P.tempo.pats`); «Tempo de: el proyecto (Master)» = Master Tempo.
- **Keygroup**: su primer instrumento con muestra, en un banco libre, como pad cromático (notas relativas a la nota raíz). Sin probar.
- **Pistas de audio** de la MPC: no se cargan (aviso).
- `P.mpc` y `pad.mpc` guardan de dónde sale cada cosa (pista, instrumento, capa, archivo).
- **MPC → SP-404MK2**: tempo por banco = el de la primera secuencia del banco (aviso si otras tienen otro); nivel por dB (100 → 127
  de la SP; por encima de 0 dB se queda en 127); grupos 11–16 → sin grupo; tono fuera de ±12 se recorta; NOTE ON → GATE.
- **SP-404MK2 → MPC**: una pista «KIT»; bancos I–J a bancos libres; pads cromáticos → copias afinadas en pads libres; el tempo de
  cada banco va a cada secuencia; BUS FX, PING-PONG, HOLD, VINYL y roll no existen en la MPC (aviso).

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

## Pruebas (`python3 tests/mpc_open.py`; crea los proyectos con `tests/make_xpj.py`; conversiones: `../sp-live-head/tests/convert.py`)
- `mpc_open.py`: zip, carpeta, .xpj suelto, gzip de dos miembros con Master Tempo, la MPC por USB-C (Melodee simulada: lista,
  baja el .xpj y sus 5 muestras, .mldp avisa), **la tarjeta en SD Card Access** (programa simulado: lista, abre, envía «demo 2» sin
  sustituir «demo» y se vuelve a abrir igual) y el navegador sin conexión directa; pads (bancos con nombre, End, NOTE ON, envolvente,
  24 bit estéreo 48 kHz, al revés, bucle, tono, grupo, +6 dB, pan), secuencias (orden del archivo distinto, tempo, 3/4, notas,
  velocidad, duración, nota silenciada fuera), rejilla con el pad 1 abajo, editor (NOTE ON, sin BUS FX, 16 grupos, dB), tempo
  por secuencia y Master Tempo, Ableton (validador, pistas, notas del Drum Rack, 5 WAV, vuelta a la app), MIDI, audio y `.mpchead`.
- `convert.py` (en sp-live-head): SP → MPC (estructura, cabecera, secuencias, tempo, 3/4, copias afinadas, 593 notas) abierto en las
  dos apps; MPC → SP (PADCONF, SMP, PTN, tempos 92/120, niveles, tono, grupo, GATE, REVERSE, 3/4); bancos I–J; compás único.
- La base común se prueba con las 24 pruebas de SP Live Head.

## Límites conocidos (26.12.34)
- **Proyectos de Melodee (.mldp)**: aún no se abren (formato binario «MELODEE1» con secciones; el lector de ellic-core
  `model/project_file.cpp`, MIT, se puede pasar a la app). Hace falta un proyecto de prueba del usuario.
- **Probado con proyectos hechos a partir de la plantilla de un proyecto real**, no con un .xpj guardado por la MPC del usuario.
- **USB-C con Melodee**: probado con una Melodee simulada que sigue su código (`web_app.cpp`), no con la MPC real. En el navegador
  (github.io) no se puede: hace falta el programa de Windows/Mac o la app de Android. En Android las muestras llegan en base64 (lento
  con proyectos grandes).
- **SD Card Access y conversiones** (26.12.34): probado con una tarjeta simulada (carpeta del ordenador) y con proyectos hechos por
  la app, **no con la MPC real ni con un .xpj guardado por ella**: puede que la MPC no abra el .xpj generado o que algún ajuste salga
  distinto. La búsqueda de la tarjeta necesita **el programa de escritorio nuevo** (cambio en el envoltorio, no basta con la web).
  El .xpj se escribe con una plantilla de un proyecto real (firmware 1.3/1.4).
- **Firmware de Akai por USB sin SD Card Access**: la MPC no ofrece archivos por USB (mpc-sample.local solo actualiza el firmware).
- **Envolvente**: ATTACK y RELEASE de la MPC (0–1) se pasan a la escala de la app (127 = 3 s) de forma aproximada; DECAY y SUSTAIN
  se guardan (`pad.mpcEnv`) pero no suenan.
- Filtro, capas (se usa la primera), Pad FX, efectos, Warp, Pad Link, chop guardado en el WAV y probabilidad de las notas: no se usan.
- Publicado el 05-12-2026: repo público con GitHub Pages; MPC-Head suelta (Windows, Mac, Android) y dentro de la plataforma SampledHead (Windows/Mac) y de la app única de Android, en la release `apps-v26.12.33` de SH-apps; lista de actualizaciones `mpc-head.json` al día.

## Historial de versiones
- **26.12.50 (14-12-2026): SampledHead App → SP Live Head y MPC-Head** (petición del usuario: mandar el generador o el Looper con sus sonidos y su secuencia). Generador: botón nuevo «Enviar a MPC-Head» (junto a «Enviar a SP Live Head»): batería, bajo y teclas, cada uno a su banco de pads, y la secuencia a un patrón/secuencia con su tempo. Looper: «Enviar a SP Live Head» y «Enviar a MPC-Head» (`lpToHead`): los pads que suenan (cada banco del sampler a su banco, en el mismo pad), el bajo y las teclas (16 sonidos cada uno, como en el generador) y las notas del bucle (pistas en silencio fuera, duración con la suelta en bajo/teclas/Gate). Menú: «⇢ Banco a MPC-Head». SP Live Head / MPC-Head (`acceptPack`, común): en la MPC el tempo va a la secuencia (antes quedaba en 90) y se abre la pista con notas para ver la secuencia al momento.
- **26.12.34** (08-12-2026) — **Firmware de Akai** (informe del usuario: «solo me conecta si tengo Melodee»): la tarjeta en SD Card
  Access se encuentra sola en el programa de escritorio (`mpccard.js` de SH-apps) y se abre o se le envían proyectos; sin programa,
  instrucciones y abrir la carpeta. **Convertir** a proyecto de la SP-404MK2 y de la MPC (zip) y **enviar** a la MPC (tarjeta o
  Melodee, proyecto nuevo). Abre proyectos de la SP. **Solo bancos A–H** (corrección del usuario) y **un compás** para todo el proyecto.
- **26.12.33** (05-12-2026) — **Primera versión.** Misma base que SP Live Head (archivos comunes + `js/machine.js`); abrir .xpj
  (zip, carpeta, suelto, la MPC por USB-C con Melodee); bancos por pista con nombre; secuencias con su tempo y compás; pad 1 abajo;
  NOTE ON; nivel en dB de la MPC; grupos 0–16; Ableton, MIDI, WAV/MP3 y `.mpchead`. Icono propio (la MPC Sample con la pegatina
  MPC-HEAD).
