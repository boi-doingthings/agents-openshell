# Student lab: campus GPU inference, local agents

In this lab, students deploy a model on institution-managed NVIDIA GPUs and run their own agents on their laptops. The campus vLLM server handles inference. Each laptop runs NemoClaw, OpenShell and an OpenClaw sandbox that manages the chat, workspace and tools. A student laptop needs a supported container runtime and access to the campus endpoint. It needs no model weights or NVIDIA GPU for this lab. Treat prompts, attachments and tool results included in model context as data sent to the campus service. Use synthetic inputs in class.

**Validation status.** The existing [Spark rehearsal](validation.md) used a model server and agent on the same Spark. The campus endpoint and laptop topology below needs a pilot on your institution's network and student OS mix.

## 1. Campus GPU host: deploy one model for the class

Give each team a turn as the serving team on an approved GPU allocation. Campus IT owns the shared ingress and credentials. The serving team chooses a licensed model, records its revision and GPU requirements, launches vLLM, verifies the API, and hands off the endpoint details to the agent teams. Reuse a compatible campus service when available. Choose a chat model with structured tool calling for the core lab. Add an image-capable model for the chart extension.

On a dedicated GPU node with a lab-approved vLLM environment, substitute the instructor-supplied values. Use the checkpoint's serving recipe for quantization, parser and GPU-specific flags. For the rehearsed Spark model, use the full [Spark profile](spark-profile.md).

```bash
MODEL_REPO=replace-with-approved-model-repository
MODEL_REV=replace-with-reviewed-revision
TOOL_PARSER=replace-with-model-specific-parser
MODEL_ID=campus-lab-model
MODEL_CACHE=/path/to/approved/model-cache
MODEL_PATH="$(hf download "$MODEL_REPO" --revision "$MODEL_REV" --cache-dir "$MODEL_CACHE" --quiet)"

vllm serve "$MODEL_PATH" --served-model-name "$MODEL_ID" \
  --host 127.0.0.1 --port 8000 \
  --enable-auto-tool-choice --tool-call-parser "$TOOL_PARSER"
```

