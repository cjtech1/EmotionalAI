"""
Mental Health Chatbot - Main application
"""

from collections import Counter
from datetime import datetime
import os
import traceback
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session

from utils.exercise_suggestions import get_exercise_for_state
from utils.mental_health_resources import get_resources_by_concern
from utils.mental_health_utils import detect_mental_health_issues, get_concern_level
from utils.response_generator import generate_response


load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or os.urandom(16)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

conversations = {}
CONVERSATION_HISTORY_LIMIT = 12


def create_session_state():
    now = datetime.now().isoformat()
    return {
        "messages": [],
        "summary": "",
        "created_at": now,
        "updated_at": now,
        "turn_count": 0,
        "last_concern_level": "low",
    }


def get_session_state(session_id):
    state = conversations.get(session_id)
    if state is None:
        state = create_session_state()
        conversations[session_id] = state
        return state

    if isinstance(state, list):
        migrated_state = create_session_state()
        migrated_state["messages"] = state
        conversations[session_id] = migrated_state
        return migrated_state

    return state


def ensure_session_state():
    session_id = session.get("session_id")
    if not session_id:
        session_id = str(uuid.uuid4())
        session["session_id"] = session_id

    state = get_session_state(session_id)
    return session_id, state


def trim_text(content, max_length=120):
    cleaned = content.replace("\n", " ").strip()
    if len(cleaned) > max_length:
        return cleaned[: max_length - 3].rstrip() + "..."
    return cleaned


def merge_summary(existing_summary, addition):
    pieces = [part.strip() for part in [existing_summary, addition] if part and part.strip()]
    if not pieces:
        return ""

    combined = " ".join(pieces)
    return combined[-900:]


def build_summary_fragment(messages):
    user_messages = [
        item.get("content", "").strip()
        for item in messages
        if item.get("role") == "user" and item.get("content", "").strip()
    ]

    if not user_messages:
        return ""

    theme_counter = Counter()
    snippets = []

    for user_message in user_messages:
        detected = detect_mental_health_issues(user_message)
        for key in ("anxiety", "depression", "burnout", "suicidal"):
            if detected.get(key, 0) >= 0.25:
                theme_counter[key] += 1

        snippets.append(trim_text(user_message, 96))

    parts = []
    themes = [name for name, count in theme_counter.most_common() if count]
    if themes:
        parts.append(f"Themes discussed: {', '.join(themes)}.")
    if snippets:
        parts.append("Earlier user messages: " + " | ".join(snippets[-3:]))

    return " ".join(parts)[:800]


def compact_conversation_state(state):
    messages = state["messages"]
    if len(messages) <= CONVERSATION_HISTORY_LIMIT:
        return

    overflow_messages = messages[:-CONVERSATION_HISTORY_LIMIT]
    summary_fragment = build_summary_fragment(overflow_messages)
    if summary_fragment:
        state["summary"] = merge_summary(state["summary"], summary_fragment)

    state["messages"] = messages[-CONVERSATION_HISTORY_LIMIT:]


def append_message(state, role, content):
    state["messages"].append(
        {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        }
    )
    state["updated_at"] = datetime.now().isoformat()


def get_suggestions_for_concern(concern_level, mental_health_data):
    if mental_health_data.get("immediate_help"):
        return [
            "Show crisis resources",
            "Help me stay safe right now",
            "Give me one grounding step",
        ]

    if concern_level == "critical":
        return [
            "Show crisis resources",
            "Help me calm down",
            "Give me a grounding exercise",
        ]

    if concern_level == "high":
        return [
            "Show coping strategies",
            "Give me a breathing exercise",
            "Recommend helpful resources",
        ]

    if concern_level == "moderate":
        return [
            "Suggest a short exercise",
            "Share coping tips",
            "Help me reflect on this",
        ]

    return [
        "Give me a breathing exercise",
        "Help me reflect on this",
        "Show me a coping tip",
    ]


@app.errorhandler(Exception)
def handle_exception(e):
    """Convert all unhandled exceptions to JSON responses"""
    error_response = {
        "error": str(e)[:200],
        "message": "An unexpected error occurred. Please try again.",
        "traceback": traceback.format_exc()[:500] if os.getenv("DEBUG") == "True" else None,
    }
    return jsonify(error_response), 500


@app.route("/")
def home():
    ensure_session_state()
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        if not request.is_json:
            return (
                jsonify(
                    {
                        "error": "Request must be JSON",
                        "message": "I'm sorry, there was an error processing your request.",
                    }
                ),
                400,
            )

        data = request.get_json(silent=True) or {}
        user_message = data.get("message", "").strip()
        if not user_message:
            return jsonify({"error": "Message is required"}), 400

        _, state = ensure_session_state()
        append_message(state, "user", user_message)

        try:
            mental_health_data = detect_mental_health_issues(user_message)
            concern_level = get_concern_level(mental_health_data)

            bot_response = generate_response(
                user_message,
                mental_health_data,
                state["messages"],
                state["summary"],
            )

            should_add_exercise = any(
                score > 0.3
                for score in [
                    mental_health_data["anxiety"],
                    mental_health_data["depression"],
                    mental_health_data["burnout"],
                ]
            )

            exercise_suggestion = None
            if should_add_exercise:
                issues = {
                    "anxiety": mental_health_data["anxiety"],
                    "depression": mental_health_data["depression"],
                    "burnout": mental_health_data["burnout"],
                }
                prominent_issue = max(issues, key=issues.get)
                exercise_suggestion = get_exercise_for_state(prominent_issue)

            resources = get_resources_by_concern(concern_level)

            append_message(state, "assistant", bot_response)
            state["turn_count"] += 1
            state["last_concern_level"] = concern_level
            compact_conversation_state(state)

            response = {
                "status": "success",
                "message": bot_response,
                "exercise": exercise_suggestion if exercise_suggestion else None,
                "resources": resources if concern_level in ["moderate", "high", "critical"] else None,
                "suggestions": get_suggestions_for_concern(concern_level, mental_health_data),
                "concern_level": concern_level,
                "turn_count": state["turn_count"],
            }

            return jsonify(response), 200

        except Exception as e:
            print(f"Error processing message: {str(e)}")
            print(traceback.format_exc())
            return (
                jsonify(
                    {
                        "error": "Processing error",
                        "message": "I apologize, but I encountered an error while processing your message. Please try again.",
                        "resources": None,
                        "exercise": None,
                        "suggestions": [],
                    }
                ),
                500,
            )

    except Exception as e:
        print(f"Error in /api/chat: {str(e)}")
        print(traceback.format_exc())

        return (
            jsonify(
                {
                    "error": str(e)[:200],
                    "message": "I'm sorry, I encountered an error processing your message. Please try again.",
                    "resources": None,
                    "exercise": None,
                    "suggestions": [],
                }
            ),
            500,
        )


@app.route("/api/reset", methods=["POST"])
def reset_conversation():
    try:
        session_id, state = ensure_session_state()
        state["messages"] = []
        state["summary"] = ""
        state["turn_count"] = 0
        state["last_concern_level"] = "low"
        state["updated_at"] = datetime.now().isoformat()

        return jsonify(
            {
                "message": "Conversation reset successfully",
                "success": True,
                "session_id": session_id,
            }
        )
    except Exception as e:
        print(f"Error in /api/reset: {str(e)}")
        print(traceback.format_exc())
        return jsonify({"error": str(e), "message": "Error resetting conversation."}), 500


if __name__ == "__main__":
    if not os.path.exists("templates"):
        os.makedirs("templates")
    if not os.path.exists("static"):
        os.makedirs("static")

    port = int(os.getenv("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)