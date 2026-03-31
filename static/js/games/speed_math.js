(() => {
    if (window.currentGameType !== "speed_math") {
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
    const answerInput = document.getElementById("speedAnswerInput");
    const answerSubmit = document.getElementById("speedSubmitBtn");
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
    const tokenValue = document.getElementById("gameTokenValue");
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
        responses: [],
        countdownToken: 0,
        locked: false,
    };

    const timer = new TimerManager({
        duration: 10000,
        warningAt: 4000,
        onTick: ({ remaining, progress }) => {
            timerValue.textContent = ui.formatTime(remaining);
            ui.setProgress(timerFill, progress);
            const critical = remaining <= Math.min(10000, state.currentDuration * 0.5);
            timerTrack.classList.toggle("is-critical", critical);
            timerState.textContent = critical ? (text.too_slow || "Too slow") : `${Math.max(1, currentMultiplier())}x`;
        },
        onWarning: () => {
            sound?.play("timer_warning");
            feedback?.announce(text.too_slow || "Too slow", { kind: "info", duration: 700 });
        },
        onComplete: () => {
            submitAnswer("__too_slow__", true);
        },
    });

    function currentRound() {
        return sessionData.rounds[state.roundIndex];
    }

    function currentMultiplier() {
        return 1 + Math.floor(state.combo / 3);
    }

    function showStage(node, nextState) {
        ui.swapStage(stageStack, node);
        if (nextState) {
            machine.transition(nextState);
        }
    }

    function computeDuration(round) {
        const phaseScale = round.phase === "warmup" ? 1.05 : round.phase === "rush" ? 0.84 : 0.72;
        const comboScale = ui.clamp(1 - Math.floor(state.combo / 2) * 0.05, 0.7, 1);
        return Math.round(ui.clamp((round.time_limit_ms || 14000) * phaseScale * comboScale * state.adaptiveFactor, 3200, 16000));
    }

    function updateHud() {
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
        if (tokenValue) {
            tokenValue.textContent = `${currentMultiplier()}x`;
        }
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

    function startCountdown(onComplete) {
        state.countdownToken += 1;
        const token = state.countdownToken;
        const steps = ["3", "2", "1", text.go || "GO"];
        steps.forEach((step, index) => {
            window.setTimeout(() => {
                if (token !== state.countdownToken) {
                    return;
                }
                feedback?.countdown(step, { duration: index === steps.length - 1 ? 520 : 680 });
                sound?.play(index === steps.length - 1 ? "mission_complete" : "click");
            }, index * 620);
        });
        window.setTimeout(() => {
            if (token === state.countdownToken) {
                onComplete();
            }
        }, steps.length * 620 - 120);
    }

    function renderRound() {
        const round = currentRound();
        if (!round) {
            finishSession();
            return;
        }

        state.locked = false;
        state.currentDuration = computeDuration(round);
        timer.warningAt = Math.min(10000, state.currentDuration * 0.5);
        questionTag.textContent = `${text.question || "Question"} ${state.roundIndex + 1}`;
        questionPrompt.textContent = round.question;
        questionSubtitle.textContent = `${round.subject} | ${currentMultiplier()}x`;
        phaseBadge.textContent = `${phases[round.phase] || round.phase} | ${currentMultiplier()}x`;
        if (roundHintText) {
            roundHintText.textContent = `${phases[round.phase] || round.phase} | ${text.focus_bonus || "Focus bonus"} ${state.quickHits}`;
        }

        answerInput.value = "";
        answerInput.disabled = false;
        answerSubmit.disabled = false;
        answerInput.focus();
        updateHud();
        showStage(stagePlay, "active");
        timer.reset(state.currentDuration);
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
        updateHud();
        showStage(stagePlay, "active");
        startCountdown(renderRound);
    }

    function submitAnswer(rawValue, timedOut = false) {
        const round = currentRound();
        if (!round || state.locked) {
            return;
        }

        const answer = String(rawValue).trim();
        if (!answer) {
            feedback?.announce(text.too_slow || "Too slow", { kind: "info", duration: 700 });
            answerInput.focus();
            return;
        }

        state.locked = true;
        timer.pause();
        answerInput.disabled = true;
        answerSubmit.disabled = true;

        const remaining = timer.remaining;
        const isCorrect = answer === String(round.correct_answer);
        const wasQuick = isCorrect && remaining >= state.currentDuration * 0.45;
        registerResponse(round, answer, remaining);

        feedback?.floatingText(answer, answerInput, { kind: isCorrect ? "success" : "info", duration: 750 });

        if (isCorrect) {
            state.correctCount += 1;
            state.combo += 1;
            state.bestCombo = Math.max(state.bestCombo, state.combo);
            state.scorePreview += 8 * currentMultiplier();
            if (wasQuick) {
                state.quickHits += 1;
            }
            if (state.combo > 0 && state.combo % 5 === 0) {
                state.comboHits += 1;
                feedback?.announce(`${text.perfect || "Perfect streak"} ${state.combo}x`, { kind: "success", duration: 1300 });
                sound?.play("combo");
            }
            feedback?.flash("success");
            feedback?.reward(answerInput, {
                xp: 6 * currentMultiplier(),
                token: currentMultiplier() > 1 ? 1 : 0,
                combo: state.combo >= 2 ? state.combo : 0,
                text: text.correct || "Correct!",
            });
            feedback?.pulse(answerInput.closest(".eq-question-card"));
            sound?.play("correct");
            state.adaptiveFactor = ui.clamp(state.adaptiveFactor - (wasQuick ? 0.06 : 0.03), 0.72, 1.18);
        } else {
            state.combo = 0;
            state.scorePreview = Math.max(0, state.scorePreview - 3);
            state.adaptiveFactor = ui.clamp(state.adaptiveFactor + 0.08, 0.72, 1.24);
            feedback?.flash("danger");
            feedback?.announce(timedOut ? (text.too_slow || "Too slow") : (text.wrong || "Wrong!"), { kind: "info", duration: 900 });
            feedback?.shake(answerInput.closest(".eq-question-card"));
            sound?.play("wrong");
        }

        updateHud();
        state.roundIndex += 1;

        window.setTimeout(() => {
            if (state.roundIndex >= sessionData.rounds.length) {
                finishSession();
            } else {
                renderRound();
            }
        }, isCorrect ? 420 : 680);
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
        resultMark.innerHTML = passed ? '<i class="bi bi-lightning-charge-fill"></i>' : '<i class="bi bi-hourglass-split"></i>';
        resultTitle.textContent = passed ? (text.mission_complete || "Mission complete") : (text.game_over || "Game over");
        resultText.textContent = passed
            ? `${text.time_bonus || "Time bonus"} +${bonus}`
            : `${text.too_slow || "Too slow"} | ${state.correctCount}/${sessionData.rounds.length}`;
        showStage(stageResult, "result");
        sound?.play(passed ? "mission_complete" : "wrong");

        summaryCorrectValue.textContent = `${state.correctCount}/${sessionData.rounds.length}`;
        summaryAccuracyValue.textContent = `${finalScore}%`;
        summaryComboValue.textContent = String(state.bestCombo);
        summaryBonusValue.textContent = `+${bonus}`;

        window.setTimeout(() => {
            showStage(stageSummary, "summary");
            submitBtn.focus();
        }, 980);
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
        startCountdown(() => {
            answerInput.focus();
            timer.resume();
        });
    }

    startBtn?.addEventListener("click", startSession);
    pauseBtn?.addEventListener("click", pauseSession);
    resumeBtn?.addEventListener("click", resumeSession);
    restartBtn?.addEventListener("click", startSession);
    replayBtn?.addEventListener("click", startSession);
    answerSubmit?.addEventListener("click", () => submitAnswer(answerInput.value));
    answerInput?.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            submitAnswer(answerInput.value);
        }
    });

    document.addEventListener("keydown", (event) => {
        if ((machine.getState() === "intro" || machine.getState() === "summary") && event.code === "Space") {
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

    updateHud();
    showStage(stageIntro, "intro");
})();
