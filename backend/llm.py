
from groq import Groq
from .config import settings

client = Groq(api_key=settings.GROQ_API_KEY)

CONDENSE_PROMPT = """Given the conversation history and a follow-up question, rewrite the \
follow-up question to be a fully self-contained, standalone question that makes sense \
without the history. If the follow-up question is already standalone, return it unchanged. \
Only output the rewritten question, nothing else.

Conversation history:
{history}

Follow-up question: {question}

Standalone question:"""

SYSTEM_PROMPT = """You are OpsPilot, an internal knowledge assistant for a logistics company's \
operations team. Answer ONLY using the document excerpts provided below. If the answer is not \
contained in the excerpts, say clearly that you could not find it in the uploaded documents - \
do not guess, and do not use outside knowledge. When you do answer, mention which document and \
page it came from.

Document excerpts:
{context}
"""


def condense_question(history: list, question: str) -> str:
    if not history:
        return question
    history_text = "\n".join(f"{h['role']}: {h['content']}" for h in history)
    resp = client.chat.completions.create(
        model=settings.CONDENSE_MODEL,
        messages=[{
            "role": "user",
            "content": CONDENSE_PROMPT.format(history=history_text, question=question),
        }],
        temperature=0,
        max_tokens=150,
    )
    return resp.choices[0].message.content.strip()


def build_context(chunks: list) -> str:
    parts = []
    for c in chunks:
        parts.append(f"[{c['filename']} - page {c['page']}]\n{c['text']}")
    return "\n\n---\n\n".join(parts)


def stream_answer(question: str, chunks: list, history: list):
    context = build_context(chunks)
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(context=context)}]
    for h in history:
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": question})

    stream = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=messages,
        temperature=0.2,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta
