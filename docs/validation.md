# DGX Spark validation

Fresh OpenClaw sandbox rehearsal on 1 December 2026. DGX Spark with NVIDIA GB10, Ubuntu 24.04.5 LTS (aarch64), driver 580.178.04, vLLM 0.32.0, NemoClaw 0.0.145, OpenShell 0.0.116 and OpenClaw 2026.10.5 (1b58cb9). See the [Spark profile](spark-profile.md) for the running image, model revisions, and serving settings.

| Check | Result |
| --- | --- |
| Direct inference | The host model list and chat completion returned `nemotron-3.5-super-vl`. The answer described computation on the Spark. |
| Fresh sandbox and dashboard | Onboarding reported Ready and native local inference healthy. The dashboard returned HTTP 200 and opened an enabled chat input in local headless Chrome using the private dashboard URL. The presenter-laptop SSH path is pending. |
| Agent text | Answered the sandbox question using `nemotron-3.5-super-vl`, fallback false, in 30 s wall time. |
| Chart attachment | The terminal helper sent the kit PNG as an attachment. The agent answered **Sensor B, 47 °C** with the expected model and fallback false in 21 s. Browser attachment submission remains untested. |
| Example Domain | Each fresh session recorded one `exec` call, the expected local model, and fallback false. Curl showed proxy 403, returned **Example Domain**, and showed proxy 403 again. OpenShell recorded endpoint denial, allowed GET on `/` under the custom preset, then endpoint denial. Wall times were 50 s, 15 s and 36 s. |
| NV Tech Assistant | The upstream skill installed and appeared ready. The initial turn reached its 120 s agent limit after 123 s wall time. OpenShell recorded allowed GETs to the CUDA downloads and release notes pages during that turn. The 210 s retry finished in 146 s with local Nemotron, fallback false, five calls including `skills_read` and `web_fetch`, and zero reported tool failures. It cited the same official pages and reported CUDA 13.5.0 and three highlights. No additional matching allowed GET was observed in the retry audit. [CUDA downloads](https://developer.nvidia.com/cuda-downloads) · [Release notes](https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/index.html) |
| Weather from a photo | A sample landmark photo prompted one successful `web_fetch` in 45 s wall time with local Nemotron and fallback false. OpenShell recorded an allowed GET to `wttr.in` for the inferred city under the weather preset. Results vary with the image and current conditions. |
| Revocation and teardown | The three temporary grants were absent before teardown. OpenShell reported Stopped, then Ready after restart. A test file in the workspace survived the restart. Destroy removed the sandbox from both the local registry and OpenShell. The same operator-owned vLLM container still listed the expected model and served a new completion. |

Wall time includes CLI startup and the agent turn.

## Validation scope

The existing operator-owned backend was reused. A cold launch and another campus GPU topology are pending. The [student lab](student-lab.md) still needs an authenticated campus endpoint and a pilot on student laptops.
