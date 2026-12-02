# NemoClaw workshop for faculty

Run a presenter-led demonstration on one DGX Spark. vLLM serves Nemotron on the GPU host. OpenClaw handles chat, attachments and tools inside the NemoClaw sandbox. OpenShell checks requests from those tools against the operator's policy.

For a hands-on class, have student teams serve a model on institution-managed GPUs and run their own agents on their laptops. Start with the [campus inference and local agents lab](docs/student-lab.md).

## DGX Spark quickstart

**Before class.** On the Spark, stage the model using the [Spark serving profile](docs/spark-profile.md). Install Docker with NVIDIA GPU access, NemoClaw, OpenShell, curl and jq. The terminal attachment option also needs Python 3 inside the sandbox. The presenter needs SSH access and a browser. Stage the images on the laptop if using the dashboard. See the [DGX Spark installation playbook](https://build.nvidia.com/spark/nemoclaw/instructions).

**Presenter laptop.** Substitute your SSH login. Keep this session open. The numbers below are examples and must match the host's dashboard port.

```bash
ssh -o ExitOnForwardFailure=yes -L 127.0.0.1:19003:127.0.0.1:19003 user@gpu-host
```

**GPU host, in that SSH session.** Change to your kit checkout and use free gateway and dashboard ports. Keep the same shell for the workshop.

```bash
export PATH="$HOME/.local/bin:$PATH"
export NEMOCLAW_GATEWAY_PORT=8993
BOX="faculty-$(date +%m%d-%H%M%S)"
UI_PORT=19003
MODEL=nemotron-3.5-super-vl
VLLM_PORT=8000
BASE="http://127.0.0.1:$VLLM_PORT"
ss -ltn
nemoclaw list
curl --noproxy '*' -fsS "$BASE/v1/models" | jq -r '.data[].id'
curl --noproxy '*' --max-time 150 -fsS "$BASE/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg model "$MODEL" '{model:$model,messages:[{role:"user",content:"When an AI model runs locally on a DGX Spark, where does the computation for generating its answer happen? Answer in one short sentence."}],max_tokens:1024,temperature:0}')" \
  | jq '{model, answer: .choices[0].message.content}'
```

Continue after the model list and completion show `nemotron-3.5-super-vl` and the answer describes computation on the Spark. Read the third-party software terms during preparation before passing the acceptance flag.

```bash
NEMOCLAW_PROVIDER=vllm NEMOCLAW_VLLM_PORT="$VLLM_PORT" \
NEMOCLAW_MODEL="$MODEL" NEMOCLAW_INFERENCE_INPUTS=text,image \
  nemoclaw onboard --name "$BOX" --control-ui-port "$UI_PORT" \
  --no-sandbox-gpu --no-observability --no-ollama-autostart \
  --non-interactive --yes --yes-i-accept-third-party-software

nemoclaw "$BOX" status
nemoclaw "$BOX" dashboard-url --quiet
```

**Presenter laptop.** Open the returned loopback dashboard URL in the browser over the SSH tunnel. Keep the full URL private because it may include an access token. Take the kit's `assets/cooling-lab.png` from a local copy or copy it from the host. Replace the example login and path.

```bash
scp user@gpu-host:/path/to/kit/assets/cooling-lab.png .
```

**Agent chat.** Start a new chat and enter:

> In one sentence, explain what a sandbox controls when an agent uses tools. Answer without using tools.

Start another chat, attach `cooling-lab.png`, and enter:

> Look at the attached chart. Which sensor has the highest temperature? Give its label and reading. Answer in one sentence. Use the attached image directly, without calling tools.

Expect **Sensor B, 47 °C**. Continue with [Example Domain and OpenShell audit](docs/presenter-guide.md#example-domain-block-allow-revoke), [optional extensions](docs/presenter-guide.md#optional-extensions) and [teardown](docs/presenter-guide.md#stop-restart-or-remove).

## Lab guides and validation

- [Campus GPU compatibility](docs/campus-gpu-profile.md)
- [Spark validation report](docs/validation.md)
- [Licensing and external components](LICENSES.md)
