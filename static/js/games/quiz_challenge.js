(() => {
    if (window.currentGameType !== "quiz_challenge") {
        return;
    }

    const core = window.EduQuestGame || {};
    const ui = core.ui;
    const feedback = core.feedback;
    const sound = core.sound;
    const GameStateMachine = core.GameStateMachine;
    const TimerManager = core.TimerManager;

    const form = document.getElementById("gameForm");
    const sessionInput = document.getElementById("sessionAnswerInput");
    const sessionData = ui?.safeJSON("game-session-data", null);
    const text = ui?.safeJSON("game-ui-text", {}) || {};
    const stageStack = document.getElementById("gameStageStack");

    if (!form || !sessionInput || !sessionData || !Array.isArray(sessionData.rounds) || !sessionData.rounds.length || !stageStack) {
        return;
    }

    const stageLoading = document.getElementById("gameStageLoading");
    const stageIntro = document.getElementById("gameStageIntro");
    const stagePlay = document.getElementById("gameStagePlay");
    const stagePause = document.getElementById("gameStagePause");
    const stageResult = document.getElementById("gameStageResult");
    const stageSummary = document.getElementById("gameStageSummary");
    const startBtn = document.getElementById("sessionStartBtn");
    const pauseBtn = document.getElementById("pauseGameBtn");
    const resumeBtn = document.getElementById("resumeGameBtn");
    const restartBtn = document.getElementById("restartSessionBtn");
    const replayBtn = document.getElementById("sessionReplayBtn");
    const submitBtn = document.getElementById("sessionSubmitBtn");
    const answerGrid = document.getElementById("answerGrid");
    const questionPrompt = document.getElementById("questionPrompt");
    const questionSubtitle = document.getElementById("questionSubtitle");
    const questionTag = document.getElementById("questionTag");
    const roundLabel = document.getElementById("gameRoundLabel");
    const phaseBadge = document.getElementById("gamePhaseBadge");
    const progressValue = document.getElementById("gameProgressValue");
    const progressFill = document.getElementById("gameProgressFill");
    const timerValue = document.getElementById("gameTimerValue");
    const timerFill = document.getElementById("gameTimerFill");
    const timerTrack = document.getElementById("gameTimerTrack");
    const timerState = document.getElementById("gameTimerState");
    const comboValue = document.getElementById("gameComboValue");
    const bestComboValue = document.getElementById("gameBestComboValue");
    const correctValue = document.getElementById("gameCorrectValue");
    const accuracyValue = document.getElementById("gameAccuracyValue");
    const scoreValue = document.getElementById("gameScoreValue");
    const summaryCorrectValue = document.getElementById("summaryCorrectValue");
    const summaryAccuracyValue = document.getElementById("summaryAccuracyValue");
    const summaryComboValue = document.getElementById("summaryComboValue");
    const summaryBonusValue = document.getElementById("summaryBonusValue");
    const resultMark = document.getElementById("sessionResultMark");
    const resultTitle = document.getElementById("sessionResultTitle");
    const resultText = document.getElementById("sessionResultText");
    const roundHintText = document.getElementById("roundHintText");

    const phases = {
        warmup: text.warmup || "Warmup",
        rush: text.rush || "Rush",
        finale: text.finale || "Finale",
    };

    const machine = new GameStateMachine({ initial: "loading" });
    const state = {
        roundIndex: 0,
        combo: 0,
        bestCombo: 0,
        correctCount: 0,
        quickHits: 0,
        comboHits: 0,
        scorePreview: 0,
        adaptiveFactor: 1,
        currentDuration: 0,
        locked: false,
        responses: [],
        countdownToken: 0,
    };

    const timer = new TimerManager({
        duration: 10000,
        warningAt: 5000,
        onTick: ({ remaining, progress }) => {
            timerValue.textContent = ui.formatTime(remaining);
            ui.setProgress(timerFill, progress);
            const critical = remaining <= Math.min(5000, state.currentDuration * 0.3);
            timerTrack.classList.toggle("is-critical", critical);
            timerState.textContent = critical ? (text.too_slow || "Too slow") : (text.playing || "Playing");
        },
        onWarning: () => {
            sound?.play("timer_warning");
            feedback?.announce(text.too_slow || "Too slow", { kind: "info", duration: 700 });
        },
        onComplete: () => {
            handleAnswer("__too_slow__", null, true);
        },
    });

    function showStage(node, nextState) {
        ui.swapStage(stageStack, node);
        if (nextState) {
            machine.transition(nextState);
        }
    }

    function currentRound() {
        return sessionData.rounds[state.roundIndex];
    }

    function computeDuration(round) {
        const phaseScale = round.phase === "warmup" ? 1.05 : round.phase === "rush" ? 0.92 : 0.8;
        const comboScale = ui.clamp(1 - Math.floor(state.combo / 3) * 0.04, 0.8, 1);
        return Math.round(ui.clamp((round.time_limit_ms || 16000) * phaseScale * comboScale * state.adaptiveFactor, 4500, 18000));
    }

    function updateProgress() {
        const total = sessionData.rounds.length;
        const current = Math.min(total, state.roundIndex + 1);
        progressValue.textContent = `${current} / ${total}`;
        roundLabel.textContent = `${text.round || "Round"} ${current}`;
        ui.setProgress(progressFill, state.roundIndex / total);
        comboValue.textContent = String(state.combo);
        bestComboValue.textContent = String(state.bestCombo);
        correctValue.textContent = String(state.correctCount);
        accuracyValue.textContent = `${state.responses.length ? Math.round((state.correctCount / state.responses.length) * 100) : 0}%`;
        scoreValue.textContent = String(state.scorePreview);
    }

    function registerResponse(round, answer, remainingMs) {
        state.responses.push({
            game_id: round.game_id,
            answer,
            timer_ms: state.currentDuration,
            remaining_ms: Math.round(remainingMs),
            phase: round.phase,
        });
    }

    function renderRound() {
        const round = currentRound();
        if (!round) {
            finishSession();
            return;
        }

        state.locked = false;
        state.currentDuration = computeDuration(round);
        timer.warningAt = Math.min(5000, state.currentDuration * 0.3);

        questionTag.textContent = `${text.question || "Question"} ${state.roundIndex + 1}`;
        questionPrompt.textContent = round.question;
        questionSubtitle.textContent = round.subject;
        phaseBadge.textContent = phases[round.phase] || round.phase;
        if (roundHintText) {
            roundHintText.textContent = `${phases[round.phase] || round.phase} | ${round.subject}`;
        }

        answerGrid.innerHTML = "";
        round.options.forEach((option, index) => {
            const card = document.createElement("button");
            card.type = "button";
            card.className = "eq-answer-card";
            card.setAttribute("data-eq-interactive", "");
            card.setAttribute("data-eq-tilt", "");
            card.innerHTML = `
                <span class="eq-answer-index">${String.fromCharCode(65 + index)}</span>
                <strong>${option}</strong>
                <small>${phases[round.phase] || round.phase}</small>
            `;
            card.addEventListener("click", () => handleAnswer(option, card, false));
            answerGrid.appendChild(card);
        });

        ui.bindInteractive(answerGrid);
        ui.bindTilt(answerGrid);
        updateProgress();
        showStage(stagePlay, "active");
        timer.reset(state.currentDuration);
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
                feedback?.countdown(step, { duration: index === steps.length - 1 ? 520 : 700 });
                sound?.play(index === steps.length - 1 ? "mission_complete" : "click");
            }, index * 680);
        });
        window.setTimeout(() => {
            if (token === state.countdownToken) {
                onComplete();
            }
        }, steps.length * 680 - 120);
    }

    function startSession() {
        timer.stop();
        state.roundIndex = 0;
        state.combo = 0;
        state.bestCombo = 0;
        state.correctCount = 0;
        state.quickHits = 0;
        state.comboHits = 0;
        state.scorePreview = 0;
        state.responses = [];
        state.adaptiveFactor = 1;
        updateProgress();
        showStage(stagePlay, "active");
        startCountdown(renderRound);
    }

    function revealRound(cardNodes, selectedCard, correctAnswer) {
        cardNodes.forEach((node) => {
            const value = node.querySelector("strong")?.textContent || "";
            node.classList.add("is-locked");
            if (value === String(correctAnswer)) {
                node.classList.add("is-correct");
            } else if (node === selectedCard) {
                node.classList.add("is-wrong");
            } else if (selectedCard && selectedCard !== node) {
                feedback?.eliminate(node);
            }
        });
    }

    function handleAnswer(answer, selectedCard, timedOut) {
        const round = currentRound();
        if (!round || state.locked) {
            return;
        }

        state.locked = true;
        timer.pause();

        const remaining = timer.remaining;
        const isCorrect = answer === round.correct_answer;
        const wasQuick = isCorrect && remaining >= state.currentDuration * 0.45;
        registerResponse(round, answer, remaining);

        const cardNodes = Array.from(answerGrid.querySelectorAll(".eq-answer-card"));
        revealRound(cardNodes, selectedCard, round.correct_answer);

        if (selectedCard) {
            feedback?.lock(selectedCard);
        }

        if (isCorrect) {
            state.correctCount += 1;
            state.combo += 1;
            state.bestCombo = Math.max(state.bestCombo, state.combo);
            state.scorePreview += 10 + Math.min(10, state.combo * 2);
            if (wasQuick) {
                state.quickHits += 1;
            }
            if (state.combo > 0 && state.combo % 5 === 0) {
                state.comboHits += 1;
                feedback?.announce(`${text.perfect || "Perfect streak"} ${state.combo}x`, { kind: "success", duration: 1300 });
                sound?.play("combo");
            }
            feedback?.flash("success");
            feedback?.reward(selectedCard || questionPrompt, {
                xp: 8 + Math.min(6, state.combo),
                token: state.combo >= 3 ? 1 : 0,
                combo: state.combo >= 2 ? state.combo : 0,
                text: text.correct || "Correct!",
            });
            feedback?.pulse(questionPrompt);
            sound?.play("correct");
            state.adaptiveFactor = ui.clamp(state.adaptiveFactor - (wasQuick ? 0.05 : 0.02), 0.78, 1.16);
        } else {
            state.combo = 0;
            state.scorePreview = Math.max(0, state.scorePreview - 2);
            state.adaptiveFactor = ui.clamp(state.adaptiveFactor + 0.08, 0.78, 1.22);
            feedback?.flash("danger");
            feedback?.announce(timedOut ? (text.too_slow || "Too slow") : (text.wrong || "Wrong!"), { kind: "info", duration: 900 });
            feedback?.shake(questionPrompt.closest(".eq-question-card"));
            sound?.play("wrong");
        }

        updateProgress();
        state.roundIndex += 1;

        window.setTimeout(() => {
            if (state.roundIndex >= sessionData.rounds.length) {
                finishSession();
            } else {
                renderRound();
            }
        }, isCorrect ? 760 : 980);
    }

    function finishSession() {
        timer.stop();
        const accuracy = state.responses.length ? Math.round((state.correctCount / state.responses.length) * 100) : 0;
        const bonus = Math.min(15, state.comboHits * 4 + state.quickHits);
        const finalScore = Math.min(100, accuracy + bonus);
        const passed = finalScore >= 70 || state.correctCount === sessionData.rounds.length;

        sessionInput.value = JSON.stringify({
            mode: "session",
            responses: state.responses,
        });

        resultMark.classList.toggle("is-danger", !passed);
        resultMark.innerHTML = passed ? '<i class="bi bi-trophy-fill"></i>' : '<i class="bi bi-arrow-repeat"></i>';
        resultTitle.textContent = passed ? (text.mission_complete || "Mission complete") : (text.game_over || "Game over");
        resultText.textContent = passed
            ? `${text.correct || "Correct"} ${state.correctCount}/${sessionData.rounds.length}`
            : `${text.wrong || "Wrong"} ${sessionData.rounds.length - state.correctCount}/${sessionData.rounds.length}`;
        showStage(stageResult, "result");
        sound?.play(passed ? "mission_complete" : "wrong");

        summaryCorrectValue.textContent = `${state.correctCount}/${sessionData.rounds.length}`;
        summaryAccuracyValue.textContent = `${finalScore}%`;
        summaryComboValue.textContent = String(state.bestCombo);
        summaryBonusValue.textContent = `+${bonus}`;

        window.setTimeout(() => {
            showStage(stageSummary, "summary");
            submitBtn.focus();
        }, 1100);
    }

    function pauseSession() {
        if (machine.getState() !== "active") {
            return;
        }
        timer.pause();
        showStage(stagePause, "paused");
    }

    function resumeSession() {
        showStage(stagePlay, "active");
        startCountdown(() => timer.resume());
    }

    startBtn?.addEventListener("click", startSession);
    pauseBtn?.addEventListener("click", pauseSession);
    resumeBtn?.addEventListener("click", resumeSession);
    restartBtn?.addEventListener("click", startSession);
    replayBtn?.addEventListener("click", startSession);

    document.addEventListener("keydown", (event) => {
        if (machine.getState() === "active" && /^[1-4]$/.test(event.key)) {
            const index = Number(event.key) - 1;
            const card = answerGrid.querySelectorAll(".eq-answer-card")[index];
            card?.click();
        } else if ((machine.getState() === "intro" || machine.getState() === "summary") && event.code === "Space") {
            event.preventDefault();
            startSession();
        } else if (machine.getState() === "active" && event.code === "Escape") {
            pauseSession();
        }
    });

    form.addEventListener("submit", () => {
        timer.stop();
        machine.transition("reward_summary");
    });

    showStage(stageIntro, "intro");
    window.setTimeout(() => {
        if (stageLoading) {
            stageLoading.classList.add("eq-hidden");
        }
    }, 30);
})();
