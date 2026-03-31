(() => {
    const root = window.EduQuestGame = window.EduQuestGame || {};

    function createWelcomeToast(body) {
        if (!body?.dataset.eqAuthenticated || body.dataset.eqAuthenticated !== "true") {
            return;
        }

        const today = body.dataset.eqToday;
        if (!today) {
            return;
        }
        const storageKey = "eduquest-daily-shell-seen";
        if (localStorage.getItem(storageKey) === today) {
            return;
        }
        localStorage.setItem(storageKey, today);

        const streak = Number(body.dataset.eqStreak || 0);
        const username = body.dataset.eqUser || "Player";
        const level = Number(body.dataset.eqLevel || 1);
        const feedback = root.feedback;
        const sound = root.sound;
        const missionTitle = body.dataset.eqDailyMission;
        const streakTitle = body.dataset.eqStreakTitle;
        const unlockTitle = body.dataset.eqUnlockTitle;

        if (streakTitle) {
            feedback?.announce(`${streakTitle}: ${streak}`, { kind: "info", duration: 1900 });
        }
        if (missionTitle) {
            window.setTimeout(() => {
                feedback?.announce(`${missionTitle}: ${username}`, { kind: "token", duration: 1800 });
            }, 260);
        }
        if (level > 1 && level % 5 === 0 && unlockTitle) {
            window.setTimeout(() => {
                feedback?.announce(`${unlockTitle} Lv.${level}`, { kind: "success", duration: 2100 });
                sound?.play("level_unlock");
            }, 620);
        }
    }

    function init() {
        root.ui?.bindInteractive(document);
        root.ui?.bindTilt(document);
        root.sound?.bindToggle(document.getElementById("soundToggle"));
        createWelcomeToast(document.body);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init, { once: true });
    } else {
        init();
    }
})();
