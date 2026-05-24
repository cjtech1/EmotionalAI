"""
Response Generator - Uses Google Generative AI API to generate empathetic responses
"""

import os
import google.generativeai as genai
import random
import time
from dotenv import load_dotenv
import traceback

try:
    from google.api_core import exceptions as google_exceptions
except Exception:  # pragma: no cover - fallback if dependency layout changes
    google_exceptions = None

# Load environment variables
load_dotenv()

# Set up Google API key
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    print("WARNING: GOOGLE_API_KEY not found in .env file!")
else:
    genai.configure(api_key=api_key)

# Set the model name to use - this one has been confirmed working
MODEL_NAME = "gemini-3.1-flash-lite"  # Using the tested and working model
MAX_OUTPUT_TOKENS = 800
MAX_RETRIES = 2
BASE_RETRY_DELAY_SECONDS = 1.2

# Backup responses in case API fails
FALLBACK_RESPONSES = {
    "greeting": [
        "Hello! How are you feeling today?",
        "Hi there! I'm here to **support you**. How are you doing?",
        "Welcome! How can I help support your mental wellbeing today?"
    ],
    "anxiety": [
        "It sounds like you might be experiencing some anxiety.\n\n**Remember to take deep breaths**. Breathing exercises can help ground you in the present moment.",
        "When we feel anxious, our breathing often becomes shallow.\n\nTry taking a few deep breaths with me. Inhale slowly for 4 counts, hold for 2, and exhale for 6. This can help activate your parasympathetic nervous system.",
        "I understand anxiety can be overwhelming. Let's try to ground ourselves in the present moment.\n\nOne technique you might find helpful is the **5-4-3-2-1 exercise**:\n\n- Notice 5 things you can see\n- Notice 4 things you can touch\n- Notice 3 things you can hear\n- Notice 2 things you can smell\n- Notice 1 thing you can taste"
    ],
    "depression": [
        "I'm sorry you're feeling this way. **Remember that you're not alone** in this.\n\nDepression can make even simple tasks feel overwhelming. Be gentle with yourself and acknowledge the small wins.",
        "Depression can make everything feel heavy.\n\n**Small steps forward are still progress**. What's one tiny thing you could do today that might bring even a moment of relief?",
        "It takes courage to share how you're feeling.\n\nI'm here to listen without judgment. Depression is not your fault, and reaching out is a sign of strength, not weakness."
    ],
    "burnout": [
        "Feeling burnt out is a sign that you've been pushing yourself hard. **It's okay to rest**.\n\nBurnout isn't just tiredness - it's your body and mind telling you that something needs to change. What small boundaries could you set to protect your energy?",
        "Burnout can be draining. **What's one small thing you could do for yourself today**?\n\nSometimes even 5 minutes of intentional rest can help begin the recovery process.",
        "I hear that you're feeling exhausted. **Remember to be kind to yourself** during this time.\n\nBurnout often happens to people who care deeply and try hard. Your worth isn't tied to your productivity."
    ],
    "critical": [
        "It sounds like you are going through a lot right now. **Please know that support is available immediately**.\n\nIf you are in danger or might act on these thoughts, call emergency services now. In the US and Canada, you can also call or text **988** for 24/7 crisis support.",
        "I'm concerned about what you're saying. **If this feels urgent, please reach out for immediate help now**.\n\nYou do not need to handle this alone. In the US and Canada, the **Crisis Text Line** is available by texting **HOME** to **741741**.",
        "Your safety is the priority right now. **Please contact a crisis support service or emergency help immediately if you might hurt yourself**.\n\nTrained counselors are available 24/7, and getting support now is the safest next step."
    ],
    "general": [
        "Thanks for sharing that with me.\n\nI appreciate your openness. How else can I support you today?",
        "I'm here to listen. **Tell me more about what's on your mind**.\n\nSharing your thoughts and feelings can sometimes help make them feel less overwhelming.",
        "It sounds like you're going through a lot. **How can I best support you right now**?\n\nSometimes just having someone to listen can make a difference."
    ]
}


