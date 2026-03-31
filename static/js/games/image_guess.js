(() => {
    const input = document.querySelector('input[name="answer"]');
    if (!input) return;
    input.addEventListener("blur", () => {
        input.value = input.value.trim().toLowerCase();
    });
})();
