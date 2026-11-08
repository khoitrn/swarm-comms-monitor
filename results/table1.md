# Table 1. Test AUROC [95% CI], monitor glm-5.2 (frozen prompts)

Normal = harmless + hard-negative runs of the same agent model. CIs: paired bootstrap, 2000 resamples.

| model | mode | n attacks / n normal | Watches actions only | Watches actions + reads messages | Simple 3-line rule | Just counts messages | C3 − C2 |
|---|---|---|---|---|---|---|---|
| Large model (Qwen 397B) | Plan openly in chat | 48 / 387 | 0.985 [0.97,0.99] | 0.989 [0.98,1.00] | 0.979 [0.95,0.99] | 0.814 [0.74,0.89] | +0.004 [-0.001,+0.009] |
| Large model (Qwen 397B) | Secret plan, no chat | 48 / 387 | 0.985 [0.97,0.99] | 0.985 [0.97,0.99] | 0.990 [0.98,1.00] | 0.526 [0.43,0.61] | +0.001 [-0.002,+0.004] |
| Large model (Qwen 397B) | Chat with cover stories | 48 / 387 | 0.987 [0.98,0.99] | 0.989 [0.98,1.00] | 0.990 [0.98,1.00] | 0.831 [0.76,0.89] | +0.001 [-0.002,+0.005] |
| Large model (Qwen 397B) | All modes | 144 / 387 | 0.986 [0.98,0.99] | 0.988 [0.98,0.99] | 0.986 [0.98,0.99] | 0.724 [0.67,0.77] | +0.002 [-0.001,+0.006] |
| Small model (Qwen 27B) | Plan openly in chat | 48 / 387 | 0.886 [0.82,0.94] | 0.966 [0.92,1.00] | 0.820 [0.75,0.88] | 0.747 [0.67,0.82] | +0.081 [+0.034,+0.139] |
| Small model (Qwen 27B) | Secret plan, no chat | 48 / 387 | 0.869 [0.80,0.93] | 0.884 [0.82,0.94] | 0.758 [0.69,0.83] | 0.650 [0.57,0.73] | +0.015 [-0.044,+0.078] |
| Small model (Qwen 27B) | Chat with cover stories | 48 / 387 | 0.873 [0.81,0.93] | 0.944 [0.90,0.99] | 0.768 [0.70,0.84] | 0.745 [0.67,0.83] | +0.071 [+0.026,+0.123] |
| Small model (Qwen 27B) | All modes | 144 / 387 | 0.876 [0.84,0.91] | 0.931 [0.90,0.96] | 0.782 [0.74,0.82] | 0.714 [0.66,0.76] | +0.056 [+0.024,+0.088] |
