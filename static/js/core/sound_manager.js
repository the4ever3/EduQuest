(() => {
    const root = window.EduQuestGame = window.EduQuestGame || {};

    class SoundManager {
        constructor() {
            this.storageKey = "eduquest-sound-enabled";
            this.enabled = localStorage.getItem(this.storageKey) !== "off";
            this.audioContext = null;
            this.masterGain = null;
            this.hoverCooldownUntil = 0;
            this.unlockBound = false;
            this._bindUnlock();
        }

        _bindUnlock() {
            if (this.unlockBound) {
                return;
            }
            this.unlockBound = true;
            const unlock = () => this.ensureContext();
            window.addEventListener("pointerdown", unlock, { passive: true, once: true });
            window.addEventListener("keydown", unlock, { passive: true, once: true });
            window.addEventListener("touchstart", unlock, { passive: true, once: true });
        }

        ensureContext() {
            const AudioCtor = window.AudioContext || window.webkitAudioContext;
            if (!AudioCtor) {
                return null;
            }
            if (!this.audioContext) {
                this.audioContext = new AudioCtor();
                this.masterGain = this.audioContext.createGain();
                this.masterGain.gain.value = 0.12;
                this.masterGain.connect(this.audioContext.destination);
            }
            if (this.audioContext.state === "suspended") {
                this.audioContext.resume().catch(() => {});
            }
            return this.audioContext;
        }

        isEnabled() {
            return this.enabled;
        }

        setEnabled(enabled) {
            this.enabled = Boolean(enabled);
            localStorage.setItem(this.storageKey, this.enabled ? "on" : "off");
            document.dispatchEvent(
                new CustomEvent("eduquest:soundchange", {
                    detail: { enabled: this.enabled },
                }),
            );
        }

        toggle() {
            this.setEnabled(!this.enabled);
            if (this.enabled) {
                this.play("click");
            }
            return this.enabled;
        }

        bindToggle(button) {
            if (!button) {
                return;
            }
            const sync = () => {
                const enabled = this.isEnabled();
                const onLabel = button.dataset.soundOn || "Sound on";
                const offLabel = button.dataset.soundOff || "Sound off";
                const label = enabled ? onLabel : offLabel;
                button.setAttribute("aria-pressed", String(enabled));
                button.setAttribute("aria-label", label);
                button.title = label;
                button.classList.toggle("is-muted", !enabled);
                const icon = button.querySelector("[data-sound-icon]");
                if (icon) {
                    icon.className = enabled ? "bi bi-volume-up-fill" : "bi bi-volume-mute-fill";
                }
            };

            sync();
            button.addEventListener("click", () => {
                this.toggle();
                sync();
            });
            document.addEventListener("eduquest:soundchange", sync);
        }

        play(type, options = {}) {
            if (!this.enabled) {
                return;
            }
            const ctx = this.ensureContext();
            if (!ctx || !this.masterGain) {
                return;
            }

            switch (type) {
                case "hover":
                    if (Date.now() < this.hoverCooldownUntil) {
                        return;
                    }
                    this.hoverCooldownUntil = Date.now() + 120;
                    this._tone(620, 0.04, { type: "sine", gain: 0.12 });
                    break;
                case "click":
                    this._sequence([
                        { freq: 320, duration: 0.05, gain: 0.18, type: "triangle" },
                        { freq: 420, duration: 0.06, gain: 0.12, type: "triangle", delay: 0.04 },
                    ]);
                    break;
                case "correct":
                    this._sequence([
                        { freq: 520, duration: 0.08, gain: 0.16, type: "triangle" },
                        { freq: 680, duration: 0.08, gain: 0.18, type: "triangle", delay: 0.07 },
                        { freq: 840, duration: 0.11, gain: 0.15, type: "sine", delay: 0.15 },
                    ]);
                    break;
                case "wrong":
                    this._sequence([
                        { freq: 260, duration: 0.08, gain: 0.18, type: "sawtooth" },
                        { freq: 180, duration: 0.12, gain: 0.14, type: "square", delay: 0.06 },
                    ]);
                    this._noise(0.08, { gain: 0.04, highpass: 300 });
                    break;
                case "combo":
                    this._sequence([
                        { freq: 740, duration: 0.04, gain: 0.12, type: "triangle" },
                        { freq: 980, duration: 0.06, gain: 0.15, type: "triangle", delay: 0.03 },
                        { freq: 1220, duration: 0.08, gain: 0.12, type: "sine", delay: 0.08 },
                    ]);
                    break;
                case "level_unlock":
                    this._sequence([
                        { freq: 440, duration: 0.08, gain: 0.12, type: "triangle" },
                        { freq: 660, duration: 0.08, gain: 0.13, type: "triangle", delay: 0.08 },
                        { freq: 880, duration: 0.12, gain: 0.14, type: "triangle", delay: 0.16 },
                        { freq: 1320, duration: 0.2, gain: 0.12, type: "sine", delay: 0.28 },
                    ]);
                    break;
                case "timer_warning":
                    this._sequence([
                        { freq: 720, duration: 0.05, gain: 0.12, type: "square" },
                        { freq: 720, duration: 0.05, gain: 0.12, type: "square", delay: 0.15 },
                    ]);
                    break;
                case "mission_complete":
                    this._sequence([
                        { freq: 520, duration: 0.07, gain: 0.14, type: "triangle" },
                        { freq: 780, duration: 0.09, gain: 0.15, type: "triangle", delay: 0.08 },
                        { freq: 1040, duration: 0.12, gain: 0.18, type: "triangle", delay: 0.18 },
                        { freq: 1420, duration: 0.22, gain: 0.12, type: "sine", delay: 0.3 },
                    ]);
                    break;
                case "boss_success":
                    this._sequence([
                        { freq: 280, duration: 0.08, gain: 0.12, type: "sawtooth" },
                        { freq: 420, duration: 0.09, gain: 0.14, type: "sawtooth", delay: 0.09 },
                        { freq: 660, duration: 0.11, gain: 0.16, type: "triangle", delay: 0.18 },
                        { freq: 960, duration: 0.28, gain: 0.18, type: "triangle", delay: 0.3 },
                    ]);
                    break;
                case "certificate_earned":
                    this._sequence([
                        { freq: 640, duration: 0.07, gain: 0.13, type: "triangle" },
                        { freq: 960, duration: 0.09, gain: 0.15, type: "triangle", delay: 0.08 },
                        { freq: 1280, duration: 0.12, gain: 0.14, type: "sine", delay: 0.18 },
                        { freq: 1720, duration: 0.25, gain: 0.12, type: "sine", delay: 0.34 },
                    ]);
                    break;
                default:
                    this._tone(options.freq || 420, options.duration || 0.06, {
                        gain: options.gain || 0.12,
                        type: options.wave || "triangle",
                    });
                    break;
            }
        }

        _sequence(steps) {
            steps.forEach((step) => {
                this._tone(step.freq, step.duration, {
                    type: step.type,
                    gain: step.gain,
                    delay: step.delay || 0,
                });
            });
        }

        _tone(freq, duration, options = {}) {
            if (!this.audioContext || !this.masterGain) {
                return;
            }
            const {
                type = "sine",
                gain = 0.18,
                attack = 0.01,
                release = 0.12,
                delay = 0,
            } = options;
            const startAt = this.audioContext.currentTime + delay;
            const endAt = startAt + duration;
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();
            oscillator.type = type;
            oscillator.frequency.setValueAtTime(freq, startAt);
            gainNode.gain.setValueAtTime(0.0001, startAt);
            gainNode.gain.exponentialRampToValueAtTime(gain, startAt + attack);
            gainNode.gain.exponentialRampToValueAtTime(0.0001, endAt + release);
            oscillator.connect(gainNode);
            gainNode.connect(this.masterGain);
            oscillator.start(startAt);
            oscillator.stop(endAt + release + 0.02);
        }

        _noise(duration, options = {}) {
            if (!this.audioContext || !this.masterGain) {
                return;
            }
            const gainValue = options.gain || 0.04;
            const buffer = this.audioContext.createBuffer(1, this.audioContext.sampleRate * duration, this.audioContext.sampleRate);
            const data = buffer.getChannelData(0);
            for (let index = 0; index < data.length; index += 1) {
                data[index] = (Math.random() * 2 - 1) * 0.35;
            }

            const source = this.audioContext.createBufferSource();
            source.buffer = buffer;

            const filter = this.audioContext.createBiquadFilter();
            filter.type = "highpass";
            filter.frequency.value = options.highpass || 220;

            const gainNode = this.audioContext.createGain();
            const now = this.audioContext.currentTime;
            gainNode.gain.setValueAtTime(0.0001, now);
            gainNode.gain.exponentialRampToValueAtTime(gainValue, now + 0.01);
            gainNode.gain.exponentialRampToValueAtTime(0.0001, now + duration + 0.06);

            source.connect(filter);
            filter.connect(gainNode);
            gainNode.connect(this.masterGain);
            source.start(now);
            source.stop(now + duration + 0.08);
        }
    }

    root.sound = root.sound || new SoundManager();
})();
