(() => {
    const root = window.EduQuestGame = window.EduQuestGame || {};

    class GameStateMachine {
        constructor(options = {}) {
            this.state = options.initial || "loading";
            this.handlers = new Map();
            this.anyHandlers = new Set();
        }

        getState() {
            return this.state;
        }

        on(state, handler) {
            if (state === "*") {
                this.anyHandlers.add(handler);
                return () => this.anyHandlers.delete(handler);
            }
            if (!this.handlers.has(state)) {
                this.handlers.set(state, new Set());
            }
            this.handlers.get(state).add(handler);
            return () => this.handlers.get(state)?.delete(handler);
        }

        transition(nextState, detail = {}) {
            if (this.state === nextState) {
                return;
            }
            const previous = this.state;
            this.state = nextState;
            const payload = { previous, next: nextState, detail };
            this.handlers.get(nextState)?.forEach((handler) => handler(payload));
            this.anyHandlers.forEach((handler) => handler(payload));
            document.dispatchEvent(
                new CustomEvent("eduquest:gamestate", {
                    detail: payload,
                }),
            );
        }
    }

    class TimerManager {
        constructor(options = {}) {
            this.duration = options.duration || 10000;
            this.remaining = this.duration;
            this.warningAt = options.warningAt ?? Math.min(5000, this.duration * 0.25);
            this.onTick = options.onTick || (() => {});
            this.onComplete = options.onComplete || (() => {});
            this.onWarning = options.onWarning || (() => {});
            this.running = false;
            this.frame = 0;
            this.lastStamp = 0;
            this.warningFired = false;
            this._loop = this._loop.bind(this);
        }

        start(duration) {
            if (duration != null) {
                this.duration = duration;
            }
            this.remaining = this.duration;
            this.warningFired = false;
            this.running = true;
            this.lastStamp = 0;
            this.frame = window.requestAnimationFrame(this._loop);
        }

        reset(duration) {
            this.stop();
            this.start(duration ?? this.duration);
        }

        pause() {
            this.running = false;
            if (this.frame) {
                window.cancelAnimationFrame(this.frame);
                this.frame = 0;
            }
        }

        resume() {
            if (this.running || this.remaining <= 0) {
                return;
            }
            this.running = true;
            this.lastStamp = 0;
            this.frame = window.requestAnimationFrame(this._loop);
        }

        stop() {
            this.running = false;
            if (this.frame) {
                window.cancelAnimationFrame(this.frame);
                this.frame = 0;
            }
            this.lastStamp = 0;
        }

        getProgress() {
            return this.duration > 0 ? this.remaining / this.duration : 0;
        }

        _loop(stamp) {
            if (!this.running) {
                return;
            }
            if (!this.lastStamp) {
                this.lastStamp = stamp;
            }
            const delta = stamp - this.lastStamp;
            this.lastStamp = stamp;
            this.remaining = Math.max(0, this.remaining - delta);
            const progress = this.getProgress();
            this.onTick({
                remaining: this.remaining,
                progress,
            });
            if (!this.warningFired && this.remaining <= this.warningAt) {
                this.warningFired = true;
                this.onWarning({
                    remaining: this.remaining,
                    progress,
                });
            }
            if (this.remaining <= 0) {
                this.running = false;
                this.onComplete();
                return;
            }
            this.frame = window.requestAnimationFrame(this._loop);
        }
    }

    root.GameStateMachine = GameStateMachine;
    root.TimerManager = TimerManager;
})();
