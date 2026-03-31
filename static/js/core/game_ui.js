(() => {
    const root = window.EduQuestGame = window.EduQuestGame || {};

    function clamp(value, min, max) {
        return Math.min(max, Math.max(min, value));
    }

    function lerp(start, end, amount) {
        return start + (end - start) * amount;
    }

    function shuffle(items) {
        const copy = [...items];
        for (let index = copy.length - 1; index > 0; index -= 1) {
            const swapIndex = Math.floor(Math.random() * (index + 1));
            [copy[index], copy[swapIndex]] = [copy[swapIndex], copy[index]];
        }
        return copy;
    }

    function formatTime(value) {
        const totalSeconds = Math.max(0, Math.ceil(value / 1000));
        const minutes = Math.floor(totalSeconds / 60);
        const seconds = totalSeconds % 60;
        return minutes > 0 ? `${minutes}:${String(seconds).padStart(2, "0")}` : `${seconds}s`;
    }

    function animateNumber(node, to, options = {}) {
        if (!node) {
            return;
        }
        const from = Number(node.dataset.value || node.textContent || 0);
        const duration = options.duration || 400;
        const start = performance.now();
        const formatter = options.formatter || ((value) => `${options.prefix || ""}${Math.round(value)}${options.suffix || ""}`);
        node.dataset.value = String(to);

        const step = (stamp) => {
            const progress = clamp((stamp - start) / duration, 0, 1);
            const eased = 1 - ((1 - progress) * (1 - progress) * (1 - progress));
            node.textContent = formatter(lerp(from, to, eased));
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                node.textContent = formatter(to);
            }
        };

        window.requestAnimationFrame(step);
    }

    function setProgress(node, value, options = {}) {
        if (!node) {
            return;
        }
        const clamped = clamp(value, 0, 1);
        node.style.setProperty("--eq-progress", `${clamped}`);
        if (node.classList.contains("eq-progress-fill") || node.classList.contains("eq-timer-fill")) {
            node.style.width = `${clamped * 100}%`;
        }
        if (options.labelNode) {
            options.labelNode.textContent = options.formatter ? options.formatter(clamped) : `${Math.round(clamped * 100)}%`;
        }
    }

    function swapStage(container, nextPanel) {
        if (!container || !nextPanel) {
            return;
        }
        Array.from(container.children).forEach((child) => {
            child.classList.add("eq-hidden");
            child.setAttribute("aria-hidden", "true");
        });
        nextPanel.classList.remove("eq-hidden");
        nextPanel.setAttribute("aria-hidden", "false");
        nextPanel.classList.remove("eq-stage-enter");
        void nextPanel.offsetWidth;
        nextPanel.classList.add("eq-stage-enter");
    }

    function bindInteractive(rootNode = document) {
        const sound = root.sound;
        rootNode.querySelectorAll("[data-eq-interactive]").forEach((node) => {
            if (node.dataset.eqBound === "true") {
                return;
            }
            node.dataset.eqBound = "true";

            node.addEventListener("pointerenter", () => {
                node.classList.add("is-hovered");
                sound?.play("hover");
            }, { passive: true });

            node.addEventListener("pointerleave", () => {
                node.classList.remove("is-hovered");
            }, { passive: true });

            node.addEventListener("pointerdown", () => {
                node.classList.add("is-pressed");
                sound?.play(node.dataset.sound || "click");
            }, { passive: true });

            const release = () => node.classList.remove("is-pressed");
            node.addEventListener("pointerup", release, { passive: true });
            node.addEventListener("pointercancel", release, { passive: true });
            node.addEventListener("blur", release, { passive: true });
        });
    }

    function bindTilt(rootNode = document) {
        rootNode.querySelectorAll("[data-eq-tilt]").forEach((node) => {
            if (node.dataset.eqTiltBound === "true") {
                return;
            }
            node.dataset.eqTiltBound = "true";
            const handleMove = (event) => {
                const rect = node.getBoundingClientRect();
                const px = (event.clientX - rect.left) / rect.width;
                const py = (event.clientY - rect.top) / rect.height;
                const rotateY = (px - 0.5) * 10;
                const rotateX = (0.5 - py) * 8;
                node.style.setProperty("--eq-rotate-x", `${rotateX.toFixed(2)}deg`);
                node.style.setProperty("--eq-rotate-y", `${rotateY.toFixed(2)}deg`);
            };
            const reset = () => {
                node.style.setProperty("--eq-rotate-x", "0deg");
                node.style.setProperty("--eq-rotate-y", "0deg");
            };
            node.addEventListener("pointermove", handleMove, { passive: true });
            node.addEventListener("pointerleave", reset, { passive: true });
            node.addEventListener("pointercancel", reset, { passive: true });
        });
    }

    function resolvePlayerRank(level) {
        if (level >= 20) {
            return "Champion";
        }
        if (level >= 12) {
            return "Master";
        }
        if (level >= 6) {
            return "Ranger";
        }
        return "Rookie";
    }

    function safeJSON(nodeId, fallback = null) {
        const node = document.getElementById(nodeId);
        if (!node) {
            return fallback;
        }
        try {
            return JSON.parse(node.textContent);
        } catch (error) {
            return fallback;
        }
    }

    root.ui = {
        animateNumber,
        bindInteractive,
        bindTilt,
        clamp,
        formatTime,
        lerp,
        resolvePlayerRank,
        safeJSON,
        setProgress,
        shuffle,
        swapStage,
    };
})();
