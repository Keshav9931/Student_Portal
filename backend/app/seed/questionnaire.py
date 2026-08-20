import asyncio, uuid
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.models.questionnaire import QuestionnaireMeta, QuestionnaireOption, QuestionnaireQuestion

# Bumped from version 1 -> 2 because this replaces the old question set.
# Using a new version (instead of editing version 1 in place) means this
# script is safe to run even if version 1 was already seeded in your DB --
# it won't collide with old rows, and it flips `active_version` so the API
# starts serving these new questions immediately.
VERSION = 2

# Each row: (key, qtype, prompt, help_text, profile_field, is_required, config_extra, options)
# options: list of (value, label, icon_emoji)
QUESTIONS = [
    (
        'account_role', 'choice',
        'Are you here as a Student or a Provider?',
        "This decides which questions you'll see next.",
        'account_role', True, {},
        [('student', 'Student', '🎓'), ('provider', 'Provider', '🏢')],
    ),
    (
        'how_heard', 'choice',
        'How did you hear about us?',
        None,
        'how_heard', True, {},
        [
            ('instagram', 'Instagram', '📷'),
            ('friend', 'A friend told me', '👥'),
            ('college', 'My college/university', '🏫'),
            ('google', 'Google search', '🔍'),
            ('linkedin', 'LinkedIn', '💼'),
            ('other', 'Other', '🙂'),
        ],
    ),
    (
        'referred_by', 'text',
        'Who referred you? (optional)',
        'If a friend or agent sent you here, let us know their name.',
        'referred_by', False, {'placeholder': 'Their name'},
        [],
    ),
    (
        'looking_for', 'choice',
        'What are you looking for on the platform?',
        None,
        'looking_for', True, {},
        [
            ('accommodation', 'Accommodation', '🏠'),
            ('jobs', 'Jobs', '💼'),
            ('car', 'Buying/selling a car', '🚗'),
        ],
    ),
    (
        'budget', 'range',
        "What's your monthly budget for accommodation?",
        None,
        'budget', False, {'min': 0, 'max': 33000, 'step': 500, 'prefix': '₹'},
        [],
    ),
    (
        'study_year', 'choice',
        'Which year of study are you in?',
        None,
        'study_year', True, {},
        [
            ('1', '1st year', None),
            ('2', '2nd year', None),
            ('3', '3rd year', None),
            ('4', '4th year', None),
            ('grad', 'Graduate/PG', None),
        ],
    ),
    (
        'preferred_city', 'text',
        'Which city are you primarily based in?',
        "We'll prioritize listings and matches near you.",
        'preferred_city', True, {'placeholder': 'e.g. Bengaluru'},
        [],
    ),
    (
        'contact_preference', 'choice',
        'How should we notify you about new matches?',
        None,
        'contact_preference', True, {},
        [
            ('email', 'Email', '✉️'),
            ('whatsapp', 'WhatsApp', '💬'),
            ('app', 'In-app notifications', '🔔'),
            ('sms', 'SMS', '📱'),
        ],
    ),
    (
        'urgency', 'choice',
        'How soon are you looking to get started?',
        None,
        'urgency', True, {},
        [
            ('immediately', 'Immediately', '⚡'),
            ('month', 'Within a month', '🗓️'),
            ('quarter', '1-3 months', '📆'),
            ('exploring', 'Just exploring', '👀'),
        ],
    ),
    (
        'signup_ease', 'rating',
        'How easy was this signup so far?',
        None,
        'signup_ease_rating', False, {'min': 1, 'max': 5, 'style': 'stars'},
        [],
    ),
    (
        'recommend_score', 'rating',
        'How likely are you to recommend Student Portal to a friend?',
        None,
        'recommendation_rating', False,
        {'min': 0, 'max': 10, 'style': 'nps', 'low_label': 'Not likely', 'high_label': 'Very likely'},
        [],
    ),
]


async def main():
    async with AsyncSessionLocal() as db:
        meta = (await db.execute(select(QuestionnaireMeta).where(QuestionnaireMeta.id == 1))).scalar_one_or_none()
        if meta is None:
            db.add(QuestionnaireMeta(id=1, active_version=VERSION))
        else:
            meta.active_version = VERSION
        exists = (
            await db.execute(
                select(QuestionnaireQuestion).where(QuestionnaireQuestion.questionnaire_version == VERSION)
            )
        ).scalars().first()
        if exists:
            await db.commit()
            return
        for order, (_, qtype, prompt, help_text, profile_field, is_required, config_extra, options) in enumerate(
            QUESTIONS, 1
        ):
            config = dict(config_extra)
            icons = {value: icon for value, _label, icon in options if icon}
            if icons:
                config['icons'] = icons
            q = QuestionnaireQuestion(
                id=uuid.uuid4(),
                questionnaire_version=VERSION,
                display_order=order,
                purpose='profile',
                question_type=qtype,
                prompt_text=prompt,
                help_text=help_text,
                is_required=is_required,
                maps_to_profile_field=profile_field,
                config=config,
            )
            db.add(q)
            await db.flush()
            for i, (value, label, _icon) in enumerate(options):
                db.add(
                    QuestionnaireOption(
                        id=uuid.uuid4(),
                        question_id=q.id,
                        option_value=value,
                        option_label=label,
                        display_order=i,
                    )
                )
        await db.commit()


if __name__ == '__main__':
    asyncio.run(main())
