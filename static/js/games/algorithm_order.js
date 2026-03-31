(() => {
    const list = document.getElementById("orderList");
    const hiddenInput = document.getElementById("orderedAnswerInput");
    const dataNode = document.getElementById("game-question-data");
    if (!list || !hiddenInput || !dataNode) return;

    const questionData = JSON.parse(dataNode.textContent);
    const items = questionData.items || [];
    let dragged = null;

    function sync() {
        const ordered = [...list.querySelectorAll("li")].map((li) => li.dataset.value);
        hiddenInput.value = JSON.stringify(ordered);
    }

    function makeLi(value) {
        const li = document.createElement("li");
        li.className = "list-group-item";
        li.draggable = true;
        li.textContent = value;
        li.dataset.value = value;
        li.addEventListener("dragstart", () => {
            dragged = li;
        });
        li.addEventListener("dragover", (event) => event.preventDefault());
        li.addEventListener("drop", (event) => {
            event.preventDefault();
            if (!dragged || dragged === li) return;
            list.insertBefore(dragged, li);
            sync();
        });
        return li;
    }

    items.forEach((value) => list.appendChild(makeLi(value)));
    sync();
})();
