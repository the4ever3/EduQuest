(() => {
    const form = document.getElementById("gameForm");
    const input = document.querySelector('input[name="answer"]');
    if (!input) return;
    input.placeholder = form?.dataset.placeholderPuzzle || "Enter your puzzle solution";
})();
