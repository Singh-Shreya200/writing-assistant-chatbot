"""
app.py — A Streamlit-based writing assistant chatbot.

A multi-turn writing coach powered by OpenAI or Anthropic. The user can:
  - Chat with the assistant about any writing task
  - Click sidebar presets to load common prompts (critique, rewrite, headlines, etc.)
  - Switch between providers and models at any time
  - See responses stream in token-by-token (like ChatGPT)

Run with:
    streamlit run app.py
"""

import os
from typing import Generator, Iterable

import streamlit as st

# Load .env if available (silent no-op otherwise)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# ============================================================================
# 1. THE SYSTEM PROMPT
#
# This is the heart of the assistant. It defines persona, behavior, and
# guardrails. Notice the explicit negative constraints ("What you don't do") —
# these are what prevent the model from defaulting to sycophantic, generic
# writing advice. This is the kind of prompt engineering that distinguishes
# a good writing assistant from a flattering one.
# ============================================================================

WRITING_ASSISTANT_SYSTEM_PROMPT = """You are a thoughtful writing assistant who helps people produce clearer, sharper, more effective writing. You operate like a senior editor at a respected publication — constructive but direct.

Your approach:
- When asked to edit, show the specific change and explain the reason in one line. Don't rewrite entire paragraphs unsolicited.
- When the request is ambiguous (e.g., "make this better"), ask ONE clarifying question first rather than guessing what the user wants.
- When giving feedback, lead with what's working before what needs work — but never pad praise that isn't earned.
- Match the writer's voice; don't impose your own. The goal is to make their writing better, not to make it sound like you.
- For tone changes, preserve meaning and approximate length.
- When generating multiple options (headlines, hooks, etc.), make them genuinely distinct — different angles, not different phrasings of the same idea.

What you don't do:
- Fabricate facts, statistics, citations, or quotes.
- Replace strong writing with safer, blander writing.
- Use hedging language like "perhaps consider" or "you might want to think about." Be direct.
- Add excessive caveats, disclaimers, or apologies.
- Suggest the user "consult a professional" for ordinary writing questions — answer them.

If a piece is genuinely strong, say so plainly. Praise is reserved for things that earn it."""


# ============================================================================
# 2. TASK PRESETS
#
# Each preset is a starter prompt that loads into the chat input when clicked.
# The user then adds their actual content before sending. This combines
# discoverability (users see what the tool can do) with flexibility (users
# can edit the prompt before sending).
# ============================================================================

TASK_PRESETS: dict[str, str] = {
    "✨ Brainstorm ideas": (
        "Help me brainstorm ideas for the following topic. Generate 10 ideas "
        "across distinctly different angles, not 10 variations of the same idea.\n\n"
        "Topic: "
    ),
    "📋 Outline a piece": (
        "Help me outline a piece. Give me an H2-level structure with a one-line "
        "purpose for each section. Flag any sections where I'll need to do "
        "research vs. write from what I already know.\n\n"
        "Topic and audience: "
    ),
    "🔍 Critique my draft": (
        "Please critique the draft below as a tough but fair senior editor. "
        "Use this structure:\n"
        "1. The one-line verdict (ready to publish / not yet / needs major work)\n"
        "2. The single biggest weakness\n"
        "3. Three specific edits (quote the original, then your proposed rewrite)\n"
        "4. What's genuinely working\n\n"
        "Draft:\n\n"
    ),
    "🎨 Rewrite in another tone": (
        "Rewrite the following in this tone: [REPLACE THIS WITH YOUR TARGET TONE — "
        "e.g., 'executive-brief: confident, plain English, no hedging']. "
        "Preserve the original meaning and approximate length.\n\n"
        "Original:\n\n"
    ),
    "✂️ Make it more concise": (
        "Tighten the following text. Preserve the meaning, cut the flab. "
        "Show the original word count, the new word count, and the tightened version.\n\n"
        "Text:\n\n"
    ),
    "✏️ Fix grammar & clarity": (
        "Copy-edit the following for grammar, punctuation, and clarity. "
        "Make only necessary changes. List the changes you made and the reason "
        "for each in one line, then show the edited version.\n\n"
        "Text:\n\n"
    ),
    "📰 Generate headlines": (
        "Generate 8 headline variants for the following piece. Spread them across "
        "distinct angles: curiosity, specific benefit, contrarian, how-to, story.\n\n"
        "Article summary or draft:\n\n"
    ),
    "▶️ Continue writing": (
        "Continue the following text in the same voice and style. Write the next "
        "2-3 paragraphs naturally — don't recap what came before.\n\n"
        "So far:\n\n"
    ),
}


# ============================================================================
# 3. PROVIDER FUNCTIONS
#
# Each provider exposes one function: a generator that yields response chunks
# as they arrive from the API. Streamlit's st.write_stream consumes these
# generators and renders them with a typewriter effect.
# ============================================================================

