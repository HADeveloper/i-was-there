"""Contact sheet of spectrograms.  python tools/audio/look.py out.png file…"""
import sys, numpy as np, librosa, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fs = sys.argv[2:]; c = min(4, len(fs)); r = -(-len(fs) // c); fig, ax = plt.subplots(r, c, figsize=(5 * c, 2.4 * r), squeeze=False)
for a in ax.flat: a.axis('off')
for a, f in zip(ax.flat, fs):
    x, sr = librosa.load(f, sr=22050, mono=True); hop = max(64, len(x) // 900); D = librosa.amplitude_to_db(np.abs(librosa.stft(x, n_fft=2048 if len(x) > 6 * sr else 1024, hop_length=hop)), ref=np.max)
    a.axis('on'); a.imshow(D, origin='lower', aspect='auto', cmap='magma', vmin=-75, vmax=0, extent=[0, len(x) / sr, 0, sr / 2]); a.set_yscale('symlog', linthresh=400); a.set_ylim(40, sr / 2); a.set_title('/'.join(f.split('/')[-2:]), fontsize=8); a.tick_params(labelsize=6)
    t = np.linspace(0, len(x) / sr, 900); e = np.array([np.abs(b).max() for b in np.array_split(x, 900)]); a2 = a.twinx(); a2.plot(t, e, 'c', lw=.5); a2.set_ylim(0, 4 * e.max()); a2.axis('off')
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=75)
