# MPC-Head — Hoja de proyecto

Familia de apps de **Sampled Head**. **Versión actual:** 26.12.86 (23-12-2026, versión común de todas las apps) ·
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
sampleed.js, ui.js, sp404.js, spfile.js, mpc.js, melodee.js, koala.js, stretch.js, screens.js, padtools.js`, `css/app.css`, `vendor/` y `tools/build-standalone.js`. Lo que cambia entre máquinas está en `js/machine.js`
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

## Formato .mldp (Melodee) — desde 26.12.51
Fuente: **ellic-core** (Kerem Kilic, MIT: `src/melodee/model/project_file.cpp`, `sampler.h`, `limits.h`, `project.h`, `pattern.h`,
`shell/mpc_wav_slices.h`). Lector propio en `js/melodee.js` (común con SP Live Head). Comprobado con «Project 10» del usuario.
- «MELODEE1» + secciones `[4 letras][u32 longitud][contenido]`, little-endian; texto = u8 longitud + bytes; se salta lo desconocido.
- Pistas de plug-in (26.12.55): `TRAK` dice motor 0 y `PLGT` (u8 pista, u8 entrada) la hace PLUGIN; `PLUG`: u8 entrada, u16 + ruta, u32 + estado (CLAP: «MCLP» + el suyo), u32 id, texto nombre, u8 transporte, texto último preset.
- `PROJ` nombre, tempo en décimas, swing, tono, escala · `TPQN` pulsos por negra (sin ella 96; la app usa 960).
- `TRAK` pista t (16 pistas): motor (6 kit, 7 MIDI, 8 plugin, 9 keygroup, 10 audio), nombre, valores, mezcla, modulación, cadena
  de efectos y los pads A–D; `KITX` los pads E–H. Pad: muestra, inicio, fin (último fotograma, como el End de la MPC; 0 = el final),
  tono ±24, fino ±50 cents, nivel 0–127 (100 = 0 dB, la escala de la MPC), pan ±50, ONE SHOT / NOTE ON, reverse, grupo 0–16,
  envolvente 0–100 (tiempo = 1 ms · 10000^(v/100)). `PAD4`: loop, punto de loop o «Loop Lock», mono, filtro, warp.
- **Colores de los pads** (comprobado con «Project 10_1» del usuario, 15-12-2026): `PCOL` = u8 pista, u8 nº, y por pad u8 pad +
  u32 color 0x00RRGGBB (solo los pads con color propio; los demás, el color de la pista). `PKCL` igual: el color que traía el kit
  (el que Melodee ofrece para volver). En el proyecto del usuario: 2AC2FF (azul, el del kit), FFC145 (amarillo, B05–B08) y 5FD97A
  (verde, B09–B16). `TCOL`: color de cada pista (índice 0–16). La app los lee desde 26.12.52 (`pad.color`).
- `SMPL`/`SMPX`: ruta de la muestra en la tarjeta (`/media/<tarjeta>/Melodee/Projects/<nombre> Samples/x.wav`) y nombre.
- `EVNT` patrón p (128 por pista = A–H × 16) de la pista t: largo y notas (pulso, duración, tecla = 36 + pad, velocidad,
  probabilidad, banderas: 8 silenciada). `ELEN` notas largas; `PTCH` semitonos por nota (16 Levels Tune); `SLCE` corte + 1 (Chop;
  los cortes están en el bloque «atem» del WAV, JSON «Slice n» con Start/End). `TIME` compás (índice de una tabla de 26) y «BPM
  por patrón»; `TIM2` tempo de cada patrón; `PSIG` su compás (+1).
- En la app: cada pista de kit ocupa sus bancos (con una sola, los mismos nombres; con varias, seguidos y con nombre «Kit · A»);
  el patrón p de todas las pistas es el patrón p de la app; tono por nota → pad cromático; golpe de corte → copia del pad con
  ese corte en un pad libre; pistas MIDI, keygroup, plugin y audio no se cargan (aviso); swing, efectos y escenas no se usan.

- **Koala Sampler (.koala)** (26.12.56, lector común `js/koala.js`; comprobado con el proyecto del usuario, Koala 2.0.33 Android):
  zip con `song.json` (nombre), `sequence.json` (`bpm`, `beatsPerBar`, `swing`, 32 `sequences[i].noteSequence.pattern`
  = `{numBars, notes[]}`) y `sampler/sampler.json` (`pads[]`, `samples[]`) + `sampler/<sampleId>.wav`. Nota: `num` (pad 0–63),
  `timeOffset` en **4096 pulsos por negra** (16 384 por compás de 4/4; medido con el proyecto del usuario: charles cada 2048),
  `length` (mismas unidades), `vel` 0–127, `pitch` semitonos (→ pad cromático), `chance`, `subPad` (−1). Pad: `pad` "0"–"63"
  (banco = ÷16, A–D; pad 1 = el primero de Koala), `start`/`end` (último fotograma), `vol` lineal (1 = 0 dB), `pan` 0–1,
  `pitch`, `oneshot`/`looping`/`reverse`/`pingpong` como texto "true"/"false", `loopPoint`, `chokeGroup` (0 = ninguno),
  `attack`/`release` en segundos, `color` "#RRGGBB", `stretching` + `stretchLength` (negras → STRETCH, 26.12.58). Secuencia i →
  patrón i (A01–B16), tempo único. Sin pasar: probabilidad, sub-pads, automatización, efectos y EQ (avisos).

## Correspondencias en la app
- **Cambiar el nombre de proyectos de la tarjeta** (26.12.53, petición del usuario): «✎» junto a cada proyecto en la ventana de
  la MPC. Como la MPC y Melodee 0.18 (`ProjectStore::rename` + `carry_loops`): .xpj = «X.xpj» y «X_[ProjectData]» (las muestras se
  nombran sin la carpeta); .mldp = «X.mldp» y sus carpetas «X Loops», «X Prints», «X Audio», «X Samples» (el .mldp sigue nombrando
  «X Samples»: Melodee y la app buscan las muestras en la carpeta nueva). Nunca sustituye (si el nombre existe, avisa y no cambia
  nada). En la tarjeta (SD Card Access o lector) con `shDesktop.mpcCard.rename` (programa de escritorio 26.12.53 o posterior);
  por USB-C con Melodee, que no tiene «renombrar» en su web: copia con el nombre nuevo (`/upload`, `/mkdir`) y luego `/delete` de
  lo de antes. Si el proyecto abierto en la app venía de ese archivo, su nombre cambia también.
- **Colores de los pads** (26.12.52, petición del usuario): `pad.color` = 0xRRGGBB, de Melodee (`PCOL`) o del .xpj
  (`program.programPads`: `Universal`/`universalPad`, `PadsFollowTrackColour`, `pads.valueN`; ellic-core `pad_colours_of`).
  Se ve en los pads y se cambia en el editor del pad («COLOR»: selector, 8 muestras y «Sin color»); se guarda en `.mpchead`/`.splive`.
  **Ableton**: cada cadena del Drum Rack toma el color de la paleta de Live (70 colores) más parecido, y su nota (`Annotation`)
  guarda el exacto («Color #rrggbb») para volver a la app; una pista cuyos pads tienen todos el mismo color (y sus clips) toma ese
  color; un pad cromático colorea su pista Sampler. Desde 26.12.62 se escribe en el .xpj (`programPads`, `Universal` = false, `pads.valueN`); en la SP no (no tiene colores de pad).
- **Bancos**: solo A–H (`MACHINE.banks`). Cada pista de batería ocupa tantos bancos como bancos A–H de la MPC use. Con
  una sola pista, los mismos nombres (A = A); con varias, seguidos y con nombre (`P.bankLabels`: «KIT · A», «Bajos · A»); hasta 8 (el resto, con aviso).
  Al abrir un proyecto de la SP, los bancos I–J pasan a bancos libres A–H (o se pierden, con aviso): `model.fitMachine`.
- **Compás**: uno para todo el proyecto (`MACHINE.tsGlobal`): cambiarlo en una secuencia lo cambia en todas. En Ableton las pistas siguen llamándose «Banco A», «Banco B»… (para volver a abrir el zip).
- **Pads**: la rejilla de la app va como la MPC (pad 1 abajo a la izquierda); en Live, Drum Rack con nota 36 + pad (C1 = pad 1).
- **Orden de los pads entre máquinas** (26.12.60, regla): cada pad va al mismo SITIO de la rejilla, no al mismo número: pad 1 de
  la SP-404MK2 o de Koala (arriba a la izquierda) = pad 13 de la MPC; las notas lo siguen. Al abrir y al exportar en las dos direcciones.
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
   (keremimo/melodee-sample) y ellic-core para el formato. También: MPC-Sample-Toolkit (tarikcampos, MIT; límites de afinación
   comprobados en la máquina). MPC Sample Project Converter (Padbangers, CC BY-NC-ND) y MPC2Live (propietario) solo como fuente de
   datos/ideas: **nunca copiar su código**.
3. Sin funciones que la MPC no tenga (sin efectos).
4. Base IndexedDB `mpchead` sin versión fija; claves de localStorage `mpchead.*`; sin `prompt()`.
5. Versión común AA.MM.N (`SH-apps/scripts/version.py`: `js/core.js` y `sw.js`).
6. Licencia GPL-3.0 (como SP Live Head). Lo sacado de ellic-core es MIT (se cita arriba).
7. Entrega: zip numerado + standalone (`node tools/build-standalone.js`) + informe .txt automático + esta hoja.

## Pruebas (`python3 tests/mpc_open.py`, `tests/melodee_open.py` (proyectos de prueba: `tests/make_mldp.py`), `../sp-live-head/tests/koala_open.py`; crea los proyectos con `tests/make_xpj.py`; conversiones: `../sp-live-head/tests/convert.py`)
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
- **Proyectos de Melodee (.mldp)** (26.12.51): se abren con su carpeta «<nombre> Samples» (zip, carpeta o la tarjeta). Probado con
  «Project 10» del usuario y con uno de prueba hecho a partir del formato; **no con pistas keygroup, cortes ni tono por nota reales**.
  Solo se leen; guardar como .mldp, no. Pistas MIDI/keygroup/plugin/audio, swing, efectos y escenas no se cargan.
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
- **STRETCH** (26.12.58): `js/stretch.js` (común). Warp del .xpj (`warpEnable` + `tempo`) y de Melodee (PAD4 warp 1 + negras o tempo
  propio en décimas) se leen como STRETCH; al escribir el .xpj la muestra va consolidada (ya estirada), no con warp.
- Filtro, capas (se usa la primera), Pad FX, efectos, Pad Link, chop guardado en el WAV y probabilidad de las notas: no se usan.
- Publicado el 05-12-2026: repo público con GitHub Pages; MPC-Head suelta (Windows, Mac, Android) y dentro de la plataforma SampledHead (Windows/Mac) y de la app única de Android, en la release `apps-v26.12.33` de SH-apps; lista de actualizaciones `mpc-head.json` al día.

## Pendiente para la próxima versión (decidido por el usuario, 12-12-2026)
Ideas sacadas de los textos de MPC2Live 1.0 (análisis en `MPC2Live_analisis.md` del proyecto Beatmaking; su motor NO se abre:
la licencia lo prohíbe). Se hacen con ellic-core (MIT) y proyectos reales del usuario:
1. **Song → vista Arrangement de Live** (`data.songs[0].items[]`: `item.sequenceIndex`, `item.repeats`), con cambios de tempo.
2. **16 Levels Tune / Filter** por nota (ellic-core `mpc_project_save.cpp`: afinación 0,5 + semitonos/240; corte (8n − 1)/127).
3. **Cambios de tempo y automatización** de volumen y afinación dentro de la secuencia (eventos tipo 0; parámetro 256 = tempo, `(tempo/10 − 20)/979`).
4. **Volumen y pan del master** → pista Main de Live; compresor del master → Compressor de Live (opcional).
5. **Muestras AIFF** en `[ProjectData]` (Chrome no las decodifica: lector AIFF propio, también útil en SP Live Head).
6. **Chops de la MPC Sample** (de MPC Sample Project Converter 1.3.0-beta, ver `MPCSampleProjectConverter_analisis.md`): los cortes
   van en un bloque `slic` del WAV (uint16 versión, uint16 nº, registros de 14 B desde el byte 10; el primer uint32 de cada uno = fin
   del corte; el último acaba en el final). En «16 Levels» de chops todos los golpes van al mismo pad y el corte lo elige un
   modificador de la nota (`modifierValueN` × 127 = nº de corte). Hoy la app toca el pad entero en cada golpe: pasar cada corte a un
   pad libre (como los cromáticos) con sus notas, en un grupo de silencio común (el pad de la MPC es mono).
7. **Melodías con 16 Levels Tune**: notas con `EnumCerealisationWrapper(selectedModifierType)` = «Tuning (coarse)» y
   `modifierActiveState0` = true; semitonos = (`modifierValue0` − 0,5) × 240. Pasar el pad a cromático con esas notas.
8. **Warp**: `warpEnable`, `tempo` (de la muestra), `bpmLock`, `stretchPercentage` del instrumento. Con warp, la MPC Sample NO aplica
   la afinación del pad (comprobado de oído por ellos): no subir/bajar el tono de esos pads; en Live, Simpler con Warp y el tempo de la muestra.
9. **Filtro y envolventes**: `synthSection.filterData.value0` (`filterType`, `filterCutoff`, `filterResonance`, `filterEnvelopeAmount`…),
   `filterEnvelope`, y en la envolvente también `Hold`, `Decay`, curvas. A Simpler de Live. `layer.pitch` = afinación total (grueso + fino).
10. **Voces y mezclador del pad**: `monophonic`, `polyphony`; `mixable.mute/solo`; nota raíz del WAV en el bloque `smpl` (byte 12).
11. **Song**: `data.songs[].items[]` con las claves literales `"item.sequenceIndex"` y `"item.repeats"`, y `ignoreTempo`.
12. **Nombres repetidos** de secuencias («Sequence 01» en varias): numerarlas «(2)», «(3)» en orden de casilla. Abrir siempre en la secuencia 1.
13. **Revisar el escritor .xpj**: sin polifonía 1 heredada de la plantilla, una sola pista armada, afinación del programa a 0.
14. **Exportar a Ableton Move** (petición del usuario, 12-12-2026; en SP Live Head y en MPC-Head, código común en sp-live-head):
set `.ablbundle` (zip: `Samples/` → `Song.abl` → `BundleInfo.json`) reutilizando lo aprendido y **ya validado en un Move real** con
CrazyHead (`exportMove`, plantilla `MOVE_TPL` 1.8.6; ver `CrazyHead_Move_set.md` y `CrazyHead_1.8_tono_stems.md`) y SampledHead App
(`moveBundle`). Reglas sabidas: máx. 4 pistas; Drum Rack de 16 celdas (`drumCell`, notas desde 36 = `receivingNote`); clip en
`clipSlots[escena]` con `isPlaying: true` (sin él no arranca), tiempos en negras; **nunca dos notas del mismo tono que se toquen**
(hueco ≥ 0,0005; Move rechaza el set); `offVelocity` 0; colores de los sets reales; `Voice_Transpose` (semitonos), `Voice_Detune`
en semitonos ±0,5 (fino/100); pan ±50 (sin confirmar); volumen en dB; sin parámetro de reverse (hornear el WAV al revés); sin tono por
nota (celda extra con otro `Voice_Transpose`); WAV mono/estéreo 16 bit 48 kHz. Por decidir al hacerlo: qué 4 bancos/canales van a las
4 pistas (elegir en una ventana), patrones/secuencias → escenas, pads cromáticos (celdas afinadas), GATE/ONE SHOT/LOOP en `drumCell`,
un solo tempo por set (avisar si los patrones tienen otro).
15. **Afinación y región en el .xpj que escribimos** (de MPC-Sample-Toolkit, tarikcampos, **MIT**, comprobado en una MPC Sample
   real): límites de la máquina **grueso −24…+24 y fino −90…+90** (ahora escribimos ±36 y ±99, y en el instrumento); la afinación va
   en la **capa** (`coarseTune`, `fineTune` y `pitch` = semitonos en float), no en el instrumento. `layer.sliceIndex` = **129** cuando
   la región la marcan `sliceInfo.Start/End` de la capa (128 también existe, sin saber qué es; 0…N−1 = cortes del bloque `slic`).
   Entrada del banco de muestras: `{loadImpl 0, metadata {key, rootNote 60, tempo 0, tune 0}, name, path, version 1}` (ya lo hacemos).
   Al leer: fino ±90 en la MPC.
Pedir al usuario un .xpj guardado por su MPC con Song, notas de 16 Levels, un cambio de tempo y una muestra .aif.

## Historial de versiones
- **26.12.86** (23-12-2026) — **Proyecto de Ableton Live compatible con Live 12.3**: la plantilla venía de Live 12.4 y Live 12.3.2 no la abría («Necesitas Ableton Live 12.4.16…»). Rehecha con piezas de 12.3.2 (`tools/plantilla_live.py`, el mismo `js/template.js` que SP Live Head). Probado en el Live 12.3.2 del usuario: se abre sin avisos.
- **26.12.77** (22-12-2026) — **Ideas de SP Architect y arrastrar pads** (petición del usuario: «implementa las todas, tanto en SP Head como en
  MPC Head las que se puedan» y «poder arrastrar los sonidos entre pads… con la opción de mover o copiar»). Análisis de SP Architect
  en el Proyecto (`SPArchitect_analisis.md`; su licencia prohíbe descompilar: solo su web y su guía).
  · **Arrastrar un pad** a otro con el ratón o el dedo (más de ~14 px): sale su ficha y al soltar se abre «Copiar o mover» con ese
    destino y «Mover» elegido. Quedarse ~0,4 s sobre la pestaña de un banco cambia de banco. También en el MAPA. (`ui.js padDrag`)
  · **MAPA** (botón «▦ Mapa» y ☰ › Ayuda): todos los bancos a la vez, tocar para oír y elegir, arrastrar entre bancos, y el
    **espacio** del proyecto (MB, minutos de audio; con la SP conectada, el libre que dice la SP, sin comprobar).
  · **BPM y tonalidad** de cada muestra al cargarla (y «🎯 BPM y tono» en el editor): `padtools.js` (golpes + autocorrelación, y el
    número redondo de negras de un loop; cromagrama + perfiles de Krumhansl). Se ven en el pad; se guardan (`pad.bpm`, `pad.key`);
    el BPM va al tempo del pad de la SP (palabra 9, parámetro 0x6F, para BPM SYNC) y al .xpj (`metadata.tempo` y `key`).
  · **Trocear** (editor › «🔪 Trocear…»): 2, 4, 8 o 16 trozos, iguales, por nivel (en los silencios) o por golpes; se oyen uno a uno
    y se crean los pads de una vez (en pads libres o desde uno elegido). Cada pad usa su trozo de la misma muestra.
  · **Fundidos** de entrada y salida (lineal o curva), con deshacer. **MULTIPAD**: un pad repartido por los 16 de un banco (tono
    −8…+7 como CHROMATIC, volumen como 16 VELOCITY o pan), opcional con STRETCH. **Bounce** (☰ › Exportar): un patrón → audio
    en un pad libre (1, 2 o 4 vueltas, con o sin cola). **Teclado** (botón «⌨ Teclado»): 1–4 / Q–R / A–F / Z–V tocan los pads
    como se ven. **⇱ WAV** en el editor: arrastrarlo al escritorio o a un DAW saca la muestra (o tocarlo la descarga).
  · Guía de la máquina (Chuleta Beat) en ☰ › Ayuda.
  Pruebas nuevas: `tests/padtools_feat.py` (en sp-live-head; se pasa en las dos apps) y `tests/spmerge.py`. **No probado** en la SP ni en la MPC reales, ni el
  arrastre con un dedo en un móvil real (sí con toques simulados), ni sacar el WAV arrastrando en el programa de escritorio.
  · Pantallas de la SP: solo en SP Live Head (MPC-Head las conserva al abrir un proyecto de la SP y al volver a exportarlo a la SP).
- **26.12.62** (16-12-2026) — **Colores de los pads en el proyecto de la MPC Sample** (informe del usuario: «al exportar en MPC-Head un
  archivo de Koala, los colores no me los exporta; se ponen todos en azul en la MPC»). Antes no se escribían: la plantilla trae
  `programPads` con un solo color para todos (`Universal` = true, `universalPad` = 0x229ED0, azul). Ahora, si algún pad tiene color,
  `Universal` = false, `PadsFollowTrackColour` = false y `pads.valueN` = 0xRRGGBB de cada pad (n = banco·16 + pad; las copias afinadas
  de un cromático, el mismo color); los pads sin color, el azul de siempre. Vale para todo lo que se exporta a la MPC (Koala, SP,
  Melodee, proyectos de la app) y para «Enviar a la MPC». Prueba: `koala_open.py` (los colores vuelven al abrir el .xpj).
  **No probado en la MPC real** (ni con el firmware de Akai ni con Melodee): `Type` se deja como en la plantilla (4), sin saber qué es.
- **26.12.60** (16-12-2026) — **Cada pad en el mismo sitio al cambiar de máquina** (petición del usuario, con capturas de Koala, MPC-Head y SP
  Live Head: «deberíamos mantener el mismo orden, aunque cambie la numeración de los pads»). SP-404MK2 y Koala ponen el pad 1 arriba a
  la izquierda; la MPC Sample y Melodee, abajo. Ahora la fila de arriba sigue arriba: pad 1 de la SP/Koala ⇄ pad 13 de la MPC (pad n →
  `M.flipIndex(n)` = (3 − fila)·4 + columna, dentro de cada banco), y las notas de los patrones siguen a su pad (suena igual).
  `P.padOrder` dice de qué máquina son los números ('top' SP/Koala, 'bottom' MPC/Melodee; el `.splive`/`.mpchead` lo guarda);
  `model.fitMachine` los pasa a los de la app al abrir; `M.inOrder(P, orden)` hace una copia para escribir el proyecto de la otra
  máquina (`spfile.build` → 'top', `mpc.build` → 'bottom'). Vale para: Koala, SP y MPC/Melodee abiertos en la otra app, «Exportar
  como proyecto de la SP / de la MPC», «Enviar a la MPC» y el archivo de una app abierto en la otra (antes sus notas no
  coincidían con los pads). Ida y vuelta = igual. Ableton ya iba por sitio (Drum Rack). Arreglado también: SP Live Head abre `.mpchead`.
  Pruebas: `convert.py`, `koala_open.py`, `melodee_open.py` (posiciones y golpes por pad). No probado en las máquinas reales.
- **26.12.59** (16-12-2026) — **Arreglado: el proyecto de Koala no se abría en Android** (informe del usuario, programa de Android, con su
  «SAMPLED HEAD IS BACK-1»): Android guarda el archivo como «… .koala (1)» (añade « (1)» detrás de la extensión) y la app no lo
  reconocía. Ahora (`SPL.tidyFile`, común) se quita « (n)» del final y, si el archivo no tiene una extensión conocida, se mira el
  contenido (zip → .zip/.koala, «MELODEE1» → .mldp, gzip → .xpj). El selector acepta también `application/octet-stream`.
  Probado en navegador headless con «.koala (1)», «.koala(2)» y un archivo sin extensión, en las dos apps; no probado en el Android real.
- **26.12.58** (16-12-2026) — **STRETCH en los pads** (petición del usuario: «el stretch del koala… a Ableton se mantendría… a la SP-404MK2 y la MPC Sample se podría consolidar el sample al tempo del proyecto»).
  `pad.stretch = { beats }`: la parte inicio–fin dura N negras al tempo, sin cambiar el tono. Motor común `js/stretch.js` (WSOLA, el de CrazyHead «Ajustar al tempo»):
  · al tocar, el pad se estira al tempo del patrón que suena (caché por tempo; al exportar audio, al tempo de cada patrón);
  · editor de muestra: fila STRETCH (Activado/Apagado, negras, 1/2/4/8/16, tempo propio de la muestra);
  · a Ableton: Simpler/Sampler con Warp (Complex) y dos marcadores con el tempo de la muestra; al volver de Live, el Warp vuelve a ser STRETCH;
  · a la SP-404MK2 y a la MPC Sample: la muestra se **consolida** (se guarda ya estirada al tempo de los patrones que la tocan; si hay varios tempos, al más usado, con aviso). El proyecto abierto no cambia;
  · lectores: Koala (`stretching` + `stretchLength` negras), Melodee (PAD4 Warp «Seq» + negras o tempo propio) y .xpj (`warpEnable` + `tempo`).
  Prueba ampliada `tests/koala_open.py` (A09 8, A10 16, A11 8 negras; 12 s a 80 BPM; Warp en el .als validado; consolidado en SP y MPC).
  No probado: en Ableton real, en la SP real, en la MPC real, ni el warp de un .xpj o de un .mldp reales (solo por el formato).
- **26.12.56** (15-12-2026) — **Abre proyectos de Koala Sampler (.koala)** (petición del usuario, con su «SAMPLED HEAD IS BACK-1»,
  Koala 2.0.33 Android) **con sus bancos y sus secuencias**, para convertirlos a proyectos de la SP-404MK2 y de la MPC Sample
  (o a Ableton): el .koala, un zip que lo contiene o la carpeta descomprimida. Lector común `js/koala.js`; prueba `tests/koala_open.py`.
- **26.12.55** (15-12-2026) — **BassHead de Melodee → Ableton Live con su plugin** (petición del usuario: «si convertimos un proyecto
  de Melodee con el MPC Head, al pasarlo a Ableton ya lo tenemos con el plugin correcto y todos sus parámetros»). `melodee.js` lee
  `PLGT` (pista de plug-in) y `PLUG` (ruta, estado «MCLP» + el del plug-in, nombre); las pistas de BassHead (`…/BassHead/BassHead.clap`)
  pasan a `P.plugins` (`{t, name, plugin, state}`: el estado en texto, «basshead 1…») y sus notas a `pattern.plug[t]` (teclas tal
  cual, 36–99 = A01–D16 de BassHead; un patrón que solo toca BassHead también se crea). En Live (`live.js`, `L.pluginDevice`): una
  pista MIDI «BassHead · <nombre>» con un `PluginDevice` VST3 (Uid de JUCE con Smhd/Bshd: −1412567295, −1853687061, 1399679076,
  1114859620; `ProcessorState` = el estado en hex; envoltorio LomId…SourceContext copiado del Simpler de la plantilla de Live 12;
  lista de `Vst3Preset` como la de Ableton-Plugin-Fixer). Opción en «Exportar a Live 12»: sin marcar, la pista lleva solo las notas.
  El proyecto de la app (.zip) guarda `plugins` y `plug`. En la app no se ven ni se editan; al volver de Live se pierden (aviso).
  Prueba: `tests/basshead_live.py` (+ `make_mldp_basshead.py`), en las dos apps. **Sin probar en Ableton Live de verdad.**
- **26.12.53** (15-12-2026) — **Cambiar el nombre de los proyectos de la MPC** (petición del usuario, con «Huu», su proyecto
  renombrado en Melodee 0.18): «✎» en la ventana de la MPC, para .xpj y .mldp, en la tarjeta y por Melodee; como lo hacen la MPC y
  Melodee (con sus carpetas). El programa de escritorio encuentra también tarjetas con solo la carpeta «Melodee». Melodee 0.18.0
  revisada: el formato .mldp no cambia lo que lee la app.
- **26.12.52** (15-12-2026) — **Colores de los pads** (petición del usuario, con «Project 10_1» y «_2»): se leen de Melodee y de
  la MPC (.xpj), se ven y se cambian en la app, se guardan y **llegan a Ableton** (color de cada cadena del Drum Rack y de la pista),
  y vuelven del zip de Live. **Arreglado**: en MPC-Head, un zip de Live hecho por la app volvía con los pads en otro sitio (A01 → A13:
  se usaba la rejilla de la SP para las notas).
- **26.12.51** (15-12-2026) — **Abre proyectos de Melodee (.mldp)** (petición del usuario, con su «Project 10»): zip, carpeta,
  la tarjeta en SD Card Access o Melodee por USB-C (sus muestras por su ruta en la tarjeta). Pads, regiones, niveles, tono, grupos,
  loop, patrones con su tempo y compás, varias pistas de kit, tono por nota (cromático) y cortes de Chop (pads nuevos). Lector común
  `js/melodee.js`; prueba `tests/melodee_open.py`. Arreglado: avisos repetidos al abrir un proyecto de otra máquina.
- **26.12.50 (14-12-2026): SampledHead App → SP Live Head y MPC-Head** (petición del usuario: mandar el generador o el Looper con sus sonidos y su secuencia). Generador: botón nuevo «Enviar a MPC-Head» (junto a «Enviar a SP Live Head»): batería, bajo y teclas, cada uno a su banco de pads, y la secuencia a un patrón/secuencia con su tempo. Looper: «Enviar a SP Live Head» y «Enviar a MPC-Head» (`lpToHead`): los pads que suenan (cada banco del sampler a su banco, en el mismo pad), el bajo y las teclas (16 sonidos cada uno, como en el generador) y las notas del bucle (pistas en silencio fuera, duración con la suelta en bajo/teclas/Gate). Menú: «⇢ Banco a MPC-Head». SP Live Head / MPC-Head (`acceptPack`, común): en la MPC el tempo va a la secuencia (antes quedaba en 90) y se abre la pista con notas para ver la secuencia al momento.
- **26.12.34** (08-12-2026) — **Firmware de Akai** (informe del usuario: «solo me conecta si tengo Melodee»): la tarjeta en SD Card
  Access se encuentra sola en el programa de escritorio (`mpccard.js` de SH-apps) y se abre o se le envían proyectos; sin programa,
  instrucciones y abrir la carpeta. **Convertir** a proyecto de la SP-404MK2 y de la MPC (zip) y **enviar** a la MPC (tarjeta o
  Melodee, proyecto nuevo). Abre proyectos de la SP. **Solo bancos A–H** (corrección del usuario) y **un compás** para todo el proyecto.
- **26.12.33** (05-12-2026) — **Primera versión.** Misma base que SP Live Head (archivos comunes + `js/machine.js`); abrir .xpj
  (zip, carpeta, suelto, la MPC por USB-C con Melodee); bancos por pista con nombre; secuencias con su tempo y compás; pad 1 abajo;
  NOTE ON; nivel en dB de la MPC; grupos 0–16; Ableton, MIDI, WAV/MP3 y `.mpchead`. Icono propio (la MPC Sample con la pegatina
  MPC-HEAD).
