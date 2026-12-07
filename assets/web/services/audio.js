/**
 * @fileoverview Motor de áudio 100% offline via Web Audio API para o Museu Bit a Bit.
 * Sintetiza música ambiente suave em estilo retro/museu, voz contínua feminina da guia
 * e efeitos sonoros sob medida para passos, navegação, carimbo e todas as dez oficinas.
 */

(function initMuseumAudio(global) {
  "use strict";

  const AudioCtx = global.AudioContext || global.webkitAudioContext || null;

  /** Converte nota MIDI para frequência em Hz. */
  const midiToHz = note => 440 * Math.pow(2, (note - 69) / 12);

  // Melodia suave em Dó Maior / Lá menor (16 compassos curtos, 32 tempos de colcheia).
  const MELODY = [
    72, 0, 76, 79, 76, 0, 74, 72,
    69, 0, 72, 76, 74, 0, 0, 0,
    72, 0, 76, 79, 81, 0, 79, 76,
    74, 0, 76, 74, 72, 0, 0, 0,
    76, 0, 79, 81, 79, 0, 76, 74,
    72, 0, 74, 76, 72, 0, 69, 0,
    69, 72, 74, 76, 74, 0, 72, 71,
    72, 0, 0, 0, 0, 0, 0, 0,
  ];

  // Baixo calmo acompanhando os acordes (C, Am, F, G, C).
  const BASS = [
    48, 0, 0, 0, 55, 0, 0, 0,
    45, 0, 0, 0, 52, 0, 0, 0,
    53, 0, 0, 0, 48, 0, 0, 0,
    55, 0, 0, 0, 48, 0, 0, 0,
    48, 0, 0, 0, 55, 0, 0, 0,
    45, 0, 0, 0, 52, 0, 0, 0,
    53, 0, 0, 0, 55, 0, 0, 0,
    48, 0, 0, 0, 48, 0, 0, 0,
  ];

  const STEP_SEC = 0.28;
  const BASE_MUSIC_VOL = 0.095;
  const DUCKED_MUSIC_VOL = 0.022;
  const BASE_SFX_VOL = 0.22;

  /** @type {AudioContext|null} */
  let ctx = null;
  /** @type {GainNode|null} */
  let musicGain = null;
  /** @type {GainNode|null} */
  let sfxGain = null;
  /** @type {AudioBuffer|null} */
  let noiseBuffer = null;
  /** @type {ArrayBuffer|null} */
  let doorRawBytes = null;
  /** @type {AudioBuffer|null} */
  let doorAudioBuffer = null;
  let doorDecodeStarted = false;

  const DOOR_AUDIO_URL = "/assets/web/audio/door-open.mp3";
  const DOOR_MAX_PLAY_SEC = 0.94;
  const DOOR_FADE_OUT_SEC = 0.14;

  // Pré-carrega o som real de porta em memória para tocar sem atraso ao clicar nas salas.
  if (typeof global.fetch === "function") {
    global
      .fetch(DOOR_AUDIO_URL)
      .then(res => (res.ok ? res.arrayBuffer() : null))
      .then(buf => {
        if (!buf) return;
        doorRawBytes = buf;
        if (ctx) decodeDoorAudio(ctx);
      })
      .catch(() => {});
  }

  function decodeDoorAudio(ac, playAfter = false) {
    if (!ac || !doorRawBytes || doorAudioBuffer || doorDecodeStarted) return;
    doorDecodeStarted = true;
    ac.decodeAudioData(doorRawBytes.slice(0))
      .then(decoded => {
        doorAudioBuffer = decoded;
        if (playAfter && sfxEnabled) playDoorBuffer(ac, decoded);
      })
      .catch(() => {
        doorDecodeStarted = false;
      });
  }

  let musicEnabled = true;
  let sfxEnabled = true;
  let ducked = false;
  let unlocked = false;

  /** @type {number|null} */
  let schedulerId = null;
  let nextNoteTime = 0;
  let stepIndex = 0;
  let footFlip = false;

  // Estado da conversa contínua da guia na tela de diálogo.
  let guideTalking = false;
  /** @type {number|null} */
  let guideTimer = null;
  let guidePhraseLeft = 0;
  let guidePhraseTotal = 0;
  let guidePitchIdx = 2;
  let guideLastLenKind = "";

  function ensureContext() {
    if (!AudioCtx) return null;
    if (!ctx) {
      ctx = new AudioCtx();
      musicGain = ctx.createGain();
      sfxGain = ctx.createGain();
      musicGain.gain.value = 0.0001;
      sfxGain.gain.value = sfxEnabled ? BASE_SFX_VOL : 0.0001;
      musicGain.connect(ctx.destination);
      sfxGain.connect(ctx.destination);

      // Buffer curto de ruído branco reutilizado para passos, cartões e obturador.
      const len = Math.floor(ctx.sampleRate * 0.25);
      noiseBuffer = ctx.createBuffer(1, len, ctx.sampleRate);
      const data = noiseBuffer.getChannelData(0);
      for (let i = 0; i < len; i++) {
        data[i] = Math.random() * 2 - 1;
      }
      decodeDoorAudio(ctx);
    }
    if (ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }
    return ctx;
  }

  function updateMusicVolume() {
    if (!ctx || !musicGain) return;
    const now = ctx.currentTime;
    const target = musicEnabled && !document.hidden ? (ducked ? DUCKED_MUSIC_VOL : BASE_MUSIC_VOL) : 0.0001;
    musicGain.gain.cancelScheduledValues(now);
    musicGain.gain.setTargetAtTime(target, now, 0.08);
  }

  function updateSfxVolume() {
    if (!ctx || !sfxGain) return;
    const now = ctx.currentTime;
    sfxGain.gain.cancelScheduledValues(now);
    sfxGain.gain.setTargetAtTime(sfxEnabled ? BASE_SFX_VOL : 0.0001, now, 0.03);
  }

  function scheduleMusicNote(freq, start, dur, type, peakGain, filterHz) {
    if (!ctx || !musicGain) return;
    const osc = ctx.createOscillator();
    const filter = ctx.createBiquadFilter();
    const env = ctx.createGain();

    osc.type = type;
    osc.frequency.setValueAtTime(freq, start);
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(filterHz, start);

    env.gain.setValueAtTime(0.0001, start);
    env.gain.linearRampToValueAtTime(peakGain, start + 0.025);
    env.gain.exponentialRampToValueAtTime(0.0001, start + dur);

    osc.connect(filter);
    filter.connect(env);
    env.connect(musicGain);

    osc.start(start);
    osc.stop(start + dur + 0.03);
  }

  function tickScheduler() {
    if (!ctx || !musicEnabled || document.hidden) return;
    const lookahead = 0.18;
    while (nextNoteTime < ctx.currentTime + lookahead) {
      const m = MELODY[stepIndex % MELODY.length];
      const b = BASS[stepIndex % BASS.length];
      if (m > 0) {
        scheduleMusicNote(midiToHz(m), nextNoteTime, STEP_SEC * 0.92, "triangle", 0.42, 1750);
      }
      if (b > 0) {
        scheduleMusicNote(midiToHz(b), nextNoteTime, STEP_SEC * 2.4, "sine", 0.38, 520);
      }
      nextNoteTime += STEP_SEC;
      stepIndex = (stepIndex + 1) % MELODY.length;
    }
  }

  function startMusicLoop() {
    if (!musicEnabled || !unlocked || document.hidden) return;
    const ac = ensureContext();
    if (!ac) return;
    updateMusicVolume();
    if (schedulerId !== null) return;
    nextNoteTime = ac.currentTime + 0.08;
    schedulerId = setInterval(tickScheduler, 100);
  }

  function stopMusicLoop() {
    if (schedulerId !== null) {
      clearInterval(schedulerId);
      schedulerId = null;
    }
    updateMusicVolume();
  }

  /**
   * Desbloqueia o AudioContext após o primeiro gesto do visitante.
   */
  function unlock() {
    if (!AudioCtx) return;
    unlocked = true;
    ensureContext();
    updateSfxVolume();
    if (musicEnabled) startMusicLoop();
    if (guideTalking && sfxEnabled && guideTimer === null) {
      scheduleNextGuideSyllable(80);
    }
  }

  /**
   * Toca um tom simples na saída de efeitos sonoros.
   */
  function tone(freq, { dur = 0.09, delay = 0, type = "triangle", gain = 0.5, freqEnd = null } = {}) {
    if (!sfxEnabled || !unlocked) return;
    const ac = ensureContext();
    if (!ac || !sfxGain) return;
    const start = ac.currentTime + delay;
    const osc = ac.createOscillator();
    const env = ac.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, start);
    if (freqEnd !== null) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(30, freqEnd), start + dur);
    }
    env.gain.setValueAtTime(0.0001, start);
    env.gain.linearRampToValueAtTime(gain, start + Math.min(0.012, dur * 0.25));
    env.gain.exponentialRampToValueAtTime(0.0001, start + dur);

    osc.connect(env);
    env.connect(sfxGain);
    osc.start(start);
    osc.stop(start + dur + 0.02);
  }

  /**
   * Toca um pulso curto de ruído filtrado (passos, estalos mecânicos, câmera).
   */
  function noise({ dur = 0.05, delay = 0, filterType = "lowpass", freq = 800, gain = 0.35 } = {}) {
    if (!sfxEnabled || !unlocked) return;
    const ac = ensureContext();
    if (!ac || !sfxGain || !noiseBuffer) return;
    const start = ac.currentTime + delay;
    const src = ac.createBufferSource();
    src.buffer = noiseBuffer;
    const filter = ac.createBiquadFilter();
    filter.type = filterType;
    filter.frequency.setValueAtTime(freq, start);
    const env = ac.createGain();
    env.gain.setValueAtTime(0.0001, start);
    env.gain.linearRampToValueAtTime(gain, start + 0.006);
    env.gain.exponentialRampToValueAtTime(0.0001, start + dur);

    src.connect(filter);
    filter.connect(env);
    env.connect(sfxGain);
    src.start(start);
    src.stop(start + dur + 0.02);
  }

  // --- Efeitos sonoros globais e de passos ---

  function playStep() {
    footFlip = !footFlip;
    const base = footFlip ? 145 : 168;
    noise({ dur: 0.045, filterType: "bandpass", freq: footFlip ? 520 : 640, gain: 0.26 });
    tone(base, { dur: 0.05, type: "sine", gain: 0.28, freqEnd: 72 });
  }

  function playClick() {
    tone(540, { dur: 0.045, type: "triangle", gain: 0.24, freqEnd: 620 });
  }

  function playLocked() {
    tone(190, { dur: 0.07, type: "triangle", gain: 0.42, freqEnd: 130 });
    tone(150, { dur: 0.09, delay: 0.08, type: "triangle", gain: 0.36, freqEnd: 110 });
  }

  function playDoorBuffer(ac, buffer) {
    if (!sfxGain || !buffer) return;
    const now = ac.currentTime;
    const playDur = Math.min(buffer.duration, DOOR_MAX_PLAY_SEC);
    const fadeStart = Math.max(0.05, playDur - DOOR_FADE_OUT_SEC);

    const src = ac.createBufferSource();
    src.buffer = buffer;

    const env = ac.createGain();
    env.gain.setValueAtTime(1.15, now);
    env.gain.setValueAtTime(1.15, now + fadeStart);
    env.gain.exponentialRampToValueAtTime(0.0001, now + playDur);

    src.connect(env);
    env.connect(sfxGain);
    src.start(now);
    src.stop(now + playDur + 0.02);
  }

  function playDoorOpen() {
    if (!sfxEnabled || !unlocked) return;
    const ac = ensureContext();
    if (!ac || !sfxGain) return;

    if (doorAudioBuffer) {
      playDoorBuffer(ac, doorAudioBuffer);
      return;
    }

    if (doorRawBytes && !doorDecodeStarted) {
      decodeDoorAudio(ac, true);
      return;
    }

    // Fallback instantâneo via elemento Audio caso o fetch/decode ainda esteja em andamento.
    if (typeof global.Audio === "function") {
      const el = new global.Audio(DOOR_AUDIO_URL);
      el.volume = Math.min(1, BASE_SFX_VOL * 1.15);
      el.play().catch(() => {});
      setTimeout(() => {
        el.pause();
        el.currentTime = 0;
      }, Math.round(DOOR_MAX_PLAY_SEC * 1000));
    }
  }

  function playSuccess() {
    tone(523.25, { dur: 0.1, type: "triangle", gain: 0.38 });
    tone(659.25, { dur: 0.14, delay: 0.08, type: "triangle", gain: 0.42 });
  }

  function playMistake() {
    tone(290, { dur: 0.11, type: "sawtooth", gain: 0.16, freqEnd: 240 });
    tone(220, { dur: 0.15, delay: 0.1, type: "sawtooth", gain: 0.15, freqEnd: 185 });
  }

  function playChallengeComplete() {
    const notes = [523.25, 659.25, 783.99, 1046.5];
    notes.forEach((hz, i) => {
      tone(hz, { dur: i === 3 ? 0.28 : 0.11, delay: i * 0.085, type: "triangle", gain: 0.4 });
    });
  }

  function playStamp() {
    // Batida firme do carimbo de borracha + brilho de confirmação.
    noise({ dur: 0.065, filterType: "lowpass", freq: 480, gain: 0.5 });
    tone(145, { dur: 0.09, type: "sine", gain: 0.5, freqEnd: 62 });
    tone(587.33, { dur: 0.1, delay: 0.085, type: "triangle", gain: 0.36 });
    tone(880, { dur: 0.16, delay: 0.16, type: "triangle", gain: 0.4 });
    tone(1174.66, { dur: 0.2, delay: 0.22, type: "sine", gain: 0.24 });
  }

  function playCompleteFanfare() {
    const notes = [523.25, 659.25, 783.99, 659.25, 1046.5];
    const delays = [0, 0.11, 0.22, 0.34, 0.45];
    const durs = [0.1, 0.1, 0.11, 0.1, 0.42];
    notes.forEach((hz, i) => {
      tone(hz, { dur: durs[i], delay: delays[i], type: "triangle", gain: 0.44 });
    });
  }

  // --- Efeitos sonoros específicos das 10 oficinas ---

  function playLoomPunch() {
    noise({ dur: 0.055, filterType: "bandpass", freq: 1450, gain: 0.38 });
    tone(320, { dur: 0.045, type: "triangle", gain: 0.28, freqEnd: 160 });
  }

  function playEniacTube() {
    tone(140, { dur: 0.32, type: "sine", gain: 0.34, freqEnd: 420 });
    tone(280, { dur: 0.26, delay: 0.08, type: "triangle", gain: 0.24, freqEnd: 560 });
  }

  function playEniacKnob(knobVal = 1) {
    noise({ dur: 0.03, filterType: "highpass", freq: 1800, gain: 0.28 });
    tone(380 + knobVal * 70, { dur: 0.06, type: "square", gain: 0.16 });
  }

  function playEniacCable(connected) {
    if (connected) {
      tone(340, { dur: 0.06, type: "triangle", gain: 0.36, freqEnd: 620 });
      noise({ dur: 0.035, delay: 0.04, filterType: "bandpass", freq: 1200, gain: 0.3 });
    } else {
      tone(460, { dur: 0.055, type: "triangle", gain: 0.28, freqEnd: 310 });
    }
  }

  function playEniacExecute() {
    // Pulsos de cálculo seguidos de impressão matricial retrô.
    for (let i = 0; i < 6; i++) {
      tone(440 + (i % 3) * 110, { dur: 0.055, delay: i * 0.11, type: "square", gain: 0.14 });
    }
    for (let i = 0; i < 7; i++) {
      noise({ dur: 0.04, delay: 0.85 + i * 0.14, filterType: "bandpass", freq: 1900, gain: 0.26 });
    }
  }

  function playShrinkSwap() {
    noise({ dur: 0.12, filterType: "bandpass", freq: 950, gain: 0.26 });
    tone(520, { dur: 0.14, delay: 0.04, type: "triangle", gain: 0.32, freqEnd: 780 });
  }

  function playWaferEtch() {
    tone(1100, { dur: 0.09, type: "sawtooth", gain: 0.13, freqEnd: 1650 });
    tone(880, { dur: 0.1, delay: 0.08, type: "triangle", gain: 0.28 });
  }

  function playChipFuse() {
    tone(260, { dur: 0.42, type: "triangle", gain: 0.32, freqEnd: 780 });
    tone(523.25, { dur: 0.22, delay: 0.38, type: "triangle", gain: 0.38 });
    tone(783.99, { dur: 0.28, delay: 0.5, type: "triangle", gain: 0.4 });
  }

  function playSwitchToggle(isOn) {
    noise({ dur: 0.028, filterType: "highpass", freq: 1600, gain: 0.25 });
    tone(isOn ? 640 : 420, { dur: 0.05, type: "square", gain: 0.14 });
  }

  function playTapeLoad() {
    for (let i = 0; i < 3; i++) {
      noise({ dur: 0.025, delay: i * 0.045, filterType: "bandpass", freq: 1500, gain: 0.24 });
    }
    tone(480, { dur: 0.08, delay: 0.12, type: "triangle", gain: 0.3 });
  }

  function playCpuStep() {
    tone(520, { dur: 0.07, type: "square", gain: 0.15 });
    tone(660, { dur: 0.09, delay: 0.07, type: "triangle", gain: 0.3 });
  }

  function playMicroSnap() {
    noise({ dur: 0.035, filterType: "bandpass", freq: 1100, gain: 0.34 });
    tone(440, { dur: 0.07, delay: 0.02, type: "triangle", gain: 0.34, freqEnd: 660 });
  }

  function playCableRotate() {
    tone(420, { dur: 0.055, type: "triangle", gain: 0.28, freqEnd: 560 });
  }

  function playUrnaKey(kind = "digit") {
    if (kind === "corrige") {
      tone(680, { dur: 0.07, type: "square", gain: 0.16, freqEnd: 520 });
    } else if (kind === "branco") {
      tone(920, { dur: 0.07, type: "sine", gain: 0.3 });
    } else {
      tone(1180, { dur: 0.055, type: "sine", gain: 0.28 });
    }
  }

  function playUrnaConfirm() {
    // Clássico "pilililim" característico da Urna Eletrônica Brasileira!
    const freqs = [1318.5, 1568, 1318.5, 1568, 1318.5, 1568];
    freqs.forEach((hz, i) => {
      tone(hz, { dur: 0.068, delay: i * 0.07, type: "sine", gain: 0.36 });
    });
  }

  function playPhoneCheck(step = 0) {
    if (step === 0) {
      // Bateria: som cristalino de smartphone ligando / recebendo carga.
      tone(523.25, { dur: 0.11, type: "sine", gain: 0.32 });
      tone(659.25, { dur: 0.11, delay: 0.065, type: "sine", gain: 0.34 });
      tone(783.99, { dur: 0.13, delay: 0.13, type: "triangle", gain: 0.32 });
      tone(1046.5, { dur: 0.22, delay: 0.19, type: "sine", gain: 0.36 });
      return;
    }
    if (step === 1) {
      // Câmera: bip suave de foco + clique mecânico do obturador em dois tempos.
      tone(1568, { dur: 0.035, type: "sine", gain: 0.22 });
      noise({ dur: 0.028, delay: 0.055, filterType: "bandpass", freq: 2800, gain: 0.46 });
      tone(260, { dur: 0.032, delay: 0.055, type: "triangle", gain: 0.32, freqEnd: 120 });
      noise({ dur: 0.035, delay: 0.11, filterType: "bandpass", freq: 1900, gain: 0.36 });
      tone(1318.5, { dur: 0.11, delay: 0.145, type: "sine", gain: 0.22 });
      return;
    }
    if (step === 2) {
      // Acelerômetro: giro fluido da tela com confirmação tátil.
      tone(440, { dur: 0.12, type: "sine", gain: 0.3, freqEnd: 740 });
      tone(659.25, { dur: 0.11, delay: 0.08, type: "triangle", gain: 0.28, freqEnd: 987.77 });
      tone(1174.66, { dur: 0.13, delay: 0.15, type: "sine", gain: 0.28 });
      return;
    }
    // Memória flash: confirmação cristalina de gravação.
    tone(783.99, { dur: 0.09, type: "sine", gain: 0.32 });
    tone(1046.5, { dur: 0.14, delay: 0.08, type: "triangle", gain: 0.36 });
    tone(1318.5, { dur: 0.18, delay: 0.16, type: "sine", gain: 0.3 });
  }

  function playRobotCmd() {
    tone(620, { dur: 0.05, type: "triangle", gain: 0.26, freqEnd: 740 });
  }

  function playRobotStep(idx = 0) {
    tone(320 + (idx % 4) * 35, { dur: 0.065, type: "square", gain: 0.14, freqEnd: 260 });
  }

  function playRobotBump() {
    noise({ dur: 0.09, filterType: "lowpass", freq: 340, gain: 0.42 });
    tone(140, { dur: 0.12, type: "sawtooth", gain: 0.2, freqEnd: 85 });
  }

  function playRobotDock() {
    [523.25, 659.25, 783.99, 1046.5].forEach((hz, i) => {
      tone(hz, { dur: 0.11, delay: i * 0.08, type: "sine", gain: 0.36 });
    });
  }

  // Formantes vocálicos femininos suaves (F1/F2) para síntese delicada de fala.
  const GUIDE_VOWELS = [
    { f1: 760, f2: 1520 }, // "a" suave
    { f1: 560, f2: 2180 }, // "e" claro
    { f1: 430, f2: 2480 }, // "i" delicado
    { f1: 540, f2: 1180 }, // "o" acolhedor
    { f1: 470, f2: 1840 }, // "e" fechado
  ];

  // Notas confortáveis de prosódia feminina (Hz) em escala maior gentil.
  const GUIDE_PITCHES = [349.23, 392.0, 415.3, 440.0, 466.16, 493.88, 523.25];

  function playGuideSyllable(baseHz, endHz, dur, vowelIdx, accent = 1) {
    if (!sfxEnabled || !unlocked || ducked || document.hidden) return;
    const ac = ensureContext();
    if (!ac || !sfxGain) return;

    const now = ac.currentTime;
    const vowel = GUIDE_VOWELS[vowelIdx % GUIDE_VOWELS.length];

    // Fonte glotal suave filtrada por dois formantes vocálicos (timbre feminino sem aspereza).
    const voiceSrc = ac.createOscillator();
    voiceSrc.type = "sawtooth";
    voiceSrc.frequency.setValueAtTime(baseHz, now);
    voiceSrc.frequency.exponentialRampToValueAtTime(Math.max(180, endHz), now + dur * 0.85);

    const warmth = ac.createOscillator();
    warmth.type = "sine";
    warmth.frequency.setValueAtTime(baseHz, now);
    warmth.frequency.exponentialRampToValueAtTime(Math.max(180, endHz), now + dur * 0.85);

    const f1 = ac.createBiquadFilter();
    f1.type = "bandpass";
    f1.frequency.setValueAtTime(vowel.f1, now);
    f1.Q.setValueAtTime(3.2, now);

    const f2 = ac.createBiquadFilter();
    f2.type = "bandpass";
    f2.frequency.setValueAtTime(vowel.f2, now);
    f2.Q.setValueAtTime(4.2, now);

    const smooth = ac.createBiquadFilter();
    smooth.type = "lowpass";
    smooth.frequency.setValueAtTime(2700, now);

    const g1 = ac.createGain();
    g1.gain.value = 0.62;
    const g2 = ac.createGain();
    g2.gain.value = 0.42;
    const gWarm = ac.createGain();
    gWarm.gain.value = 0.24;

    const env = ac.createGain();
    const peak = 0.36 * accent;
    env.gain.setValueAtTime(0.0001, now);
    env.gain.linearRampToValueAtTime(peak, now + 0.018);
    env.gain.setValueAtTime(peak * 0.86, now + dur * 0.56);
    env.gain.exponentialRampToValueAtTime(0.0001, now + dur);

    voiceSrc.connect(f1);
    voiceSrc.connect(f2);
    f1.connect(g1);
    f2.connect(g2);
    g1.connect(smooth);
    g2.connect(smooth);
    warmth.connect(gWarm);
    gWarm.connect(smooth);
    smooth.connect(env);
    env.connect(sfxGain);

    voiceSrc.start(now);
    warmth.start(now);
    voiceSrc.stop(now + dur + 0.03);
    warmth.stop(now + dur + 0.03);
  }

  function pickNextGuidePhraseLength() {
    // Alterna organicamente entre falas curtas, médias e longas para soar natural.
    const roll = Math.random();
    let kind;
    if (guideLastLenKind === "long") {
      kind = roll < 0.62 ? "short" : (roll < 0.88 ? "medium" : "long");
    } else if (guideLastLenKind === "short") {
      kind = roll < 0.45 ? "long" : (roll < 0.78 ? "medium" : "short");
    } else {
      kind = roll < 0.38 ? "short" : (roll < 0.68 ? "long" : "medium");
    }
    guideLastLenKind = kind;
    if (kind === "short") return 3 + Math.floor(Math.random() * 4);   // 3 a 6 sílabas
    if (kind === "medium") return 7 + Math.floor(Math.random() * 5);  // 7 a 11 sílabas
    return 12 + Math.floor(Math.random() * 8);                        // 12 a 19 sílabas
  }

  function scheduleNextGuideSyllable(delayMs) {
    clearTimeout(guideTimer);
    guideTimer = null;
    if (!guideTalking || !sfxEnabled || document.hidden) return;

    guideTimer = setTimeout(() => {
      guideTimer = null;
      if (!guideTalking || !sfxEnabled || document.hidden) return;

      if (guidePhraseLeft <= 0) {
        guidePhraseTotal = pickNextGuidePhraseLength();
        guidePhraseLeft = guidePhraseTotal;
      }

      const isPhraseEnd = guidePhraseLeft === 1;
      const isPhraseStart = guidePhraseLeft === guidePhraseTotal;
      // Em frases longas, faz uma pequena pausa de vírgula no meio.
      const isCommaPause =
        !isPhraseEnd &&
        !isPhraseStart &&
        guidePhraseTotal >= 11 &&
        guidePhraseLeft === Math.floor(guidePhraseTotal / 2) + 1;

      // Caminha suavemente pela escala (passos melódicos naturais, sem saltos bruscos).
      const delta = Math.floor(Math.random() * 3) - 1; // -1, 0 ou +1
      guidePitchIdx = Math.max(0, Math.min(GUIDE_PITCHES.length - 1, guidePitchIdx + delta));
      if (isPhraseStart && Math.random() < 0.5) {
        guidePitchIdx = 2 + Math.floor(Math.random() * 3);
      }

      const baseHz = GUIDE_PITCHES[guidePitchIdx] * (0.985 + Math.random() * 0.03);
      let inflection;
      if (isPhraseEnd) {
        // Terminação suave: desce acolhedoramente ou sobe levemente como pergunta simpática.
        inflection = Math.random() < 0.3 ? 1.08 : 0.89;
      } else if (isCommaPause) {
        inflection = 1.05;
      } else {
        inflection = 0.96 + Math.random() * 0.11;
      }

      const dur = isPhraseEnd
        ? 0.14 + Math.random() * 0.04
        : 0.085 + Math.random() * 0.045;
      const vowelIdx = Math.floor(Math.random() * GUIDE_VOWELS.length);
      const accent = isPhraseEnd ? 0.94 : (0.78 + Math.random() * 0.24);

      playGuideSyllable(baseHz, baseHz * inflection, dur, vowelIdx, accent);
      guidePhraseLeft--;

      let nextGap;
      if (isPhraseEnd) {
        nextGap = 250 + Math.floor(Math.random() * 270);
      } else if (isCommaPause) {
        nextGap = 180 + Math.floor(Math.random() * 90);
      } else {
        nextGap = 95 + Math.floor(Math.random() * 50);
      }
      scheduleNextGuideSyllable(nextGap);
    }, delayMs);
  }

  function startGuideTalk() {
    guideTalking = true;
    guidePhraseLeft = 0;
    guideLastLenKind = "";
    if (!sfxEnabled || !unlocked || document.hidden) return;
    if (guideTimer === null) {
      scheduleNextGuideSyllable(60);
    }
  }

  function stopGuideTalk() {
    guideTalking = false;
    if (guideTimer !== null) {
      clearTimeout(guideTimer);
      guideTimer = null;
    }
  }

  // --- Controles de estado ---

  function setMusicEnabled(enabled) {
    musicEnabled = Boolean(enabled);
    if (musicEnabled) {
      startMusicLoop();
    } else {
      stopMusicLoop();
    }
  }

  function setSfxEnabled(enabled) {
    sfxEnabled = Boolean(enabled);
    updateSfxVolume();
    if (!sfxEnabled) {
      if (guideTimer !== null) {
        clearTimeout(guideTimer);
        guideTimer = null;
      }
    } else if (guideTalking && unlocked && guideTimer === null) {
      scheduleNextGuideSyllable(80);
    }
  }

  function setDucking(isSpeaking) {
    ducked = Boolean(isSpeaking);
    updateMusicVolume();
  }

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      stopMusicLoop();
      if (guideTimer !== null) {
        clearTimeout(guideTimer);
        guideTimer = null;
      }
    } else {
      if (musicEnabled && unlocked) startMusicLoop();
      if (guideTalking && sfxEnabled && unlocked && guideTimer === null) {
        scheduleNextGuideSyllable(120);
      }
    }
  });

  // Desbloqueia áudio automaticamente na primeira interação do visitante.
  for (const evt of ["pointerdown", "keydown"]) {
    global.addEventListener(evt, unlock, { once: true, passive: true });
  }

  global.MuseumAudio = Object.freeze({
    supported: Boolean(AudioCtx),
    unlock,
    setMusicEnabled,
    setSfxEnabled,
    setDucking,
    playStep,
    playClick,
    playLocked,
    playDoorOpen,
    playSuccess,
    playMistake,
    playChallengeComplete,
    playStamp,
    playCompleteFanfare,
    playLoomPunch,
    playEniacTube,
    playEniacKnob,
    playEniacCable,
    playEniacExecute,
    playShrinkSwap,
    playWaferEtch,
    playChipFuse,
    playSwitchToggle,
    playTapeLoad,
    playCpuStep,
    playMicroSnap,
    playCableRotate,
    playUrnaKey,
    playUrnaConfirm,
    playPhoneCheck,
    playRobotCmd,
    playRobotStep,
    playRobotBump,
    playRobotDock,
    startGuideTalk,
    stopGuideTalk,
  });
})(window);
