# Inkling 2 Mini dependency audit

**Cannel has a documented path to self-host Inkling 2 Mini with a separate LoRA adapter.** Downloading that adapter alone would leave training recovery dependent on the original trainer. Independent inference and independent continuation of training need different evidence.

Public sources checked 23 December 2026. No weights were downloaded, model calls made or restores performed.

## What the public record establishes

| Component | Verified | Still unverified for Cannel |
|---|---|---|
| Model | The [publisher’s model card](https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c/README.md) identifies the instruction-tuned Mini, a looped mixture-of-experts model with 26.4B parameters. It describes roughly 20 GB of mixed NVFP4 and MXFP8 weights. | Equivalence between this revision and a particular hosted training snapshot, memory under load, tool accuracy and latency on the intended hardware. |
| Files | The [pinned file inventory](https://huggingface.co/api/models/thinkingmachines/Inkling-2-Mini/tree/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c) lists the main safetensors file at 19,526,019,168 bytes and a separate `mtp.safetensors` at 635,801,416 bytes. | Actual bytes and hashes after download. Checkpoint size excludes the runtime, working memory and training state. |
| Adapter | Tinker [documents external export](https://tinker-docs.thinkingmachines.ai/tinker/howto/checkpoints/index.md) via [`save_weights_external`](https://github.com/thinking-machines-lab/tinker/blob/6343d5309d7ef3f74d65b65c04cb06f8eda0b9bb/src/tinker/lib/public_interfaces/training_client.py#L1076-L1138) and signed per-file URLs from `get_external_weights_urls`. Its [Mini serving recipe](https://tinker-docs.thinkingmachines.ai/tinker/howto/serve_checkpoints/index.md) loads an unmerged adapter in SGLang. Merging into quantized weights can change behavior. | Account entitlement, successful export and compatibility with a specific base, rank, renderer and inference engine. |
| Hosted service | [Tinker Serving](https://tinker-docs.thinkingmachines.ai/tinker/serving/core-concepts/checkpoint-eligibility/index.md) requires an accessible sampler checkpoint from a finished session on a matching model. The [Serving Addendum §§2–4](https://thinkingmachines.ai/legal/tinker-serving-addendum/) describes beta status, no service-level commitment and customer responsibility for tool actions. | Continued availability and a recovery time guarantee. |

## Rights follow the artifact

The card names [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0.txt). For redistribution, preserve the license, relevant notices, change statements and applicable NOTICE content under §4. Trademark rights are limited under §6. The publisher also states that its [Model Acceptable Use Policy](https://thinkingmachines.ai/model-acceptable-use-policy/) covers downloads, modifications and downstream products.

Under [Tinker Service Terms](https://thinkingmachines.ai/legal/terms/) §3(b), the company retains its underlying model and disclaims ownership of customer-created incremental changes. Section 1(d) permits lawful commercial use of downloaded fine-tuned models subject to the agreement. Section 1(f) excludes Company Model weights from “Available Weights” without express written agreement. Acquire the published weights through their own distribution channel. Document the applicable contract, rights to training data, permission to export and retain the specific adapter, and any separate redistribution rights. Resolve unclear rights before relying on a hosted export. No Cannel-specific agreement was inspected.

## Two independent recovery tests

**Serving.** On a clean machine with empty caches, no provider credentials and outbound traffic blocked, restore the pinned model, tokenizer, chat template, renderer, adapter weights and config, engine image and dependencies from Cannel-controlled storage. Verify each digest. Load the adapter by local path. Confirm a known adapter-sensitive output differs from the base-only control. Replay fixed tool calls, corrections and revoked access. Require the approved actions and arguments, zero unauthorized calls and zero external requests. Measure cold-start time and peak memory. Exercise rollback to the last verified local release. If both releases fail, retain manual control and disable model-driven actions.

**Training.** Tinker’s [full-state restore](https://tinker-docs.thinkingmachines.ai/tinker/howto/checkpoints/index.md) can resume optimizer state within Tinker. The public export documentation does not establish portable optimizer state. For independent continuation, restore trainable tensors, optimizer moments, scheduler, step, random states, data cursor, immutable batch and trainer image on a second disconnected machine. Repeat the next update from the same checkpoint. Compare target IDs, masks, loss and parameter deltas with an uninterrupted control under predeclared numerical tolerances. An adapter-only restart with a fresh optimizer is a new run.

## Revision and maintenance

Pin `thinkingmachines/Inkling-2-Mini` at `5703cc202c340ac1bfcaa761345d5fd4cfc1d21c`. Record artifact hashes, runtime and driver versions, rights review date, data lineage and both restore receipts per release. Check [model retirements](https://tinker-docs.thinkingmachines.ai/tinker/model-deprecations/index.md), terms and checkpoint expiry monthly and before each release. Repeat affected recovery tests after any change. Keep the previous verified bundle available through rollback testing.
