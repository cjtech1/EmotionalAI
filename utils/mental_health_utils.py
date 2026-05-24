"""
Mental Health Utils - Contains functions to identify potential signs of 
mental health issues from user input.
"""
import re

# Ensure NLTK data is downloaded

# Keywords related to different mental health states
ANXIETY_KEYWORDS = [
    'anxiety', 'anxious', 'worry', 'worried', 'panic', 'fear', 'scared', 
    'nervous', 'stress', 'stressed', 'overwhelming', 'tension', 'afraid', 
    'frightened', 'apprehensive', 'uneasy', 'restless'
]

DEPRESSION_KEYWORDS = [
    'depression', 'depressed', 'sad', 'unhappy', 'hopeless', 'worthless', 
    'empty', 'numb', 'tired', 'exhausted', 'despair', 'miserable', 'lonely', 
    'alone', 'grief', 'down', 'blue', 'upset', 'hurt', 'lost'
]

BURNOUT_KEYWORDS = [
    'burnout', 'exhausted', 'tired', 'fatigue', 'overwhelmed', 'drained', 
    'overworked', 'stressed', 'workload', 'pressure', 'deadlines', 'too much', 
    'can\'t cope', 'can\'t handle', 'breaking point', 'overload'
]

SUICIDAL_KEYWORDS = [
    'suicide', 'suicidal', 'kill myself', 'end it all', 'want to die', 
    'better off dead', 'no reason to live', 'can\'t go on', 'too much to bear'
]

IMMEDIATE_HELP_NEEDED_PHRASES = [
    'kill myself', 'end my life', 'want to die', 'planning to commit suicide',
    'going to kill myself', 'no reason to live', 'better off dead',
    'can\'t go on anymore', 'want to end it all', 'ready to die'
]

def _normalize_message(message):
    """
    Collapse the message into a simplified lowercase text string.
    """
    return " ".join(re.findall(r"[a-z0-9']+", message.lower()))

def _score_terms(normalized_message, keywords, word_weight=0.28, phrase_weight=0.4):
    """
    Score keyword and phrase matches using unique terms only.
    """
    score = 0.0
    matches = []

    for term in keywords:
        if " " in term:
            if term in normalized_message:
                score += phrase_weight
                matches.append(term)
        else:
            if re.search(rf"\b{re.escape(term)}\b", normalized_message):
                score += word_weight
                matches.append(term)

    return min(score, 1.0), matches

def detect_mental_health_issues(message):
    """
    Detect potential mental health issues from user input.
    Returns a dictionary with detected issues and confidence scores.
    """
    result = {
        'anxiety': 0,
        'depression': 0,
        'burnout': 0,
        'suicidal': 0,
        'immediate_help': False,
        'themes': [],
        'matched_terms': []
    }

    if not message:
        return result

    normalized_message = _normalize_message(message)

    # Check for immediate help needed phrases first.
    for phrase in IMMEDIATE_HELP_NEEDED_PHRASES:
        if phrase in normalized_message:
            result['immediate_help'] = True
            result['suicidal'] = 1.0
            result['themes'].append('suicidal')
            result['matched_terms'].append(phrase)
            break

    anxiety_score, anxiety_matches = _score_terms(normalized_message, ANXIETY_KEYWORDS)
    depression_score, depression_matches = _score_terms(normalized_message, DEPRESSION_KEYWORDS)
    burnout_score, burnout_matches = _score_terms(normalized_message, BURNOUT_KEYWORDS)
    suicidal_score, suicidal_matches = _score_terms(
        normalized_message,
        SUICIDAL_KEYWORDS,
        word_weight=0.45,
        phrase_weight=0.65,
    )

    result['anxiety'] = anxiety_score
    result['depression'] = depression_score
    result['burnout'] = burnout_score

    if not result['immediate_help']:
        result['suicidal'] = suicidal_score
    else:
        result['suicidal'] = 1.0

    result['matched_terms'].extend(anxiety_matches)
    result['matched_terms'].extend(depression_matches)
    result['matched_terms'].extend(burnout_matches)
    result['matched_terms'].extend(suicidal_matches)

    category_scores = {
        'anxiety': anxiety_score,
        'depression': depression_score,
        'burnout': burnout_score,
        'suicidal': result['suicidal'],
    }

    for category, score in sorted(category_scores.items(), key=lambda item: item[1], reverse=True):
        if score > 0:
            result['themes'].append(category)

    result['matched_terms'] = list(dict.fromkeys(result['matched_terms']))[:12]
    result['themes'] = list(dict.fromkeys(result['themes']))

    return result

def get_concern_level(mental_health_data):
    """
    Determine overall concern level based on detected mental health issues.
    Returns: low, moderate, high, or critical
    """
    if mental_health_data['immediate_help']:
        return "critical"

    max_score = max(
        mental_health_data['anxiety'],
        mental_health_data['depression'],
        mental_health_data['burnout'],
        mental_health_data['suicidal']
    )

    if mental_health_data['suicidal'] > 0.3:
        return "critical"
    elif max_score >= 0.7:
        return "high"
    elif max_score >= 0.25:
        return "moderate"
    else:
        return "low"
def detect_mental_health_issues(message):
    """
    Detect potential mental health issues from user input.
    Returns a dictionary with detected issues and confidence scores.
    """
    if not message:
        return {
            'anxiety': 0,
            'depression': 0,
            'burnout': 0,
            'suicidal': 0,
            'immediate_help': False
        }
        
    message = message.lower()
    
    # Use a simple word split instead of NLTK tokenization to avoid errors
    words = message.split()
    
    result = {
        'anxiety': 0,
        'depression': 0,
        'burnout': 0,
        'suicidal': 0,
        'immediate_help': False
    }
    
    # Check for immediate help needed phrases first
    for phrase in IMMEDIATE_HELP_NEEDED_PHRASES:
        if phrase in message:
            result['immediate_help'] = True
            result['suicidal'] = 1.0
            break
            
    # Calculate confidence scores
    word_count = len(words)
    if word_count == 0:
        return result
        
    for word in words:
        if word in ANXIETY_KEYWORDS:
            result['anxiety'] += 1/word_count
        if word in DEPRESSION_KEYWORDS:
            result['depression'] += 1/word_count
        if word in BURNOUT_KEYWORDS:
            result['burnout'] += 1/word_count
        if word in SUICIDAL_KEYWORDS:
            result['suicidal'] += 1/word_count
    
    # Normalize scores between 0 and 1
    for key in ['anxiety', 'depression', 'burnout', 'suicidal']:
        result[key] = min(result[key], 1.0)
        
    return result

def get_concern_level(mental_health_data):
    """
    Determine overall concern level based on detected mental health issues.
    Returns: low, moderate, high, or critical
    """
    if mental_health_data['immediate_help']:
        return "critical"
    
    max_score = max(
        mental_health_data['anxiety'],
        mental_health_data['depression'],
        mental_health_data['burnout'],
        mental_health_data['suicidal']
    )
    
    if mental_health_data['suicidal'] > 0.3:
        return "critical"
    elif max_score > 0.6:
        return "high"
    elif max_score > 0.3:
        return "moderate"
    else:
        return "low"
