# Public-data, local LLM pilot (2026-12-23)

**Experimental, not a production quality claim.** The measured result is from actual CPU inference, with no API calls or external side effects. Existing evaluations remain intact. The small quantized model is not approved for application decisions. A larger evaluation and stronger model are required before activation.

## Dataset and task

CLINC150 original held-out test, crowdsourced intent utterances. [Original source](https://github.com/clinc/oos-eval).

Balanced 24-case device support vs unrelated requests, six intent categories per class, two utterances each. Existing viewer assessment mapped to answered/not answered. Proxy for routing, not genuine IT tickets, multi-agent tool use, production approval or resolution.

Source file Git blob hashes are enforced by `prepare_pilot.py`. Fixed case IDs are in `manifest.json`; input hashes are recorded in the report. Raw data is downloaded locally rather than redistributed here. Data licenses and original attribution still apply. The benchmark lexical ranker is copied from [RAG Reliability Lab at the audited commit](https://github.com/vikash219/rag-reliability-lab/tree/be0d6f352180278cfb08738db83c80087c04b6dc).

## Recorded results

| Metric | Result |
|---|---:|
| Inference cases | 24 |
| Existing baseline accuracy | 50.00% |
| LLM accuracy | 58.33% |
| LLM macro F1 | 57.14% |
| Median per-case local inference | 1.297 s |

Model: [Qwen2.5-0.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), official SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`; llama-cpp-python 0.3.38, CPU, two threads, 1024-token context, greedy temperature 0, seed 42. Classification constrained to one-letter grammar; generation max 24 tokens and a literal source gate. Latency varies with hardware. Exact match is case/punctuation normalized (not the official SQuAD scorer). A literal span must still be judged for correctness; source gating does not guarantee correct answers.

## Reproduce

From the repository root (Python 3.11+; C++ build tools may be needed):

```bash
cd benchmark_v2
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
mkdir -p inputs
curl -fL 'https://raw.githubusercontent.com/vikash219/agent-evaluation-toolkit/99746877f511c9a510aeb88c0e79903b7647ff86/data_full.json' -o inputs/clinc.json
python prepare_pilot.py ops --source inputs/clinc.json --output inputs
curl -fL 'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf' -o inputs/model.gguf
python run_pilot.py --model inputs/model.gguf --threads 2 --output-dir rerun ops
python verify_report.py ops-report.json rerun/ops-report.json
```

The verifier recomputes saved row-level aggregates without inference; it does not independently validate gold annotations or the aggregate-only full-data rule benchmark. Compare row IDs, input hashes, predictions, and aggregates, not wall-clock timings. The benchmark pilot itself ran locally; the portable download path has not been independently rerun on a fresh clone in this environment. No inference is added to the application, no external service is called, and no model weights are committed. Preserve existing rules and approval boundaries.

Next: evaluate a stronger model on a larger held-out set, include negative/adversarial examples and confidence intervals, establish task-specific acceptance criteria, and only then consider optional shadow-mode application integration.
