(() => {
    const root = window.EduQuestGame = window.EduQuestGame || {};

    class FeedbackManager {
        constructor() {
            this.layer = null;
            this.bannerLayer = null;
            this.flashNode = null;
            this._ensureLayers();
        }

        _ensureLayers() {
            if (this.layer) {
                return;
            }

            this.layer = document.createElement("div");
            this.layer.className = "eq-feedback-layer";
            this.layer.setAttribute("aria-hidden", "true");

            this.bannerLayer = document.createElement("div");
            this.bannerLayer.className = "eq-feedback-banner-layer";
            this.bannerLayer.setAttribute("aria-live", "polite");

            this.flashNode = document.createElement("div");
            this.flashNode.className = "eq-screen-flash";

            document.body.append(this.flashNode, this.layer, this.bannerLayer);
        }

        getPoint(anchor) {
            if (!anchor) {
                return { x: window.innerWidth / 2, y: window.innerHeight / 2 };
            }
            const rect = anchor.getBoundingClientRect();
            return {
                x: rect.left + rect.width / 2,
                y: rect.top + rect.height / 2,
            };
        }

        announce(text, options = {}) {
            const banner = document.createElement("div");
            banner.className = `eq-feedback-banner is-${options.kind || "info"}`;
            banner.textContent = text;
            this.bannerLayer.appendChild(banner);
            requestAnimationFrame(() => banner.classList.add("is-visible"));
            window.setTimeout(() => {
                banner.classList.remove("is-visible");
                window.setTimeout(() => banner.remove(), 260);
            }, options.duration || 1400);
        }

        floatingText(text, anchor, options = {}) {
            const point = this.getPoint(anchor);
            const node = document.createElement("div");
            node.className = `eq-floating-text is-${options.kind || "info"}`;
            node.textContent = text;
            node.style.left = `${point.x}px`;
            node.style.top = `${point.y}px`;
            this.layer.appendChild(node);
            requestAnimationFrame(() => node.classList.add("is-live"));
            window.setTimeout(() => node.remove(), options.duration || 900);
        }

        particleBurst(anchor, options = {}) {
            const point = this.getPoint(anchor);
            const count = options.count || 14;
            for (let index = 0; index < count; index += 1) {
                const particle = document.createElement("span");
                const angle = (Math.PI * 2 * index) / count;
                const distance = 36 + Math.random() * 48;
                const driftX = Math.cos(angle) * distance;
                const driftY = Math.sin(angle) * distance;
                particle.className = `eq-particle is-${options.kind || "success"}`;
                particle.style.left = `${point.x}px`;
                particle.style.top = `${point.y}px`;
                particle.style.setProperty("--eq-drift-x", `${driftX}px`);
                particle.style.setProperty("--eq-drift-y", `${driftY}px`);
                particle.style.setProperty("--eq-rotate", `${Math.random() * 220 - 110}deg`);
                this.layer.appendChild(particle);
                window.setTimeout(() => particle.remove(), 760);
            }
        }

        flash(kind = "success") {
            this.flashNode.className = `eq-screen-flash is-live is-${kind}`;
            window.setTimeout(() => {
                this.flashNode.classList.remove("is-live");
            }, 260);
        }

        shake(node) {
            if (!node) {
                return;
            }
            node.classList.remove("eq-shake");
            void node.offsetWidth;
            node.classList.add("eq-shake");
        }

        pulse(node) {
            if (!node) {
                return;
            }
            node.classList.remove("eq-pulse");
            void node.offsetWidth;
            node.classList.add("eq-pulse");
        }

        glow(node) {
            if (!node) {
                return;
            }
            node.classList.remove("eq-glow");
            void node.offsetWidth;
            node.classList.add("eq-glow");
        }

        eliminate(node) {
            if (!node) {
                return;
            }
            node.classList.add("eq-eliminate");
        }

        lock(node) {
            if (!node) {
                return;
            }
            node.classList.remove("eq-lock");
            void node.offsetWidth;
            node.classList.add("eq-lock");
        }

        reward(anchor, payload = {}) {
            const { xp = 0, token = 0, combo = 0, text = "" } = payload;
            if (text) {
                this.floatingText(text, anchor, { kind: combo ? "combo" : "success" });
            }
            if (xp) {
                this.floatingText(`+${xp} XP`, anchor, { kind: "success", duration: 1100 });
            }
            if (token) {
                this.floatingText(`+${token} TOK`, anchor, { kind: "token", duration: 1200 });
            }
            if (combo) {
                this.floatingText(`${combo}x COMBO`, anchor, { kind: "combo", duration: 1300 });
            }
            this.particleBurst(anchor, { kind: combo ? "combo" : "success", count: combo ? 22 : 16 });
        }

        countdown(text, options = {}) {
            const overlay = document.createElement("div");
            overlay.className = "eq-countdown";
            overlay.textContent = text;
            this.bannerLayer.appendChild(overlay);
            requestAnimationFrame(() => overlay.classList.add("is-visible"));
            window.setTimeout(() => overlay.remove(), options.duration || 820);
        }
    }

    root.feedback = root.feedback || new FeedbackManager();
})();
