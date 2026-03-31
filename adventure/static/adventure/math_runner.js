(() => {
    const core = window.EduQuestGame || {};
    const ui = core.ui;
    const feedback = core.feedback;
    const sound = core.sound;
    const GameStateMachine = core.GameStateMachine;
    const TimerManager = core.TimerManager;

    const canvas = document.getElementById("runnerCanvas");
    const form = document.getElementById("runnerSubmitForm");
    const eventsPayload = document.getElementById("eventsPayload");
    const payload = ui?.safeJSON("runnerData", null);
    const text = ui?.safeJSON("runner-ui-text", {}) || {};
    const stageStack = document.getElementById("runnerStageStack");

    if (!canvas || !form || !eventsPayload || !payload || !Array.isArray(payload.questions) || !stageStack) {
        return;
    }

    const ctx = canvas.getContext("2d");
    const machine = new GameStateMachine({ initial: "intro" });
    const questions = [...payload.questions];
    const settings = payload.settings || {};
    const node = payload.node || {};

    const stageIntro = document.getElementById("runnerStageIntro");
    const stagePlay = document.getElementById("runnerStagePlay");
    const stagePause = document.getElementById("runnerStagePause");
    const stageResult = document.getElementById("runnerStageResult");
    const stageSummary = document.getElementById("runnerStageSummary");
    const startBtn = document.getElementById("startRunnerBtn");
    const pauseBtn = document.getElementById("pauseRunnerBtn");
    const resumeBtn = document.getElementById("resumeRunnerBtn");
    const restartBtn = document.getElementById("restartRunnerBtn");
    const replayBtn = document.getElementById("runnerReplayBtn");
    const submitBtn = document.getElementById("runnerSubmitBtn");

    const scoreNode = document.getElementById("runnerScore");
    const comboNode = document.getElementById("runnerCombo");
    const livesNode = document.getElementById("runnerLives");
    const speedNode = document.getElementById("runnerSpeed");
    const timeNode = document.getElementById("runnerTime");
    const progressFill = document.getElementById("runnerProgressFill");
    const timerTrack = document.getElementById("runnerTimerTrack");
    const timerFill = document.getElementById("runnerTimerFill");
    const timerState = document.getElementById("runnerTimerState");
    const stageLabel = document.getElementById("runnerStageLabel");
    const phaseBadge = document.getElementById("runnerPhaseBadge");
    const questionLabel = document.getElementById("runnerQuestionLabel");
    const questionSub = document.getElementById("runnerQuestionSub");
    const accuracyNode = document.getElementById("runnerAccuracy");
    const bestComboNode = document.getElementById("runnerBestCombo");
    const correctNode = document.getElementById("runnerCorrectCount");
    const multiplierNode = document.getElementById("runnerMultiplier");
    const hintText = document.getElementById("runnerHintText");
    const resultMark = document.getElementById("runnerResultMark");
    const resultTitle = document.getElementById("runnerResultTitle");
    const resultText = document.getElementById("runnerResultText");
    const summaryCorrect = document.getElementById("runnerSummaryCorrect");
    const summaryAccuracy = document.getElementById("runnerSummaryAccuracy");
    const summaryCombo = document.getElementById("runnerSummaryCombo");
    const summarySpeed = document.getElementById("runnerSummarySpeed");

    const lanes = [0.22, 0.5, 0.78];
    const state = {
        running: false,
        paused: false,
        finished: false,
        phase: "warmup",
        laneIndex: 1,
        targetLane: 1,
        playerX: 0,
        playerBaseY: 0,
        playerRadius: 26,
        jumpVelocity: 0,
        jumpOffset: 0,
        activeGate: null,
        questionIndex: 0,
        spawnCooldown: 0,
        answeredEvents: [],
        score: 0,
        combo: 0,
        bestCombo: 0,
        correctCount: 0,
        lives: Number(settings.maxLives || 3),
        speed: Number(settings.baseSpeed || 2.8),
        baseSpeed: Number(settings.baseSpeed || 2.8),
        topSpeed: Number(settings.baseSpeed || 2.8),
        remainingTime: Number(settings.timeLimit || 60) * 1000,
        totalTime: Number(settings.timeLimit || 60) * 1000,
        lastFrame: 0,
        shake: 0,
        particles: [],
        trails: [],
        countdownToken: 0,
        viewWidth: 960,
        viewHeight: 540,
    };

    function showStage(node, nextState) {
        ui.swapStage(stageStack, node);
        if (nextState) {
            machine.transition(nextState);
        }
    }

    function resizeCanvas() {
        const width = canvas.clientWidth || 960;
        const height = Math.max(420, Math.round(width * 0.58));
        const dpr = window.devicePixelRatio || 1;
        canvas.width = Math.round(width * dpr);
        canvas.height = Math.round(height * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        state.viewWidth = width;
        state.viewHeight = height;
        state.playerBaseY = height - 88;
        state.playerX = width * lanes[state.targetLane];
    }

    function totalMultiplier() {
        return 1 + Math.floor(state.combo / 3);
    }

    function laneCenter(index) {
        return state.viewWidth * lanes[index];
    }

    function updatePhase() {
        const ratio = state.questionIndex / Math.max(1, questions.length);
        if (ratio < 0.34) {
            state.phase = "warmup";
        } else if (ratio < 0.7) {
            state.phase = "rush";
        } else {
            state.phase = "finale";
        }
        const phaseBoost = state.phase === "warmup" ? 0 : state.phase === "rush" ? 1.2 : 2.4;
        const comboBoost = Math.min(2.6, state.combo * 0.18);
        state.speed = state.baseSpeed + phaseBoost + comboBoost;
        state.topSpeed = Math.max(state.topSpeed, state.speed);
        phaseBadge.textContent = text[state.phase] || state.phase;
        stageLabel.textContent = `${text.round || "Round"} ${Math.min(questions.length, state.questionIndex + 1)} / ${questions.length}`;
    }

    function emitTrail() {
        state.trails.push({
            x: state.playerX,
            y: state.playerBaseY - state.jumpOffset + 24,
            radius: 8 + Math.random() * 4,
            life: 1,
        });
        if (state.trails.length > 50) {
            state.trails.shift();
        }
    }

    function burst(x, y, kind) {
        for (let index = 0; index < 16; index += 1) {
            const angle = (Math.PI * 2 * index) / 16;
            const speed = 1.6 + Math.random() * 2.4;
            state.particles.push({
                x,
                y,
                vx: Math.cos(angle) * speed,
                vy: Math.sin(angle) * speed - 0.4,
                life: 1,
                kind,
            });
        }
    }

    function syncHud() {
        scoreNode.textContent = String(state.score);
        comboNode.textContent = String(state.combo);
        livesNode.textContent = String(state.lives);
        speedNode.textContent = state.speed.toFixed(1);
        timeNode.textContent = ui.formatTime(state.remainingTime);
        accuracyNode.textContent = `${state.answeredEvents.length ? Math.round((state.correctCount / state.answeredEvents.length) * 100) : 0}%`;
        bestComboNode.textContent = String(state.bestCombo);
        correctNode.textContent = String(state.correctCount);
        multiplierNode.textContent = `${totalMultiplier()}x`;
        ui.setProgress(progressFill, state.questionIndex / Math.max(1, questions.length));
        ui.setProgress(timerFill, state.remainingTime / Math.max(1, state.totalTime));
        const critical = state.remainingTime <= 10000;
        timerTrack.classList.toggle("is-critical", critical);
        timerState.textContent = critical ? (text.too_slow || "Too slow") : (text.playing || "Playing");
        hintText.textContent = `${text[state.phase] || state.phase} | ${text.combo || "Combo"} ${state.combo}`;
    }

    function setLane(index) {
        state.targetLane = ui.clamp(index, 0, 2);
    }

    function jump() {
        if (state.jumpOffset > 4) {
            return;
        }
        state.jumpVelocity = 13.8;
        sound?.play("click");
    }

    function nextGate() {
        if (state.activeGate || state.questionIndex >= questions.length) {
            return;
        }
        const item = questions[state.questionIndex];
        const width = state.viewWidth;
        state.activeGate = {
            id: item.id,
            text: item.text,
            answers: item.answers,
            correct: String(item.correct),
            correctLane: item.answers.findIndex((answer) => String(answer) === String(item.correct)),
            y: -118,
            height: 104,
            width: Math.min(190, width * 0.2),
            answered: false,
        };
        questionLabel.textContent = item.text;
        state.questionIndex += 1;
        updatePhase();
        questionSub.textContent = `${node.topic || ""} | ${text[state.phase] || state.phase}`;
        syncHud();
    }

    function resolveGate(kind) {
        const gate = state.activeGate;
        if (!gate || gate.answered) {
            return;
        }
        gate.answered = true;

        let selectedAnswer = "__skip__";
        if (kind === "collision") {
            selectedAnswer = String(gate.answers[state.laneIndex]);
        } else if (kind === "near_miss") {
            selectedAnswer = "__skip__";
        }

        state.answeredEvents.push({
            question_id: gate.id,
            selected_answer: selectedAnswer,
        });

        const centerX = laneCenter(state.laneIndex);
        const hitY = state.playerBaseY - 26;
        const isCorrect = kind === "collision" && selectedAnswer === gate.correct;

        if (isCorrect) {
            state.correctCount += 1;
            state.combo += 1;
            state.bestCombo = Math.max(state.bestCombo, state.combo);
            state.score += 10 * totalMultiplier();
            feedback?.flash("success");
            feedback?.reward(canvas, {
                xp: 10 * totalMultiplier(),
                token: state.combo >= 3 ? 1 : 0,
                combo: state.combo >= 2 ? state.combo : 0,
                text: text.correct || "Correct!",
            });
            sound?.play("correct");
            burst(centerX, hitY, "success");
            if (state.combo > 0 && state.combo % 5 === 0) {
                feedback?.announce(`${text.perfect || "Perfect streak"} ${state.combo}x`, { kind: "success", duration: 1300 });
                sound?.play("combo");
            }
        } else if (kind === "near_miss") {
            state.combo = 0;
            feedback?.announce(text.near_miss || "Near miss", { kind: "info", duration: 900 });
            feedback?.floatingText(text.near_miss || "Near miss", canvas, { kind: "info", duration: 850 });
            sound?.play("timer_warning");
            burst(centerX, hitY, "info");
        } else {
            state.combo = 0;
            state.lives -= 1;
            state.shake = 16;
            feedback?.flash("danger");
            feedback?.announce(text.wrong || "Wrong!", { kind: "info", duration: 900 });
            feedback?.shake(canvas.closest(".eq-question-card"));
            sound?.play("wrong");
            burst(centerX, hitY, "danger");
        }

        state.spawnCooldown = 360;
        syncHud();
    }

    function finishRun() {
        if (state.finished) {
            return;
        }
        state.finished = true;
        state.running = false;
        timer.stop();

        const total = state.answeredEvents.length || 1;
        const accuracy = Math.round((state.correctCount / total) * 100);
        const passed = state.score >= Number(node.pass_score || 100) || state.correctCount >= 8;

        resultMark.classList.toggle("is-danger", !passed);
        resultMark.innerHTML = passed ? '<i class="bi bi-trophy-fill"></i>' : '<i class="bi bi-arrow-repeat"></i>';
        resultTitle.textContent = passed ? (text.boss_success || text.mission_complete || "Mission complete") : (text.game_over || "Game over");
        resultText.textContent = `${text.correct || "Correct"} ${state.correctCount}/${total}`;
        showStage(stageResult, "result");
        sound?.play(passed ? "boss_success" : "wrong");

        summaryCorrect.textContent = `${state.correctCount}/${total}`;
        summaryAccuracy.textContent = `${accuracy}%`;
        summaryCombo.textContent = String(state.bestCombo);
        summarySpeed.textContent = state.topSpeed.toFixed(1);

        window.setTimeout(() => {
            showStage(stageSummary, "summary");
            submitBtn.focus();
        }, 1100);
    }

    const timer = new TimerManager({
        duration: state.totalTime,
        warningAt: 10000,
        onTick: ({ remaining }) => {
            state.remainingTime = remaining;
            syncHud();
        },
        onWarning: () => {
            sound?.play("timer_warning");
            feedback?.announce(text.too_slow || "Too slow", { kind: "info", duration: 900 });
        },
        onComplete: () => {
            finishRun();
        },
    });

    function resetState() {
        state.running = false;
        state.paused = false;
        state.finished = false;
        state.phase = "warmup";
        state.laneIndex = 1;
        state.targetLane = 1;
        state.playerX = laneCenter(1);
        state.jumpVelocity = 0;
        state.jumpOffset = 0;
        state.activeGate = null;
        state.questionIndex = 0;
        state.spawnCooldown = 0;
        state.answeredEvents = [];
        state.score = 0;
        state.combo = 0;
        state.bestCombo = 0;
        state.correctCount = 0;
        state.lives = Number(settings.maxLives || 3);
        state.speed = Number(settings.baseSpeed || 2.8);
        state.baseSpeed = Number(settings.baseSpeed || 2.8);
        state.topSpeed = state.baseSpeed;
        state.remainingTime = state.totalTime;
        state.lastFrame = 0;
        state.shake = 0;
        state.particles = [];
        state.trails = [];
        questionLabel.textContent = node.topic || "Runner";
        questionSub.textContent = text.tap_to_start || "Tap to start";
        updatePhase();
        syncHud();
    }

    function startCountdown(onComplete) {
        state.countdownToken += 1;
        const token = state.countdownToken;
        const steps = ["3", "2", "1", text.go || "GO"];
        steps.forEach((step, index) => {
            window.setTimeout(() => {
                if (token !== state.countdownToken) {
                    return;
                }
                feedback?.countdown(step, { duration: index === steps.length - 1 ? 520 : 720 });
                sound?.play(index === steps.length - 1 ? "mission_complete" : "click");
            }, index * 700);
        });
        window.setTimeout(() => {
            if (token === state.countdownToken) {
                onComplete();
            }
        }, steps.length * 700 - 80);
    }

    function startRun() {
        resetState();
        showStage(stagePlay, "active");
        startCountdown(() => {
            state.running = true;
            timer.reset(state.totalTime);
            nextGate();
        });
    }

    function pauseRun() {
        if (!state.running) {
            return;
        }
        state.running = false;
        timer.pause();
        showStage(stagePause, "paused");
    }

    function resumeRun() {
        showStage(stagePlay, "active");
        startCountdown(() => {
            state.running = true;
            timer.resume();
        });
    }

    function drawBackground(width, height) {
        const gradient = ctx.createLinearGradient(0, 0, 0, height);
        gradient.addColorStop(0, "#081528");
        gradient.addColorStop(1, "#102645");
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, width, height);

        ctx.fillStyle = "rgba(255,255,255,0.08)";
        for (let index = 0; index < 40; index += 1) {
            const x = ((index * 157) + state.score * 2) % width;
            const y = (index * 53 + state.questionIndex * 27) % height;
            ctx.fillRect(x, y, 2, 2);
        }

        ctx.strokeStyle = "rgba(110, 178, 255, 0.18)";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(width * 0.08, height);
        ctx.lineTo(width * 0.32, 0);
        ctx.moveTo(width * 0.92, height);
        ctx.lineTo(width * 0.68, 0);
        ctx.stroke();

        lanes.forEach((lane) => {
            const x = width * lane;
            ctx.strokeStyle = "rgba(110, 178, 255, 0.22)";
            ctx.lineWidth = 2;
            ctx.beginPath();
            ctx.moveTo(x, 0);
            ctx.lineTo(x, height);
            ctx.stroke();
        });
    }

    function drawTrails() {
        state.trails = state.trails.filter((trail) => trail.life > 0);
        state.trails.forEach((trail) => {
            trail.life -= 0.045;
            ctx.fillStyle = `rgba(82, 242, 212, ${trail.life * 0.35})`;
            ctx.beginPath();
            ctx.arc(trail.x, trail.y, trail.radius * trail.life, 0, Math.PI * 2);
            ctx.fill();
        });
    }

    function drawParticles() {
        state.particles = state.particles.filter((particle) => particle.life > 0);
        state.particles.forEach((particle) => {
            particle.x += particle.vx;
            particle.y += particle.vy;
            particle.vy += 0.08;
            particle.life -= 0.035;
            const color = particle.kind === "success" ? "61,220,151" : particle.kind === "danger" ? "255,107,107" : "84,166,255";
            ctx.fillStyle = `rgba(${color}, ${particle.life})`;
            ctx.beginPath();
            ctx.arc(particle.x, particle.y, 4 * particle.life, 0, Math.PI * 2);
            ctx.fill();
        });
    }

    function drawGate(width) {
        const gate = state.activeGate;
        if (!gate) {
            return;
        }
        gate.answers.forEach((answer, index) => {
            const center = laneCenter(index);
            const x = center - gate.width / 2;
            const isCorrectLane = index === gate.correctLane;
            const baseColor = isCorrectLane ? "61,220,151" : "84,166,255";
            const glow = state.phase === "finale" ? 0.2 : 0.12;
            ctx.fillStyle = `rgba(${baseColor}, ${gate.answered ? 0.14 : 0.2 + glow})`;
            ctx.strokeStyle = `rgba(${baseColor}, 0.82)`;
            ctx.lineWidth = 3;
            roundedRectPath(x, gate.y, gate.width, gate.height, 22);
            ctx.fill();
            ctx.stroke();

            ctx.fillStyle = "#ffffff";
            ctx.font = "700 22px Arial";
            ctx.textAlign = "center";
            ctx.fillText(String(answer), center, gate.y + 58);
            ctx.font = "600 12px Arial";
            ctx.fillStyle = "rgba(255,255,255,0.72)";
            ctx.fillText(`${index + 1}`, center, gate.y + 80);
        });
        ctx.textAlign = "left";
    }

    function roundedRectPath(x, y, width, height, radius) {
        const r = Math.min(radius, width / 2, height / 2);
        ctx.beginPath();
        ctx.moveTo(x + r, y);
        ctx.lineTo(x + width - r, y);
        ctx.arcTo(x + width, y, x + width, y + r, r);
        ctx.lineTo(x + width, y + height - r);
        ctx.arcTo(x + width, y + height, x + width - r, y + height, r);
        ctx.lineTo(x + r, y + height);
        ctx.arcTo(x, y + height, x, y + height - r, r);
        ctx.lineTo(x, y + r);
        ctx.arcTo(x, y, x + r, y, r);
        ctx.closePath();
    }

    function drawPlayer() {
        const targetX = laneCenter(state.targetLane);
        state.playerX += (targetX - state.playerX) * 0.18;
        const bob = Math.sin(performance.now() / 120) * 3;
        const y = state.playerBaseY - state.jumpOffset + bob;

        ctx.save();
        ctx.translate(state.playerX, y);
        ctx.fillStyle = state.combo >= 4 ? "#52f2d4" : "#54a6ff";
        ctx.shadowBlur = state.combo >= 4 ? 22 : 10;
        ctx.shadowColor = state.combo >= 4 ? "rgba(82,242,212,0.65)" : "rgba(84,166,255,0.45)";
        ctx.beginPath();
        ctx.arc(0, 0, state.playerRadius, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;

        ctx.fillStyle = "#0e1a2d";
        ctx.beginPath();
        ctx.arc(-7, -6, 3, 0, Math.PI * 2);
        ctx.arc(7, -6, 3, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = "rgba(255,255,255,0.36)";
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(-10, 12);
        ctx.lineTo(0, 18);
        ctx.lineTo(10, 12);
        ctx.stroke();
        ctx.restore();
    }

    function drawCanvasPrompt(width) {
        ctx.fillStyle = "#ffffff";
        ctx.font = "700 26px Arial";
        ctx.fillText(state.activeGate?.text || node.topic || "Runner", 24, 40);
        ctx.font = "600 14px Arial";
        ctx.fillStyle = "rgba(255,255,255,0.72)";
        ctx.fillText(`${text[state.phase] || state.phase} | ${totalMultiplier()}x`, 24, 62);
    }

    function loop(stamp) {
        const width = state.viewWidth;
        const height = state.viewHeight;

        if (!state.lastFrame) {
            state.lastFrame = stamp;
        }
        const delta = Math.min(34, stamp - state.lastFrame);
        state.lastFrame = stamp;

        if (state.jumpVelocity !== 0 || state.jumpOffset > 0) {
            state.jumpOffset = Math.max(0, state.jumpOffset + state.jumpVelocity);
            state.jumpVelocity -= 0.75;
            if (state.jumpOffset <= 0) {
                state.jumpOffset = 0;
                state.jumpVelocity = 0;
            }
        }

        if (state.running) {
            state.spawnCooldown = Math.max(0, state.spawnCooldown - delta);
            emitTrail();
            if (!state.activeGate && state.spawnCooldown <= 0) {
                nextGate();
            }
            if (state.activeGate) {
                state.activeGate.y += state.speed * (delta / 16);
                const hitLine = state.playerBaseY - 40;
                if (!state.activeGate.answered && state.activeGate.y + state.activeGate.height >= hitLine) {
                    if (state.jumpOffset > 48) {
                        resolveGate("near_miss");
                    } else {
                        resolveGate("collision");
                    }
                }
                if (state.activeGate.answered && state.activeGate.y > height + 140) {
                    state.activeGate = null;
                }
            }
            if (state.lives <= 0 || (state.questionIndex >= questions.length && !state.activeGate)) {
                finishRun();
            }
        }

        state.shake = Math.max(0, state.shake - 0.8);

        ctx.save();
        if (state.shake > 0) {
            ctx.translate((Math.random() - 0.5) * state.shake, (Math.random() - 0.5) * state.shake);
        }
        drawBackground(width, height);
        drawTrails();
        drawGate(width);
        drawPlayer();
        drawParticles();
        drawCanvasPrompt(width);
        ctx.restore();

        window.requestAnimationFrame(loop);
    }

    function handlePointer(clientX, clientY) {
        if (!state.running) {
            return;
        }
        const rect = canvas.getBoundingClientRect();
        const x = clientX - rect.left;
        const y = clientY - rect.top;
        if (y < rect.height * 0.45) {
            jump();
            return;
        }
        const lane = Math.floor((x / rect.width) * 3);
        setLane(lane);
    }

    let touchStart = null;

    canvas.addEventListener("pointerdown", (event) => {
        handlePointer(event.clientX, event.clientY);
    });

    canvas.addEventListener("touchstart", (event) => {
        const point = event.touches[0];
        touchStart = { x: point.clientX, y: point.clientY };
    }, { passive: true });

    canvas.addEventListener("touchend", (event) => {
        if (!touchStart) {
            return;
        }
        const point = event.changedTouches[0];
        const dx = point.clientX - touchStart.x;
        const dy = point.clientY - touchStart.y;
        if (Math.abs(dx) > 42) {
            setLane(state.targetLane + (dx > 0 ? 1 : -1));
        } else if (dy < -42) {
            jump();
        } else {
            handlePointer(point.clientX, point.clientY);
        }
        touchStart = null;
    }, { passive: true });

    window.addEventListener("keydown", (event) => {
        if (event.code === "ArrowLeft" || event.code === "KeyA" || event.key === "1") {
            setLane(0);
        } else if (event.code === "ArrowDown" || event.code === "KeyS" || event.key === "2") {
            setLane(1);
        } else if (event.code === "ArrowRight" || event.code === "KeyD" || event.key === "3") {
            setLane(2);
        } else if (event.code === "ArrowUp" || event.code === "KeyW" || event.code === "Space") {
            if (machine.getState() === "intro" || machine.getState() === "summary") {
                event.preventDefault();
                startRun();
            } else {
                jump();
            }
        } else if (event.code === "Escape" && machine.getState() === "active") {
            pauseRun();
        }
    });

    startBtn?.addEventListener("click", startRun);
    pauseBtn?.addEventListener("click", pauseRun);
    resumeBtn?.addEventListener("click", resumeRun);
    restartBtn?.addEventListener("click", startRun);
    replayBtn?.addEventListener("click", startRun);
    submitBtn?.addEventListener("click", () => {
        eventsPayload.value = JSON.stringify(state.answeredEvents);
        form.submit();
    });

    window.addEventListener("resize", resizeCanvas);
    resizeCanvas();
    resetState();
    showStage(stageIntro, "intro");
    window.requestAnimationFrame(loop);
})();
