"""remote-comfy save nodes: two gaps in ComfyUI's core SaveImage, found on live pods (2026-11-29).

SaveImage16  an IMAGE as a 16-bit greyscale PNG (channel 0). Core SaveImage quantises to 8 bits,
             so a depth map pushed far (relief, displacement) shows steps on smooth floors and skies.
SaveMasks    a MASK batch as 8-bit white-on-black PNGs. An EMPTY batch (SAM found nothing for a
             class) saves nothing; core SaveImage raises "index 0 is out of bounds" there and the
             error aborts every node after it, so one absent class lost a frame's depth and cut-out.

Both return their files in the node's ui, so /history and /view serve them like any saved image.
Installed by provision-comfyui.sh when /workspace/rc_nodes exists (scp -r pod/rc_nodes first).
"""
import os

import numpy as np
from PIL import Image

import folder_paths


def _np(t):
    """torch tensor or array-like -> float32 numpy (tests pass numpy; ComfyUI passes torch)."""
    if hasattr(t, "detach"):
        t = t.detach().cpu().float().numpy()
    return np.asarray(t, dtype=np.float32)


def _target(prefix, w, h):
    out_dir = folder_paths.get_output_directory()
    full, name, counter, sub, _ = folder_paths.get_save_image_path(prefix, out_dir, w, h)
    return full, name, counter, sub


class SaveImage16:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"images": ("IMAGE",), "filename_prefix": ("STRING", {"default": "depth16"})}}

    RETURN_TYPES = ()
    FUNCTION = "save"
    OUTPUT_NODE = True
    CATEGORY = "image"

    def save(self, images, filename_prefix="depth16"):
        a = _np(images)
        if a.size == 0:
            return {"ui": {"images": []}}
        if a.ndim == 3:            # H W C, no batch
            a = a[None]
        full, name, counter, sub = _target(filename_prefix, a.shape[2], a.shape[1])
        results = []
        for i, img in enumerate(a):
            g = img[..., 0] if img.ndim == 3 else img
            u16 = np.clip(np.round(g * 65535.0), 0, 65535).astype(np.uint16)
            fn = "%s_%05d_.png" % (name, counter + i)
            Image.fromarray(u16).save(os.path.join(full, fn))
            results.append({"filename": fn, "subfolder": sub, "type": "output"})
        return {"ui": {"images": results}}


class SaveMasks:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"mask": ("MASK",), "filename_prefix": ("STRING", {"default": "mask"})}}

    RETURN_TYPES = ()
    FUNCTION = "save"
    OUTPUT_NODE = True
    CATEGORY = "mask"

    def save(self, mask, filename_prefix="mask"):
        if mask is None:
            return {"ui": {"images": []}}
        m = _np(mask)
        if m.size == 0 or m.ndim < 2:
            return {"ui": {"images": []}}
        if m.ndim == 2:
            m = m[None]
        full, name, counter, sub = _target(filename_prefix, m.shape[2], m.shape[1])
        results = []
        for i, one in enumerate(m):
            a = np.clip(np.round(one * 255.0), 0, 255).astype(np.uint8)
            fn = "%s_%05d_.png" % (name, counter + i)
            Image.fromarray(a).save(os.path.join(full, fn))
            results.append({"filename": fn, "subfolder": sub, "type": "output"})
        return {"ui": {"images": results}}


NODE_CLASS_MAPPINGS = {"SaveImage16": SaveImage16, "SaveMasks": SaveMasks}
