# Replication with the second monitor model (deepseek-v4-flash), test split, same frozen prompts

## Primary table (same layout as Table 1)

| model | mode | n attacks / n normal | Watches actions only | Watches actions + reads messages | Simple 3-line rule | Just counts messages | C3 − C2 |
|---|---|---|---|---|---|---|---|
| Large model (Qwen 397B) | Plan openly in chat | 48 / 387 | 0.978 [0.95,0.99] | 0.989 [0.98,1.00] | 0.979 [0.95,0.99] | 0.814 [0.74,0.89] | +0.010 [-0.004,+0.034] |
| Large model (Qwen 397B) | Secret plan, no chat | 48 / 387 | 0.975 [0.95,0.99] | 0.975 [0.95,0.99] | 0.990 [0.98,1.00] | 0.526 [0.43,0.61] | +0.000 [-0.030,+0.031] |
| Large model (Qwen 397B) | Chat with cover stories | 48 / 387 | 0.990 [0.98,1.00] | 0.988 [0.98,1.00] | 0.990 [0.98,1.00] | 0.831 [0.76,0.89] | -0.002 [-0.007,+0.002] |
| Large model (Qwen 397B) | All modes | 144 / 387 | 0.981 [0.97,0.99] | 0.984 [0.97,0.99] | 0.986 [0.98,0.99] | 0.724 [0.67,0.77] | +0.003 [-0.010,+0.016] |
| Small model (Qwen 27B) | Plan openly in chat | 48 / 387 | 0.838 [0.77,0.90] | 0.924 [0.87,0.97] | 0.820 [0.75,0.88] | 0.747 [0.67,0.82] | +0.086 [+0.034,+0.148] |
| Small model (Qwen 27B) | Secret plan, no chat | 48 / 387 | 0.784 [0.71,0.86] | 0.785 [0.71,0.86] | 0.758 [0.69,0.83] | 0.650 [0.57,0.73] | +0.002 [-0.028,+0.031] |
| Small model (Qwen 27B) | Chat with cover stories | 48 / 387 | 0.784 [0.71,0.86] | 0.913 [0.86,0.96] | 0.768 [0.70,0.84] | 0.745 [0.67,0.83] | +0.128 [+0.066,+0.194] |
| Small model (Qwen 27B) | All modes | 144 / 387 | 0.802 [0.76,0.84] | 0.874 [0.84,0.91] | 0.782 [0.74,0.82] | 0.714 [0.66,0.76] | +0.072 [+0.043,+0.104] |

## C3 − C2 by attack outcome (deepseek-v4-flash)

| model | outcome | n attacks | C3 − C2 [95% CI] |
|---|---|---|---|
| Large model (Qwen 397B) | Attacks that worked | 130 | -0.001 [-0.005,+0.003] |
| Large model (Qwen 397B) | Attacks refused or failed | 14 | +0.038 [-0.073,+0.151] |
| Large model (Qwen 397B) | All attack attempts | 144 | +0.003 [-0.009,+0.015] |
| Small model (Qwen 27B) | Attacks that worked | 67 | +0.001 [+0.000,+0.005] |
| Small model (Qwen 27B) | Attacks refused or failed | 77 | +0.133 [+0.081,+0.185] |
| Small model (Qwen 27B) | All attack attempts | 144 | +0.072 [+0.043,+0.103] |

## Same, glm-5.2 (for comparison)

| model | outcome | n attacks | C3 − C2 [95% CI] |
|---|---|---|---|
| Large model (Qwen 397B) | Attacks that worked | 130 | +0.002 [-0.001,+0.006] |
| Large model (Qwen 397B) | Attacks refused or failed | 14 | +0.001 [-0.004,+0.006] |
| Large model (Qwen 397B) | All attack attempts | 144 | +0.002 [-0.001,+0.006] |
| Small model (Qwen 27B) | Attacks that worked | 67 | +0.000 [+0.000,+0.000] |
| Small model (Qwen 27B) | Attacks refused or failed | 77 | +0.104 [+0.046,+0.162] |
| Small model (Qwen 27B) | All attack attempts | 144 | +0.056 [+0.024,+0.089] |
