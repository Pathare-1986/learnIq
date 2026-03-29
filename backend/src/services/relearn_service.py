import base64
import json
import logging
import os
from urllib import parse, request
from urllib.error import HTTPError, URLError

from src.core.exceptions import AppException
from src.models.relearn import RelearnGenerateRequest, RelearnGenerateResponse

OPENAI_API_KEY_ENV = "OPENAI_API_KEY"
IMAGEKIT_PRIVATE_KEY_ENV = "IMAGEKIT_PRIVATE_KEY"
VOICE_RSS_API_KEY_ENV = "VOICE_RSS_API_KEY"
logger = logging.getLogger(__name__)


def _http_json_post(url: str, payload: dict, headers: dict[str, str], timeout: float = 20.0) -> dict:
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(url=url, data=body, headers=headers, method="POST")

    try:
        with request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise AppException(
            status_code=502,
            error="provider_http_error",
            message=f"Provider request failed: {detail or str(exc)}",
        ) from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AppException(
            status_code=502,
            error="provider_request_failed",
            message="Provider request failed while generating relearn content.",
        ) from exc


def _fallback_summary(topic: str) -> str:
    return (
        f"{topic} explained in simple language:\n\n"
        "1) Big idea: Start by understanding what the topic is trying to do and why it is useful. "
        "Think of it as a tool that helps you solve one type of problem step by step.\n\n"
        "2) Core concepts: Learn the key words, what each symbol means, and when each method is used. "
        "Do not memorize blindly; connect each concept to a small example.\n\n"
        "3) Formulas and rules: For every formula, know three things: what each part means, when to apply it, "
        "and what common mistake to avoid.\n\n"
        "4) Problem-solving flow: Read the question, identify the pattern, choose the right rule, solve slowly, "
        "and verify your final answer.\n\n"
        "5) Mistake prevention: Watch signs carefully, check domain/conditions, and verify each transformation. "
        "If you get stuck, break the problem into smaller steps.\n\n"
        "6) Practice plan: Start with easy questions, then medium ones, then mixed problems. "
        "After each question, write one line about what worked and what confused you."
    )


def _generate_summary_simple(topic: str, topic_content: str) -> str:
    api_key = os.getenv(OPENAI_API_KEY_ENV, "").strip()
    if not api_key:
        return _fallback_summary(topic)

    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a math tutor for weak learners. Create a detailed summary in very simple words. "
                    "Use 220-420 words. Cover all important parts from the input: theory, objectives, core concepts, "
                    "formula meaning, step-by-step approach, common mistakes, and quick practice direction. "
                    "Use short sentences and a supportive tone. Include one real-life analogy and one small worked-style explanation."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Topic: {topic}\n\n"
                    "Please explain this topic clearly for a weak learner and keep the language very easy.\n\n"
                    f"Content:\n{topic_content}"
                ),
            },
        ],
        "temperature": 0.5,
    }

    try:
        result = _http_json_post(
            url="https://api.openai.com/v1/chat/completions",
            payload=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
        )
    except AppException:
        return _fallback_summary(topic)

    choices = result.get("choices")
    if not isinstance(choices, list) or not choices:
        raise AppException(
            status_code=502,
            error="openai_invalid_response",
            message="OpenAI did not return a summary.",
        )

    message = choices[0].get("message", {})
    summary = str(message.get("content", "")).strip()
    if not summary:
        return _fallback_summary(topic)

    return summary


