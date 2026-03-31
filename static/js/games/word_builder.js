(() => {
    const form = document.getElementById("gameForm");
    const input = form ? form.querySelector('input[name="answer"]') : null;
    if (!form || !input) return;

    input.addEventListener("input", () => {
        input.value = input.value.toLowerCase().replace(/[^a-z]/g, "");
    });
})();