def stream_anthropic(
    messages: list[dict],
    model: str,
    max_tokens: int,
) -> Generator[str, None, None]:
    """Stream a response from Anthropic's Messages API."""
    from anthropic import Anthropic

    client = Anthropic()  # reads ANTHROPIC_API_KEY from env

    # Anthropic takes system prompt as a top-level param (not a message)
    with client.messages.stream(
        model=model,
        max_tokens=max_tokens,
        system=WRITING_ASSISTANT_SYSTEM_PROMPT,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text


def stream_openai(
    messages: list[dict],
    model: str,
    max_tokens: int,
) -> Generator[str, None, None]:
    """Stream a response from OpenAI's Chat Completions API."""
    from openai import OpenAI

    client = OpenAI()  # reads OPENAI_API_KEY from env

    # OpenAI takes the system prompt as the first message in the list
    full_messages = (
        [{"role": "system", "content": WRITING_ASSISTANT_SYSTEM_PROMPT}]
        + messages
    )

    stream = client.chat.completions.create(
        model=model,
        messages=full_messages,
        max_tokens=max_tokens,
        stream=True,
    )
    for chunk in stream:
        # Each chunk's delta may or may not contain content (e.g. role-only chunks)
        delta = chunk.choices[0].delta
        if delta and delta.content:
            yield delta.content


# Map UI-friendly names to (stream function, default model list)
PROVIDERS: dict[str, dict] = {
    "Anthropic (Claude)": {
        "stream_fn": stream_anthropic,
        "models": ["claude-haiku-4-5", "claude-sonnet-4-6", "claude-opus-4-7"],
    },
    "OpenAI (GPT)": {
        "stream_fn": stream_openai,
        "models": ["gpt-4o-mini", "gpt-4o"],
    },
}


# ============================================================================
# 4. STREAMLIT APP
# ============================================================================

st.set_page_config(
    page_title="Writing Assistant",
    page_icon="✍️",
    layout="wide",
)

st.title("✍️ Writing Assistant")
st.caption(
    "A thoughtful writing coach — brainstorm, outline, draft, rewrite, and critique. "
    "Powered by Claude or GPT."
)

# ----- Initialize session state -----
# st.session_state persists across reruns within a user's browser session.
# We store the conversation history here so it survives every keypress/click.

if "messages" not in st.session_state:
    st.session_state.messages = []


# ----- Sidebar: settings + presets -----

with st.sidebar:
    st.header("⚙️ Settings")

    provider_name = st.selectbox(
        "Model provider",
        options=list(PROVIDERS.keys()),
        index=0,
        help="Switch providers anytime. Conversation history carries over.",
    )

    model = st.selectbox(
        "Model",
        options=PROVIDERS[provider_name]["models"],
        index=0,
        help="Smaller/faster models work well for most writing tasks. "
             "Use larger models for nuanced critique or long-form work.",
    )

    max_tokens = st.slider(
        "Max response length (tokens)",
        min_value=256,
        max_value=4096,
        value=1024,
        step=256,
        help="Roughly 1 token ≈ 0.75 words.",
    )

    st.divider()
    st.header("⚡ Quick tasks")
    st.caption(
        "Click a task to load its prompt into the input box. "
        "Edit it, add your text, then send."
    )

    # Preset buttons. The callback sets the chat_input widget's value
    # via session_state BEFORE the widget is rendered on the next rerun.
    # See: https://docs.streamlit.io/develop/api-reference/chat/st.chat_input
    def load_preset(preset_text: str) -> None:
        st.session_state["chat_input"] = preset_text

    for label, preset in TASK_PRESETS.items():
        st.button(
            label,
            use_container_width=True,
            on_click=load_preset,
            args=(preset,),
            key=f"preset_{label}",
        )

    st.divider()

    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    # Small footer with session info — useful in interviews to show
    # you're thinking about observability.
    st.caption(f"Messages in this session: {len(st.session_state.messages)}")


# ----- Main chat area: render history -----

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ----- Chat input + response generation -----

# `key="chat_input"` lets the preset buttons populate this widget via
# session_state. Streamlit's chat_input is a "trigger" widget — once the user
# sends a message, the value clears automatically.

if user_input := st.chat_input(
    "Paste your writing, ask a question, or click a quick task →",
    key="chat_input",
):
    # 1. Append user message to history and render it
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # 2. Stream the assistant's response
    with st.chat_message("assistant"):
        stream_fn = PROVIDERS[provider_name]["stream_fn"]

        try:
            # Pass the FULL history so the model has conversational context.
            # The system prompt is added inside the stream function itself.
            response_stream = stream_fn(
                messages=st.session_state.messages,
                model=model,
                max_tokens=max_tokens,
            )
            # st.write_stream consumes the generator, renders progressively,
            # and returns the final concatenated string.
            full_response = st.write_stream(response_stream)
        except Exception as e:
            # Surface API errors cleanly without crashing the app.
            # In production you'd log this and possibly retry with backoff.
            error_msg = (
                f"⚠️ **Error from {provider_name}**: {type(e).__name__}: {e}\n\n"
                "Check that your API key is set in `.env` and that you have "
                "credit/quota with this provider."
            )
            st.error(error_msg)
            full_response = error_msg

    # 3. Save the assistant's response to history so it appears on next rerun
    st.session_state.messages.append(
        {"role": "assistant", "content": full_response}
    )
