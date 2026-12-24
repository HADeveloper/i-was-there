"""Raw photographic surfaces for the library, from the local image model.
Run:  .venv/bin/python tools/library/gen_raw.py [name ...]
Each picture is one job through tools/gpu.sh. Files that exist are skipped."""
import subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"; RAW.mkdir(exist_ok=True)
GPU = str(HERE.parent / "gpu.sh")
FLAT = ("Orthographic straight-down texture scan, perfectly flat even diffuse lighting, no shadows, no vignette, "
        "no perspective, edge to edge, fills the whole frame, photorealistic, sharp, museum archive quality. ")
J = {  # name: (w, h, seeds, prompt)
 "limestone": (1024, 1024, [3, 4], FLAT + "Surface of a single huge block of old hand-dressed pale limestone, warm grey beige, fine chisel tooling marks, small pits and fossils, hairline cracks, faint soot stains. One continuous stone surface, no joints, no bricks, no mortar."),
 "flagstone": (1024, 1024, [5, 6], FLAT + "Surface of one old limestone floor slab, worn smooth and slightly polished by centuries of feet, grey-brown, fine scratches, tiny pits, subtle stains and mineral veins. One continuous surface, no joints, no tiles, no gaps."),
 "oak": (1024, 1024, [11, 12], FLAT + "Surface of very old dark brown oak timber, long vertical wood grain running top to bottom, fine open pores, hairline cracks along the grain, a few small knots, waxed and darkened by age. One continuous board, no plank gaps, no nails."),
 "oakrough": (1024, 1024, [13], FLAT + "Surface of an ancient rough hewn oak ceiling beam, vertical wood grain running top to bottom, adze marks, deep drying cracks along the grain, dry grey-brown weathered wood. One continuous surface."),
 "leather": (1024, 1024, [21], FLAT + "Old worn mid-brown calf leather of an antique book binding, fine pores, creases, rubbed lighter patches, small scuffs and scratches, blank, no text, no stitching."),
 "parchment": (1024, 1024, [31], FLAT + "Blank antique vellum parchment page, warm cream colour, faint mottling, subtle fibres, slightly darker stains toward the edges, no text, no drawing."),
 "rug": (1024, 1536, [41, 42], "Perfectly flat top-down orthographic museum catalogue photograph of a complete antique hand-knotted Anatolian wool rug, deep madder red and faded indigo with camel and ivory, geometric medallions, worn threadbare patches, low pile, visible knots, the rug fills the whole frame edge to edge, exactly rectangular, even diffuse lighting, no shadows, no fringe, no floor visible."),
 "terracotta": (1024, 1024, [51], FLAT + "Surface of ancient unglazed fired terracotta clay pottery, warm orange-brown, horizontal wheel-throwing lines, small grit inclusions, pale mineral bloom and smoke stains."),
 "linen": (1024, 1024, [52], FLAT + "Coarse hand-woven undyed wool and linen cloth, visible irregular weave threads, natural oatmeal colour, slightly fuzzy."),
 "reed": (1024, 1024, [53], FLAT + "Hand-woven reed and straw mat, regular herringbone over-under weave of flat dry reeds, golden tan, worn."),
 "bread": (1024, 1024, [54], FLAT + "Crust of rustic round barley flatbread baked in a clay oven, golden brown with darker charred blisters and a dusting of flour, close-up."),
 "bronze": (1024, 1024, [55], FLAT + "Surface of old cast bronze, dark brown patina with rubbed golden highlights, faint hammer marks and greenish oxidation in the pits."),
 "vellumedge": (1024, 512, [61], FLAT + "Extreme close-up of the closed page edges of a thick antique book, hundreds of thin horizontal parallel paper page edges, cream to brown, slightly uneven, stained."),
 "night": (1024, 1536, [71, 72], "Photograph of a moonlit night sky over a dark valley with distant low hills and a few cypress trees, thin silver clouds near a bright full moon high in the frame, deep blue night, faint stars, mist in the valley, long exposure, natural, photorealistic, no buildings, no people."),
 "door": (1024, 1536, [81], "Perfectly flat straight-on orthographic photograph of a massive medieval oak plank door, rectangular, vertical dark oak planks, forged black iron strap hinges and rows of iron studs, iron ring handle on the right, fills the entire frame edge to edge, even diffuse lighting, no wall visible, no shadows."),
}
for i, s in enumerate([101, 102, 103, 104, 105, 106]):
    tone = ["dark brown, oxblood and black calf leather", "faded tan, honey and russet leather", "dark green, brown and burgundy leather",
            "very old cream vellum and pale parchment bindings mixed with brown leather", "deep red, umber and navy worn leather", "crumbling brown leather, very worn, missing pieces"][i]
    J[f"spines{i}"] = (1024, 1024, [s], "Perfectly flat straight-on orthographic photograph of a tightly packed row of ten upright antique hand-bound books, only the spines visible, "
        + tone + ", raised bands, a little rubbed gold tooling, no titles, no letters, every spine runs the full height of the picture, spines fill the whole frame, even soft diffuse lighting, no shelf visible, no shadows, very sharp, photorealistic.")
only = sys.argv[1:]
ORDER = ["spines1", "rug", "spines3", "night", "spines2", "vellumedge", "door", "bronze", "terracotta", "linen", "reed", "bread", "leather", "parchment", "spines0"]
SMALL = {"bronze", "terracotta", "linen", "reed", "bread"}
jobs = []
for name in only or ORDER + [n for n in J if n in ()]:
    w, h, seeds, prompt = J[name]
    if name in SMALL: w = h = 768
    for s in seeds[:1] if name in ("rug", "night") and not only else seeds:
        out = RAW / f"{name}_{s}.png"
        if not out.exists(): jobs.append((name, ["mflux-generate-flux2", "--model", "mflux-community/flux2-klein-4b-mflux-q4", "--base-model", "flux2-klein-4b",
            "--steps", "4", "--width", str(w), "--height", str(h), "--seed", str(s), "--prompt", prompt, "--output", str(out)]))
import shlex
for i in range(0, len(jobs), 3):   # three pictures per turn on the GPU, under five minutes
    pair = jobs[i:i + 3]; subprocess.run([GPU, "bash", "-c", " ; ".join(shlex.join(c) for _, c in pair)], check=False); print([n for n, _ in pair], flush=True)
