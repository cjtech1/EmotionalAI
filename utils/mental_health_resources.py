"""
Mental Health Resources - Contains information about mental health resources
"""

# Crisis Resources
CRISIS_RESOURCES = [
    {
        "name": "988 Suicide & Crisis Lifeline",
        "description": "24/7, free and confidential support for people in distress in the US and Canada",
        "contact": "Call or text 988",
        "website": "https://988lifeline.org/"
    },
    {
        "name": "Crisis Text Line",
        "description": "Free 24/7 text support for those in crisis in the US and Canada",
        "contact": "Text HOME to 741741",
        "website": "https://www.crisistextline.org/"
    }
]

# General Mental Health Resources
GENERAL_RESOURCES = [
    {
        "name": "National Alliance on Mental Illness (NAMI)",
        "description": "Advocacy, education, and support for individuals affected by mental illness",
        "website": "https://www.nami.org/",
        "helpline": "1-800-950-NAMI (6264)"
    },
    {
        "name": "Mental Health America",
        "description": "Promotes mental health and provides resources and screenings",
        "website": "https://www.mhanational.org/"
    },
    {
        "name": "Substance Abuse and Mental Health Services Administration (SAMHSA)",
        "description": "Information and treatment referrals",
        "website": "https://www.samhsa.gov/",
        "helpline": "1-800-662-HELP (4357)"
    }
]

# Apps and Online Resources
ONLINE_RESOURCES = [
    {
        "name": "Headspace",
        "description": "Meditation and mindfulness app",
        "website": "https://www.headspace.com/"
    },
    {
        "name": "Calm",
        "description": "Sleep, meditation and relaxation app",
        "website": "https://www.calm.com/"
    },
    {
        "name": "7 Cups",
        "description": "Online therapy and free emotional support",
        "website": "https://www.7cups.com/"
    },
    {
        "name": "Moodfit",
        "description": "Tools to help your mental health, including mood tracking",
        "website": "https://www.getmoodfit.com/"
    }
]

# Books and Reading Materials
READING_RESOURCES = [
    {
        "name": "The Anxiety and Phobia Workbook",
        "author": "Edmund J. Bourne",
        "description": "Practical guide with exercises for managing anxiety"
    },
    {
        "name": "Feeling Good: The New Mood Therapy",
        "author": "David D. Burns",
        "description": "Classic self-help book using cognitive behavioral therapy principles"
    },
    {
        "name": "The Upward Spiral",
        "author": "Alex Korb",
        "description": "Uses neuroscience to explain how to reverse depression"
    }
]

def get_resources_by_concern(concern_level):
    """
    Return appropriate resources based on concern level
    """
    # Default empty structure to ensure consistent response format
    response = {
        "message": "",
        "resources": [],
        "type": concern_level  # Adding type for frontend handling
    }
    
    if concern_level == "critical":
        response.update({
            "message": "These resources can provide immediate support right now:",
            "resources": CRISIS_RESOURCES,
            "priority": "high"
        })
    elif concern_level == "high":
        response.update({
            "message": "Here are some helpful mental health resources and urgent support options:",
            "resources": CRISIS_RESOURCES + GENERAL_RESOURCES[:1],
            "priority": "medium"
        })
    elif concern_level == "moderate":
        response.update({
            "message": "These resources might be helpful as you work through this:",
            "resources": GENERAL_RESOURCES + ONLINE_RESOURCES[:2],
            "priority": "low"
        })
    else:
        response.update({
            "message": "If you're interested in learning more about mental wellness, check out these resources:",
            "resources": ONLINE_RESOURCES + READING_RESOURCES[:1],
            "priority": "info"
        })
    
    return response