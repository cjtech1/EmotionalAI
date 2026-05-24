# Mind Companion

Mind Companion is a Flask-based mental health support chatbot built for supportive, safety-aware conversations. It combines a modern chat interface, lightweight issue detection, Gemini-powered responses, and context-aware suggestions for coping exercises and resources.

## Overview

The application is designed to respond empathetically to user messages, adapt guidance based on the concern level, and surface helpful follow-up actions when a conversation suggests anxiety, depression, burnout, or crisis language.

## Key Features

- Supportive chat responses with Markdown formatting
- Mood tracker quick-start buttons for common states of mind
- Dynamic suggestion chips for guided follow-up prompts
- Context-aware resource recommendations when concern levels increase
- Exercise suggestions such as breathing, grounding, journaling, and movement
- Crisis-aware fallback handling for immediate-help scenarios
- Session-based conversation state with compacted history and summary storage
- Dark mode and responsive UI for demo and interview use

## Tech Stack

- Backend: Python, Flask
- AI response generation: Google Gemini via `google-generativeai`
- Detection logic: custom keyword and phrase scoring
- Frontend: HTML, CSS, JavaScript
- UI helpers: Marked.js and Font Awesome
- Environment loading: `python-dotenv`

## Project Structure

- `app.py` - Flask application, API routes, and session state management
- `utils/mental_health_utils.py` - issue detection and concern scoring
- `utils/response_generator.py` - Gemini prompt construction and response generation
- `utils/exercise_suggestions.py` - coping exercise selection
- `utils/mental_health_resources.py` - resource grouping by concern level
- `templates/index.html` - main chat interface
- `static/css/style.css` - visual styling
- `static/js/script.js` - client-side chat behavior

## Getting Started

### Prerequisites

- Python 3.8 or newer
- A Google Gemini API key

### Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configure Environment

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
SECRET_KEY=your_flask_secret_key
```

### Run the App

```bash
python app.py
```

Open the app in your browser at `http://localhost:5000`.

## How It Works

1. The user sends a message through the chat interface.
2. The backend scores the message for anxiety, depression, burnout, and suicidal language.
3. Gemini generates a supportive response using the latest message and conversation context.
4. The app returns exercises, resources, and suggestion chips when they are relevant.
5. The frontend renders the response with markdown, suggestion chips, and conditional resource panels.

## API Endpoints

### `POST /api/chat`

Sends a user message to the chatbot.

Request body:

```json
{
  "message": "I have been feeling very anxious lately"
}
```

Response fields include:

- `message` - chatbot reply
- `concern_level` - `low`, `moderate`, `high`, or `critical`
- `exercise` - suggested coping exercise, when applicable
- `resources` - resource bundle, when applicable
- `suggestions` - suggested follow-up quick actions
- `turn_count` - number of turns in the current session

### `POST /api/reset`

Resets the current conversation state for the session.

## Safety Note

Mind Companion is not a substitute for professional mental health care. If you or someone else may be in immediate danger, contact local emergency services right away. In the US and Canada, you can call or text `988` for 24/7 crisis support.

## Development Notes

- The conversation history is stored per session and compacted into a short summary as it grows.
- Resource panels are shown only when the backend returns relevant recommendations.
- Suggestion chips are driven by backend output so they stay aligned with the detected concern level.

## License

No license file is currently included in the project.