def _topic_visual_prompt(topic: str, topic_content: str) -> str:
    topic_lower = topic.lower()

    base = (
        "Create a clean educational concept image for weak learners. "
        "Use an infographic style with labels, arrows, and a small solved example. "
        "High contrast, minimal clutter, no decorative stock-photo look, 16:9 layout."
    )

    if "algebra" in topic_lower:
        return (
            f"{base} Topic: Algebra. Show equation balancing as a scale diagram, factor tree, "
            "and one worked example transforming 2x+7=23 to x=8 with clear step labels."
        )
    if "functions" in topic_lower:
        return (
            f"{base} Topic: Functions. Show input-output mapping boxes, domain/range region, "
            "composition f(g(x)) flow arrows, and a mini inverse check diagram."
        )
    if "limit" in topic_lower:
        return (
            f"{base} Topic: Limits. Show a graph approaching a point from left/right, "
            "an indeterminate 0/0 simplification panel, and continuity checklist."
        )
    if "different" in topic_lower:
        return (
            f"{base} Topic: Differentiation. Show tangent slope at a point, "
            "power rule flow, chain rule nesting arrows, and one compact worked derivative."
        )
    if "integrat" in topic_lower:
        return (
            f"{base} Topic: Integration. Show area-under-curve shading, "
            "antiderivative relation to derivative, and a definite integral bounds example."
        )

    return f"{base} Topic: {topic}. Content hints: {topic_content[:600]}"


def _generate_openai_image_data_url(topic: str, topic_content: str) -> str | None:
    api_key = os.getenv(OPENAI_API_KEY_ENV, "").strip()
    if not api_key:
        logger.warning("OpenAI image skipped: missing OPENAI_API_KEY")
        return None

    payload = {
        "model": "gpt-image-1",
        "prompt": _topic_visual_prompt(topic, topic_content),
        "size": "1536x1024",
    }

    try:
        result = _http_json_post(
            url="https://api.openai.com/v1/images/generations",
            payload=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            timeout=45.0,
        )
    except AppException as exc:
        logger.error("OpenAI image generation failed: %s", exc.message)
        return None

    data = result.get("data")
    if not isinstance(data, list) or not data:
        logger.error("OpenAI image generation returned empty data list")
        return None

    first = data[0]
    b64 = first.get("b64_json") if isinstance(first, dict) else None
    if not isinstance(b64, str) or not b64.strip():
        logger.error("OpenAI image generation missing b64_json payload")
        return None

    return f"data:image/png;base64,{b64}"


