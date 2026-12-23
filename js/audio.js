// Synthesized Irish Trad Pub Session Audio Engine (Web Audio API — zero external dependencies)
window.HSD = window.HSD || {};

window.HSD.Audio = (function () {
  let ctx = null;
  let muted = false;
  let musicTimer = null;
  let step = 0;

  // 6/8 Irish Trad Pub Jig in D Mixolydian / D Major (MIDI notes, 125ms per eighth note)
  // Phrase A + Phrase B (48 eighth-note steps = 8 lively bars!)
  const WHISTLE = [
    // Bar 1 (D)
    74, 78, 81, 83, 81, 78,
    // Bar 2 (G / A)
    79, 76, 74, 76, 74, 71,
    // Bar 3 (D)
    74, 78, 81, 86, 83, 81,
    // Bar 4 (A -> D)
    79, 78, 76, 74, 76, 74,
    // Bar 5 (C / G Mixolydian stomp!)
    72, 76, 79, 81, 79, 76,
    // Bar 6 (D)
    74, 78, 81, 81, 78, 74,
    // Bar 7 (G / A)
    79, 81, 83, 86, 83, 79,
    // Bar 8 (A -> D turnaround)
    81, 78, 76, 73, 74, 0
  ];

  // Banjo / guitar chords per bar (root + 5th + 3rd)
  const CHORD_BARS = [
    [50, 57, 62], // D
    [55, 62, 67], // G
    [50, 57, 62], // D
    [57, 64, 69], // A
    [48, 55, 60], // C
    [50, 57, 62], // D
    [55, 62, 67], // G
    [57, 64, 69]  // A
  ];

  function ensureCtx() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) ctx = new AC();
    }
    if (ctx && ctx.state === 'suspended') {
      ctx.resume().catch(() => {});
    }
    return ctx;
  }

  function midiToFreq(m) {
    return 440 * Math.pow(2, (m - 69) / 12);
  }

  function tone(freq, endFreq, dur, type = 'triangle', vol = 0.12, delay = 0) {
    if (muted) return;
    const c = ensureCtx();
    if (!c) return;
    const now = c.currentTime + delay;
    const osc = c.createOscillator();
    const gain = c.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(Math.max(25, freq), now);
    osc.frequency.exponentialRampToValueAtTime(Math.max(25, endFreq), now + dur);
    gain.gain.setValueAtTime(vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + dur);
    osc.connect(gain);
    gain.connect(c.destination);
    osc.start(now);
    osc.stop(now + dur + 0.01);
  }

  function noiseBurst(dur, vol = 0.14, delay = 0, hpFreq = 0) {
    if (muted) return;
    const c = ensureCtx();
    if (!c) return;
    const now = c.currentTime + delay;
    const bufferSize = Math.max(1, Math.floor(c.sampleRate * dur));
    const buffer = c.createBuffer(1, bufferSize, c.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      data[i] = (Math.random() * 2 - 1) * (1 - i / bufferSize);
    }
    const src = c.createBufferSource();
    src.buffer = buffer;
    const gain = c.createGain();
    gain.gain.setValueAtTime(vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + dur);
    if (hpFreq > 0) {
      const filt = c.createBiquadFilter();
      filt.type = 'highpass';
      filt.frequency.setValueAtTime(hpFreq, now);
      src.connect(filt);
      filt.connect(gain);
    } else {
      src.connect(gain);
    }
    gain.connect(c.destination);
    src.start(now);
  }

  // Tin whistle with light Irish ornament grace-note cut
  function playWhistle(midi, beatInBar) {
    const f = midiToFreq(midi);
    const isAccent = beatInBar === 0 || beatInBar === 3;
    const startF = isAccent ? midiToFreq(midi + 2) : f;
    tone(startF, f, 0.02, 'sine', 0.032); // quick cut/grace note
    tone(f, f * 1.002, 0.115, 'sine', isAccent ? 0.055 : 0.042, 0.014);
    tone(f * 2, f * 2, 0.085, 'triangle', 0.014, 0.014); // breathy harmonic
  }

  // Plucky banjo / acoustic guitar offbeat chop
  function playBanjoChop(chord, isBass) {
    if (isBass) {
      tone(midiToFreq(chord[0]), midiToFreq(chord[0]) * 0.99, 0.11, 'triangle', 0.048);
    } else {
      chord.forEach((n, idx) => {
        tone(midiToFreq(n + 12), midiToFreq(n + 12) * 0.995, 0.065, 'sawtooth', 0.014, idx * 0.008);
      });
    }
  }

  // Bodhrán Irish frame drum
  function playBodhran(accent) {
    if (accent === 'boom') {
      tone(128, 62, 0.14, 'sine', 0.11);
      noiseBurst(0.055, 0.028, 0, 350);
    } else if (accent === 'tap') {
      tone(220, 140, 0.065, 'triangle', 0.045);
      noiseBurst(0.035, 0.024, 0, 1400);
    }
  }

  function startMusic() {
    stopMusic();
    step = 0;
    musicTimer = setInterval(() => {
      if (muted) return;
      const beatInBar = step % 6;
      const bar = Math.floor(step / 6) % CHORD_BARS.length;
      const chord = CHORD_BARS[bar];

      const melNote = WHISTLE[step % WHISTLE.length];
      if (melNote > 0) playWhistle(melNote, beatInBar);

      // Bodhrán 6/8 jig pattern: BOOM - - BOOM - tap
      if (beatInBar === 0 || beatInBar === 3) {
        playBodhran('boom');
        playBanjoChop(chord, true);
      } else if (beatInBar === 1 || beatInBar === 2 || beatInBar === 4 || beatInBar === 5) {
        playBanjoChop(chord, false);
        if (beatInBar === 2 || beatInBar === 5) playBodhran('tap');
      }

      step++;
    }, 125);
  }

  function stopMusic() {
    if (musicTimer) {
      clearInterval(musicTimer);
      musicTimer = null;
    }
  }

  return {
    isMuted: () => muted,
    toggleMute() {
      muted = !muted;
      return muted;
    },
    startMusic,
    stopMusic,
    sfxLane: () => tone(280, 380, 0.055, 'sine', 0.07),
    sfxJump: () => tone(210, 560, 0.14, 'triangle', 0.13),
    sfxDuck: () => tone(300, 110, 0.11, 'sawtooth', 0.09),
    sfxPunchSwing: () => {
      tone(190, 75, 0.09, 'square', 0.1);
      noiseBurst(0.06, 0.08);
    },
    sfxPunchHit: () => {
      tone(140, 440, 0.13, 'sawtooth', 0.16);
      noiseBurst(0.11, 0.18);
    },
    sfxSeagull: () => {
      tone(980, 620, 0.12, 'sawtooth', 0.09);
      tone(840, 520, 0.1, 'sawtooth', 0.07, 0.09);
    },
    sfxGuitar: () => {
      tone(293.66, 293.66, 0.18, 'triangle', 0.085); // D
      tone(369.99, 369.99, 0.18, 'triangle', 0.075, 0.04); // F#
      tone(440.0, 440.0, 0.2, 'triangle', 0.075, 0.08); // A
    },
    sfxHorse: () => {
      tone(520, 740, 0.11, 'sawtooth', 0.055);
      tone(740, 420, 0.18, 'sawtooth', 0.05, 0.1);
    },
    sfxBikeBell: () => {
      tone(1820, 1800, 0.14, 'sine', 0.065);
      tone(1820, 1800, 0.14, 'sine', 0.065, 0.12);
    },
    sfxLuasBell: () => {
      // Classic Dublin Luas brass tram bell: DING - DING!
      tone(1180, 1170, 0.32, 'sine', 0.14);
      tone(2360, 2340, 0.22, 'triangle', 0.06);
      tone(1180, 1170, 0.36, 'sine', 0.14, 0.26);
      tone(2360, 2340, 0.24, 'triangle', 0.06, 0.26);
    },
    sfxPickup: () => {
      tone(523, 659, 0.09, 'sine', 0.12);
      tone(659, 1046, 0.12, 'sine', 0.12, 0.07);
    },
    sfxSpiceBag: () => {
      tone(440, 554, 0.1, 'square', 0.1);
      tone(554, 659, 0.1, 'square', 0.1, 0.08);
      tone(659, 880, 0.18, 'square', 0.12, 0.16);
    },
    sfxHit: () => {
      tone(160, 48, 0.25, 'sawtooth', 0.2);
      noiseBurst(0.18, 0.2);
    },
    sfxStart: () => {
      tone(293.66, 440, 0.09, 'triangle', 0.12);
      tone(440, 587.33, 0.16, 'triangle', 0.14, 0.08);
    }
  };
})();
