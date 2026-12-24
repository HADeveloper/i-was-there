# Pictures to 3D models

`mesh.py` turns one picture on plain grey into a textured GLB, on Apple silicon, with nothing sent anywhere.
Matte (BiRefNet) -> Pixal3D single view, resolution 1024 (`pixal3d.cpp`, Metal) -> decimate, unwrap, bake -> `clean.py` (Blender: weld, floaters, metres, feet at y=0, face +z) -> `look.py` (a sheet of four sides in `art/tmp/mesh/<id>.jpg`: look at it).

Licences: pixal3d.cpp MIT; Pixal3D and TRELLIS.2 weights MIT; DINOv3 weights under Meta's DINOv3 licence (commercial use allowed, no military use); BiRefNet MIT; Blender GPL (tool only). What it makes is ours.

## Set up (another Mac: about 13 GB, 10 minutes)
Needs Xcode command line tools, `brew install cmake ninja`, and Blender 5 (`brew install --cask blender`). Start in the folder that will hold both `i-was-there` and `i-was-there-tools` side by side (from the project copy only `tools/gpu.sh`, `tools/world/mesh/` and `art/raw/{figures,things}` are needed).
```bash
mkdir -p i-was-there-tools/mesh/models-sv i-was-there-tools/mesh/models-t2 && cd i-was-there-tools/mesh
git clone --recursive https://github.com/raven38/pixal3d.cpp && cd pixal3d.cpp && git checkout 1421050 && git submodule update --init --recursive
git apply ../../../i-was-there/tools/world/mesh/steps.patch        # lets IWT_STEPS choose fewer steps
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release && cmake --build build -j
cd ../models-sv
for f in dinov3 pixal3d_naf pixal3d_ss_flow_sv ss_dec shape_dec tex_dec pixal3d_shape_flow_512_sv pixal3d_shape_flow_1024_sv pixal3d_tex_flow_1024_sv; do
  curl -LO -C - https://huggingface.co/raven38/pixal3d-sv-q8_0-v1/resolve/main/$f.gguf; done
cd ../models-t2 && curl -LO -C - https://huggingface.co/ilintar/trellis2-gguf/resolve/main/birefnet.gguf
# optional, the quicker and rougher engine (--engine trellis, resolution 512), 4.1 GB more:
for f in ss_flow shape_flow_512 tex_flow_512; do curl -LO -C - https://huggingface.co/ilintar/trellis2-gguf/resolve/main/q8/$f.gguf; done
for f in dinov3 ss_dec shape_dec tex_dec; do ln -sf ../models-sv/$f.gguf .; done
```

## Run
```bash
cd i-was-there
python3 tools/world/mesh/mesh.py in.png out.glb --height 1.7          # one
python3 tools/world/mesh/mesh.py --batch --watch                      # the whole list, waits for pictures still to come
python3 tools/world/mesh/mesh.py --batch --only mary,joseph           # some of it; run it on two Macs with different ids
```
The list is `jobs.json`, in order of need; a finished `art/mesh/<kind>/<id>.glb` is skipped, so copying results between Macs is all the syncing there is. Times go to `art/tmp/mesh/times.txt`.
Useful: `--seed 7` for another try, `--steps 8` for speed, `--keep --again` to keep the raw model.