def _topic_svg_diagram_data_url(topic: str) -> str:
    topic_lower = topic.lower()

    if "algebra" in topic_lower:
        svg = """
<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>
<rect width='1280' height='720' fill='#f8fafc'/>
<text x='60' y='80' font-size='44' font-family='Segoe UI' fill='#0f172a'>Algebra Concept Map</text>
<rect x='70' y='120' width='520' height='220' rx='16' fill='#e0f2fe' stroke='#0284c7' stroke-width='3'/>
<text x='95' y='170' font-size='28' fill='#0c4a6e'>Equation Balance</text>
<text x='95' y='215' font-size='22' fill='#0f172a'>2x + 7 = 23  ->  2x = 16  ->  x = 8</text>
<line x1='650' y1='230' x2='1120' y2='230' stroke='#334155' stroke-width='4'/>
<line x1='885' y1='230' x2='835' y2='300' stroke='#334155' stroke-width='4'/>
<line x1='885' y1='230' x2='935' y2='300' stroke='#334155' stroke-width='4'/>
<text x='760' y='360' font-size='24' fill='#334155'>Balance both sides equally</text>
</svg>
"""
    elif "functions" in topic_lower:
        svg = """
<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>
<rect width='1280' height='720' fill='#f8fafc'/>
<text x='60' y='80' font-size='44' font-family='Segoe UI' fill='#0f172a'>Functions: Input -> Rule -> Output</text>
<rect x='80' y='160' width='220' height='120' rx='16' fill='#dcfce7' stroke='#16a34a' stroke-width='3'/><text x='130' y='230' font-size='30'>Input x</text>
<rect x='520' y='160' width='240' height='120' rx='16' fill='#fef9c3' stroke='#ca8a04' stroke-width='3'/><text x='580' y='230' font-size='30'>f(x)=2x+1</text>
<rect x='980' y='160' width='220' height='120' rx='16' fill='#dbeafe' stroke='#2563eb' stroke-width='3'/><text x='1020' y='230' font-size='30'>Output</text>
<line x1='300' y1='220' x2='520' y2='220' stroke='#334155' stroke-width='4'/><line x1='760' y1='220' x2='980' y2='220' stroke='#334155' stroke-width='4'/>
<text x='90' y='390' font-size='28' fill='#1f2937'>Composition: (f o g)(x) = f(g(x))</text>
<text x='90' y='440' font-size='24' fill='#374151'>Check inverse by f(f^-1(x)) = x</text>
</svg>
"""
    elif "limit" in topic_lower:
        svg = """
<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>
<rect width='1280' height='720' fill='#f8fafc'/>
<text x='60' y='80' font-size='44' font-family='Segoe UI' fill='#0f172a'>Limits and Continuity</text>
<line x1='120' y1='520' x2='620' y2='520' stroke='#334155' stroke-width='3'/><line x1='220' y1='620' x2='220' y2='180' stroke='#334155' stroke-width='3'/>
<path d='M 140 500 C 260 410, 310 330, 430 320 C 500 315, 560 360, 600 460' stroke='#2563eb' stroke-width='5' fill='none'/>
<circle cx='430' cy='320' r='9' fill='#ef4444'/>
<text x='660' y='280' font-size='26' fill='#1f2937'>Approach from left and right</text>
<text x='660' y='330' font-size='24' fill='#374151'>If both match, limit exists</text>
<text x='660' y='380' font-size='24' fill='#374151'>Then compare with f(a) for continuity</text>
</svg>
"""
    elif "different" in topic_lower:
        svg = """
<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>
<rect width='1280' height='720' fill='#f8fafc'/>
<text x='60' y='80' font-size='44' font-family='Segoe UI' fill='#0f172a'>Differentiation: Rate of Change</text>
<line x1='120' y1='540' x2='620' y2='540' stroke='#334155' stroke-width='3'/><line x1='190' y1='620' x2='190' y2='180' stroke='#334155' stroke-width='3'/>
<path d='M 130 520 C 280 470, 350 360, 600 260' stroke='#7c3aed' stroke-width='5' fill='none'/>
<line x1='360' y1='390' x2='540' y2='300' stroke='#ef4444' stroke-width='4'/>
<text x='650' y='260' font-size='26' fill='#1f2937'>Tangent slope = derivative</text>
<text x='650' y='320' font-size='24' fill='#374151'>Power rule: d/dx(x^n)=n x^(n-1)</text>
<text x='650' y='370' font-size='24' fill='#374151'>Chain rule for nested functions</text>
</svg>
"""
    elif "integrat" in topic_lower:
        svg = """
<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>
<rect width='1280' height='720' fill='#f8fafc'/>
<text x='60' y='80' font-size='44' font-family='Segoe UI' fill='#0f172a'>Integration: Area and Accumulation</text>
<line x1='120' y1='520' x2='620' y2='520' stroke='#334155' stroke-width='3'/><line x1='190' y1='620' x2='190' y2='180' stroke='#334155' stroke-width='3'/>
<path d='M 130 500 C 230 420, 320 350, 600 280' stroke='#0891b2' stroke-width='5' fill='none'/>
<path d='M 200 520 L 200 450 C 260 420, 320 390, 400 360 C 460 340, 530 310, 580 290 L 580 520 Z' fill='#67e8f9' opacity='0.7'/>
<text x='650' y='260' font-size='26' fill='#1f2937'>Definite integral = net area</text>
<text x='650' y='320' font-size='24' fill='#374151'>int_a^b f(x) dx = F(b) - F(a)</text>
<text x='650' y='370' font-size='24' fill='#374151'>Antiderivative reverses derivative</text>
</svg>
"""
    else:
        safe_title = topic.replace("&", "and")
        svg = f"""
<svg xmlns='http://www.w3.org/2000/svg' width='1280' height='720'>
<rect width='1280' height='720' fill='#f8fafc'/>
<text x='80' y='120' font-size='52' font-family='Segoe UI' fill='#0f172a'>{safe_title}</text>
<rect x='80' y='180' width='1120' height='420' rx='20' fill='#e2e8f0' stroke='#334155' stroke-width='3'/>
<text x='120' y='280' font-size='30' fill='#1f2937'>Concept map</text>
<text x='120' y='340' font-size='24' fill='#374151'>- Key idea</text>
<text x='120' y='390' font-size='24' fill='#374151'>- Steps</text>
<text x='120' y='440' font-size='24' fill='#374151'>- Common mistakes</text>
<text x='120' y='490' font-size='24' fill='#374151'>- Mini practice</text>
</svg>
"""

    encoded = parse.quote(svg.strip())
    return f"data:image/svg+xml;utf8,{encoded}"


