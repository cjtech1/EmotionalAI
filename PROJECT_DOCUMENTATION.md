# Mind Companion - Technical Documentation

## Project Overview

Mind Companion is a Flask-based mental health support chatbot that combines a polished frontend, lightweight emotional-state detection, Gemini-powered response generation, and safety-aware resource suggestions. It was originally built as a hackathon project and is now being refined to present better in interviews and on GitHub.

## Key Features

- Supportive conversation flow with Markdown-rendered responses
- Detection of anxiety, depression, burnout, and crisis language
- Context-aware exercise suggestions for breathing, mindfulness, journaling, and movement
- Resource recommendations that change with concern level
- Dark mode, mood selection, quick prompts, and reset support
- Mobile-friendly visual redesign with clearer hierarchy and stronger presentation

## Technology Stack

### Backend Technologies

1. Python 3
   - Core language for the Flask application and support logic

2. Flask
   - Serves the HTML template, handles chat and reset routes, and manages session state

3. NLP and heuristics
   - NLTK plus custom keyword and phrase scoring for detecting emotional states

4. State management
   - Flask sessions and an in-memory conversation store for the current browser session

### Frontend Technologies

1. HTML5
   - Semantic structure for the chat layout, hero panel, and support cards

2. CSS3
   - Modern design system, responsive layout, theme support, and motion polish

3. JavaScript (ES6+)
   - Message handling, fetch-based API calls, resource rendering, and UI interactions

4. Marked.js
   - Converts Markdown bot responses into formatted HTML

5. Font Awesome
   - Provides icons for controls, chips, resources, and onboarding elements

## Core Components

### 1. Mental Health Analysis (`utils/mental_health_utils.py`)

- Detects potential mental health concerns using keyword matching and simple scoring
- Flags crisis language and returns a concern level of low, moderate, high, or critical

### 2. Response Generation (`utils/response_generator.py`)

- Builds prompts for the Gemini model based on the detected concern level
- Provides fallback responses when the API is unavailable
- Keeps tone supportive, concise, and non-diagnostic

### 3. Resource Recommendations (`utils/mental_health_resources.py`)

- Returns crisis, general, and wellness resources based on concern level
- Uses current crisis wording and clearer support copy

### 4. Exercise Suggestions (`utils/exercise_suggestions.py`)

- Selects suitable exercises based on the dominant emotional state
- Supports breathing, mindfulness, journaling, and physical reset suggestions

### 5. Web Application (`app.py`)

- Hosts the UI and chat API
- Orchestrates detection, response generation, exercise selection, and resource selection

## Data Flow

1. User sends a message through the web interface.
2. The frontend posts the message to `/api/chat`.
3. The backend analyzes the message for emotional-state signals.
4. Gemini generates a supportive response, or a fallback response is used.
5. Exercises and resources are attached when appropriate.
6. The frontend renders the response, resources, and exercise card.

## Session Management

User conversations are stored in memory and grouped by a Flask session ID.

```python
conversations = {}

if 'session_id' not in session:
    session['session_id'] = str(uuid.uuid4())
    conversations[session['session_id']] = []
```

## Frontend Components

- `templates/index.html` contains the main layout, hero panel, chat shell, and resource sections
- `static/css/style.css` implements the updated visual design system and responsive behavior
- `static/js/script.js` handles sending messages, rendering responses, showing typing states, and resetting the conversation

## Security and Safety Considerations

- No persistent database storage is used for user conversations yet
- API keys are loaded from environment variables
- Crisis responses are routed to hotline-style support language and resource panels
- The chatbot should not be treated as a substitute for professional care

## Future Enhancements

1. Persist conversation history or summaries in a database
2. Improve the detection logic with more nuanced scoring or model-based classification
3. Add stronger rate limiting and moderation safeguards
4. Expand accessibility and multilingual support
5. Add screenshots and a short demo video to the GitHub repository

## Development Notes

This codebase now presents best as a product-demo style mental health support assistant rather than a raw hackathon prototype. The next improvements should focus on clarity, safety, and an even more polished interview narrative.
