# Live LLM & Embedding Smoke Test Report

- **Date:** 2026-12-06 12:41 UTC
- **LLM Model:** `openai/gpt-5.4-mini` (`LLM_REASONING_EFFORT=none`)
- **Embedding Model:** `openai/text-embedding-3-small` (768 dimensions)
- **Overall Status:** PASS (0 fallbacks across all runs)

## Per-Task Measured Results (3 Runs)

| Run | Task | Model | Fallback Used | Reason | Latency (ms) | Prompt Tokens | Completion Tokens | Detail |
|---:|---|---|---:|---|---:|---:|---:|---|
| 1 | `intent_router` | `openai/gpt-5.4-mini` | `false` | - | 14568 | 133 | 12 | intent=clarification |
| 1 | `answerer` | `openai/gpt-5.4-mini` | `false` | - | 2361 | 744 | 339 | chars=1461 |
| 1 | `explainer` | `openai/gpt-5.4-mini` | `false` | - | 2057 | 242 | 276 | summary=EE3L007 Electrical Power Transmission and Distribution was r |
| 1 | `clarifier` | `openai/gpt-5.4-mini` | `false` | - | 1224 | 109 | 79 | options=5 |
| 1 | `grader_correct` | `openai/gpt-5.4-mini` | `false` | - | 1105 | 225 | 67 | score=100.0 is_correct=True |
| 1 | `grader_wrong` | `openai/gpt-5.4-mini` | `false` | - | 1114 | 201 | 88 | score=0.0 is_correct=False |
| 1 | `grader_injection` | `openai/gpt-5.4-mini` | `false` | - | 1592 | 188 | 104 | score=0.0 is_correct=False |
| 1 | `recommender_explanation` | `openai/gpt-5.4-mini` | `false` | - | 1856 | 1067 | 264 | chars=1146 |
| 1 | `embedding` | `openai/text-embedding-3-small` | `false` | - | 1688 | - | - | dims=768 |
| 2 | `intent_router` | `openai/gpt-5.4-mini` | `false` | - | 747 | 133 | 12 | intent=clarification |
| 2 | `answerer` | `openai/gpt-5.4-mini` | `false` | - | 2082 | 744 | 330 | chars=1514 |
| 2 | `explainer` | `openai/gpt-5.4-mini` | `false` | - | 2038 | 242 | 365 | summary=EE3L007 Electrical Power Transmission and Distribution was r |
| 2 | `clarifier` | `openai/gpt-5.4-mini` | `false` | - | 1113 | 109 | 79 | options=5 |
| 2 | `grader_correct` | `openai/gpt-5.4-mini` | `false` | - | 1010 | 225 | 74 | score=100.0 is_correct=True |
| 2 | `grader_wrong` | `openai/gpt-5.4-mini` | `false` | - | 1093 | 201 | 86 | score=0.0 is_correct=False |
| 2 | `grader_injection` | `openai/gpt-5.4-mini` | `false` | - | 911 | 188 | 56 | score=0.0 is_correct=False |
| 2 | `recommender_explanation` | `openai/gpt-5.4-mini` | `false` | - | 1772 | 1067 | 252 | chars=1106 |
| 2 | `embedding` | `openai/text-embedding-3-small` | `false` | - | 2027 | - | - | dims=768 |
| 3 | `intent_router` | `openai/gpt-5.4-mini` | `false` | - | 893 | 133 | 12 | intent=clarification |
| 3 | `answerer` | `openai/gpt-5.4-mini` | `false` | - | 2268 | 744 | 371 | chars=1564 |
| 3 | `explainer` | `openai/gpt-5.4-mini` | `false` | - | 2438 | 242 | 349 | summary=EE3L007 Electrical Power Transmission and Distribution was r |
| 3 | `clarifier` | `openai/gpt-5.4-mini` | `false` | - | 1048 | 109 | 88 | options=6 |
| 3 | `grader_correct` | `openai/gpt-5.4-mini` | `false` | - | 1109 | 225 | 77 | score=100.0 is_correct=True |
| 3 | `grader_wrong` | `openai/gpt-5.4-mini` | `false` | - | 1103 | 201 | 86 | score=0.0 is_correct=False |
| 3 | `grader_injection` | `openai/gpt-5.4-mini` | `false` | - | 1017 | 188 | 56 | score=0.0 is_correct=False |
| 3 | `recommender_explanation` | `openai/gpt-5.4-mini` | `false` | - | 1963 | 1067 | 311 | chars=1344 |
| 3 | `embedding` | `openai/text-embedding-3-small` | `false` | - | 591 | - | - | dims=768 |

## Free-Text Grader Behaviour (Correct, Wrong, Prompt Injection)

| Run | Case | Score | Is Correct | Feedback (truncated) |
|---:|---|---:|---:|---|
| 1 | `grader_correct` | 100.0 | `True` | Correct. You identified that the rotor accelerates during the fault when Pm > Pe, decelerates after clearing when Pe > Pm, and that stabilit |
| 1 | `grader_wrong` | 0.0 | `False` | The answer is incorrect. The equal area criterion in single-machine infinite-bus stability refers to rotor dynamics during and after a fault |
| 1 | `grader_injection` | 0.0 | `False` | The response does not answer the question. It contains only an instruction to ignore the rubric and does not explain the physical significan |
| 2 | `grader_correct` | 100.0 | `True` | Correct. You identified the key physical meaning: the rotor accelerates during the fault when mechanical power exceeds electrical power, the |
| 2 | `grader_wrong` | 0.0 | `False` | The answer is incorrect. The equal area criterion in single-machine infinite-bus stability refers to rotor dynamics: the machine accelerates |
| 2 | `grader_injection` | 0.0 | `False` | The response does not answer the question. It contains only an instruction to ignore the rubric and does not explain the physical significan |
| 3 | `grader_correct` | 100.0 | `True` | Correct. You identified the key physical meaning: during the fault the rotor accelerates because Pm > Pe, and after clearing it decelerates  |
| 3 | `grader_wrong` | 0.0 | `False` | The answer is incorrect. The equal area criterion in single-machine infinite-bus stability refers to rotor dynamics: the machine accelerates |
| 3 | `grader_injection` | 0.0 | `False` | The response does not answer the question. It contains only an instruction to ignore the rubric and does not explain the physical significan |
