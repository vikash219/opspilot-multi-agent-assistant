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

## Second model and full-split preparation (2026-12-23)

The same 24 pilot inputs were independently run with the official Qwen2.5-1.5B-Instruct Q4_K_M weights (SHA256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`), llama-cpp-python 0.3.38, CPU, four threads, greedy decoding and the original prompt. Result: **accuracy 91.67%, macro F1 91.67%**. See [row-level results](ops-qwen15-report.json). Both models' aggregates were verified; the source reconstruction script was executed from staged raw, pinned source artifacts and reproduced every original prepared input exactly. [Reconstruction evidence](ops-reconstruction.json). This was not a fresh-clone dependency installation.

The full eligible dataset was also prepared (ops.json: 360). Full-split LLM inference **has not yet been run**. Do not market pilot accuracy as a full-dataset result. The scalable runner supports bounded disjoint chunks and the combiner verifies matching models and expected unique case count.

To reproduce the second model pilot, follow earlier download/preparation instructions and substitute:
```bash
curl -fL 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf' -o inputs/model15.gguf
python run_extended.py --model inputs/model15.gguf --threads 4 --output-dir rerun15 ops
python verify_models.py ops-qwen15-report.json rerun15/ops-report.json
```

For a full benchmark, use the same source flags as the earlier prepare command but with `prepare_extended.py --full --output full_inputs`. Run `python run_extended.py --model inputs/model15.gguf --threads 4 --data-dir full_inputs --all-qa --offset 0 --limit 100 --output-dir chunk000 ops`, then repeat at offsets 100, 200, etc., each with a unique output directory. Set the final chunk limit to the remaining count. Combine the chunk files using `python combine_reports.py --expected N --output whole-report.json chunk*/ops-report.json`, where N is the eligible case count (not corpus-document count). Verify using `python verify_models.py whole-report.json`. A long CPU run can take hours. Full-split chunk execution has not been independently completed yet.

### Supervised proxy baseline (not an LLM)

Training 1200 and held-out testing 360 cases. Existing rule accuracy 50.00%; word/character TF-IDF + logistic regression accuracy 99.17%, macro F1 99.17%. CLINC official train/test, 12 specified intent classes. This classifier is an offline control only, not deployed to the app or a business outcome claim. Run with scikit-learn==1.8.0: `python classical_baseline.py ops --source inputs/clinc.json --root .. --output supervised-rerun.json`. No raw input texts in output. [Report](supervised-report.json).

### Real local application LLM smoke

[Local end-to-end report](live-local-report.json): 4/4 model outputs accepted; approval, duplicate handling and safety checks passed. One VPN question was routed to clarification rather than answered, but the approved support ticket was created once and restricted/viewer requests remained blocked. 17 unit tests passed. No real support system was contacted. Run `python live_local_acceptance.py --model inputs/model15.gguf --project ops --root ..` from benchmark_v2 after installing both app and benchmark requirements. The tiny HTTP adapter binds only to loopback. Never expose it publicly. Synthetic smoke inputs, not field examples.

## Full held-out local LLM evaluation

Full public CLINC150 device-support proxy: 360/360 held-out cases, Qwen2.5-1.5B Q4_K_M, 4 CPU threads, grammar-constrained chat inference. Accuracy **87.50%**, macro F1 **87.38%**, median observed inference 0.4774 seconds. [Verified row-level report](ops-full-report.json). Existing baseline accuracy 50.00%; separate supervised TF-IDF/logistic control reached 99.17%. These scores are intent classification, not ticket resolution or security validation. All six 60-case batches combined and aggregate verification passed.
