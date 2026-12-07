# Blackwell GPUs: pick the torch CUDA build by compute capability

**Context.** The provisioner installed one torch trio, `2.14.0 / 0.29.1 / 2.11.0` from the
`cu126` index. CUDA 12.6 builds stop at Hopper (sm_90), so on a Blackwell card (B200, B300,
RTX PRO 6000, RTX 5090) torch either reports the device unsupported or fails at the first
kernel with "no kernel image is available". Blackwell was therefore ruled out of every run
so far, including the 2026-11-15 use-cases run, while RunPod lists B300 (288 GB) in high
stock. A B300 benchmark needs a provisioner that runs there.

**Decision (2026-12-07).** Keep the same trio versions and choose the CUDA variant from the
GPU's compute capability, read with `nvidia-smi --query-gpu=compute_cap`:

- major version 10 or higher (Blackwell): `cu130`
- anything older: `cu126`, unchanged
- `TORCH_CU=<variant>` overrides the choice, for a card or driver the rule gets wrong.

After the install, the existing check (the three CUDA variants agree, CUDA is visible,
`comfy_kitchen` imports) now also asserts that the device's `sm_XY` is in
`torch.cuda.get_arch_list()` and runs one small bf16 matmul on the GPU, so a build without
kernels for the card fails during provisioning rather than inside the first workflow.

**Rejected.**
- `cu128` / `cu129`: the PyTorch index has no 2.14.0 wheels for them (checked 2026-12-07).
- `cu132` everywhere: needs a newer driver than `cu130` and drops nothing we need; one index
  for every card would also change the build that already ran on Ada and Hopper.
- A Blackwell-specific pod image: pip wheels carry their own CUDA runtime, so only the host
  driver matters; the image stays `runpod/pytorch:2.4.0-py3.11-cuda12.4.1`.

**Checked live (2026-12-07).** One B300 SXM6 (288 GB, $9.29/hr), stock pod image, host
driver 595 (CUDA 13.2), `provision-comfyui.sh 3d`. The provisioner read compute capability
10.3 and installed `2.14.0+cu130`. `get_arch_list()` held `sm_100` but not `sm_103`, and
the kernels ran anyway, which is why the check launches kernels instead of matching that
list. Provisioning took 3.6 minutes, with no missing model files. The pod ran 11.9 minutes
in total and cost $1.80, read back from the account balance.

The same graphs and settings as the 2026-11-15 L40S run (bf16, 60k faces):

| Job | B300 | L40S, 2026-11-15 | B300 speed | Cost per asset, B300 / L40S |
|---|---|---|---|---|
| TRELLIS.2, first (cold) | 202 s | 534 s | 2.6x | |
| TRELLIS.2, warm | 58-60 s | 166-169 s | 2.8x | $0.15 / $0.05 |
| Pixal3D, warm | 48 s | 178 s | 3.7x | $0.12 / $0.05 |
| Depth (MoGe 2), warm | 3 s | 3-15 s | | |

A B300 costs 8.5 times as much per hour as an L40S, so at about 3x the speed each 3D asset
costs about 3 times as much. The models match the L40S ones by eye.

**Would change it.** A RunPod Blackwell host whose driver is too old for `cu130` (then
`TORCH_CU` or a per-host rule), or a trio bump that ships `cu126` wheels no longer.
