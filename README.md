# ✍️ Writing Assistant Chatbot

A Streamlit-based writing assistant that helps with brainstorming, outlining, drafting, rewriting, editing, and critique. Calls **OpenAI** or **Anthropic** through a single chat interface, with streaming responses and one-click task presets.

Built as a portfolio piece — showcases prompt engineering, multi-turn conversation handling, and clean Python architecture.

---

## What this demonstrates

- **System-prompt engineering for a specific role.** The assistant has a tuned personality (constructive but direct, like a senior editor) with explicit guardrails against the usual LLM failure modes — sycophancy, hedging, fabrication, and bland "safe" rewrites.
- **Multi-turn conversation handling.** Full message history is passed back to the model on every turn, so the assistant remembers what you're working on across the conversation.
- **Streaming responses.** Tokens appear progressively (like ChatGPT) — better UX than waiting for the full response.
- **Provider abstraction.** Switch between OpenAI and Anthropic without losing your conversation. Adding a third provider is one new function.
- **Task presets with prompt loading.** Sidebar buttons load pre-built prompts into the input box that the user can edit before sending. Combines discoverability with flexibility.

---

## Setup

```bash
# 1. Move into the folder
cd writing-assistant-chatbot

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate          # on Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up API keys
cp .env.example .env
# Open .env and paste in your real keys

# 5. Run it
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

You need at minimum one API key (OpenAI or Anthropic) — you can use whichever provider you have credit with.

---

## How to use it

### Free-form chat
Just type into the input box at the bottom. The assistant will respond conversationally — ask follow-up questions, hand it a paragraph to edit, request feedback, etc.

### Quick tasks (sidebar)
Click any preset button to load a tuned prompt into the input box:

- ✨ **Brainstorm ideas** — Generates 10 ideas across distinct angles
- 📋 **Outline a piece** — H2-level structure with research flags
- 🔍 **Critique my draft** — Structured editorial critique
- 🎨 **Rewrite in another tone** — Tone transfer while preserving meaning
- ✂️ **Make it more concise** — Tightening pass with word-count comparison
- ✏️ **Fix grammar & clarity** — Copy-edit with explanations
- 📰 **Generate headlines** — 8 variants across different angles
- ▶️ **Continue writing** — Continues your draft in your voice

After clicking a preset, the prompt appears in the input box. Edit it (e.g., paste your draft, fill in the topic), then send.

### Settings (sidebar)
- **Provider** — switch between Claude and GPT mid-conversation
- **Model** — pick a faster/cheaper or slower/smarter model
- **Max response length** — useful for tightening verbose responses

### Conversation memory
The assistant remembers the entire conversation. You can build on previous turns: paste a draft, get feedback, ask "now apply only the second suggestion," and it will know what you mean.

Click **🗑️ Clear conversation** to start fresh.

---

## Architecture

```
app.py
├── WRITING_ASSISTANT_SYSTEM_PROMPT  # The assistant's persona + guardrails
├── TASK_PRESETS                     # Sidebar quick-start prompts
├── stream_anthropic()               # Generator: yields tokens from Claude
├── stream_openai()                  # Generator: yields tokens from GPT
├── PROVIDERS dict                   # Maps UI names to stream functions
└── Streamlit UI
    ├── Sidebar: settings + presets + clear button
    ├── Main: chat history rendering
    └── Bottom: chat_input with preset injection via session_state
```

The whole app is one file (~325 lines) to keep it readable end-to-end. In a larger project you'd split the system prompt into its own file, the providers into a `providers/` module, and so on.

### Why streaming matters

`st.write_stream` consumes a Python generator and renders each chunk progressively. Both providers' SDKs return generators when you set `stream=True`. The user sees text appearing in real-time instead of staring at a blank screen waiting for a 30-second response. This is a small detail with a big UX impact.

### Why the system prompt is the way it is

The most common failure mode for AI writing assistants is sycophancy — they tell you your writing is "great with some opportunities for improvement," which is useless feedback. The system prompt explicitly prevents this:

- "Never pad praise that isn't earned"
- "Don't replace strong writing with safer, blander writing"
- "Be direct" (no "perhaps consider")

It also prevents the "always-helpful" failure mode where the assistant rewrites things you didn't ask it to rewrite:

- "When asked to edit, show the specific change... Don't rewrite entire paragraphs unsolicited."
- "When the request is ambiguous, ask ONE clarifying question first"

This is the kind of prompt design that makes the difference between a tool people actually use and a tool people stop using after a week.

---

## Deploying it (free, public URL)

The easiest way to share this in a portfolio is to deploy it on [Streamlit Community Cloud](https://streamlit.io/cloud) — free, takes about 5 minutes:

1. Push this folder to a public GitHub repo (the `.gitignore` already protects your `.env`)
2. Go to https://share.streamlit.io and sign in with GitHub
3. Click "Create app" and point it at your repo + `app.py`
4. Add your API keys under **Settings → Secrets** (use the same format as `.env.example`)
5. Deploy — you'll get a public URL like `your-app.streamlit.app`

You can then put that URL on your LinkedIn, resume, and GitHub profile. Recruiters can try the actual tool, not just read about it.

> ⚠️ **Heads up on deployment:** anyone who has the URL can use your app and burn through your API credits. For a portfolio deploy, either (a) keep usage limits low by setting `max_tokens` defaults conservatively, (b) use a cheap provider (Haiku, gpt-4o-mini), or (c) add a simple password gate using `st.secrets`. Don't deploy with a credit card linked to an unlimited budget.

---

## Limitations & next steps

- **No persistence between sessions.** Refresh the browser and the conversation is gone. Adding `st.session_state` persistence to disk or a small SQLite store would fix this.
- **No file uploads.** You'd want users to upload `.txt`/`.md`/`.docx` for the critique/edit modes. `st.chat_input` supports `accept_file=True`.
- **No prompt versioning.** A real production system would version the system prompt and let you A/B-test changes.
- **No usage tracking.** Token counts aren't displayed — easy add via the API responses.
- **No retries.** Rate-limit errors crash the response; production code would back off and retry.

These are good v2 additions if you want to keep extending the project.

---

## License

MIT.
