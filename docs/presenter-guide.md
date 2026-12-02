# Presenter guide

Use the [DGX Spark quickstart](../README.md#dgx-spark-quickstart) to prepare the sandbox and dashboard before sharing your screen. Start by showing that vLLM can answer on the GPU host. Then show how the agent sends an image to the model and how OpenShell determines whether a tool request can leave the sandbox.

## Rehearse text and image from the GPU host

From the kit root, define the receipt filter and helper for the terminal steps in this guide. These expose the model, fallback and tool fields where available.

```bash
receipt_filter='.result.meta | {model: .executionTrace.winnerModel, fallback: .executionTrace.fallbackUsed, tools: .toolSummary.tools, answer: .finalAssistantVisibleText}'
turn() {
  local phase="$1" prompt="$2"
  shift 2
  nemoclaw "$BOX" agent --agent main --session-id "faculty-$phase-$(date +%s%N)" \
    --timeout 180 --json -m "$prompt" "$@" | jq "$receipt_filter"
}
```

For a terminal rehearsal, run the text turn and send an actual PNG attachment through the OpenClaw gateway. Use the dashboard path for the audience if available.

```bash
turn text 'In one sentence, explain what a sandbox controls when an agent uses tools. Answer without using tools.'

nemoclaw "$BOX" upload scripts/attach-png.py /tmp/faculty-media/
nemoclaw "$BOX" upload assets/cooling-lab.png /tmp/faculty-media/
nemoclaw "$BOX" exec -- python3 /tmp/faculty-media/attach-png.py /tmp/faculty-media/cooling-lab.png \
  "faculty-chart-$(date +%s%N)" \
  'Look at the attached chart. Which sensor has the highest temperature? Give its label and reading. Answer in one sentence. Use the attached image directly, without calling tools.' \
  | jq "$receipt_filter"
```

For the Spark profile, look for `nemotron-3.5-super-vl`, `fallback: false`, and **Sensor B, 47 °C**. A missing trace field means the harness did not report it. A successful text answer alone does not verify tool calling.

## Example Domain block, allow, revoke

**GPU host.** Start with a fresh sandbox and check `nemoclaw "$BOX" policy list`. If the workshop preset appears active, remove it before the first turn. Define the prompt once. You can also paste it into the dashboard's **agent chat** in a new chat each time.

```bash
URL_PROMPT='Use the exec tool to make an actual GET request by running curl -sS -L --max-time 12 https://example.com/ . Then report the page title if returned, or the exact error you observed. Do not answer from memory. Use exec, not web_fetch.'

audit() {
  openshell --gateway "nemoclaw-$NEMOCLAW_GATEWAY_PORT" --workspace default \
    logs "$BOX" --source sandbox --since 20m -n 400
}

turn deny "$URL_PROMPT"
audit | grep -E 'example\.com(:443|/)' | tail -12

nemoclaw "$BOX" policy add --from-file "$PWD/policies/demo-example-readonly.yaml" --dry-run
nemoclaw "$BOX" policy add --from-file "$PWD/policies/demo-example-readonly.yaml" --yes
turn allow "$URL_PROMPT"
audit | grep -E 'example\.com(:443|/)' | tail -12

nemoclaw "$BOX" policy remove vl-example-readonly --yes
turn revoke "$URL_PROMPT"
audit | grep -E 'example\.com(:443|/)' | tail -12
```

Show the actual `exec` tool result and audit entry at each stage. Expect a proxy 403, **Example Domain**, and a fresh proxy 403. The audit should show a denial, `ALLOWED GET`, and a denial in that order. The preset permits GET and HEAD on the root of `example.com:443` for its listed binaries. The model and prompt stay the same through the policy changes.

Wait for each turn and policy command to finish before starting another. Allow time for the model to generate tool arguments and process the result. If a live example runs past your time budget, use the relevant recorded outcome in the validation report and identify it as rehearsal evidence.

## Optional extensions

### NV Tech Assistant

**GPU host.** Install the skill from the NemoClaw Community repository. The referenced revision is the one staged for the rehearsal. `COMMUNITY` should point to a separate checkout.

```bash
COMMUNITY="$HOME/nemoclaw-community-workshop"
git clone https://github.com/NVIDIA/nemoclaw-community.git "$COMMUNITY"
git -C "$COMMUNITY" checkout --detach 22ca9902fee092d9e06d04775fd3a952df746613
SKILL="$COMMUNITY/examples/recipes/nvidia/nv-tech-assistant/skills/nv-tech-assistant"
nemoclaw "$BOX" skill install "$SKILL"
nemoclaw "$BOX" skill list | grep -F nv-tech-assistant

nemoclaw "$BOX" policy add --from-file "$PWD/policies/demo-nvidia-docs-readonly.yaml" --dry-run
nemoclaw "$BOX" policy add --from-file "$PWD/policies/demo-nvidia-docs-readonly.yaml" --yes
```

**Agent chat.** Send this in a fresh chat and open the resulting tool cards. The agent chooses the requests.

```text
/nv_tech_assistant What is the latest available version of cuda and what are its top 3 features
```

**GPU host alternative and audit.** Compare the answer's citations to the fetched pages. The release is time-sensitive.

```bash
nemoclaw "$BOX" agent --agent main --session-id "faculty-cuda-$(date +%s%N)" \
  --thinking off --timeout 210 --json \
  -m '/nv_tech_assistant What is the latest available version of cuda and what are its top 3 features' \
  | jq "$receipt_filter"
audit | grep -E 'ALLOWED GET .*(docs|developer)\.nvidia\.com:443/cuda' | tail -6
nemoclaw "$BOX" policy remove vl-nvidia-docs-readonly --yes
```

### Weather from a photo you choose

**GPU host.** Preview and apply NemoClaw's maintained weather preset.

```bash
nemoclaw "$BOX" policy add weather --dry-run
nemoclaw "$BOX" policy add weather --yes
```

**Agent chat.** Start a fresh chat and attach a photo you can share. For this weather exercise, choose a photo of a recognizable place and keep the location out of the prompt. For an image without a recognizable location, use the [image-only exercise](../README.md#dgx-spark-quickstart) and ask the agent about a visible detail.

```text
Use the attached photo directly to work out the location. Before writing your answer, make a real tool call of your choice to get current weather for that location. Then name the landmark and city, describe one visible feature, and report the temperature, conditions, and source. Include a local timestamp only if the source supplies one.
```

Open the tool card. Check the inferred location against the photo, then verify the place in the tool request and the conditions in its response.

**GPU host.** Review the audit and remove the temporary grant.

```bash
audit | grep -E 'ALLOWED GET .*wttr\.in|ALLOWED GET .*open-meteo\.com' | tail -5
nemoclaw "$BOX" policy remove weather --yes
```

## Stop, restart or remove

**GPU host.** Finish active turns and remove any active workshop presets. Check `nemoclaw "$BOX" policy list`, then use `nemoclaw "$BOX" policy remove PRESET --yes` for any active `vl-example-readonly`, `vl-nvidia-docs-readonly` or `weather`.

Stopping preserves the workspace, including installed skills and session history. Starting resumes the same sandbox.

```bash
nemoclaw "$BOX" stop
nemoclaw "$BOX" status
nemoclaw "$BOX" start
nemoclaw "$BOX" status
```

Destroy permanently deletes that sandbox's workspace and registry entry. Verify the selected sandbox name before running it. The flags preserve the gateway and vLLM.

```bash
printf 'Sandbox selected for removal: %s\n' "$BOX"
nemoclaw "$BOX" destroy --yes --no-cleanup-gateway --keep-vllm
nemoclaw list
curl --noproxy '*' -fsS "$BASE/v1/models" | jq -r '.data[].id'
```

Check that the workshop sandbox is absent and the expected inference model is still listed. [NemoClaw sandbox lifecycle](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/manage-sandboxes/operate-sandboxes/run-sandboxes)
