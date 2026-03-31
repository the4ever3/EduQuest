(() => {
    const select = document.querySelector('select[name="answer"]');
    if (!select) return;

    window.addEventListener("keydown", (event) => {
        if (event.key.toLowerCase() === "t") select.value = "true";
        if (event.key.toLowerCase() === "f") select.value = "false";
    });
})();
