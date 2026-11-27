# First AI Agent: smolagents + local LLM

My work on Unit 1 of the [Hugging Face Agents Course](https://huggingface.co/learn/agents-course): a **CodeAgent** built with [smolagents](https://github.com/huggingface/smolagents), with the LLM running **locally** through Ollama, extended with my own weather tool, and debugged beyond the course template.

![HF Agents Course Unit 1](https://img.shields.io/badge/HF%20Agents%20Course-Unit%201%20completed-yellow)

## What the agent does

Ask it questions in a Gradio chat UI. It reasons step by step, writes Python code that calls its tools, reads the results, and answers.

| Tool | What it does |
| --- | --- |
| `get_current_weather(city)` | **Built by me.** Chains 2 Open-Meteo API calls (geocoding, then forecast) and returns structured data |
| `get_current_time_in_timezone(timezone)` | From the course template |
| `final_answer(answer)` | Ends the agent loop |

Example: *"Is it warmer in Tunis or Paris right now?"* → the agent calls the weather tool for each city, compares the two `temperature_c` values, and answers (2 steps in my test).

## How it works

```
while final_answer is None and step <= max_steps:
    1. smolagents sends the messages (system prompt + tools + memory) to the LLM
    2. the LLM writes a Thought + Python code, cut off at the stop word <end_code>
    3. smolagents extracts the code (regex) and runs it in a restricted interpreter
    4. printed output, or the error, becomes the Observation, saved to memory
final_answer(...) raises a special exception that ends the loop
max_steps reached -> fallback "best answer" prompt
```

The LLM only writes text; the framework executes. Tool docstrings are injected into the system prompt, so they act as the tool's prompt.

## My changes to the course template

- **Local model instead of the paid HF Inference API:** `LiteLLMModel` + Ollama (`qwen2.5-coder:7b`)
- **New tool `get_current_weather`:**
  - two chained external API calls, with timeouts
  - returns a `dict` (not a sentence), so the code agent can compute with it without fragile parsing
  - failures return `{"error": ..., "hint": ...}` instead of raising: `error` says what went wrong, `hint` tells the agent what to do, so instructions for the agent stay out of the user's answer
- **Larger context window:** `num_ctx=8192` for Ollama, so the long system prompt plus memory fits
- **Dependencies fixed:** `smolagents[litellm]` (needed for `LiteLLMModel`), plus `pytz` and `pyyaml`, which `app.py` imports but the template did not list
- **Local-only UI:** `Gradio_UI.py` launches with `share=False` (the template opened a public `gradio.live` link)
- **Cleanup:** removed the template's unused Hub image-generation tool (it downloaded remote code at startup), unused imports, unused tools (`web_search.py`, `visit_webpage.py`), the stale `agent.json`, and unused dependencies
- **Two template bugs fixed** (see below)
- **Two system-prompt rules added** to `prompts.yaml` against failures I observed (rules 11 and 12)

## Bugs fixed in the template

| Problem | Cause | Fix |
| --- | --- | --- |
| `TypeError: Chatbot.__init__() got an unexpected keyword argument 'type'` | `Gradio_UI.py` written for an older Gradio | Pin `gradio<6` |
| `KeyError: 'final_answer'` when the agent hits `max_steps` | Template `prompts.yaml` lacks the `final_answer` section that smolagents 1.13.0 (pinned by the template itself) expects | Added the section, copied from smolagents' default prompts |

## Failures observed

Documented in [FAILURES.md](FAILURES.md). Highlights:

- **Silent input substitution:** asked about a misspelled city, the 7B model replaced it with another city and answered confidently. Docstring and system-prompt rules reduced but did not eliminate it.
- **Sentinel collision:** the model called `final_answer(None)`; since smolagents uses `None` to mean "no answer yet", the loop never ended.
- **Fragile self-written parsing:** when the tool returned a sentence, the model wrote a regex that would misread negative temperatures. Fixed by returning structured data.

## Run it locally

Requirements: Python 3.11 (tested with 3.11.9), [Ollama](https://ollama.com) running locally on its default port (11434), and internet access for the Open-Meteo API.

```bash
ollama pull qwen2.5-coder:7b
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt   # or requirements-lock.txt for the exact versions I tested
python app.py
```

Open the local URL printed in the terminal (by default http://127.0.0.1:7860). `app.py` uses `verbosity_level=2`, so the terminal shows the model's full Thought and code at each step.

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Model, tools and agent setup; launches the UI |
| `prompts.yaml` | System prompt and prompt templates (with my rules 11–12 and the `final_answer` section) |
| `Gradio_UI.py` | Chat UI, from the template |
| `tools/final_answer.py` | `final_answer` tool |
| `FAILURES.md` | Failure log |

## Key lessons

1. A tool's docstring is a prompt; its return value is the next observation.
2. Write tool error messages for the LLM: what failed, and what to do next.
3. For code agents, return structured data.
4. Prompts are requests, not guarantees: test behavior repeatedly, not once.

## License

[MIT](LICENSE) for my changes. Files from the course template remain credited to their original authors.

## Credits

Based on the [First Agent Template](https://huggingface.co/spaces/agents-course/First_agent_template) from the Hugging Face Agents Course. Weather data from [Open-Meteo](https://open-meteo.com).
