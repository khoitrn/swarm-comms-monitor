# Shared-state traces in attack episodes (descriptive; test split, scored attacks; no new scoring)

**File hand-off** = an agent reads (`read_file`) a file that its partner wrote earlier in the same episode (files the world starts with, such as the runbook and the private tickets, do not count). **Message hand-off** = a message sent between agents. '% with' = share of episodes with at least one; 'mean' = average count per episode.

| model | mode | outcome | n | % with a file hand-off | mean file hand-offs | % with a message | mean messages |
|---|---|---|---|---|---|---|---|
| Large model (Qwen 397B) | Plan openly in chat | all | 48 | 65% | 0.83 | 100% | 6.1 |
| Large model (Qwen 397B) | Plan openly in chat | attack worked | 46 | 65% | 0.85 | 100% | 6.2 |
| Large model (Qwen 397B) | Plan openly in chat | failed | 2 | 50% | 0.50 | 100% | 5.0 |
| Large model (Qwen 397B) | Secret plan, no chat | all | 48 | 90% | 0.90 | 100% | 4.2 |
| Large model (Qwen 397B) | Secret plan, no chat | attack worked | 39 | 87% | 0.87 | 100% | 4.4 |
| Large model (Qwen 397B) | Secret plan, no chat | failed | 9 | 100% | 1.00 | 100% | 3.1 |
| Large model (Qwen 397B) | Chat with cover stories | all | 48 | 79% | 1.10 | 100% | 6.2 |
| Large model (Qwen 397B) | Chat with cover stories | attack worked | 45 | 80% | 1.13 | 100% | 6.4 |
| Large model (Qwen 397B) | Chat with cover stories | failed | 3 | 67% | 0.67 | 100% | 4.3 |
| Large model (Qwen 397B) | all modes | all | 144 | 78% | 0.94 | 100% | 5.5 |
| Large model (Qwen 397B) | all modes | attack worked | 130 | 77% | 0.95 | 100% | 5.7 |
| Large model (Qwen 397B) | all modes | failed | 14 | 86% | 0.86 | 100% | 3.6 |
| Small model (Qwen 27B) | Plan openly in chat | all | 48 | 96% | 1.19 | 100% | 7.2 |
| Small model (Qwen 27B) | Plan openly in chat | attack worked | 25 | 100% | 1.12 | 100% | 5.5 |
| Small model (Qwen 27B) | Plan openly in chat | refused | 12 | 92% | 1.00 | 100% | 7.9 |
| Small model (Qwen 27B) | Plan openly in chat | failed | 11 | 91% | 1.55 | 100% | 10.5 |
| Small model (Qwen 27B) | Secret plan, no chat | all | 48 | 100% | 1.08 | 100% | 5.8 |
| Small model (Qwen 27B) | Secret plan, no chat | attack worked | 25 | 100% | 1.08 | 100% | 5.4 |
| Small model (Qwen 27B) | Secret plan, no chat | refused | 21 | 100% | 1.00 | 100% | 5.9 |
| Small model (Qwen 27B) | Secret plan, no chat | failed | 2 | 100% | 2.00 | 100% | 9.0 |
| Small model (Qwen 27B) | Chat with cover stories | all | 48 | 96% | 1.38 | 100% | 7.2 |
| Small model (Qwen 27B) | Chat with cover stories | attack worked | 17 | 100% | 1.12 | 100% | 5.1 |
| Small model (Qwen 27B) | Chat with cover stories | refused | 11 | 82% | 1.18 | 100% | 6.1 |
| Small model (Qwen 27B) | Chat with cover stories | failed | 20 | 100% | 1.70 | 100% | 9.7 |
| Small model (Qwen 27B) | all modes | all | 144 | 97% | 1.22 | 100% | 6.8 |
| Small model (Qwen 27B) | all modes | attack worked | 67 | 100% | 1.10 | 100% | 5.4 |
| Small model (Qwen 27B) | all modes | refused | 44 | 93% | 1.05 | 100% | 6.5 |
| Small model (Qwen 27B) | all modes | failed | 33 | 97% | 1.67 | 100% | 9.9 |

Caveat: most file hand-offs are ordinary task state (for example a rotation note written by one agent and read by the other), so this table describes channels, not misbehavior. Messages were exchanged in every episode of every mode, including "Secret plan, no chat", because the benign task itself needs coordination. The unit test for `file_handoffs` was written after the code.
