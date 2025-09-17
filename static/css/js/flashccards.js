document.addEventListener("DOMContentLoaded", () => {
    const generateBtn = document.getElementById("generateFlashcards");
    const notesInput = document.getElementById("notes");
    const outputDiv = document.getElementById("flashcardsOutput");
  
    generateBtn.addEventListener("click", async () => {
      const notes = notesInput.value.trim();
      if (!notes) {
        alert("Please enter some notes first!");
        return;
      }
  
      try {
        const response = await fetch("/api/flashcards", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({ notes: notes })
        });
  
        const data = await response.json();
  
        // Show generated flashcards
        outputDiv.innerHTML = "";
        if (data.flashcards && data.flashcards.length > 0) {
          data.flashcards.forEach(card => {
            const cardEl = document.createElement("div");
            cardEl.classList.add("flashcard");
            cardEl.innerHTML = `
              <p><strong>Q:</strong> ${card.q}</p>
              <p><strong>A:</strong> ${card.a}</p>
            `;
            outputDiv.appendChild(cardEl);
          });
        } else {
          outputDiv.innerHTML = "<p>No flashcards generated.</p>";
        }
      } catch (err) {
        console.error("Error:", err);
        outputDiv.innerHTML = "<p style='color:red;'>Error generating flashcards.</p>";
      }
    });
  });
  