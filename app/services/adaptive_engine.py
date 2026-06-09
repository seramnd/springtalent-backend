import random
from collections import defaultdict
from sqlalchemy.orm import Session

from app.models.question import Question




DOMAINS = [
    "digital_design",
    "analog_design",
    "backend",
    "mixed_signal",
    "eda_tools",
    "verification"
]

TOTAL_QUESTIONS = 20


# Base allocation per domain (balanced for small + large datasets)
BASE_DISTRIBUTION = {
    "digital_design": 4,
    "analog_design": 4,
    "backend": 3,
    "mixed_signal": 3,
    "eda_tools": 3,
    "verification": 3
}


# Difficulty weights (used later for adaptive upgrade)
DIFFICULTY_WEIGHTS = {
    1: 1.5,  # easy
    2: 1.2,
    3: 1.0,  # medium
    4: 0.8,
    5: 0.6   # hard
}




def get_questions_by_domain(db: Session, domain: str):
    return db.query(Question).filter(
        Question.domain == domain
    ).all()


def shuffle_weighted(questions):
    """
    Weighted shuffle (bias toward easier questions slightly)
    """
    weighted = []

    for q in questions:
        weight = DIFFICULTY_WEIGHTS.get(q.difficulty, 1.0)
        weighted.extend([q] * int(weight * 10))

    random.shuffle(weighted)

    seen = set()
    result = []

    for q in weighted:
        if q.id not in seen:
            result.append(q)
            seen.add(q.id)

    return result


def pick_n(questions, n, used_ids):
    
    available = [q for q in questions if q.id not in used_ids]

    if not available:
        return []

    selected = random.sample(
        available,
        min(n, len(available))
    )

    for q in selected:
        used_ids.add(q.id)

    return selected


def generate_assessment_questions(db: Session):
    """
    Generates 20 balanced + weighted questions
    """

    selected_questions = []
    used_ids = set()

    domain_questions = {
        domain: shuffle_weighted(get_questions_by_domain(db, domain))
        for domain in DOMAINS
    }

    # STEP 1: Balanced per domain
    for domain, count in BASE_DISTRIBUTION.items():
        questions = domain_questions.get(domain, [])

        picked = pick_n(questions, count, used_ids)
        selected_questions.extend(picked)

    # STEP 2: Fill remaining slots (if any)
    all_questions = [
        q for qs in domain_questions.values()
        for q in qs
    ]

    remaining_slots = TOTAL_QUESTIONS - len(selected_questions)

    if remaining_slots > 0:
        extra = pick_n(all_questions, remaining_slots, used_ids)
        selected_questions.extend(extra)

    # STEP 3: Final shuffle for randomness
    random.shuffle(selected_questions)

    return selected_questions[:TOTAL_QUESTIONS]