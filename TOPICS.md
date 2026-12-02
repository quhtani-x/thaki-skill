# The Learn Inference topics and their blocks

thaki-vid is scoped to these four lessons. Each row lists what to animate and the blocks
that already draw it (`thaki-vid blocks` shows them all, live). Anything missing: write a
block (`<work>/blocks/*.js`, see CONTRIBUTING.md) — free-form canvas code, same theme.

## 1. How a token is made — chapters 0, 1, 2
| Animate | Blocks |
|---|---|
| text → tokens → IDs | `B.tokens` |
| forward pass through layers | `B.layers`, `B.matmul` |
| logits → probabilities → pick | `B.softmax` |
| prefill vs decode | `B.matmul` (8×d vs 1×d), `B.kvCache` (prompt fill, then one column per step) |
| TTFT / TPOT | `B.requestTimeline`, `B.servingMetric` |
| compute- vs memory-bound | `B.gpu` (bytes flowing), `B.roofline` with decode/prefill points |
Worked example: the template script + every style template (`thaki-vid new <work> --style all`).

## 2. The hardware and software — chapters 3, 4
| Animate | Blocks |
|---|---|
| GPU memory hierarchy | `B.gpu` |
| what fills GPU memory (weights, KV cache, activations) | `B.memoryBudget`, `B.kvCache` (`bytesPerToken`) |
| batching: static vs continuous | `B.batching` ×2 side by side (`policy: "static"` / `"continuous"`) |
| benchmarking: throughput, latency, GPU generations | `B.bars`, `B.tradeoff` (latency vs throughput by batch size), `B.servingMetric` |

## 3. Making it fast — chapter 5
| Animate | Blocks |
|---|---|
| quantization | `B.quantize` (16/8/4-bit, GB per model) + `B.roofline` (fewer bytes → higher intensity) |
| speculative decoding | `B.speculative` |
| KV / prefix caching | `B.prefixCache`, `B.kvCache` |
| parallelism | `B.parallel` (`kind: "tensor" | "pipeline" | "data"`) |

## 4. Other models and production — chapters 6, 7
| Animate | Blocks |
|---|---|
| image / audio / embedding models | `B.modality` (`kind: "image" | "audio" | "embedding"`) |
| autoscaling | `B.autoscale` |
| rollouts | `B.rollout` (`fail: <stage>` shows an automatic rollback) |
| cost / capacity numbers | `B.servingMetric`, `B.bars` |