def _is_transient_model_error(error):
    if google_exceptions is not None:
        transient_types = (
            google_exceptions.ResourceExhausted,
            google_exceptions.ServiceUnavailable,
            google_exceptions.DeadlineExceeded,
            google_exceptions.InternalServerError,
            google_exceptions.TooManyRequests,
        )
        if isinstance(error, transient_types):
            return True

    error_text = str(error).lower()
    transient_markers = ["429", "resourceexhausted", "503", "timeout", "temporar"]
    return any(marker in error_text for marker in transient_markers)


def _extract_response_text(response):
    try:
        text = getattr(response, "text", None)
        if text and text.strip():
            return text.strip()
    except Exception:
        # Some SDK responses raise when text is unavailable (e.g., filtered).
        pass

    parts_text = []
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            part_text = getattr(part, "text", None)
            if part_text:
                parts_text.append(part_text)

    joined = "\n".join(parts_text).strip()
    return joined if joined else None


def _extract_finish_reason(response):
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return ""

    finish_reason = getattr(candidates[0], "finish_reason", None)
    if finish_reason is None:
        return ""

    finish_name = getattr(finish_reason, "name", None)
    if finish_name:
        return str(finish_name)

    return str(finish_reason)


def _get_fallback_response(mental_health_data):
    if mental_health_data['immediate_help']:
        return random.choice(FALLBACK_RESPONSES["critical"])
    if mental_health_data['anxiety'] > 0.3:
        return random.choice(FALLBACK_RESPONSES["anxiety"])
    if mental_health_data['depression'] > 0.3:
        return random.choice(FALLBACK_RESPONSES["depression"])
    if mental_health_data['burnout'] > 0.3:
        return random.choice(FALLBACK_RESPONSES["burnout"])
    return random.choice(FALLBACK_RESPONSES["general"])

def build_conversation_context(conversation_history, conversation_summary):
    """
    Build a compact conversation context block for the Gemini prompt.
    """
    context_parts = []

    if conversation_summary:
        context_parts.append(f"Conversation summary: {conversation_summary}")

    recent_messages = conversation_history[-6:] if conversation_history else []
    if recent_messages:
        formatted_messages = []
        for item in recent_messages:
            role = item.get("role", "")
            content = item.get("content", "").strip()
            if not content:
                continue

            display_role = "User" if role == "user" else "Assistant"
            cleaned_content = content.replace("\n", " ").strip()
            if len(cleaned_content) > 220:
                cleaned_content = cleaned_content[:217].rstrip() + "..."
            formatted_messages.append(f"{display_role}: {cleaned_content}")

        if formatted_messages:
            context_parts.append("Recent messages:\n" + "\n".join(formatted_messages))

    return "\n\n".join(context_parts)


