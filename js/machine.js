/* MPC-Head — la máquina de esta app: Akai MPC Sample (firmware de Akai, proyectos .xpj, y Melodee, proyectos .mldp).
 * El resto de js/ es COMÚN con SP Live Head (misma base, mismo código): se edita en sp-live-head y se copia con
 * `node tools/share.js` desde allí. Lo propio de la MPC: este archivo, js/mpc.js (leer los proyectos) y js/mpc-device.js
 * (la MPC por USB-C a través de Melodee).
 * Cómo funciona la MPC Sample: fichas de Chuleta Beat («MPC Sample» y «MPC Sample · Melodee»), la guía de Melodee y el
 * código de ellic-core (MIT) de Melodee, que lee los .xpj (src/melodee/shell/mpc_project.cpp).
 */
window.SPL_MACHINE = {
  id: 'mpc', name: 'MPC Sample', app: 'MPC-Head', slug: 'mpc-head', key: 'mpchead', db: 'mpchead', ext: 'mpchead', me: 'mpchead',
  banks: 'ABCDEFGH',        // la MPC Sample: 8 bancos de pads A–H (128 pads, un solo kit) y 8 de secuencias A–H (128)
  formats: ['mpc', 'sp'],   // abre proyectos de la MPC y de la SP-404MK2 (en este orden)
  tsGlobal: true,           // un compás para todas las secuencias del proyecto (guía de Akai)
  padOrder: 'bottom',       // pad 1 abajo a la izquierda; nota del pad = 36 + pad (padNoteMap por defecto de la MPC)
  muteMax: 16,              // grupos de silencio de la MPC (whichMuteGroup 0–16)
  tempo: 'pattern',         // cada secuencia tiene su tempo (o el del proyecto con Master Tempo)
  levelScale: 'mpc', levelDefault: 100,      // nivel como lo enseña la MPC: 100 = 0 dB, 127 = +6 dB (Melodee model/sampler.h)
  pitchRange: 24,
  gateLabel: 'NOTE ON',     // la MPC llama Note On a lo que la SP llama GATE
  feat: { bus: false, pingpong: false, hold: false, vinyl: false, chromatic: true, usb: false, midi: true },
  deviceLabel: 'MPC Sample (tarjeta o Melodee)', deviceHint: 'SD Card Access (firmware de Akai) o USB-C con Melodee',
  folderLabel: 'Abrir carpeta del proyecto…',
  midiName: /MPC/i,
  midiNote: 'La MPC Sample manda por MIDI los pads del banco B (notas 52–67, canal 1): en la app tocan los pads del banco B (nota 36 + pad, como la MPC).',
  /* MIDI de la MPC: nota 36 + índice de pad (A01 = 36 … B01 = 52), como el padNoteMap por defecto de la MPC */
  midiPad: function (note, channel, M) {
    var x = note - 36; if (x < 0 || x > 159) return null;
    return M.padLabel(M.BANKS[Math.floor(x / 16)], x % 16);
  },
  patName: 'secuencia', patNames: 'secuencias'
};
