# Pick the torch CUDA build per pod, so Blackwell GPUs work

**Context.** `provision-comfyui.sh` installed torch 2.14.0 from the cu126 index on every
pod. That build has no kernels for Blackwell (compute capability 10.x: B200, B300; 12.x:
RTX 5090, RTX PRO 6000), so those cards were ruled out (see
`2026-11-15-use-cases-run.md`), even when they would be the cheapest per output for big
video or 3D jobs. RunPod rents Blackwell pods up to the B300, so the limit was costing options.

**Decision (2026-12-06).** The provisioner reads the GPU's compute capability and the
driver's CUDA version from `nvidia-smi` before it downloads anything:

- below 10.0 (Ampere, Ada, Hopper): cu126, the build verified on a 4090 on 2026-10-20;
- Blackwell, driver reports CUDA >= 13.0: cu130 (the build PyPI ships for torch 2.14);
- Blackwell, driver reports 12.8 or 12.9: cu128, the first build with sm_100 and sm_120;
- Blackwell on an older driver: `PROVISION_FAILED` at once, so the pod can be redrawn.

B300 is sm_103 and runs sm_100 code, so it needs no build of its own. `TORCH_CUDA`
overrides the pick; `--pick-torch` prints it without installing. After installing, the
provisioner asserts torch is the build it picked and launches a bf16 matmul, because
`torch.cuda.is_available()` is True even when the build has no kernels for the card.

**Rejected.** cu130 everywhere: one build is simpler, but it needs a driver reporting
CUDA 13.0, and older hosts would then fail where cu126 runs today. A Blackwell-specific
pod image: it moves the problem into `pod_ctl.py create` and still depends on the driver.

**What would change it.** A live Blackwell run (open questions lists what is unverified).
If every RunPod host reports CUDA >= 13.0, drop cu126 and cu128 and use cu130 everywhere.