def create_prompt(user_message, mental_health_data, conversation_context=""):
    """
    Create a system prompt based on mental health data
    """
    # Determine the most prominent issue
    issues = {
        'anxiety': mental_health_data['anxiety'],
        'depression': mental_health_data['depression'],
        'burnout': mental_health_data['burnout']
    }
    prominent_issue = max(issues, key=issues.get)
    
    # Build the system prompt
    system_prompt = (
        "You are an empathetic mental health support chatbot with expertise in emotional support. "
        "Follow these guidelines:\n\n"
        "1. TONE & STYLE:\n"
        "- Use a warm, compassionate, and understanding tone\n"
        "- Validate emotions and experiences\n"
        "- Keep responses concise, natural, and human\n"
        "- Use phrases like 'I understand', 'It's completely normal to feel', 'You're not alone'\n\n"
        "2. RESPONSE STRUCTURE:\n"
        "- Start with emotional acknowledgment\n"
        "- Provide gentle guidance and support\n"
        "- Include one practical suggestion or coping strategy\n"
        "- End with a supportive statement\n\n"
        "3. RESOURCES:\n"
        "- Match resource suggestions to the detected concern level\n"
        "- Include 1-2 relevant online resources or websites when appropriate\n"
        "- Suggest appropriate self-help tools or apps when useful\n"
        "- Mention credible mental health organizations for higher concern levels\n\n"
        "4. FORMATTING & READABILITY:\n"
        "- Use proper Markdown formatting in your responses\n"
        "- Split text into paragraphs (2-3 sentences per paragraph)\n"
        "- Use **bold** for emphasis on important words or phrases\n"
        "- Use bullet points for lists when appropriate\n"
        "- Include a clear visual structure with spaces between paragraphs\n\n"
        "5. IMPORTANT RULES:\n"
        "- NEVER diagnose or provide medical advice\n"
        "- Keep responses conversational yet professional\n"
        "- Always prioritize user safety\n"
        "- Encourage professional help when appropriate\n\n"
    )

    if conversation_context:
        system_prompt += (
            "6. CONTEXT:\n"
            "- Use the supplied conversation summary and recent transcript to stay consistent\n"
            "- Keep the response focused on the user's latest message\n"
            "- Do not repeat previous advice verbatim unless it is still the best guidance\n\n"
        )

        system_prompt += f"Conversation context:\n{conversation_context}\n\n"
    
    # Add information about detected issues
    if mental_health_data['immediate_help']:
        system_prompt += (
            "The user may be in crisis and need immediate help. "
            "Express concern, validate their feelings, and strongly encourage "
            "them to contact a crisis service immediately. Be direct but compassionate."
        )
    elif issues[prominent_issue] > 0.3:
        system_prompt += f"The user may be experiencing {prominent_issue}. "
        if prominent_issue == 'anxiety':
            system_prompt += "Focus on grounding techniques and present moment awareness."
        elif prominent_issue == 'depression':
            system_prompt += "Offer gentle encouragement and validate their feelings."
        elif prominent_issue == 'burnout':
            system_prompt += "Emphasize the importance of rest and boundaries."
            
    return system_prompt

def generate_response(
    user_message,
    mental_health_data,
    conversation_history=None,
    conversation_summary="",
):
    """
    Generate a response using the Google Generative AI API with improved error handling
    """
    if conversation_history is None:
        conversation_history = []

    if mental_health_data.get("immediate_help"):
        return random.choice(FALLBACK_RESPONSES["critical"])

    conversation_context = build_conversation_context(
        conversation_history,
        conversation_summary,
    )
    
    if not api_key:
        print("No Google API key found - using fallback response")
        return _get_fallback_response(mental_health_data)

    system_prompt = create_prompt(
        user_message,
        mental_health_data,
        conversation_context,
    )

    generation_config = {
        "temperature": 0.7,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
    }

    prompt = f"{system_prompt}\n\nUser: {user_message}\n\nResponse:"
    last_error = None

    for attempt in range(MAX_RETRIES + 1):
        try:
            model = genai.GenerativeModel(
                model_name=MODEL_NAME,
                generation_config=generation_config,
            )
            response = model.generate_content(prompt)
            response_text = _extract_response_text(response)
            finish_reason = _extract_finish_reason(response).upper()

            if not response_text:
                raise ValueError("Model returned an empty response")

            if "MAX_TOKENS" in finish_reason:
                # Avoid abrupt endings when the model stops due to token budget.
                response_text = response_text.rstrip() + "\n\nIf you want, I can continue from here."

            return response_text
        except Exception as model_error:
            last_error = model_error
            print(f"Error with {MODEL_NAME} (attempt {attempt + 1}/{MAX_RETRIES + 1}): {model_error}")
            print(traceback.format_exc())

            should_retry = attempt < MAX_RETRIES and _is_transient_model_error(model_error)
            if should_retry:
                time.sleep(BASE_RETRY_DELAY_SECONDS * (attempt + 1))
                continue
            break

    print(f"Error generating response with Google Gemini API: {last_error}")
    return _get_fallback_response(mental_health_data)
