"""Downloads the small analysis models used by process_shots.py."""
from huggingface_hub import snapshot_download
for m in ("CIDAS/clipseg-rd64-refined", "IDEA-Research/grounding-dino-tiny", "depth-anything/Depth-Anything-V2-Small-hf"):
    print(snapshot_download(m, ignore_patterns=["*.h5", "*.msgpack", "*.bin"]), flush=True)
