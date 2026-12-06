from datetime import datetime, timezone
import json
import os
from flask import current_app, has_app_context

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - optional until dependencies are installed
    genai = None
    types = None

AVAILABLE_MODELS = [
    {'id': 'gemini-3.5-flash-lite', 'label': 'Gemini 3.5 Flash-Lite', 'description': 'Fast everyday tutor & practice generator'},
    {'id': 'gemini-3.5-flash', 'label': 'Gemini 3.5 Flash', 'description': 'Balanced reasoning & clear explanations'},
    {'id': 'gemini-3.8-flash', 'label': 'Gemini 3.8 Flash', 'description': 'Latest flash reasoning model'},
]
ALLOWED_MODEL_IDS = {m['id'] for m in AVAILABLE_MODELS}


class AIServiceError(RuntimeError):
    """Raised when the configured LLM provider fails to produce a response."""


def _ai_settings():
    if has_app_context():
        provider = (current_app.config.get('AI_PROVIDER') or 'mock').strip().lower()
        api_key = (current_app.config.get('AI_API_KEY') or '').strip()
        default_model = (current_app.config.get('AI_MODEL') or 'gemini-3.5-flash-lite').strip()
    else:
        provider = os.getenv('AI_PROVIDER', 'mock').strip().lower()
        api_key = os.getenv('AI_API_KEY', '').strip()
        default_model = os.getenv('AI_MODEL', 'gemini-3.5-flash-lite').strip()
    if default_model not in ALLOWED_MODEL_IDS:
        default_model = 'gemini-3.5-flash-lite'
    return provider, api_key, default_model


def _resolve_model(requested_model, default_model):
    candidate = (requested_model or '').strip()
    return candidate if candidate in ALLOWED_MODEL_IDS else default_model


def get_ai_status():
    provider, api_key, default_model = _ai_settings()
    gemini_ready = provider == 'gemini' and bool(api_key) and genai is not None
    return {
        'provider': 'gemini' if gemini_ready else 'mock',
        'configured_provider': provider,
        'gemini_configured': bool(api_key),
        'sdk_installed': genai is not None,
        'model': default_model if gemini_ready else 'mock-v1',
        'default_model': default_model,
        'available_models': AVAILABLE_MODELS,
    }


def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _mock_answer(message, context=''):
    text = (message or '').strip()
    lower = text.lower()
    if 'list comprehension' in lower:
        answer = (
            'A **list comprehension** is a concise Python expression that creates a new list by transforming '
            'or filtering items from an iterable.\n\n'
            '```python\nsquares = [n * n for n in numbers if n % 2 == 0]\n```'
        )
    elif 'python' in lower:
        answer = (
            '**Python** is a readable, general-purpose language used for web backends, automation, data science, and AI. '
            'Start with variables, conditionals, loops, functions, and small hands-on projects.'
        )
    elif 'study' in lower or 'learn' in lower:
        answer = (
            'Try a focused **25-minute study block**:\n'
            '- Review one core concept in your own words\n'
            '- Build or trace one small example\n'
            '- Complete two active-recall practice questions'
        )
    else:
        answer = (
            f'Here is a learning-friendly starting point for **“{text}”**:\n'
            '- Break the concept into a plain-English definition\n'
            '- Walk through one concrete example\n'
            '- Test yourself with a short practice question'
        )
    return {
        'answer': answer,
        'suggestions': ['Ask for a simpler explanation', 'Generate a practice question', 'Summarize this topic'],
        'provider': 'mock',
        'model': 'mock-v1',
        'context_used': bool(context),
        'created_at': _now_iso(),
    }


def _mock_practice(topic, difficulty='medium', count=3):
    safe_count = max(1, min(int(count or 3), 5))
    bank = [
        {
            'question': f'What is the core idea behind {topic}?',
            'options': ['Its foundational concept and purpose', 'An unrelated UI layout', 'A random file extension', 'A hardware cable'],
            'answer': 'Its foundational concept and purpose',
            'explanation': f'Understanding why {topic} exists makes every later detail easier to connect.',
        },
        {
            'question': f'Which study activity best reinforces {topic}?',
            'options': ['Memorize without practice', 'Build and test a small example', 'Skip the exercises', 'Read only the headings'],
            'answer': 'Build and test a small example',
            'explanation': 'Active recall and hands-on examples build durable understanding.',
        },
        {
            'question': f'When debugging or reviewing {topic}, what is the best first step?',
            'options': ['Verify inputs and expected output', 'Delete all your work', 'Ignore error messages', 'Guess randomly'],
            'answer': 'Verify inputs and expected output',
            'explanation': 'Checking expected behavior against actual behavior quickly isolates gaps.',
        },
    ]
    return {
        'topic': topic,
        'difficulty': difficulty,
        'questions': bank[:safe_count],
        'provider': 'mock',
        'model': 'mock-v1',
    }


def _extract_json(text):
    raw = (text or '').strip()
    if raw.startswith('```'):
        lines = raw.splitlines()
        if lines and lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].strip() == '```':
            lines = lines[:-1]
        raw = '\n'.join(lines).strip()
    return json.loads(raw)


