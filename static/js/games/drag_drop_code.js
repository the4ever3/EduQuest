(() => {
    const list = document.getElementById("orderList");
    const hiddenInput = document.getElementById("orderedAnswerInput");
    const dataNode = document.getElementById("game-question-data");
    if (!list || !hiddenInput || !dataNode) return;

    const questionData = JSON.parse(dataNode.textContent);
    const items = questionData.items || [];
    let dragged = null;

    function updateValue() {
        const order = [...list.querySelectorAll("li")].map((item) => item.dataset.value);
        hiddenInput.value = JSON.stringify(order);
    }

    function makeItem(text) {
        const li = document.createElement("li");
        li.className = "list-group-item";
        li.draggable = true;
        li.textContent = text;
        li.dataset.value = text;
        li.addEventListener("dragstart", () => {
            dragged = li;
        });
        li.addEventListener("dragover", (e) => e.preventDefault());
        li.addEventListener("drop", (e) => {
            e.preventDefault();
            if (!dragged || dragged === li) return;
            const all = [...list.children];
            const draggedIndex = all.indexOf(dragged);
            const targetIndex = all.indexOf(li);
            if (draggedIndex < targetIndex) {
                list.insertBefore(dragged, li.nextSibling);
            } else {
                list.insertBefore(dragged, li);
            }
            updateValue();
        });
        return li;
    }

    items.forEach((item) => list.appendChild(makeItem(item)));
    updateValue();
})();
