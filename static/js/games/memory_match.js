(() => {
    const board = document.getElementById("memoryBoard");
    const hiddenInput = document.getElementById("matchedCountInput");
    const dataNode = document.getElementById("game-question-data");
    if (!board || !hiddenInput || !dataNode) return;

    const questionData = JSON.parse(dataNode.textContent);
    const pairs = questionData.pairs || [];
    const cards = [];
    pairs.forEach((pair, index) => {
        cards.push({ pairIndex: index, value: pair[0] });
        cards.push({ pairIndex: index, value: pair[1] });
    });
    cards.sort(() => Math.random() - 0.5);

    let first = null;
    let lock = false;
    let matched = 0;

    function updateMatched() {
        hiddenInput.value = String(matched);
    }

    function flip(cardNode, item) {
        if (lock || cardNode.classList.contains("matched") || cardNode.classList.contains("flipped")) return;
        cardNode.classList.add("flipped");
        cardNode.textContent = item.value;

        if (!first) {
            first = { node: cardNode, item };
            return;
        }

        lock = true;
        if (first.item.pairIndex === item.pairIndex) {
            cardNode.classList.add("matched");
            first.node.classList.add("matched");
            matched += 1;
            updateMatched();
            first = null;
            lock = false;
            return;
        }

        setTimeout(() => {
            cardNode.classList.remove("flipped");
            first.node.classList.remove("flipped");
            cardNode.textContent = "?";
            first.node.textContent = "?";
            first = null;
            lock = false;
        }, 700);
    }

    cards.forEach((item) => {
        const card = document.createElement("button");
        card.type = "button";
        card.className = "memory-card btn btn-outline-primary";
        card.textContent = "?";
        card.addEventListener("click", () => flip(card, item));
        board.appendChild(card);
    });

    updateMatched();
})();