def _format_history(history):
    if not isinstance(history, list):
        return ''
    trimmed = []
    for item in history[-8:]:
        if not isinstance(item, dict):
            continue
        role = 'Student' if item.get('from') == 'user' else 'Tutor'
        text = str(item.get('text') or '').strip()
        if text:
            trimmed.append(f'{role}: {text[:1200]}')
    return '\n'.join(trimmed)


def answer_question(message, context='', history=None, model=None, user_role='student'):
    provider, api_key, default_model = _ai_settings()
    if provider != 'gemini' or not api_key or genai is None:
        return _mock_answer(message, context)

    chosen_model = _resolve_model(model, default_model)
    role_guidance = {
        'teacher': 'You are assisting an instructor on Learnova LMS with curriculum ideas, explanations, and teaching strategies.',
        'admin': 'You are assisting an administrator on Learnova LMS with educational operations and concise guidance.',
        'student': 'You are Learnova AI, a warm, encouraging study tutor for students on Learnova LMS.',
    }.get(user_role, 'You are Learnova AI, a helpful educational assistant on Learnova LMS.')

    system_instruction = (
        f'{role_guidance} Explain clearly using short paragraphs, bullet points, and fenced code blocks when helpful. '
        'Always return valid JSON with keys "answer" (markdown string) and "suggestions" (array of 3 concise follow-up prompts).'
    )

    parts = []
    if context:
        parts.append(f'Course & lesson context:\n{context.strip()[:4000]}')
    history_block = _format_history(history)
    if history_block:
        parts.append(f'Recent conversation:\n{history_block}')
    parts.append(f'Current question:\n{message.strip()}')
    prompt = '\n\n'.join(parts)

    schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            'answer': types.Schema(type=types.Type.STRING),
            'suggestions': types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
            ),
        },
        required=['answer', 'suggestions'],
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=chosen_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.6,
                response_mime_type='application/json',
                response_schema=schema,
            ),
        )
        parsed = _extract_json(response.text)
        answer_text = str(parsed.get('answer') or '').strip() or (response.text or '').strip()
        suggestions = [str(s).strip() for s in (parsed.get('suggestions') or []) if str(s).strip()][:3]
        if not suggestions:
            suggestions = ['Explain with an example', 'Quiz me on this', 'Summarize key takeaways']
        return {
            'answer': answer_text,
            'suggestions': suggestions,
            'provider': 'gemini',
            'model': chosen_model,
            'context_used': bool(context),
            'created_at': _now_iso(),
        }
    except Exception as exc:
        raise AIServiceError(f'Gemini request failed: {exc}') from exc


def generate_practice(topic, difficulty='medium', count=3, context='', model=None):
    provider, api_key, default_model = _ai_settings()
    safe_difficulty = difficulty if difficulty in ('easy', 'medium', 'hard') else 'medium'
    try:
        safe_count = max(1, min(int(count or 3), 5))
    except (TypeError, ValueError):
        safe_count = 3

    if provider != 'gemini' or not api_key or genai is None:
        return _mock_practice(topic, safe_difficulty, safe_count)

    chosen_model = _resolve_model(model, default_model)
    prompt_parts = [
        f'Generate {safe_count} {safe_difficulty}-difficulty multiple-choice practice questions on the topic: "{topic}".',
        'Each question must have 4 distinct options, the exact matching answer string from options, and a 1-2 sentence explanation.',
    ]
    if context:
        prompt_parts.append(f'Align questions with this course context:\n{context.strip()[:3000]}')

    question_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            'question': types.Schema(type=types.Type.STRING),
            'options': types.Schema(type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)),
            'answer': types.Schema(type=types.Type.STRING),
            'explanation': types.Schema(type=types.Type.STRING),
        },
        required=['question', 'options', 'answer', 'explanation'],
    )
    root_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            'questions': types.Schema(type=types.Type.ARRAY, items=question_schema),
        },
        required=['questions'],
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=chosen_model,
            contents='\n\n'.join(prompt_parts),
            config=types.GenerateContentConfig(
                system_instruction='You are an expert educator creating accurate, clear multiple-choice practice questions.',
                temperature=0.5,
                response_mime_type='application/json',
                response_schema=root_schema,
            ),
        )
        parsed = _extract_json(response.text)
        questions = []
        for item in (parsed.get('questions') or [])[:safe_count]:
            if not isinstance(item, dict):
                continue
            opts = [str(o).strip() for o in (item.get('options') or []) if str(o).strip()][:4]
            ans = str(item.get('answer') or '').strip()
            if opts and ans not in opts:
                ans = opts[0]
            if item.get('question') and opts:
                questions.append({
                    'question': str(item['question']).strip(),
                    'options': opts,
                    'answer': ans,
                    'explanation': str(item.get('explanation') or '').strip(),
                })
        if not questions:
            raise AIServiceError('Gemini returned no valid practice questions.')
        return {
            'topic': topic,
            'difficulty': safe_difficulty,
            'questions': questions,
            'provider': 'gemini',
            'model': chosen_model,
        }
    except AIServiceError:
        raise
    except Exception as exc:
        raise AIServiceError(f'Gemini practice generation failed: {exc}') from exc
