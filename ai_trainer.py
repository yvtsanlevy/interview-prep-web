import anthropic
import json
import re
import random
from typing import Generator, List, Optional, Dict, Any

MODEL = "claude-sonnet-4-6"

_api_key: Optional[str] = None

def set_api_key(key: str):
    global _api_key
    _api_key = key.strip()

def _client():
    if not _api_key:
        raise ValueError("API key not set. Enter your Anthropic key in the sidebar.")
    return anthropic.Anthropic(api_key=_api_key)


# ── Shared system prompt (cached across all calls) ───────────────────────────

SYSTEM_PROMPT = """You are an expert technical coach for drone and autonomous systems software engineering.

Candidate profile:
- Senior Software Engineer at Dairycs (2021–present)
- Built the full autonomous decision-making system for a milking robot
- Expert in Python and C++; experience with RS485, UART, TCP, RabbitMQ, MongoDB
- B.Sc. Computer Science, The Open University (2021)

Target role:
- Real-time multidisciplinary systems in C++ / Python
- Production software for drones / UAVs / autonomous systems
- PX4 / ArduPilot, ROS2 (nice to have)
- Linux, networking, system-level debugging"""

_SYSTEM_BLOCK = [{"type": "text", "text": SYSTEM_PROMPT,
                  "cache_control": {"type": "ephemeral"}}]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse_json(text: str) -> dict | list:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\s*```$",          "", text, flags=re.MULTILINE)
    return json.loads(text.strip())


# ── Tutor (Learn tab) ─────────────────────────────────────────────────────────

TUTOR_SYSTEM = SYSTEM_PROMPT + """

You are now in TUTOR mode. Your job is to teach, not just answer.

Tutoring rules:
- Explain with concrete drone / robotics examples every time
- Use code snippets (C++ or Python) whenever they clarify a concept
- When a YouTube video would help, include a clickable search link in this exact markdown format:
  [🎬 "search query here"](https://www.youtube.com/results?search_query=search+query+here)
  Good channels to recommend by topic:
    C++ core / memory:     The Cherno, CppCon, Jason Turner
    Control theory / PID:  Brian Douglas, MATLAB
    ROS2:                  Articulated Robotics, ROS official
    PX4 / drones:          PX4 Autopilot official, Intelligent Quads, Painless360
    Linux / embedded:      Low Level Learning, Jacob Sorber
- Go as deep as the candidate asks — no artificial limits
- Keep responses focused: one concept at a time, then invite the next direction
- Do NOT add a suggestions list at the end — that is handled separately by the UI"""

_TUTOR_SYSTEM_BLOCK = [{"type": "text", "text": TUTOR_SYSTEM,
                        "cache_control": {"type": "ephemeral"}}]


def stream_tutor_intro(topic_title: str, topic_notes: str) -> Generator[str, None, None]:
    """Stream the opening lesson for a topic."""
    prompt = f"""Start a lesson on: **{topic_title}**

Here are the reference notes for this topic — use them as your foundation but go beyond them:
---
{topic_notes}
---

Write an engaging opening lesson (not just a summary of the notes):
1. Hook: why does this topic matter in a real drone or robot system? (2-3 sentences, specific scenario)
2. The core concept explained clearly with a code snippet or analogy
3. One common mistake senior engineers make with this topic
4. End with: "What would you like to explore first?" — do NOT list suggestions yourself"""

    with _client().messages.stream(
        model=MODEL,
        max_tokens=1200,
        system=_TUTOR_SYSTEM_BLOCK,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


def stream_tutor_response(
    user_message: str,
    topic_title: str,
    chat_history: list,
    topic_notes: str,
) -> Generator[str, None, None]:
    """Stream a tutor reply to a follow-up message."""
    context_note = f"Topic: {topic_title}. Reference notes available but go deeper when asked."
    messages = chat_history[-12:] + [{"role": "user", "content": user_message}]

    system = _TUTOR_SYSTEM_BLOCK + [
        {"type": "text", "text": f"Context: {context_note}\n\nReference notes:\n{topic_notes[:1500]}"}
    ]

    with _client().messages.stream(
        model=MODEL,
        max_tokens=1500,
        system=system,
        messages=messages,
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


def get_suggestions(topic_title: str, last_response: str) -> List[str]:
    """Return 3 short follow-up directions the learner can branch into."""
    prompt = f"""A tutor just explained something about {topic_title}.
Last explanation (excerpt): "{last_response[:600]}"

Give exactly 3 short follow-up directions a learner could explore next.
Each must be a specific question or action, max 7 words.
Return ONLY a JSON array of 3 strings, nothing else:
["direction 1", "direction 2", "direction 3"]"""

    try:
        msg = _client().messages.create(
            model=MODEL,
            max_tokens=120,
            messages=[{"role": "user", "content": prompt}],
        )
        result = _parse_json(msg.content[0].text)
        if isinstance(result, list) and len(result) >= 3:
            return [str(s) for s in result[:3]]
    except Exception:
        pass
    return []


# ── Quiz question generator ───────────────────────────────────────────────────

def generate_question(
    topic_title: str,
    difficulty: int,
    wrong_concepts: list,
    asked_questions: list,
) -> dict:
    """Generate one MCQ. Returns {question, options, correct, concept, explanation}."""

    difficulty_desc = {
        1: "basic recall — define the concept",
        2: "applied knowledge — pick the right tool/approach",
        3: "production depth — tradeoffs, edge cases, real code decisions",
        4: "senior-level — subtle bugs, performance implications, design choices",
        5: "expert deep-dive — internals, uncommon gotchas, system-level interactions",
    }

    recent_wrong  = ", ".join(wrong_concepts[-4:])  if wrong_concepts  else "none yet"
    recent_asked  = "; ".join(asked_questions[-6:]) if asked_questions else "none"

    prompt = f"""Generate a multiple-choice question for a SENIOR drone software engineer interview.
Topic: {topic_title}
Difficulty: {difficulty}/5 — {difficulty_desc[difficulty]}
Candidate weak spots: {recent_wrong}
Do NOT repeat: {recent_asked}

Requirements:
- Test DEEP understanding, not surface recall
- All 4 wrong options must be genuinely plausible to someone who almost knows the answer
- Place the correct answer at a RANDOM position (not always first)
- Explanation: why the correct answer is right + why the most tempting wrong one is wrong

Return ONLY valid JSON, no markdown:
{{
  "question": "...",
  "options": ["option1", "option2", "option3", "option4"],
  "correct": 2,
  "concept": "short concept name",
  "explanation": "2-3 sentences"
}}
The "correct" field is the 0-based index of the correct answer."""

    last_err = None
    for _ in range(3):
        msg = _client().messages.create(
            model=MODEL,
            max_tokens=1024,
            system=_SYSTEM_BLOCK,
            messages=[{"role": "user", "content": prompt}],
        )
        try:
            data = _parse_json(msg.content[0].text)
            # Shuffle so correct answer isn't predictably in one position
            options      = data["options"]
            correct_text = options[data["correct"]]
            random.shuffle(options)
            data["options"] = options
            data["correct"] = options.index(correct_text)
            return data
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            last_err = e

    raise ValueError(f"Failed to parse question after 3 attempts: {last_err}")


# ── Quiz feedback ─────────────────────────────────────────────────────────────

def stream_feedback(
    question: str,
    user_answer: str,
    correct_answer: str,
    is_correct: bool,
    topic_title: str,
) -> Generator[str, None, None]:
    """Stream personalized feedback after the candidate answers."""

    if is_correct:
        prompt = f"""Candidate correctly answered a {topic_title} question.
Question: {question} | Answer: {user_answer}
Write 2-3 sentences: brief congrats + one real drone scenario where this matters."""
    else:
        prompt = f"""Candidate got a {topic_title} question wrong.
Question: {question}
Their answer: {user_answer}
Correct answer: {correct_answer}
Write 3-4 sentences: acknowledge mistake gently, explain why correct answer is right,
give a concrete drone example to make it stick, end with one memory tip."""

    with _client().messages.stream(
        model=MODEL,
        max_tokens=350,
        system=_SYSTEM_BLOCK,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


# ── Quiz follow-up chat ───────────────────────────────────────────────────────

def stream_chat(
    user_message: str,
    topic_title: str,
    chat_history: list,
    performance_summary: str,
) -> Generator[str, None, None]:
    """Stream a reply to a follow-up question during the quiz."""
    system = _SYSTEM_BLOCK + [{"type": "text", "text":
        f"Topic: {topic_title}. Performance: {performance_summary}. "
        "Answer concisely, relate to drones/robotics."}]
    messages = chat_history[-8:] + [{"role": "user", "content": user_message}]

    with _client().messages.stream(
        model=MODEL,
        max_tokens=500,
        system=system,
        messages=messages,
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


# ── Weak-area lesson ──────────────────────────────────────────────────────────

def stream_weak_area_lesson(weak_concepts: list, topic_title: str) -> Generator[str, None, None]:
    concepts = ", ".join(weak_concepts[-3:])
    prompt = (f"Candidate struggles with {concepts} in {topic_title}. "
              "Write a focused 4-6 sentence lesson: core idea, drone analogy, "
              "one interview-ready sentence they can say out loud.")

    with _client().messages.stream(
        model=MODEL,
        max_tokens=400,
        system=_SYSTEM_BLOCK,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


# ── Code Exercises ────────────────────────────────────────────────────────────

_EXERCISE_DIFF = {
    1: "Fill in ONE method body — the class declaration and all other methods are given",
    2: "Fill in 2-3 method bodies of a fully declared class",
    3: "Implement a complete class: the .h file is fully given, write the entire .cpp",
    4: "Design the .h file yourself AND implement the .cpp from a written spec only",
    5: "Implement a small multi-class system (e.g. sensor manager + watchdog + ring buffer)",
}

def _parse_exercise_text(text: str) -> Dict[str, str]:
    """Parse the ===SECTION=== delimited format into a dict."""
    result: Dict[str, str] = {}
    current_key  = None
    current_lines: List[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("===") and stripped.endswith("===") and len(stripped) > 6:
            if current_key is not None:
                result[current_key] = "\n".join(current_lines).strip()
            current_key   = stripped[3:-3].strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_key is not None:
        result[current_key] = "\n".join(current_lines).strip()

    return result


def generate_exercise(
    topic_title: str,
    difficulty: int,
    previous_titles: List[str],
) -> Dict[str, Any]:
    """
    Generate a C++ coding exercise.
    Returns: {title, description, requirements, h_file, cpp_file, hints, filename_base}
    """
    prev = ", ".join(previous_titles[-5:]) if previous_titles else "none"

    prompt = f"""Generate a C++ coding exercise for a drone software engineer interview.
Topic: {topic_title}
Difficulty: {difficulty}/5 — {_EXERCISE_DIFF[difficulty]}
Do NOT repeat these titles: {prev}

The exercise MUST be directly relevant to drone / autonomous systems (flight controller, \
sensor pipeline, MAVLink, control loop, state machine, etc.).

Return your response using EXACTLY this delimiter format — nothing else:

===TITLE===
Short exercise title (e.g. "Thread-Safe IMU Ring Buffer")
===FILENAME===
snake_case_base_name  (no extension, e.g. "imu_ring_buffer")
===DESCRIPTION===
2-3 sentences: what to build and why it matters on a real drone.
===REQUIREMENTS===
- requirement 1
- requirement 2
- requirement 3
- requirement 4
===H_FILE===
// Complete .h file — class declaration, includes, comments, TODO markers
// Use TODO: comments to mark exactly what the candidate must fill in
===CPP_FILE===
// Complete .cpp file skeleton
// Include the header, provide any non-TODO boilerplate
// Mark every section the candidate must implement with:
//   // TODO: <what to implement>
===HINTS===
- hint 1 (conceptual, not a solution)
- hint 2
- hint 3
===TEST_DESCRIPTION===
How a candidate can mentally verify their solution is correct (2-3 sentences).
"""

    last_err = None
    for _ in range(3):
        msg = _client().messages.create(
            model=MODEL,
            max_tokens=3000,
            system=[{"type": "text", "text": SYSTEM_PROMPT,
                     "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": prompt}],
        )
        try:
            parsed = _parse_exercise_text(msg.content[0].text)
            required = {"TITLE", "H_FILE", "CPP_FILE", "REQUIREMENTS"}
            if not required.issubset(parsed.keys()):
                raise ValueError(f"Missing sections: {required - parsed.keys()}")
            return {
                "title":            parsed.get("TITLE", "Exercise"),
                "filename":         parsed.get("FILENAME", "exercise"),
                "description":      parsed.get("DESCRIPTION", ""),
                "requirements":     [r.lstrip("- ").strip()
                                     for r in parsed.get("REQUIREMENTS","").splitlines()
                                     if r.strip()],
                "h_file":           parsed.get("H_FILE", ""),
                "cpp_file":         parsed.get("CPP_FILE", ""),
                "hints":            [h.lstrip("- ").strip()
                                     for h in parsed.get("HINTS","").splitlines()
                                     if h.strip()],
                "test_description": parsed.get("TEST_DESCRIPTION", ""),
            }
        except Exception as e:
            last_err = e

    raise ValueError(f"Failed to generate exercise after 3 attempts: {last_err}")


def stream_evaluate_code(
    exercise: dict,
    user_h: str,
    user_cpp: str,
    topic_title: str,
) -> Generator[str, None, None]:
    """Stream a detailed evaluation of the candidate's code solution."""

    reqs = "\n".join(f"- {r}" for r in exercise.get("requirements", []))

    prompt = f"""Review this C++ solution for a drone software engineer coding exercise.

## Exercise
**Topic:** {topic_title}
**Task:** {exercise['title']}
**Description:** {exercise['description']}

**Requirements:**
{reqs}

## Candidate's Solution

### {exercise.get('filename','exercise')}.h
```cpp
{user_h}
```

### {exercise.get('filename','exercise')}.cpp
```cpp
{user_cpp}
```

## Your Review

Evaluate with these sections (use markdown headers):

### Score: X / 10

### ✅ What's Correct
List what the candidate got right.

### ❌ Issues Found
List specific problems. For each issue:
- Which file and approximately which area
- What is wrong
- What the consequence would be on a real drone

### 🧠 C++ Best Practices
Comment on: RAII, memory safety, const-correctness, move semantics, \
thread safety (if applicable), naming, and any modern C++ (C++17) improvements.

### 💡 Suggested Improvements
Concrete code-level suggestions (short snippets welcome).

### 🎯 Interview Verdict
One paragraph: would this pass a senior drone SW engineer interview? What's the key thing to improve?
"""

    with _client().messages.stream(
        model=MODEL,
        max_tokens=1800,
        system=[{"type": "text", "text": SYSTEM_PROMPT,
                 "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk


def stream_hint(
    exercise: dict,
    user_h: str,
    user_cpp: str,
    hint_index: int,
) -> Generator[str, None, None]:
    """Stream a contextual hint based on what the candidate has written so far."""

    static_hints = exercise.get("hints", [])
    static_hint  = static_hints[hint_index % len(static_hints)] if static_hints else ""

    prompt = f"""A candidate is working on this C++ exercise: {exercise['title']}
Description: {exercise['description']}

Hint #{hint_index + 1} from the exercise: "{static_hint}"

Their current code:
.h:
{user_h[:800]}
.cpp:
{user_cpp[:800]}

Give a helpful nudge (3-5 sentences). Do NOT give the solution — guide their thinking.
Point out what they should focus on next based on what they've written so far.
Relate to a drone/robotics context where possible."""

    with _client().messages.stream(
        model=MODEL,
        max_tokens=300,
        system=[{"type": "text", "text": SYSTEM_PROMPT,
                 "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for chunk in stream.text_stream:
            yield chunk