Run the process inside the GPU job or service approved by the lab. Test `/v1/models` and `/v1/chat/completions` on the backend. Then have campus IT route those API paths through its authenticated HTTPS gateway. The loopback binding above assumes that the gateway's backend proxy can reach that node's loopback. On other topologies, use a campus-approved private backend interface restricted to the proxy. Keep the raw vLLM listener private and enforce student authentication and quotas at the gateway. Pilot with several concurrent students to size the GPU allocation and client timeouts. [vLLM OpenAI-compatible server](https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/) · [NVIDIA vLLM tool calling](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/set-up-vllm#configure-structured-tool-calls)

Hand off the HTTPS base URL ending in `/v1`, exact model ID from `/v1/models`, supported inputs and tools, campus Wi-Fi or VPN instructions, and the supported NemoClaw release. Issue each student a short-lived credential through the campus-approved channel. Tell students how the service handles request logs and when the endpoint closes.

## 2. Student laptop: verify access and create a local sandbox

Install NemoClaw with OpenClaw following NVIDIA's prerequisites for your platform. The class should qualify its Linux, Apple Silicon macOS, or Windows WSL2 configurations in advance. Use Bash, curl, and jq for the commands below. Connect to campus Wi-Fi or VPN as directed by the instructor. [NemoClaw prerequisites](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/get-started/prerequisites) · [Platform support](https://docs.nvidia.com/nemoclaw/latest/user-guide/openclaw/reference/platform-support)

```bash
BASE=https://inference.campus.example/v1
MODEL=campus-lab-model
BOX="class-$(date +%m%d-%H%M%S)"
UI_PORT=19003

read -r -s -p 'Campus API key: ' CAMPUS_API_KEY
printf '\n'
campus_api() {
  printf 'Authorization: Bearer %s\n' "$CAMPUS_API_KEY" \
    | curl --fail-with-body --silent --show-error --max-time 120 --header @- "$@"
}

campus_api "$BASE/models" | jq -e --arg model "$MODEL" 'any(.data[]; .id == $model)'
campus_api "$BASE/chat/completions" -H 'Content-Type: application/json' \
  --data "$(jq -nc --arg model "$MODEL" '{model:$model,messages:[{role:"user",content:"Say hello in one short sentence."}],max_tokens:512}')" \
  | jq -e --arg model "$MODEL" 'select(.model == $model) | .choices[0].message.content | select(type == "string" and length > 0)'
```

Continue when both probes pass. An authentication error goes to campus IT. DNS, TLS and timeouts should be checked against the campus network instructions while keeping certificate verification enabled.

Choose a free dashboard port. Read the third-party software terms before passing the acceptance flag. For an endpoint that resolves to a private address, set `NEMOCLAW_TRUSTED_PRIVATE_HOSTS` to the exact hostname supplied by campus IT, without the scheme or path. Keep this shell on the laptop.

```bash
NEMOCLAW_PROVIDER=custom NEMOCLAW_ENDPOINT_URL="$BASE" \
NEMOCLAW_MODEL="$MODEL" COMPATIBLE_API_KEY="$CAMPUS_API_KEY" \
  nemoclaw onboard --name "$BOX" --control-ui-port "$UI_PORT" \
  --no-sandbox-gpu --no-observability --no-ollama-autostart \
  --non-interactive --yes --yes-i-accept-third-party-software
unset CAMPUS_API_KEY
unset -f campus_api

nemoclaw "$BOX" status
nemoclaw "$BOX" dashboard-url --quiet
```

Open the returned dashboard URL in a browser on the same laptop and keep the URL private. For vLLM tool use, verify that the configured API uses Chat Completions and that tool calls arrive as structured calls. Follow the installed release's endpoint setup if the wizard or API selection differs. [OpenClaw custom endpoint setup](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/custom-endpoints/set-up-openai-compatible-endpoint)

## 3. Agent chat: prove which machine did the work

1. **Student laptop.** Send a short text question through the dashboard or use this terminal command to capture the model and fallback fields if available.

   ```bash
   nemoclaw "$BOX" agent --agent main --session-id "class-text-$(date +%s)" \
     --timeout 180 --json -m 'In one sentence, explain what a sandbox controls when an agent uses tools. Answer without using tools.' \
     | jq '.result.meta | {model: .executionTrace.winnerModel, fallback: .executionTrace.fallbackUsed, answer: .finalAssistantVisibleText}'
   ```

   **Serving team.** Match the turn to a campus gateway request using its time and model alias. Report status or latency without copying prompts or credentials from service logs.
2. **Student laptop.** Create a synthetic sample and upload it from the laptop into the local sandbox. Use the resulting sandbox path in the prompt below.

   ```bash
   sample_dir="$(mktemp -d)"
   printf '%s\n' alpha beta gamma delta > "$sample_dir/class-sample.txt"
   nemoclaw "$BOX" upload "$sample_dir/class-sample.txt" /tmp/class-lab/
   ```

   **Agent chat.**

   > Use the exec tool to run wc -l /tmp/class-lab/class-sample.txt. Report the count and one sentence explaining where the file was read.

   Expect **4** and a real tool call in the laptop dashboard. The campus model selected the tool and produced its arguments. The student's sandbox executed it and returned the result. The GPU server does not need direct access to the laptop file.
3. **Optional.** If the endpoint supports image input and the sandbox is configured for it, attach the [cooling chart](../assets/cooling-lab.png) and run the [chart prompt](../README.md#dgx-spark-quickstart). Expect **Sensor B, 47 °C**. For a policy exercise, adapt the [Example Domain sequence](presenter-guide.md#example-domain-block-allow-revoke) to the laptop's actual gateway name and keep the campus inference route in place.

For the lab record, submit the GPU and model configuration, one successful endpoint check, and a redacted local tool result. Explain where inference ran, where the tool ran, and what crossed the network. For a faculty pilot, record student OS and runtime versions and any failing combination.

**Cleanup on the student laptop.** Revoke any Example Domain grant you enabled. Run `nemoclaw "$BOX" stop` to preserve your workspace. Run `nemoclaw "$BOX" start` to resume. When finished, `nemoclaw "$BOX" destroy --yes --no-cleanup-gateway --keep-vllm` deletes that sandbox and its workspace. The serving team checks that the campus API still answers after one student's sandbox is removed. Campus IT handles credential expiration and the serving team ends its GPU allocation after the class finishes.
