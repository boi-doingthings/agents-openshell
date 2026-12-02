# DGX Spark serving profile

## Reuse a running server

This profile uses an operator-owned vLLM server and an OpenClaw sandbox on the same DGX Spark. The [validation report](validation.md) gives the observed versions and outcomes. Reuse the server if both the model list and direct completion in the [quickstart](../README.md#dgx-spark-quickstart) pass. The sandbox needs no dedicated GPU. vLLM holds the checkpoint and uses the Spark GPU.

| Component | Observed configuration |
| --- | --- |
| GPU and OS | DGX Spark, NVIDIA GB10, Ubuntu 24.04.5 LTS, aarch64, NVIDIA driver 580.178.04 |
| Runtime | `vllm/vllm-openai:v0.32.0`, digest `sha256:befccf0e7e4089aa23926bb6f887a85c0d46c2a99e6de5c5ffdf5cb7957c5b34` |
| Checkpoint | Nemotron 3.5 Super VL 120B-A12B NVFP4, revision `ae1368329b1fc76b71534c5d04b87b35d9cc6e15` |
| Draft checkpoint | LiLiCorr NVFP4, revision `292bf1efc06ba39567da7351f2ad7a522afa3959` |
| Serving settings | One concurrent sequence, GPU memory utilization target 0.75, 8,192 max batched tokens |

On the rehearsal Spark, the two checkpoints total about 71 GiB of logical weight files. Allow additional storage for container layers, downloads and runtime caches. The Spark has 128 GB of unified memory shared by the GPU and host processes. Stage a warm server before the session and budget headroom for KV caches and sandbox processes. Use the [model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4) and [vLLM guidance](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/set-up-vllm) when qualifying a different configuration.

The rehearsal server listened on host loopback with an operator-managed bridge listener on the same port. Set up the host-to-sandbox route with your lab's Docker and firewall configuration. Keep the API accessible from loopback and the private OpenShell Docker bridge only. The sandbox connects through the NemoClaw-managed inference route. Verify sandbox inference after onboarding. [NVIDIA vLLM network setup](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/set-up-vllm#use-an-existing-server)

## Reproduce the serving flags on a dedicated Spark

The command below records the running configuration. A cold boot with this command was outside the validation run. Use it on a dedicated Spark after staging the checkpoints and reviewing the model terms and pinned remote code. Leave existing listeners and services under their operator's control.

**GPU host.** Download into an operator-owned cache outside this checkout.

```bash
MODEL_REPO=nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4
MODEL_REV=ae1368329b1fc76b71534c5d04b87b35d9cc6e15
DRAFT_REPO=nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4-LiLiCorr
DRAFT_REV=292bf1efc06ba39567da7351f2ad7a522afa3959
HF_CACHE="${HF_HUB_CACHE:-${HF_HOME:-$HOME/.cache/huggingface}/hub}"
hf download "$MODEL_REPO" --revision "$MODEL_REV" --cache-dir "$HF_CACHE"
hf download "$DRAFT_REPO" --revision "$DRAFT_REV" --cache-dir "$HF_CACHE"
```

Use a free local inference port and a new container name. The command binds vLLM to loopback. Complete the private bridge setup described above before onboarding.

```bash
VLLM_PORT=8000
DRAFT_PATH="/root/.cache/huggingface/hub/models--${DRAFT_REPO//\//--}/snapshots/$DRAFT_REV"
VLLM_CACHE="$HOME/.cache/workshop-vllm"
mkdir -p "$VLLM_CACHE"
docker run -d --name workshop-nemotron-vllm --gpus all --ipc host --network host \
  -e HF_HUB_OFFLINE=1 \
  -v "$HF_CACHE:/root/.cache/huggingface/hub:ro" \
  -v "$VLLM_CACHE:/root/.cache/vllm" \
  vllm/vllm-openai:v0.32.0@sha256:befccf0e7e4089aa23926bb6f887a85c0d46c2a99e6de5c5ffdf5cb7957c5b34 \
  "$MODEL_REPO" --revision "$MODEL_REV" --host 127.0.0.1 --port "$VLLM_PORT" \
  --load-format runai_streamer \
  --model-loader-extra-config '{"memory_limit":4294967296,"concurrency":4}' \
  --served-model-name nemotron-3.5-super-vl --max-num-seqs 1 \
  --trust-remote-code --gpu-memory-utilization 0.75 --max-num-batched-tokens 8192 \
  --speculative-config "$(jq -nc --arg model "$DRAFT_PATH" '{model:$model,num_speculative_tokens:7,method:"dflash"}')" \
  --mamba-backend flashinfer --mamba-ssm-cache-dtype float16 \
  --enable-mamba-cache-stochastic-rounding --mamba-cache-philox-rounds 5 \
  --enable-mamba-shared-prefix-checkpoint --video-pruning-rate 0.5 \
  --media-io-kwargs '{"video":{"fps":2,"num_frames":256}}' \
  --block-size 64 --prefix-match-unit 64 --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder --reasoning-parser nemotron_v3

curl --noproxy '*' -fsS "http://127.0.0.1:$VLLM_PORT/health"
```

While the model loads, use `docker logs --tail 100 workshop-nemotron-vllm`. Once healthy, return to the quickstart and verify the served model and a direct completion. Leave this server running when stopping or destroying a workshop sandbox.
