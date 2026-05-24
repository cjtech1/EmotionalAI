document.addEventListener("DOMContentLoaded", () => {
  const chatMessages = document.getElementById("chatMessages");
  const userInput = document.getElementById("userInput");
  const sendButton = document.getElementById("sendButton");
  const resetButton = document.getElementById("resetBtn");
  const resourcesContainer = document.getElementById("resourcesContainer");
  const resourcesContent = document.getElementById("resourcesContent");
  const closeResources = document.getElementById("closeResources");
  const exerciseContainer = document.getElementById("exerciseContainer");
  const exerciseContent = document.getElementById("exerciseContent");
  const closeExercise = document.getElementById("closeExercise");
  const darkModeToggle = document.getElementById("darkModeToggle");
  const moodTracker = document.getElementById("moodTracker");
  const moodOptions = document.querySelectorAll(".mood-option");
  const welcomeScreen = document.getElementById("welcomeScreen");
  const scrollToBottomBtn = document.getElementById("scrollToBottom");
  const sessionStatus = document.getElementById("sessionStatus");
  const sessionStatusText = document.getElementById("sessionStatusText");

  let isSending = false;
  const defaultSuggestions = [
    "I'm feeling anxious",
    "Feeling down today",
    "Need help managing stress",
    "Can't sleep well",
  ];

  const prefersDarkMode = window.matchMedia(
    "(prefers-color-scheme: dark)",
  ).matches;

  if (
    localStorage.getItem("darkMode") === "true" ||
    (prefersDarkMode && localStorage.getItem("darkMode") === null)
  ) {
    document.body.classList.add("dark-mode");
    darkModeToggle.innerHTML = '<i class="fas fa-sun"></i>';
  }

  sendButton.addEventListener("click", sendMessage);
  userInput.addEventListener("keypress", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  });

  resetButton.addEventListener("click", resetConversation);
  closeResources.addEventListener("click", () => {
    resourcesContainer.style.display = "none";
  });
  closeExercise.addEventListener("click", () => {
    exerciseContainer.style.display = "none";
  });

  darkModeToggle.addEventListener("click", () => {
    document.body.classList.toggle("dark-mode");

    if (document.body.classList.contains("dark-mode")) {
      darkModeToggle.innerHTML = '<i class="fas fa-sun"></i>';
      localStorage.setItem("darkMode", "true");
    } else {
      darkModeToggle.innerHTML = '<i class="fas fa-moon"></i>';
      localStorage.setItem("darkMode", "false");
    }
  });

  moodOptions.forEach((option) => {
    option.addEventListener("click", () => {
      moodOptions.forEach((button) => button.classList.remove("selected"));
      option.classList.add("selected");

      const mood = option.getAttribute("data-mood");
      userInput.value = `I'm feeling ${mood} today`;
      sendMessage();

      moodTracker.style.animation = "slideInUp 0.5s ease-out forwards reverse";
      setTimeout(() => {
        moodTracker.style.display = "none";
      }, 500);
    });
  });

  chatMessages.addEventListener("scroll", () => {
    const isScrolledToBottom =
      chatMessages.scrollHeight - chatMessages.clientHeight <=
      chatMessages.scrollTop + 100;

    if (!isScrolledToBottom) {
      scrollToBottomBtn.classList.add("visible");
    } else {
      scrollToBottomBtn.classList.remove("visible");
    }
  });

  scrollToBottomBtn.addEventListener("click", scrollToBottom);

  chatMessages.addEventListener("click", (event) => {
    const chip = event.target.closest(".suggestion-chip");
    if (!chip || !chatMessages.contains(chip)) {
      return;
    }

    userInput.value = chip.textContent;
    sendMessage();
  });

  setTimeout(() => {
    welcomeScreen.style.display = "none";
  }, 3500);

  setTimeout(() => {
    userInput.focus();
  }, 3600);

  updateSessionStatus("low");

  function setComposerDisabled(disabled) {
    userInput.disabled = disabled;
    sendButton.disabled = disabled;
  }

  function updateSessionStatus(level) {
    if (!sessionStatus || !sessionStatusText) {
      return;
    }

    const normalizedLevel = level || "low";
    sessionStatus.dataset.level = normalizedLevel;

    const labelMap = {
      low: "Private session",
      moderate: "Support mode: moderate",
      high: "Support mode: high",
      critical: "Urgent support mode",
    };

    sessionStatusText.textContent =
      labelMap[normalizedLevel] || "Private session";
  }

  function sendMessage() {
    if (isSending) {
      return;
    }

    const message = userInput.value.trim();
    if (!message) {
      return;
    }

    isSending = true;
    setComposerDisabled(true);

    appendMessage(message, "user");
    userInput.value = "";
    showTypingIndicator();

    const controller = new AbortController();
    const requestTimeout = setTimeout(() => controller.abort(), 45000);

    fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ message }),
      signal: controller.signal,
    })
      .then((response) => {
        const contentType = response.headers.get("content-type");

        if (contentType && contentType.indexOf("application/json") !== -1) {
          return response.json().then((payload) => {
            if (!response.ok) {
              const error = new Error(
                payload.message ||
                  `Request failed with status ${response.status}`,
              );
              error.payload = payload;
              throw error;
            }
            return payload;
          });
        }

        return response.text().then((text) => {
          try {
            const parsed = JSON.parse(text);
            if (!response.ok) {
              const error = new Error(
                parsed.message ||
                  `Request failed with status ${response.status}`,
              );
              error.payload = parsed;
              throw error;
            }
            return parsed;
          } catch (parseError) {
            throw new Error(
              "Server did not return valid JSON. Response: " +
                (text.length > 100 ? text.substring(0, 100) + "..." : text),
            );
          }
        });
      })
      .then((data) => {
        removeTypingIndicator();
        const botMessage =
          typeof data.message === "string" && data.message.trim()
            ? data.message
            : "I am having trouble generating a complete response right now. Please try again.";
        appendMessage(botMessage, "bot");

        if (data.concern_level) {
          updateSessionStatus(data.concern_level);
        }

        if (data.resources) {
          displayResources(data.resources);
        }

        if (data.exercise) {
          displayExercise(data.exercise);
        }

        displaySuggestions(
          data.suggestions || buildFallbackSuggestions(botMessage),
        );
        scrollToBottom();
      })
      .catch((error) => {
        console.error("Error:", error);
        removeTypingIndicator();

        let errorMessage = "Sorry, I encountered an error. Please try again.";

        if (error.name === "AbortError") {
          errorMessage =
            "The request is taking longer than expected. Please try again in a moment.";
        } else if (error.message && error.message.trim()) {
          errorMessage = error.message;
        }

        if (error.message && error.message.includes("Response:")) {
          try {
            const jsonStr = error.message.split("Response:")[1].trim();
            const parsedError = JSON.parse(jsonStr);
            if (parsedError && parsedError.message) {
              errorMessage = parsedError.message;
            }
          } catch (parseError) {
            console.error("Error parsing error response:", parseError);
          }
        }

        appendMessage(errorMessage, "bot");
      })
      .finally(() => {
        clearTimeout(requestTimeout);
        isSending = false;
        setComposerDisabled(false);
        userInput.focus();
      });
  }

  function appendMessage(content, sender) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${sender}-message`;

    const contentDiv = document.createElement("div");
    contentDiv.className = "message-content";
    const safeContent =
      typeof content === "string" ? content : String(content || "");

    if (sender === "bot") {
      try {
        contentDiv.innerHTML = marked.parse(safeContent);
      } catch (renderError) {
        console.error("Markdown render error:", renderError);
        const paragraph = document.createElement("p");
        paragraph.textContent = safeContent;
        contentDiv.appendChild(paragraph);
      }

      const reactionsDiv = document.createElement("div");
      reactionsDiv.className = "message-reactions";

      const reactions = [
        { emoji: "❤️", title: "Thank you" },
        { emoji: "👍", title: "Helpful" },
        { emoji: "🔄", title: "Try another response" },
      ];

      reactions.forEach((reaction) => {
        const button = document.createElement("button");
        button.className = "reaction-button";
        button.innerHTML = reaction.emoji;
        button.title = reaction.title;

        button.addEventListener("click", () => {
          if (reaction.emoji === "🔄") {
            userInput.value = "Can you give me another perspective on this?";
            sendMessage();
          } else {
            button.style.transform = "scale(1.5)";
            setTimeout(() => {
              button.style.transform = "scale(1)";
            }, 300);
          }
        });

        reactionsDiv.appendChild(button);
      });

      contentDiv.appendChild(reactionsDiv);
    } else {
      const paragraph = document.createElement("p");
      paragraph.textContent = safeContent;
      contentDiv.appendChild(paragraph);
    }

    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    scrollToBottom();

    return messageDiv;
  }

  function showTypingIndicator() {
    const typingDiv = document.createElement("div");
    typingDiv.className = "message bot-message typing-indicator";
    typingDiv.id = "typingIndicator";

    const contentDiv = document.createElement("div");
    contentDiv.className = "message-content";

    const dots = document.createElement("p");
    dots.innerHTML = "<span>.</span><span>.</span><span>.</span>";

    const typingText = document.createElement("div");
    typingText.style.fontSize = "0.8rem";
    typingText.style.opacity = "0.7";
    typingText.style.marginTop = "5px";
    typingText.textContent = "Mind Companion is thinking...";

    contentDiv.appendChild(dots);
    contentDiv.appendChild(typingText);
    typingDiv.appendChild(contentDiv);
    chatMessages.appendChild(typingDiv);

    scrollToBottom();

    if (!window.typingAnimation) {
      window.typingAnimation = setInterval(() => {
        dots.style.opacity = dots.style.opacity === "0.4" ? "1" : "0.4";
      }, 500);
    }
  }

  function removeTypingIndicator() {
    const typingIndicator = document.getElementById("typingIndicator");
    if (!typingIndicator) {
      return;
    }

    typingIndicator.style.opacity = "0";
    typingIndicator.style.transform = "translateY(10px)";
    typingIndicator.style.transition = "opacity 0.3s, transform 0.3s";

    if (window.typingAnimation) {
      clearInterval(window.typingAnimation);
      window.typingAnimation = null;
    }

    setTimeout(() => {
      if (typingIndicator.parentNode) {
        typingIndicator.remove();
      }
    }, 300);
  }

  function displayResources(resources) {
    if (!resources) {
      resourcesContainer.style.display = "none";
      return;
    }

    const hasList =
      Array.isArray(resources.resources) && resources.resources.length > 0;
    const hasMessage = resources.message && resources.message.trim().length > 0;

    if (!hasList && !hasMessage) {
      resourcesContainer.style.display = "none";
      return;
    }

    resourcesContent.innerHTML = "";

    if (hasMessage) {
      const messageElement = document.createElement("p");
      messageElement.textContent = resources.message;
      resourcesContent.appendChild(messageElement);
    }

    if (hasList) {
      resources.resources.forEach((resource, index) => {
        const resourceItem = document.createElement("div");
        resourceItem.className = "resource-item";
        resourceItem.style.animation = "fadeIn 0.5s ease-out forwards";
        resourceItem.style.opacity = "0";
        resourceItem.style.animationDelay = `${index * 0.15}s`;

        const name = document.createElement("h3");
        name.textContent = resource.name;
        resourceItem.appendChild(name);

        const description = document.createElement("p");
        description.textContent = resource.description;
        resourceItem.appendChild(description);

        if (resource.website) {
          const website = document.createElement("p");
          const link = document.createElement("a");
          link.href = resource.website;
          link.target = "_blank";
          link.className = "resource-link";
          link.innerHTML =
            '<i class="fas fa-external-link-alt"></i> Visit Website';
          website.appendChild(link);
          resourceItem.appendChild(website);
        }

        if (resource.contact) {
          const contact = document.createElement("p");
          contact.innerHTML = `<i class="fas fa-address-card"></i> <strong>Contact:</strong> ${resource.contact}`;
          resourceItem.appendChild(contact);
        }

        if (resource.helpline) {
          const helpline = document.createElement("p");
          helpline.innerHTML = `<i class="fas fa-phone"></i> <strong>Helpline:</strong> ${resource.helpline}`;
          resourceItem.appendChild(helpline);
        }

        resourcesContent.appendChild(resourceItem);
      });

      resourcesContainer.style.display = "block";
      resourcesContainer.style.animation = "slideInUp 0.5s ease-out";
    }
  }

  function displayExercise(exercise) {
    exerciseContent.innerHTML = "";

    const name = document.createElement("h3");
    name.className = "exercise-name";
    name.textContent = exercise.name;
    exerciseContent.appendChild(name);

    const description = document.createElement("p");
    description.className = "exercise-description";
    description.textContent = exercise.description;
    exerciseContent.appendChild(description);

    const benefits = document.createElement("p");
    benefits.className = "exercise-benefits";
    benefits.textContent = `Benefits: ${exercise.benefits}`;
    exerciseContent.appendChild(benefits);

    if (
      exercise.name.toLowerCase().includes("breath") ||
      exercise.description.toLowerCase().includes("breath")
    ) {
      const breathingDiv = document.createElement("div");
      breathingDiv.className = "breathing-exercise";

      const circle = document.createElement("div");
      circle.className = "breathing-circle";
      circle.innerHTML = "Breathe";

      const instructions = document.createElement("p");
      instructions.className = "breathing-instructions";
      instructions.innerHTML =
        "Breathe in as the circle expands<br>Breathe out as it contracts";

      breathingDiv.appendChild(circle);
      breathingDiv.appendChild(instructions);
      exerciseContent.appendChild(breathingDiv);
    }

    exerciseContainer.style.display = "block";
    exerciseContainer.style.animation = "slideInUp 0.5s ease-out";
  }

  function displaySuggestions(suggestions) {
    const items = Array.isArray(suggestions)
      ? suggestions.filter((item) => item && item.trim())
      : [];

    if (items.length === 0) {
      return;
    }

    const botMessages = chatMessages.querySelectorAll(".bot-message");
    const latestBotMessage = botMessages[botMessages.length - 1];
    if (!latestBotMessage) {
      return;
    }

    const existingContainer =
      latestBotMessage.querySelector(".suggestion-chips");
    if (existingContainer) {
      existingContainer.remove();
    }

    const suggestionsDiv = document.createElement("div");
    suggestionsDiv.className = "suggestion-chips";

    items.slice(0, 4).forEach((suggestion) => {
      const chip = document.createElement("button");
      chip.className = "suggestion-chip";
      chip.type = "button";
      chip.textContent = suggestion;
      suggestionsDiv.appendChild(chip);
    });

    latestBotMessage
      .querySelector(".message-content")
      .appendChild(suggestionsDiv);
  }

  function buildFallbackSuggestions(message) {
    const content = (message || "").toLowerCase();

    if (content.includes("sleep")) {
      return ["Sleep meditation", "Insomnia tips", "Breathing exercise"];
    }

    if (content.includes("anxiety") || content.includes("stress")) {
      return ["Breathing exercise", "Grounding exercise", "Coping tips"];
    }

    if (
      content.includes("sad") ||
      content.includes("down") ||
      content.includes("low")
    ) {
      return ["Talk it through", "Mood reset tips", "Journaling prompt"];
    }

    return defaultSuggestions;
  }

  function resetConversation() {
    chatMessages.innerHTML = `
      <div class="message bot-message">
        <div class="message-content">
          <p>Resetting our conversation...</p>
        </div>
      </div>
    `;

    fetch("/api/reset", {
      method: "POST",
    })
      .then((response) => {
        const contentType = response.headers.get("content-type");
        if (contentType && contentType.indexOf("application/json") !== -1) {
          return response.json();
        }

        return response.text().then((text) => {
          throw new Error("Server did not return JSON. Response: " + text);
        });
      })
      .then(() => {
        const messages = chatMessages.querySelectorAll(".message");
        messages.forEach((message) => {
          message.style.opacity = "0";
          message.style.transform = "translateY(20px)";
          message.style.transition = "opacity 0.5s, transform 0.5s";
        });

        setTimeout(() => {
          chatMessages.innerHTML = "";

          moodTracker.style.display = "block";
          moodTracker.style.animation = "slideInDown 0.5s ease-out";

          moodOptions.forEach((option) => {
            option.classList.remove("selected");
          });

          appendMessage(
            "Hello! I'm Mind Companion, your mental health support chatbot. How are you feeling today?",
            "bot",
          );
          displaySuggestions(defaultSuggestions);
          updateSessionStatus("low");

          resourcesContainer.style.display = "none";
          exerciseContainer.style.display = "none";

          isSending = false;
          setComposerDisabled(false);
          userInput.focus();
        }, 500);
      })
      .catch((error) => console.error("Error:", error));
  }

  function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }
});
