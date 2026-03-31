(() => {
    const list = document.getElementById("orderList");
    const hiddenInput = document.getElementById("orderedAnswerInput");
    const dataNode = document.getElementById("game-question-data");
    if (!list || !hiddenInput || !dataNode) return;

    const questionData = JSON.parse(dataNode.textContent);
    const words = questionData.words || [];
    let dragged = null;

    function update() {
        const ordered = [...list.querySelectorAll("li")].map((li) => li.dataset.value);
        hiddenInput.value = JSON.stringify(ordered);
    }

    words.forEach((word) => {
        const li = document.createElement("li");
        li.className = "list-group-item";
        li.draggable = true;
        li.textContent = word;
        li.dataset.value = word;
        li.addEventListener("dragstart", () => {
            dragged = li;
        });
        li.addEventListener("dragover", (event) => event.preventDefault());
        li.addEventListener("drop", (event) => {
            event.preventDefault();
            if (!dragged || dragged === li) return;
            list.insertBefore(dragged, li.nextSibling);
            update();
        });
        list.appendChild(li);
    });

    update();
})();
