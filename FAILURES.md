# Failure log

Agent failures observed while building this project, what I tried, and the result.
Model: `qwen2.5-coder:7b` via Ollama, smolagents 1.13.0, `max_steps=6`.

---

## 1. Hallucinated tools

- **Input:** "What time is it in Tunis?" (agent had no time tool yet)
- **Actual:** over 6 steps the model called tools that don't exist: `current_time()`, `web_search()` (3 times), `get_current_time_from_api()`, `visit_webpage()`. Each was blocked by the restricted interpreter.
- **Cause:** no suitable tool; the model copied tool names from examples in the system prompt.
- **Lesson:** the sandbox worked as intended. The model repeated the same failing call despite a prompt rule against it.

## 2. Crash at max_steps: `KeyError: 'final_answer'`

- **Actual:** after 6 failed steps, the app crashed instead of returning a fallback answer.
- **Cause:** the template's `prompts.yaml` has no `final_answer` section, but smolagents 1.13.0 reads it when `max_steps` is reached.
- **Fix:** added the section (copied from smolagents' own default prompts).
- **Result:** fixed.

## 3. Correct answer from a guessed fact

- **Input:** "What time is it in Tokyo?" (no time tool)
- **Actual:** `import pytz` was blocked; the model fell back to UTC + `timedelta(hours=9)`. The answer was correct.
- **Risk:** the offset came from the model's memory. For cities with daylight saving time, the same approach can give a confident wrong answer.
- **Lesson:** use a tool for anything that must be correct.

## 4. Silent input substitution

- **Inputs:** "What's the weather in Tttttttt", "weather in tttt", "weather in Ttu"
- **Expected:** call the weather tool with the exact input; report "city not found".
- **Actual:** the model decided the city was a typo and fetched another city (Paris, Tunis) without telling the user.
- **Fixes tried, in order:**
  1. Restart to clear conversation memory: still happened.
  2. Tool docstring: "ALWAYS call this tool with the exact city name the user gave": still happened.
  3. System-prompt rule 11: "Never assume the user's input is invalid and never replace it": "ttttt" worked (tool called, error reported); "Ttu" was still silently replaced by "Tunis".
- **Status:** open. Next step: test a larger model (`qwen2.5-coder:14b`).
- **Lesson:** prompts are requests, not guarantees. An agent may make assumptions, but it must make them visible.

## 5. Sentinel collision: `final_answer(None)` never ends the loop

- **Actual:** the model printed "City not recognized" and then called `final_answer(None)`. The loop continued, the model repeated itself, then produced text without a code block (parsing errors) until `max_steps`.
- **Cause:** smolagents' loop runs `while final_answer is None`, so a real answer of `None` looks like "no answer yet".
- **Fix:** system-prompt rule 12: "Never call final_answer(None)…"
- **Result:** in the next test the agent ended with a real message.

## 6. Fragile parsing of a string tool output

- **Input:** "Is it warmer in Tunis or Paris right now?"
- **Actual:** the tool returned a sentence; the model first tried `result['temperature']` (TypeError), then wrote the regex `(\d+\.\d+)°C`. Correct today, but it would misread `-1.5°C` as 1.5 and fail on `3°C`.
- **Fix:** the tool returns a dict (`temperature_c`, `wind_kmh`, ...).
- **Result:** answered in 2 steps with no parsing.

## 7. Agent hint leaked to the user

- **Actual:** the final answer contained the tool's instruction text: "…Tell the user the city does not exist…"
- **Cause:** the model passed the tool's error message straight to `final_answer`.
- **Fix:** split errors into `error` (what went wrong) and `hint` (instruction for the agent), applied to every error the tool returns, and told the model in the docstring to explain errors in its own words.
- **Status:** not yet re-tested.
