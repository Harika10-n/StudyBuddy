document.addEventListener("DOMContentLoaded", function () {

    // SHOW / HIDE PASSWORD
    const toggleButtons = document.querySelectorAll(".toggle-password");

    toggleButtons.forEach(function (button) {
        button.addEventListener("click", function () {

            const inputId = button.dataset.target;
            const passwordInput = document.getElementById(inputId);

            if (!passwordInput) return;

            const isPassword = passwordInput.type === "password";

            passwordInput.type = isPassword ? "text" : "password";
            button.textContent = isPassword ? "Hide" : "Show";

        });
    });


    // AI TUTOR LOADING MESSAGE
    const aiForm = document.querySelector(".ai-card form");
    const askButton = document.getElementById("askButton");
    const loadingMessage = document.getElementById("loadingMessage");

    if (aiForm) {

        aiForm.addEventListener("submit", function () {

            if (loadingMessage) {
                loadingMessage.style.display = "block";
            }

            if (askButton) {
                askButton.disabled = true;
                askButton.textContent = "Generating Answer...";
            }

        });

    }


    // COPY AI ANSWER
    const copyButton = document.getElementById("copyAnswer");
    const answerContent = document.getElementById("answerContent");
    const copyMessage = document.getElementById("copyMessage");

    if (copyButton && answerContent) {

        copyButton.addEventListener("click", async function () {

            const text = answerContent.innerText.trim();

            if (!text) {
                alert("There is no answer to copy.");
                return;
            }

            try {

                await navigator.clipboard.writeText(text);

                copyButton.textContent = "Copied!";

                if (copyMessage) {
                    copyMessage.style.display = "block";
                }

                setTimeout(function () {
                    copyButton.textContent = "Copy Answer";

                    if (copyMessage) {
                        copyMessage.style.display = "none";
                    }

                }, 2000);

            } catch (error) {

                // Fallback copy method
                const textArea = document.createElement("textarea");

                textArea.value = text;
                textArea.style.position = "fixed";
                textArea.style.left = "-9999px";

                document.body.appendChild(textArea);

                textArea.focus();
                textArea.select();

                const copied = document.execCommand("copy");

                document.body.removeChild(textArea);

                if (copied) {

                    copyButton.textContent = "Copied!";

                    setTimeout(function () {
                        copyButton.textContent = "Copy Answer";
                    }, 2000);

                } else {

                    alert("Copy failed. Please select the answer and press Ctrl + C.");

                }

            }

        });

    }

});