def _generate_topic_image_url(topic: str, topic_content: str) -> str:
    _ = os.getenv(IMAGEKIT_PRIVATE_KEY_ENV, "").strip()

    openai_image = _generate_openai_image_data_url(topic, topic_content)
    if openai_image:
        return openai_image

    logger.warning("Falling back to local SVG concept diagram for topic=%s", topic)
    return _topic_svg_diagram_data_url(topic)


def _build_tts_script(topic: str, topic_content: str, summary: str) -> str:
    base = (
        f"This is the relearn audio for {topic}. "
        f"Main explanation: {summary} "
        "Now quick reminder of the topic flow: understand the core idea, apply formulas carefully, "
        "follow the step-by-step method, and avoid common mistakes. "
        f"Practice prompt: {topic_content.split('Quick exercise:')[-1].strip()}"
    )

    # VoiceRSS requests can fail on very long source text.
    return base[:900]


def _generate_tts_audio_data_url(text: str) -> str | None:
    api_key = os.getenv(VOICE_RSS_API_KEY_ENV, "").strip()
    if not api_key:
        logger.warning("VoiceRSS skipped: missing VOICE_RSS_API_KEY")
        return None

    params = parse.urlencode(
        {
            "key": api_key,
            "hl": "en-us",
            "src": text,
            "c": "MP3",
            "f": "44khz_16bit_stereo",
        }
    )
    url = f"https://api.voicerss.org/?{params}"

    req = request.Request(url=url, method="GET")
    try:
        with request.urlopen(req, timeout=25.0) as response:
            audio_bytes = response.read()
            logger.info(
                "VoiceRSS response received: status=%s bytes=%s content_type=%s",
                getattr(response, "status", "unknown"),
                len(audio_bytes),
                response.headers.get("Content-Type", "unknown"),
            )
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        logger.error(
            "VoiceRSS HTTPError: status=%s reason=%s body=%s",
            exc.code,
            exc.reason,
            detail[:500],
        )
        return None
    except URLError as exc:
        logger.error("VoiceRSS URLError: reason=%s", str(exc.reason))
        return None
    except TimeoutError:
        logger.error("VoiceRSS TimeoutError: request timed out")
        return None

    if audio_bytes.startswith(b"ERROR"):
        err_text = audio_bytes.decode("utf-8", errors="ignore")
        logger.error("VoiceRSS provider error payload: %s", err_text[:500])
        return None

    encoded = base64.b64encode(audio_bytes).decode("ascii")
    return f"data:audio/mpeg;base64,{encoded}"


def generate_relearn_content(payload: RelearnGenerateRequest) -> RelearnGenerateResponse:
    summary = _generate_summary_simple(payload.topic, payload.topic_content)
    image_url = _generate_topic_image_url(payload.topic, payload.topic_content)

    tts_script = _build_tts_script(payload.topic, payload.topic_content, summary)
    audio_data_url = _generate_tts_audio_data_url(tts_script)

    return RelearnGenerateResponse(
        summary=summary,
        image_url=image_url,
        audio_data_url=audio_data_url,
    )
