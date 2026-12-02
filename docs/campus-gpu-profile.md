# Campus GPU compatibility

The workshop was qualified on the single Spark configuration in the [validation report](validation.md). A campus NVIDIA GPU, x86_64 host, cluster job, or different server or checkpoint needs its own qualification. Record GPU model and count, memory, OS and architecture, driver, serving version, model revision and quantization, context limit, model alias, NemoClaw, OpenShell and agent versions.

Use the [student lab](student-lab.md) when the campus hosts inference centrally and each student runs an agent sandbox on their own computer.

| Topology | Kit validation |
| --- | --- |
| DGX Spark GB10, aarch64, Ubuntu 24.04.5, vLLM 0.32.0, Super VL NVFP4 | Refer to [fresh-sandbox results](validation.md) |
| Existing local vLLM on another NVIDIA GPU host | Campus test pending |
| Separate inference node or non-vLLM OpenAI-compatible server | Campus test pending |
| Text-only checkpoint | Candidate for text and Example Domain if structured tools pass |

## Existing vLLM on the campus GPU host

Install NemoClaw and OpenShell on the host that runs the lab-owned vLLM server. Use the campus-approved GPU workload and firewall patterns. Place model storage and credentials outside the kit. Configure host loopback and the OpenShell private bridge as documented by NVIDIA. Bind the server only to the required interfaces. The local provider probes a host-local port. [Existing vLLM and structured calls](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/set-up-vllm)

**Campus GPU host.** Set the actual local port and choose the exact model ID from the server's response. Use free gateway and dashboard ports as in the Spark quickstart.

```bash
VLLM_PORT=8000
BASE="http://127.0.0.1:$VLLM_PORT"
curl --noproxy '*' -fsS "$BASE/v1/models" | jq -r '.data[].id'
MODEL=replace-with-served-model-id
INPUTS=text,image
NEMOCLAW_PROVIDER=vllm NEMOCLAW_VLLM_PORT="$VLLM_PORT" \
NEMOCLAW_MODEL="$MODEL" NEMOCLAW_INFERENCE_INPUTS="$INPUTS" \
  nemoclaw onboard --name "$BOX" --control-ui-port "$UI_PORT" \
  --no-sandbox-gpu --no-observability --no-ollama-autostart \
  --non-interactive --yes --yes-i-accept-third-party-software
```

Set `INPUTS=text` for a text-only model.

## Lab-managed server on a separate node

On the NemoClaw GPU or gateway host, run `nemoclaw onboard --name "$BOX" --control-ui-port "$UI_PORT"` and choose **Other OpenAI-compatible endpoint** if your installed release supports it. Provide the lab's HTTPS API base URL ending in `/v1`, the served model ID, and the campus-issued credential in the provider setup. Use the documented exact-host trust setting if the endpoint resolves to a private address. Use Chat Completions for vLLM so structured tool calls go through its tool parser. Confirm the route from inside the sandbox as part of the checks below. [OpenClaw compatible endpoint setup](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/custom-endpoints/set-up-openai-compatible-endpoint) · [NVIDIA inference options](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/choose-local-inference-server)

## Qualify the lab configuration

1. Run the direct completion in the [quickstart](../README.md#dgx-spark-quickstart) with the lab's alias. Check the returned model and final answer.
2. Verify sandbox readiness and dashboard access over the presenter laptop's SSH tunnel. Run the text turn and check the winning model and fallback status where reported.
3. For full workshop compatibility, attach the actual chart and verify **Sensor B, 47 °C**.
4. Use vLLM's automatic tool choice and model-specific tool parser. Validate a real structured tool call via the Example Domain sequence. Verify each OpenShell audit decision and revoke the preset.
5. Stop and start the test sandbox, then remove it and verify the lab endpoint still serves a completion. Record the tested hardware and software combination with any limitations.
