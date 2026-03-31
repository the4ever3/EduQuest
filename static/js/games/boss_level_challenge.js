(() => {
    const form = document.getElementById("gameForm");
    const hiddenInput = document.getElementById("bossAnswersInput");
    if (!form || !hiddenInput) return;

    form.addEventListener("submit", (event) => {
        const groups = [...form.querySelectorAll('input[type="radio"]')]
            .map((input) => input.name)
            .filter((value, index, self) => self.indexOf(value) === index && value.startsWith("boss_answer_"));
        const answers = [];
        for (const name of groups) {
            const checked = form.querySelector(`input[name="${name}"]:checked`);
            if (!checked) {
                event.preventDefault();
                alert(form.dataset.msgBossAll || "Please answer all boss questions.");
                return;
            }
            answers.push(checked.value);
        }
        hiddenInput.value = JSON.stringify(answers);
    });
})();
