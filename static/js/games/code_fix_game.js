(() => {
    const textarea = document.querySelector('textarea[name="answer"]');
    if (!textarea) return;
    textarea.addEventListener("keydown", (event) => {
        if (event.key === "Tab") {
            event.preventDefault();
            const start = textarea.selectionStart;
            textarea.value = `${textarea.value.slice(0, start)}    ${textarea.value.slice(start)}`;
            textarea.selectionStart = textarea.selectionEnd = start + 4;
        }
    });
})();
