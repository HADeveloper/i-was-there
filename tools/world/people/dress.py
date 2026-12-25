"""A whole person without a picture-to-3D mesh: draped clothes (wardrobe.py), hands and sandalled feet, and a head shaped from the portrait's own outline.
  dress.py id [id...]    portrait -> public/world/people/<id>.glb. What each person wears is in LOOKS."""
import sys, os, json, numpy as np, cv2
from PIL import Image
import trimesh, scipy.sparse as sp, fast_simplification
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.interpolate import LinearNDInterpolator
import skel, head, body as B, mannequin as MQ
from hair import cards, beard, join, ground, wisps, mass, roots
import bust as BU, cloths as CL, hand as HD
R, TMP, OUT, sm = B.R, B.TMP, B.OUT, head.sm
LINEN, WOOL, DARK = (.56, .47, .36), (.30, .215, .15), (.085, .075, .07)
WRAPS = ('joseph', 'mary', 'elder', 'stout', 'levite', 'king')
LOOKS = {   # clothes set, tunic, second cloth, belt; colours as the eye sees them; h: height
 'mattan': dict(bust=True, drop=.012, neck=1.05, hairc=(.40, .37, .32), nape_hair=(.045, .075), nape_light=1.2, turban=(.52, .46, .37), beard=dict(core=True, tint=(.64, .595, .52), length=(.016, .042, .095), n=520, nr=8, lip=.0085, width=(.007, .014)), plain=True, end=False, set='mattan', fur='C', nape='cloth', tail=True, split=(.27, 'dark'), T=(.44, .39, .33), C=(.235, .195, .160), belt=(.60, .50, .37), h=1.66, pleat=.8, rough=dict(C=1.)),
 'shimon': dict(bust=True, plain=True, mane=dict(style='back', tied=True, n=230, length=(.15, .23), width=(.012, .022), lift=(.002, .010), wave=.004, nr=9, tips=1.), beard=dict(length=(.012, .022, .038), n=380, nr=5), set='shimon', own=True, knot=True, fur='C', split=(.40, 'light'), T=(.47, .355, .235), C=(.50, .44, .36), belt=(.33, .25, .17), h=1.81, pleat=1.3),
 'joseph': dict(drop=.022, back=.006, neck=1.10, nape_hair=(.055, .095), beard=dict(length=(.006, .010, .014), n=420, nr=4), bust=True, turban=(.50, .445, .355), own=True, headpic=True, plain=True, set='joseph', end=True, folds=1.7, T=(.60, .53, .42), clavi=((.29, .17, .11), .085, .012), C=(.30, .185, .12), stripe=('C', (.60, .53, .42), [(.05, .010), (.085, .004), (.105, .004)]), belt=(.40, .32, .23), h=1.75),
 'mary': dict(bust=True, gentle=True, close=True, veil=(.385, .425, .465), part=True, own=True, plain=True, set='mary', end=True, folds=1.7, T=(.60, .52, .43), S=(.335, .372, .412), belt=(.42, .35, .26), h=1.62, pleat=1.15, hood=True),
 'angel': dict(set='joseph', end=True, ground=True, T=(.84, .80, .72), C=(.88, .85, .78), belt=None, own=True, plain=True, mottle=.2, h=1.9, bare=True, hair=True, bust=True, hairc=(.150, .118, .092), mane=dict(style='part', back=True, n=380, length=(.25, .42), width=(.012, .024), wave=.012, lift=(.002, .012), nr=13, tips=1.15, light=1.2), folds=1.35, pleat=.8),
 'elizabeth': dict(bust=True, veil=(.50, .455, .375), part=True, own=True, plain=True, set='elder', end=True, folds=1.7, T=(.45, .425, .36), S=(.36, .25, .21), stripe=('S', (.56, .49, .39), [(.03, .010), (.052, .004)]), belt=None, h=1.54, pleat=1.4, hood=True),
 'zechariah': dict(bust=True, drop=.018, back=.005, neck=1.08, hairc=(.45, .42, .37), nape_hair=(.045, .075), nape_light=1.2, turban=(.46, .42, .34), beard=dict(core=True, tint=(.70, .655, .58), length=(.016, .055, .135), n=560, nr=9, lip=.0085, width=(.007, .015)), own=True, plain=True, set='levite', folds=1.6, T=(.66, .62, .54), S=(.13, .15, .225), stripe=('S', (.55, .50, .41), [(.03, .006), (.055, .012), (.08, .006)]), belt=(.45, .38, .28), h=1.7, pleat=.75),
 'tirzah': dict(bust=True, veil=(.36, .125, .125), part=True, own=True, plain=True, set='stout', end=True, folds=1.6, hood=True, T=(.45, .35, .215), S=(.40, .225, .18), belt=(.35, .25, .17), h=1.55, pleat=.7),
 'herod': dict(bust=True, mane=dict(style='short', n=260, length=(.14, .24), width=(.013, .024), lift=(.002, .009), wave=.008, nr=10, tips=1.05), beard=dict(length=(.010, .019, .030), n=400, nr=5), loose=None, own=True, plain=True, set='king', folds=1.6, T=(.60, .53, .42), clavi=((.42, .08, .07), .085, .020), C=(.17, .05, .175), stripe=('C', (.66, .49, .17), [(.02, .008), (.045, .003)]), belt=(.20, .06, .05), sash=True, hair=True, pin=(.70, .52, .18), diadem=True, h=1.73, pleat=1.2),
 'ardavan': dict(bust=True, drop=.007, back=.003, neck=1.08, hairc=(.47, .44, .39), nape_hair=(.060, .100), nape_light=1.25, cap=dict(colour=(.56, .50, .40), brim=.012, tall=1.25, tip=.008), figure=dict(S=(.012, .080, (.42, .10, .08)), T=(.62, .46, .18)), beard=dict(core=True, tint=(.70, .67, .62), length=(.014, .046, .120), n=620, nr=9, lip=.0085, width=(.007, .014)), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.155, .20, .32), clavi=((.62, .46, .18), .075, .013), S=(.60, .53, .41), stripe=('S', (.16, .20, .33), [(.03, .012), (.055, .004), (.07, .004)]), belt=(.60, .44, .18), sash=True, h=1.74, pleat=.9),
 'mihran': dict(bust=True, scalp=.006, drop=.004, neck=1.05, figure=dict(S=(.012, .080, (.62, .47, .20)), T=(.64, .48, .20)), mane=dict(style='short', n=760, length=(.045, .10), width=(.011, .019), lift=(.003, .020), wave=.026, nr=7, tips=1.15), beard=dict(length=(.012, .024, .040), n=400, nr=6), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.40, .125, .095), clavi=((.64, .48, .20), .085, .014), S=(.50, .335, .125), stripe=('S', (.33, .09, .08), [(.03, .010), (.052, .005), (.07, .005)]), belt=(.22, .13, .09), sash=True, h=1.70, pleat=1.1),
 'priest': dict(bust=True, drop=.018, back=.005, neck=1.08, hairc=(.34, .31, .27), nape_hair=(.045, .075), nape_light=1.1, turban=(.80, .78, .73), beard=dict(core=True, tint=(.80, .76, .69), length=(.016, .050, .115), n=540, nr=8, lip=.0085, width=(.007, .015)), own=True, plain=True, set='levite', folds=1.5, T=(.76, .73, .66), S=(.70, .66, .58), stripe=('S', (.20, .25, .42), [(.03, .006), (.045, .006)]), belt=(.38, .16, .20), sash=True, h=1.72, pleat=1.25),
 'man_a': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(length=(.008, .015, .024), n=420, nr=4), bust=True, turban=(.50, .44, .34), own=True, plain=True, set='joseph', end=True, folds=1.6, T=(.50, .44, .35), C=(.215, .15, .105), stripe=('C', (.40, .31, .22), [(.03, .006), (.05, .006), (.07, .006)]), belt=(.40, .32, .23), h=1.71, pleat=1.25),
 'woman_a': dict(bust=True, veil=(.52, .465, .385), part=True, own=True, plain=True, set='mary', end=True, folds=1.6, hood=True, T=(.29, .175, .135), S=(.52, .465, .385), belt=(.42, .35, .26), h=1.60, pleat=.95),
 'man_b': dict(bust=True, under=.5, mane=dict(style='short', n=520, length=(.022, .045), width=(.010, .017), lift=(.003, .016), wave=.020, nr=5, tips=1.1), beard=dict(length=(.006, .009, .012), n=380, nr=4), own=True, plain=True, set='joseph', end=True, folds=1.5, hair=True, T=(.56, .49, .39), C=(.27, .26, .245), belt=(.42, .34, .25), h=1.76, pleat=.85),
 'woman_b': dict(bust=True, veil=(.105, .10, .10), part=True, own=True, plain=True, set='elder', end=True, folds=1.6, hood=True, T=(.21, .235, .27), S=(.105, .10, .10), belt=None, h=1.50),
 'traveller_a': dict(beard=dict(length=(.007, .011, .017), n=420, nr=4), bust=True, cap=dict(colour=(.44, .30, .13), tip=.045, brim=.010), own=True, plain=True, set='joseph', end=True, folds=1.7, T=(.47, .315, .13), clavi=((.23, .13, .08), .085, .010), C=(.43, .375, .29), stripe=('C', (.38, .15, .09), [(.03, .010), (.06, .005)]), belt=(.22, .15, .10), h=1.77, pleat=1.1),
 'traveller_b': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(length=(.010, .020, .034), n=400, nr=5), bust=True, turban=(.10, .105, .12), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.30, .255, .18), S=(.185, .20, .125), stripe=('S', (.40, .34, .22), [(.03, .005), (.045, .005)]), belt=(.30, .21, .14), h=1.70),
 'jesus': dict(bust=True, scalp=.0005, under=.62, mane=dict(style='part', back=True, n=420, seam=120, over=.008, high=.012, length=(.19, .30), width=(.011, .022), wave=.030, lift=(.001, .008), nr=13, tips=1.25, light=1.3), hairc=(.185, .146, .115), beard=dict(length=(.010, .018, .028), n=420, nr=5), own=True, plain=True, set='joseph', end=True, folds=1.6, hair=True, T=(.70, .635, .52), C=(.43, .345, .25), stripe=('C', (.30, .22, .15), [(.03, .006), (.045, .004)]), belt=(.46, .37, .26), h=1.75, pleat=1.05),
 'nahum': dict(bust=True, under=.5, scalp=.003, mane=dict(style='short', n=880, length=(.020, .040), width=(.013, .021), lift=(.002, .010), wave=.012, nr=3, tips=1.05), beard=dict(length=(.007, .012, .017), n=420, nr=4), own=True, plain=True, set='levite', folds=1.7, hair=True, T=(.52, .46, .36), S=(.30, .33, .33), belt=(.33, .26, .18), h=1.80, pleat=.9),
 'joel': dict(bust=True, under=.5, least=.86, scalp=.005, mane=dict(style='short', n=720, length=(.030, .070), width=(.014, .022), lift=(.003, .020), wave=.026, nr=6, tips=1.15), beard=dict(length=(.010, .018, .028), n=400, nr=5), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.545, .40, .215), S=(.32, .235, .15), belt=(.25, .17, .11), h=1.64, pleat=.9),
 'perez': dict(drop=.018, back=.005, neck=1.08, hairc=(.24, .22, .19), nape_hair=(.045, .080), beard=dict(length=(.009, .017, .030), n=420, nr=5), bust=True, turban=(.225, .285, .335), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.43, .405, .35), S=(.20, .245, .285), stripe=('S', (.44, .42, .36), [(.03, .006), (.05, .004)]), belt=(.30, .22, .15), h=1.71, pleat=1.2),
 'reuben': dict(bust=True, least=.86, mane=dict(style='back', tied=True, n=230, length=(.15, .23), width=(.012, .022), lift=(.002, .010), wave=.004, nr=9, tips=1.), beard=dict(length=(.014, .026, .046), n=420, nr=6), own=True, plain=True, set='stout', end=True, folds=1.6, T=(.36, .29, .20), S=(.23, .15, .11), belt=(.18, .12, .08), h=1.85, pleat=1.1),
 'scribe_a': dict(bust=True, drop=.018, back=.005, neck=1.08, hairc=(.38, .36, .32), nape_hair=(.045, .075), nape_light=1.1, turban=(.66, .62, .54), beard=dict(length=(.016, .050, .110), n=320, nr=8, lip=.0085, width=(.011, .020)), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.61, .565, .48), S=(.125, .135, .20), stripe=('S', (.58, .54, .46), [(.03, .010), (.052, .010), (.075, .004)]), belt=(.24, .15, .12), sash=True, h=1.71, pleat=1.1),
 'scribe_b': dict(bust=True, drop=.018, back=.005, neck=1.08, hairc=(.45, .42, .37), nape_hair=(.045, .075), nape_light=1.2, turban=(.24, .17, .13), beard=dict(core=True, tint=(.70, .655, .58), length=(.016, .046, .100), n=560, nr=9, lip=.0085, width=(.007, .015)), own=True, plain=True, set='joseph', end=True, folds=1.6, T=(.55, .49, .395), C=(.34, .13, .10), stripe=('C', (.60, .50, .34), [(.03, .012), (.055, .004)]), belt=(.40, .32, .22), h=1.66, pleat=1.2),
 'gideon': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(length=(.007, .013, .022), n=420, nr=4), bust=True, turban=(.115, .165, .30), own=True, plain=True, set='mantle', end=True, folds=1.6, T=(.52, .465, .37), C=(.235, .160, .110), stripe=('C', (.36, .27, .18), [(.02, .008), (.04, .004)]), belt=(.38, .30, .21), h=1.74, pleat=1.15),
 'jezer': dict(bust=True, under=.5, scalp=.004, mane=dict(style='short', n=760, length=(.045, .095), width=(.011, .019), lift=(.003, .022), wave=.026, nr=7, tips=1.15), beard=dict(core=True, tint=(.20, .185, .17), length=(.016, .040, .085), n=560, nr=8, lip=.0085, width=(.007, .014)), hairc=(.15, .14, .13), own=True, plain=True, set='heavy', end=True, folds=1.6, hair=True, T=(.40, .115, .090), S=(.17, .135, .105), belt=(.42, .34, .24), h=1.86, pleat=.8),
 'zabad': dict(drop=.018, back=.005, neck=1.08, hairc=(.12, .10, .09), nape_hair=(.045, .080), beard=dict(length=(.007, .014, .026), n=420, nr=4), bust=True, turban=(.60, .55, .45), own=True, plain=True, set='stout', end=True, folds=1.6, T=(.50, .40, .27), S=(.29, .235, .165), stripe=('S', (.47, .41, .30), [(.03, .006), (.05, .004)]), belt=(.24, .16, .10), h=1.66, pleat=1.),
 'david': dict(bust=True, under=.5, scalp=.004, mane=dict(style='short', n=760, length=(.045, .095), width=(.011, .019), lift=(.003, .022), wave=.026, nr=7, tips=1.15, light=1.), strap=((.075, 1.40, 0), (-.175, .93, 0), .011), hairc=(.165, .095, .060), own=True, plain=True, set='youth', end=True, folds=1.6, hair=True, T=(.60, .53, .41), S=(.43, .315, .20), belt=(.27, .17, .10), h=1.63, pleat=1.1),
 'david_mail': dict(bust=True, helm=(.50, .355, .17), hairc=(.30, .165, .095), own=True, plain=True, set='mail', folds=1.2, T=(.60, .53, .41), mail=dict(colour=(.50, .355, .17), low=.43, size=.036), belt=(.22, .14, .08), h=1.63, pleat=1.),
 'imma': dict(bust=True, veil=(.50, .355, .125), part=True, own=True, plain=True, set='stout', end=True, folds=1.6, hood=True, T=(.44, .345, .245), S=(.32, .215, .145), belt=(.42, .35, .26), h=1.56, pleat=.9),
 'girl': dict(bust=True, under=.5, scalp=.004, size=1.10, hairc=(.13, .095, .075), mane=dict(style='part', back=True, n=380, length=(.15, .26), width=(.012, .024), wave=.022, lift=(.002, .014), nr=12, tips=1.15, light=1.1), own=True, plain=True, set='youth', end=True, folds=1.5, hair=True, T=(.56, .49, .385), S=(.40, .30, .20), belt=(.36, .27, .18), h=1.10, pleat=1.),
 'lad': dict(bust=True, under=.5, scalp=.004, size=1.06, mane=dict(style='short', n=760, length=(.035, .070), width=(.011, .019), lift=(.003, .018), wave=.024, nr=6, tips=1.15), own=True, plain=True, set='youth', end=True, folds=1.6, hair=True, T=(.52, .43, .32), S=(.30, .32, .30), belt=(.30, .21, .13), h=1.32, pleat=1.05),
 'baruch': dict(bust=True, drop=.018, back=.005, neck=1.08, hairc=(.62, .59, .54), nape_hair=(.045, .075), nape_light=1.2, turban=(.50, .475, .41), beard=dict(core=True, tint=(.80, .77, .71), length=(.014, .032, .070), n=520, nr=8, lip=.0085, width=(.007, .014)), own=True, plain=True, set='joseph', end=True, folds=1.7, T=(.47, .42, .34), C=(.265, .185, .125), stripe=('C', (.42, .32, .22), [(.03, .006), (.05, .004)]), belt=(.38, .30, .21), h=1.60, pleat=.95),
 'andrew': dict(bust=True, under=.5, scalp=.004, mane=dict(style='short', n=760, length=(.040, .080), width=(.012, .020), lift=(.003, .020), wave=.028, nr=7, tips=1.15), beard=dict(length=(.012, .024, .040), n=420, nr=6), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.185, .235, .335), S=(.36, .29, .21), belt=(.50, .41, .28), h=1.72, pleat=1.),
 'captain': dict(bust=True, under=.5, scalp=.004, hairc=(.17, .16, .155), mane=dict(style='short', n=820, length=(.026, .052), width=(.011, .018), lift=(.003, .016), wave=.030, nr=6, tips=1.1), beard=dict(core=True, tint=(.22, .21, .205), length=(.016, .038, .080), n=580, nr=8, lip=.0085, width=(.007, .014)), own=True, plain=True, set='king', folds=1.5, hair=True, T=(.175, .215, .315), C=(.215, .165, .125), belt=(.33, .21, .12), sash=True, pin=(.62, .45, .20), h=1.80, pleat=1.2),
 'mago': dict(bust=True, drop=.007, back=.003, neck=1.08, hairc=(.60, .58, .54), nape_hair=(.060, .100), nape_light=1.25, cap=dict(colour=(.47, .15, .11), brim=.010, tall=1.75, tip=.007), beard=dict(core=True, tint=(.78, .755, .71), length=(.012, .034, .080), n=560, nr=8, lip=.0085, width=(.007, .014)), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.56, .49, .385), S=(.40, .345, .27), stripe=('S', (.16, .30, .42), [(.03, .010), (.052, .004)]), belt=(.17, .33, .45), sash=True, h=1.65, pleat=.9),
 'paser': dict(bust=True, under=.5, scalp=.003, hairc=(.10, .085, .075), size=1.02, mane=dict(style='short', n=820, length=(.010, .020), width=(.012, .020), lift=(.001, .005), wave=.006, nr=3, tips=1.05), own=True, plain=True, set='youth', end=True, folds=1.6, hair=True, T=(.70, .66, .57), S=(.20, .36, .40), belt=(.46, .31, .15), h=1.52, pleat=1.05),
 'jonah': dict(drop=.018, back=.005, neck=1.08, hairc=(.13, .115, .10), nape_hair=(.045, .080), beard=dict(core=True, tint=(.145, .13, .115), length=(.014, .034, .062), n=560, nr=7, lip=.0085, width=(.007, .014)), bust=True, turban=(.345, .255, .175), own=True, headpic=True, plain=True, set='joseph', end=True, folds=1.7, T=(.45, .355, .245), C=(.285, .185, .120), stripe=('C', (.62, .53, .40), [(.03 + .092 * i, .009 if i % 2 else .017) for i in range(16)]), belt=(.36, .26, .17), h=1.74),
 'trader': dict(bust=True, veil=(.50, .095, .075), part=True, own=True, plain=True, set='stout', end=True, folds=1.6, hood=True, T=(.60, .47, .27), S=(.50, .095, .075), belt=(.16, .24, .36), h=1.60, pleat=1.),
 'philip': dict(bust=True, under=.5, scalp=.003, mane=dict(style='short', n=820, length=(.030, .060), width=(.012, .020), lift=(.002, .012), wave=.014, nr=5, tips=1.1), beard=dict(length=(.007, .013, .020), n=420, nr=4), own=True, plain=True, set='levite', folds=1.7, hair=True, T=(.52, .46, .365), S=(.27, .29, .165), belt=(.33, .25, .17), h=1.83, pleat=1.1),
 'saul': dict(bust=True, hairc=(.12, .11, .105), mane=dict(style='short', n=260, length=(.14, .24), width=(.013, .024), lift=(.002, .009), wave=.008, nr=10, tips=1.05), beard=dict(length=(.012, .026, .048), n=420, nr=6), own=True, plain=True, set='king', folds=1.6, T=(.62, .55, .43), clavi=((.40, .13, .07), .085, .018), C=(.36, .085, .065), stripe=('C', (.62, .47, .19), [(.02, .008), (.045, .003)]), belt=(.24, .14, .08), sash=True, hair=True, pin=(.70, .52, .18), diadem=True, h=1.93, pleat=1.2),
 'eliab': dict(bust=True, cap=dict(colour=(.30, .195, .115), brim=.010, tall=1.05, tip=.0), beard=dict(length=(.009, .017, .028), n=420, nr=5), own=True, plain=True, set='mantle', end=True, folds=1.6, T=(.42, .31, .19), C=(.20, .165, .125), stripe=('C', (.40, .30, .18), [(.02, .008), (.04, .004)]), belt=(.34, .24, .14), h=1.81, pleat=1.1),
 'goliath': dict(bust=True, size=.90, helm=(.56, .40, .19), own=True, plain=True, set='giant', folds=.9, T=(.30, .085, .055), mail=dict(colour=(.56, .40, .19), low=.72, size=.034), greaves=(.54, .385, .185), belt=(.20, .125, .07), h=2.9, pleat=1.),
 'dreamer': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(length=(.006, .009, .013), n=360, nr=4), bust=True, turban=(.150, .105, .080), own=True, plain=True, set='levite', end=True, folds=1.7, T=(.135, .115, .105), S=(.19, .125, .085), stripe=('S', (.42, .30, .17), [(.02, .008), (.05, .008), (.08, .008)]), belt=(.30, .10, .07), h=1.72),
 'friend': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(core=True, tint=(.075, .062, .055), length=(.016, .046, .100), n=560, nr=8, lip=.0085, width=(.007, .014)), bust=True, turban=(.27, .055, .055), own=True, plain=True, set='stout', end=True, folds=1.6, T=(.105, .110, .125), S=(.22, .20, .175), belt=(.36, .27, .16), sash=True, h=1.73, pleat=.85),
 'guard': dict(bust=True, helm=(.36, .27, .15), beard=dict(length=(.007, .011, .015), n=380, nr=4), own=True, plain=True, set='king', folds=1.5, T=(.235, .06, .06), C=(.30, .26, .20), belt=(.13, .085, .055), sash=True, pin=(.50, .36, .16), h=1.80, pleat=1.2),
 'rahab': dict(bust=True, veil=(.285, .070, .072), part=True, own=True, plain=True, set='stout', end=True, folds=1.6, hood=True, T=(.62, .55, .43), S=(.285, .070, .072), belt=(.45, .33, .18), h=1.63, pleat=1.),
 'jer_mother': dict(bust=True, veil=(.115, .135, .235), part=True, own=True, plain=True, set='elder', end=True, folds=1.6, hood=True, T=(.43, .345, .245), S=(.115, .135, .235), belt=None, h=1.52),
 'jer_father': dict(bust=True, drop=.018, back=.005, neck=1.08, nape_hair=(.045, .075), nape_light=1.2, turban=(.56, .44, .30), beard=dict(core=True, tint=(.78, .74, .67), length=(.012, .026, .048), n=520, nr=7, lip=.0085, width=(.007, .014)), hairc=(.62, .59, .54), own=True, plain=True, set='mantle', end=True, folds=1.6, T=(.50, .42, .31), C=(.27, .175, .115), stripe=('C', (.45, .33, .20), [(.02, .008), (.04, .004)]), belt=(.38, .29, .19), h=1.66, pleat=1.),
 'abdi': dict(bust=True, under=.5, scalp=.004, mane=dict(style='short', n=760, length=(.050, .105), width=(.011, .019), lift=(.003, .024), wave=.032, nr=8, tips=1.15), beard=dict(length=(.008, .015, .024), n=420, nr=4), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.52, .37, .19), S=(.24, .29, .22), belt=(.30, .20, .12), h=1.74, pleat=1.),
 'jer_spy': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(length=(.008, .015, .024), n=420, nr=4), bust=True, turban=(.52, .43, .28), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.46, .38, .27), S=(.25, .18, .125), stripe=('S', (.45, .36, .24), [(.03, .006), (.05, .004)]), belt=(.24, .16, .10), h=1.76, pleat=1.),
 'jer_spy2': dict(bust=True, under=.5, scalp=.004, mane=dict(style='short', n=820, length=(.030, .060), width=(.012, .020), lift=(.002, .014), wave=.016, nr=5, tips=1.1), beard=dict(length=(.005, .008, .011), n=360, nr=4), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.40, .32, .22), S=(.22, .24, .19), belt=(.27, .18, .11), h=1.72, pleat=1.),
 'jer_captain': dict(bust=True, under=.5, scalp=.003, hairc=(.24, .22, .20), mane=dict(style='short', n=820, length=(.012, .022), width=(.012, .020), lift=(.001, .006), wave=.006, nr=3, tips=1.05), beard=dict(core=True, tint=(.30, .28, .25), length=(.014, .030, .060), n=560, nr=8, lip=.0085, width=(.007, .014)), own=True, plain=True, set='king', folds=1.5, hair=True, T=(.33, .075, .075), C=(.27, .20, .13), belt=(.17, .11, .07), sash=True, pin=(.50, .36, .16), h=1.82, pleat=1.2),
 'elijah': dict(bust=True, under=.5, scalp=-.012, hairc=(.24, .22, .195), mane=dict(style='short', n=420, length=(.13, .23), width=(.012, .022), lift=(.002, .010), wave=.014, nr=10, tips=1.1), beard=dict(core=True, tint=(.44, .42, .39), length=(.011, .023, .040), n=560, nr=7, lip=.0085, width=(.007, .014)), own=True, plain=True, set='mantle', end=True, folds=1.6, hair=True, T=(.47, .405, .305), C=(.170, .118, .085), stripe=('C', (.25, .18, .125), [(.02, .010), (.045, .004)]), belt=(.23, .14, .08), h=1.76, pleat=1.05),
 'gaddi': dict(drop=.018, back=.005, neck=1.08, nape_hair=(.045, .080), beard=dict(length=(.006, .011, .016), n=400, nr=4), bust=True, turban=(.36, .115, .095), own=True, plain=True, set='stout', end=True, folds=1.6, T=(.48, .37, .245), S=(.36, .305, .22), stripe=('S', (.35, .13, .11), [(.03, .012), (.06, .005)]), belt=(.42, .34, .23), h=1.71, pleat=.95),
 'noa': dict(bust=True, under=.5, scalp=-.004, size=1.10, hairc=(.17, .115, .082), mane=dict(style='part', back=True, n=460, length=(.17, .29), width=(.012, .024), wave=.018, lift=(.002, .012), nr=12, tips=1.15, light=1.1), own=True, plain=True, set='youth', end=True, folds=1.5, hair=True, T=(.50, .43, .325), S=(.28, .345, .375), belt=(.45, .37, .26), h=1.12, pleat=1.),
 'ahab': dict(bust=True, under=.5, scalp=.003, hairc=(.115, .095, .085), mane=dict(style='short', n=820, length=(.034, .068), width=(.011, .018), lift=(.002, .012), wave=.028, nr=6, tips=1.1), beard=dict(length=(.012, .026, .046), n=440, nr=6), own=True, plain=True, set='king', folds=1.6, T=(.56, .48, .36), clavi=((.20, .045, .115), .085, .020), C=(.215, .050, .125), stripe=('C', (.66, .49, .17), [(.02, .010), (.045, .004)]), belt=(.55, .40, .15), sash=True, hair=True, pin=(.70, .52, .18), diadem=True, h=1.75, pleat=1.2),
 # Shushan (Esther 4-8): crowns and hats are put on by the story (src/world/esther/props.ts)
 'esther': dict(bust=True, gentle=True, close=True, veil=(.84, .78, .64), part=True, own=True, plain=True, set='mary', end=True, folds=1.7, T=(.40, .055, .085), clavi=((.70, .52, .18), .080, .014), S=(.84, .78, .64), stripe=('S', (.62, .44, .15), [(.018, .008), (.040, .003)]), belt=(.62, .45, .16), h=1.64, pleat=1.15, hood=True),
 'mordecai': dict(bust=True, under=.5, scalp=.002, hairc=(.62, .60, .56), mane=dict(style='short', n=760, length=(.034, .070), width=(.011, .019), lift=(.002, .014), wave=.022, nr=6, tips=1.1), beard=dict(core=True, tint=(.78, .765, .73), length=(.018, .050, .110), n=560, nr=8, lip=.0085, width=(.007, .015)), own=True, plain=True, hair=True, h=1.70, set='mantle', end=True, folds=1.6, T=(.185, .150, .118), C=(.125, .098, .078), belt=(.24, .18, .12), pleat=1.),
 'mordecai_royal': dict(bust=True, under=.5, scalp=.002, hairc=(.62, .60, .56), mane=dict(style='short', n=760, length=(.034, .070), width=(.011, .019), lift=(.002, .014), wave=.022, nr=6, tips=1.1), beard=dict(core=True, tint=(.78, .765, .73), length=(.018, .050, .110), n=560, nr=8, lip=.0085, width=(.007, .015)), own=True, plain=True, hair=True, h=1.70, set='king', folds=1.5, T=(.13, .27, .60), clavi=((.82, .80, .74), .085, .022), C=(.30, .07, .34), stripe=('C', (.82, .80, .74), [(.02, .012), (.050, .004)]), belt=(.80, .77, .70), sash=True, pin=(.70, .52, .18), pleat=1.2),
 'ahasuerus': dict(bust=True, under=.5, scalp=.004, hairc=(.095, .085, .08), mane=dict(style='short', n=820, length=(.050, .100), width=(.011, .019), lift=(.003, .020), wave=.034, nr=8, tips=1.1), beard=dict(core=True, tint=(.105, .095, .09), length=(.020, .055, .120), n=620, nr=9, lip=.0085, width=(.007, .015)), own=True, plain=True, set='king', folds=1.5, hair=True, T=(.33, .055, .27), clavi=((.70, .52, .18), .085, .024), C=(.215, .050, .235), stripe=('C', (.70, .52, .18), [(.02, .012), (.048, .004), (.062, .003)]), belt=(.66, .48, .16), sash=True, pin=(.70, .52, .18), h=1.80, pleat=1.2),
 'haman': dict(bust=True, under=.5, scalp=.003, hairc=(.085, .07, .06), mane=dict(style='short', n=820, length=(.022, .045), width=(.011, .018), lift=(.002, .010), wave=.020, nr=5, tips=1.1), beard=dict(core=True, tint=(.095, .075, .065), length=(.010, .024, .046), n=560, nr=7, lip=.0085, width=(.007, .014)), own=True, plain=True, set='king', folds=1.5, hair=True, T=(.80, .47, .085), clavi=((.42, .10, .05), .085, .016), C=(.64, .33, .055), stripe=('C', (.40, .08, .05), [(.02, .010), (.045, .004)]), belt=(.38, .09, .06), sash=True, pin=(.70, .52, .18), h=1.77, pleat=1.2),
 'harbonah': dict(bust=True, under=.5, scalp=.002, hairc=(.60, .58, .54), hair=True, mane=dict(style='short', n=700, length=(.018, .034), width=(.010, .016), lift=(.001, .006), wave=.012, nr=5, tips=1.1), own=True, plain=True, set='levite', end=True, folds=1.6, T=(.74, .70, .60), S=(.17, .33, .42), stripe=('S', (.72, .68, .56), [(.03, .010), (.052, .004)]), belt=(.20, .34, .42), sash=True, h=1.70, pleat=1.1),
 'kashaya': dict(bust=True, gentle=True, close=True, veil=(.62, .50, .30), part=True, own=True, plain=True, set='mary', end=True, folds=1.7, T=(.11, .36, .27), S=(.62, .50, .30), belt=(.60, .48, .28), h=1.50, pleat=1.1, hood=True),
 'susa_guard': dict(bust=True, under=.5, scalp=.003, hairc=(.10, .085, .075), mane=dict(style='short', n=820, length=(.030, .060), width=(.011, .018), lift=(.003, .014), wave=.032, nr=6, tips=1.1), beard=dict(core=True, tint=(.11, .09, .08), length=(.012, .026, .050), n=560, nr=7, lip=.0085, width=(.007, .014)), own=True, plain=True, set='king', folds=1.5, hair=True, T=(.76, .60, .30), clavi=((.12, .28, .42), .085, .022), C=(.13, .30, .36), stripe=('C', (.74, .55, .20), [(.02, .012), (.048, .005)]), belt=(.30, .17, .09), sash=True, pin=(.70, .52, .18), h=1.80, pleat=1.1),
 # Jerusalem, the first day of the week (Luke 23-24)
 'magdalene': dict(bust=True, gentle=True, close=True, veil=(.345, .062, .072), part=True, own=True, plain=True, set='mary', end=True, folds=1.7, T=(.235, .165, .115), S=(.345, .062, .072), belt=(.33, .25, .16), h=1.62, pleat=1.1, hood=True),
 'maryj': dict(bust=True, gentle=True, close=True, veil=(.66, .61, .50), part=True, own=True, plain=True, set='elder', end=True, folds=1.6, hood=True, T=(.33, .285, .235), S=(.255, .225, .20), belt=None, h=1.53),
 'arimathea': dict(bust=True, under=1.15, scalp=.002, hairc=(.60, .58, .54), hair=True, mane=dict(style='short', n=760, length=(.040, .080), width=(.011, .019), lift=(.002, .014), wave=.022, nr=7, tips=1.1), beard=dict(core=True, tint=(.78, .75, .70), length=(.014, .036, .074), n=560, nr=8, lip=.0085, width=(.007, .015)), own=True, plain=True, set='mantle', end=True, folds=1.6, T=(.60, .54, .43), C=(.085, .075, .085), stripe=('C', (.36, .055, .065), [(.045, .034)]), belt=(.30, .09, .08), h=1.73, pleat=1.),
 'follower': dict(bust=True, under=.5, scalp=.002, hairc=(.095, .082, .075), mane=dict(style='short', n=820, length=(.014, .028), width=(.011, .018), lift=(.001, .007), wave=.012, nr=4, tips=1.05), beard=dict(length=(.008, .017, .028), n=440, nr=5), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.40, .35, .27), S=(.105, .135, .275), belt=(.27, .18, .11), h=1.74, pleat=1.),
 'peter': dict(bust=True, under=.5, scalp=-.012, hairc=(.20, .185, .17), mane=dict(style='short', n=640, length=(.034, .066), width=(.011, .018), lift=(.003, .018), wave=.040, nr=7, tips=1.12), beard=dict(core=True, tint=(.25, .235, .22), length=(.012, .028, .052), n=560, nr=8, lip=.0085, width=(.007, .014)), own=True, plain=True, set='stout', end=True, folds=1.5, hair=True, T=(.40, .155, .075), S=(.27, .20, .14), belt=(.24, .16, .10), h=1.80, pleat=1.1),
 'shining_a': dict(bust=True, under=.5, scalp=.004, hairc=(.115, .088, .072), mane=dict(style='short', n=820, length=(.055, .110), width=(.011, .019), lift=(.002, .012), wave=.028, nr=8, tips=1.1), beard=dict(length=(.007, .013, .020), n=420, nr=4), own=True, plain=True, set='mantle', end=True, folds=1.6, hair=True, T=(.84, .80, .72), C=(.88, .85, .78), belt=None, h=1.88, pleat=1.1),
 'shining_b': dict(bust=True, under=.5, scalp=.004, hairc=(.105, .080, .068), mane=dict(style='short', n=820, length=(.040, .080), width=(.011, .018), lift=(.004, .020), wave=.044, nr=8, tips=1.1), own=True, plain=True, set='stout', end=True, folds=1.6, hair=True, T=(.84, .80, .72), S=(.88, .85, .78), belt=None, h=1.86, pleat=1.1),
}
np.seterr(invalid="ignore"); _seg = None


def segment(img):
    """0 behind, 1 hair, 2 body skin, 3 face skin, 4 clothes, 5 other."""
    global _seg
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    if _seg is None: _seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(f'{head.TOOLS}/selfie_multiclass_256x256.tflite'), output_confidence_masks=True, output_category_mask=False))
    r = _seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img))); return np.stack([np.squeeze(m.numpy_view()) for m in r.confidence_masks], -1)


def flatten(img, k=.8):
    """Takes the photographer's light out of a portrait: inside each stuff (skin, beard, hair, each cloth) slow changes of brightness go, so only our fire and moon light the person."""
    a = np.array(img.convert('RGB')).astype(np.float32) / 255; H, W = a.shape[:2]; P = head.landmarks(img); fh = P[152, 1] - P[10, 1]; C = cv2.resize(segment((a * 255).astype(np.uint8)), (W, H)).argmax(-1); f = 160 / fh if fh > 160 else 1.; sz = (int(W * f), int(H * f)); q = cv2.resize(a, sz, interpolation=cv2.INTER_AREA); c = cv2.resize(C.astype(np.uint8), sz, interpolation=cv2.INTER_NEAREST); L = q.mean(-1) + .004; ch = np.dstack([gaussian_filter(q[..., 0] / (3 * L), 2), gaussian_filter(q[..., 2] / (3 * L), 2)]); lab = np.zeros(c.shape, int)
    for j in range(1, 6):
        m = c == j
        if m.sum() < 400: continue
        X = np.dstack([ch * 6, np.log(gaussian_filter(L, 3)) * .35])[m].astype(np.float32); _, l, cen = cv2.kmeans(X, 2, None, (3, 30, .001), 3, cv2.KMEANS_PP_CENTERS); l = l.ravel(); apart = np.abs(cen[0] - cen[1]).sum() > .55; lab[m] = j * 2 + (l if apart else 0)
    g = np.ones(c.shape, np.float32); sg = fh * f * .26
    for j in np.unique(lab):
        if j == 0: continue
        w = (lab == j).astype(np.float32); lg = np.log(L); low = gaussian_filter(lg * w, sg) / (gaussian_filter(w, sg) + 1e-4); m = w > 0; g[m] = np.exp(np.clip((np.median(lg[m]) - low[m]) * (k if j > 7 or j < 6 else .6), *((-.4, .5) if j > 7 or j < 6 else (-.12, .22))))
    g = gaussian_filter(g, 1.6); g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR); return even(np.clip(a * g[..., None], 0, 1), C, P, fh)


SKIN = np.array([1.30, .95, .69])                                    # the hue of skin that a fire can warm: red over green over blue, for one of brightness
def even(a, C, P, fh, k=.62, warm=.55):
    """The studio's small shadows and shine (beside the nose, under the cheekbones, on the forehead) go from the skin, half and more of them, and its hue moves to one warm base. Beard, brows, eyes and lips keep theirs."""
    H, W = a.shape[:2]; f = min(1., 220 / fh); sz = (int(W * f), int(H * f)); q = cv2.resize(a.astype(np.float32), sz, interpolation=cv2.INTER_AREA); c = cv2.resize(C.astype(np.uint8), sz, interpolation=cv2.INTER_NEAREST); L = q.mean(-1) + .004; b = fh * f; p2 = P[:, :2] * f
    sat = (q[..., 0] - q[..., 2]) / L; face = (c == 3) | (c == 2); med = np.median(L[face]); bg = gaussian_filter(L, b * .012); w = (face & (bg > med * .58) & (sat > .12)).astype(np.float32); out = np.zeros(sz[::-1], np.uint8)
    for ids, gr in (((33, 160, 158, 133, 153, 144), 1.35), ((263, 387, 385, 362, 380, 373), 1.35), ((61, 40, 37, 0, 267, 270, 291, 321, 314, 17, 84, 91), 1.12), ((70, 63, 105, 66, 107, 55, 65, 52, 53, 46), 1.15), ((300, 293, 334, 296, 336, 285, 295, 282, 283, 276), 1.15)): o = p2[list(ids)]; m = o.mean(0); cv2.fillPoly(out, [cv2.convexHull(((o - m) * gr + m).astype(np.int32))], 1)
    w = w * (out == 0); w = np.where(cv2.erode(w, np.ones((3, 3))) > 0, 1., 0.).astype(np.float32); lg = np.log(L); n = lambda sg: gaussian_filter(lg * w, sg) / (gaussian_filter(w, sg) + 1e-3); mid = np.median(lg[w > 0]); low = n(b * .055); g = np.exp(np.clip((mid - low) * k, -.45, .55)); soft = gaussian_filter(w, b * .010)
    m = q[w > 0].mean(0); t = SKIN * m.mean() / SKIN.mean(); hue = 1 + (t / m - 1) * warm; print('   skin', np.round(m / m.mean(), 2), 'shading', round(float(np.std(low[w > 0])), 3)); r = 1 + soft[..., None] * (g[..., None] * hue - 1); r = cv2.resize(r.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); return Image.fromarray((np.clip(a * r, 0, 1) * 255 + .5).astype(np.uint8))


_flat = {}
def shot(path):
    if path not in _flat: _flat[path] = flatten(Image.open(path))
    return _flat[path]


def head_of(portrait, L, look):
    """The head, its hair, beard and wrappings as one surface, blown up from the outline in the portrait. Returns V, F, colours, landmarks M, cloth flags."""
    im = np.array(portrait.convert('RGB')); H, W = im.shape[:2]; P = head.landmarks(portrait); fh = P[152, 1] - P[10, 1]; s = .176 * (look['h'] / 1.72) ** .6 / fh                       # metres a pixel
    x0, x1 = int(max(0, P[4, 0] - fh * 1.5)), int(min(W, P[4, 0] + fh * 1.5)); y0, y1 = int(max(0, P[10, 1] - fh * 1.15)), int(min(H, P[152, 1] + fh * 1.3)); crop = im[y0:y1, x0:x1]
    C = segment(crop); C = cv2.resize(C, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_LINEAR); fg = 1 - C[..., 0]; gm = np.where(fg > .92, 1, np.where(fg > .5, 3, np.where(fg > .06, 2, 0))).astype(np.uint8); g = gm.copy()
    try: cv2.grabCut(crop[..., ::-1].copy(), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK); fg = gaussian_filter(((g == 1) | (g == 3)).astype(float), 1.2)
    except cv2.error: pass
    cat = C.argmax(-1); chin, brow = P[152, 1] - y0, P[9, 1] - y0; yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]; cx = P[4, 0] - x0; lum = crop.mean(-1)
    if look.get('fur') and look.get('split'): furry = gaussian_filter(lum / 255., 2.5) < look['split'][0]; furry = furry if look['split'][1] == 'dark' else ~furry; cat = np.where((yy > chin) & furry & (cat == 3) & (np.abs(xx - cx) > fh * .3), 4, cat)
    # under the chin keep only hair and beard (and a hood); the neck and shoulders have their own shape
    hair = gaussian_filter(((cat == 1) | (cat == 5) | ((cat == 3) & (np.abs(xx - cx) < (P[454, 0] - P[234, 0]) / 2 * np.clip(1.24 - .62 * (yy - chin) / fh, .3, 1.24)))).astype(float), 1.5); locks = gaussian_filter((cat == 1).astype(float), 1.) > .45; hw = (P[454, 0] - P[234, 0]) / 2
    if look.get('hood'): low = chin + fh * .42; keep = np.where(yy < chin - fh * .1, 1, np.clip(1.25 - np.abs(xx - cx) / (hw * (1.55 + .35 * (yy - chin) / fh)), 0, .2) * 5) * (yy < low)
    else:
        low = chin + fh * .95; bw = hw * np.clip(1.24 - .55 * (yy - chin) / fh, .3, 1.24); keep = np.where(yy < chin - fh * .12, 1, np.clip(hair * 2.4 * (np.abs(xx - cx) < bw * (1.5 if look.get('long_hair') else 1)), 0, 1)) * (yy < low)
        side = np.abs(xx - cx) > hw * 1.32; keep = np.where((yy > brow + fh * .28) & (np.abs(xx - cx) > hw * 1.16) & (cat != 1), 0, keep); keep = np.where((yy > chin - fh * .55) & side & (cat == 4) & (yy > brow), 0, keep); keep = np.where(locks & (np.abs(xx - cx) < hw * 1.7) & (yy < chin + fh * (.35 if not look.get('long_hair') else .9)), 1, keep)
        if look.get('bound'): keep = np.where((yy > chin + fh * .015) | ((yy > brow - fh * .25) & (np.abs(xx - cx) > hw * (1.42 - .38 * sm(brow - fh * .25, brow + fh * .35, yy) - .12 * sm(brow + fh * .4, chin, yy)))), 0, keep)
        if look.get('tail'): tl = (cat == 4) & (lum / 255. > look['split'][0]) & (xx < cx - hw * .95) & (xx > cx - hw * (1.45 + .3 * np.clip((yy - chin) / fh, 0, 1))) & (yy < chin + fh * .8) & (yy > brow); keep = np.where(tl, 1, keep)        # cloth on the shoulders is not head
    m = (fg * keep > .5).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == lab[int(P[4, 1] - y0), int(cx)]).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    # a working grid about 3 mm apart
    st = max(1., .0030 / s); gw, gh = int(crop.shape[1] / st), int(crop.shape[0] / st); M8 = cv2.resize(gaussian_filter(m.astype(np.float32), st * .5), (gw, gh), interpolation=cv2.INTER_AREA) > .5; M8 = cv2.morphologyEx(M8.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool); d = s * st
    gx = (np.arange(gw) + .5) * st + x0; gy = (np.arange(gh) + .5) * st + y0; GX, GY = np.meshgrid(gx, gy); eye = (P[33] + P[263]) / 2; ey = L['eyey']; X, Y = (GX - P[4, 0]) * s, ey - (GY - eye[1]) * s
    F0, ov = head.topology(); zf = LinearNDInterpolator(P[:468, :2], -P[:468, 2] * s)(np.c_[GX.ravel(), GY.ravel()]).reshape(gh, gw); ovp = P[[o for o, _ in ov], 2]; zs = -np.percentile(-ovp * -1, 50) * s if False else float(np.median(-P[[234, 454, 127, 356], 2]) * s) - .022     # the outline of the head lies a little behind the cheekbones
    face = np.isfinite(zf) & M8; face = cv2.erode(face.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); idx = -np.ones((gh, gw), int); free = M8 & ~face; idx[free] = np.arange(free.sum())
    def inflate(free, idx, fixed, val, src):
        n = free.sum(); r, c = np.nonzero(free); A = sp.lil_matrix((n, n)); b = np.full(n, src * d * d, float) if np.isscalar(src) else src[free] * d * d; k = idx[r, c]; dg = np.full(n, 4.); rows, cols = [], []
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = np.clip(r + dy, 0, gh - 1), np.clip(c + dx, 0, gw - 1); f = free[rr, cc]; rows.append(k[f]); cols.append(idx[rr[f], cc[f]]); fx = fixed[rr, cc] & ~f; b[k[fx]] += val[rr[fx], cc[fx]]
        A = sp.csr_matrix((np.full(sum(map(len, rows)), -1.), (np.concatenate(rows), np.concatenate(cols))), (n, n)) + sp.diags(dg); u = np.zeros((gh, gw)); u[free] = spsolve(A.tocsc(), b); return u
    zF = np.where(face, np.maximum(zf - zs, .004), 0); u = inflate(free, idx, face, zF ** 2, 4.2); u[face] = zF[face] ** 2; zfront = np.sqrt(np.maximum(u, 0))
    small = cv2.resize(crop.astype(np.float32) / 255, (gw, gh), interpolation=cv2.INTER_AREA); l = gaussian_filter(small.mean(-1), .8); det = gaussian_filter(l, .7) - gaussian_filter(l, 4); zfront = zfront + np.where(free, np.clip(det, -.12, .12) * (.03 if fh < 200 else .02) * np.clip(zfront / .03, 0, 1), 0)
    i2 = -np.ones((gh, gw), int); below = GY > P[152, 1] - fh * .15; i2[M8] = np.arange(M8.sum()); srcb = np.where(below & (not look.get('hood')), 3.0 if False else 1.6, 5.2); ub = inflate(M8, i2, np.zeros_like(M8), u, srcb); zback = np.sqrt(np.maximum(ub, 0)); zback = np.where(below & (not look.get('hood')), np.minimum(zback, .05), zback * .95)
    # colours: the picture in front; behind, the wrapping or hair carried round
    pic = im.astype(np.float32) / 255; col = np.stack([map_coordinates(pic[..., k], [GY, GX], order=1) for k in range(3)], -1); top = np.nonzero(M8.any(1))[0][0]; br = int((P[10, 1] - y0) / st); band = max(4, br - top); rowsrc = np.arange(gh); q = (rowsrc - top) % (2 * band); rowsrc = np.clip(top + np.where(q < band, q, 2 * band - 1 - q), top + 2, br - 1); X8 = np.arange(gw)
    back = np.zeros_like(col); cen = np.array([np.nonzero(M8[r])[0].mean() if M8[r].any() else gw / 2 for r in range(gh)]); wid = np.array([max(3, M8[r].sum() / 2) for r in range(gh)])
    for r in range(gh): rs = rowsrc[r]; t = (X8 - cen[r]) / wid[r]; back[r] = col[rs, np.clip((cen[rs] + t * wid[rs] * .86).astype(int), 0, gw - 1)]
    edge = cv2.distanceTransform(M8.astype(np.uint8), cv2.DIST_L2, 5); inner = cv2.erode(M8.astype(np.uint8), np.ones((5, 5), np.uint8)); dt, lb = cv2.distanceTransformWithLabels(1 - inner, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(inner); mp_ = np.zeros(lb.max() + 1, int); mp_[lb[ys, xs]] = np.arange(len(ys)); col = np.where((inner == 0)[..., None], col[ys[mp_[lb]], xs[mp_[lb]]], col)      # no wall colour at the outline
    k = i2; nV = M8.sum(); Vf = np.c_[X[M8], Y[M8], zs + zfront[M8]]; Vb = np.c_[X[M8], Y[M8], zs - zback[M8]]; F = []
    a, b, c_, d_ = k[:-1, :-1], k[:-1, 1:], k[1:, :-1], k[1:, 1:]; full = (a >= 0) & (b >= 0) & (c_ >= 0) & (d_ >= 0); F += [np.c_[a[full], c_[full], b[full]], np.c_[b[full], c_[full], d_[full]]]; F = np.vstack(F); e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); de = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); un, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True); bd = de[cnt[inv.ravel()] == 1]
    rimF = np.vstack([np.c_[bd[:, 1], bd[:, 0], bd[:, 0] + nV], np.c_[bd[:, 1], bd[:, 0] + nV, bd[:, 1] + nV]]); V = np.vstack([Vf, Vb]); Fa = np.vstack([F, F[:, ::-1] + nV, rimF]); col2 = np.vstack([col[M8], back[M8]]); m3 = trimesh.Trimesh(V, Fa, process=False)
    # the outline runs through the soft edge of the mask, not along the grid
    Bf = gaussian_filter(cv2.resize(gaussian_filter(m.astype(np.float32), st * .5), (gw, gh), interpolation=cv2.INTER_AREA), 1.1); gyy, gxx = np.gradient(Bf); g2 = gxx ** 2 + gyy ** 2 + 1e-5; stp = np.clip((.5 - Bf) / g2, -8, 8); on = np.zeros(nV, bool); on[np.unique(bd)] = True; mvx, mvy = np.clip(stp * gxx, -1., 1.)[M8], np.clip(stp * gyy, -1., 1.)[M8]
    for o_ in (0, nV): V[o_:o_ + nV, 0] += np.where(on, mvx * d, 0); V[o_:o_ + nV, 1] -= np.where(on, mvy * d, 0)
    # one light smoothing where front meets back
    z = V.copy(); A = m3.edges_unique; deg = np.bincount(A.ravel(), minlength=len(V)); rim = np.r_[edge[M8] < 2.6, edge[M8] < 2.6]
    for _ in range(14): acc = np.zeros_like(V); np.add.at(acc, A[:, 0], z[A[:, 1]]); np.add.at(acc, A[:, 1], z[A[:, 0]]); z = np.where(rim[:, None], z * .4 + acc / np.maximum(deg, 1)[:, None] * .6, z)
    V = z; N0 = head.normals(V, Fa); cc = np.where(cat == 5, 1, np.where((cat == 4) & ((yy < brow) | bool(look.get('hood'))), 1, 0)) * (fg > .95) * (np.abs(xx - cx) < hw * 2) * (yy < chin); cc = cv2.erode(cc.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool); hh = cv2.erode(((cat == 1) & (fg > .9)).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
    cp = crop.reshape(-1, 3)[cc.ravel()] / 255.; ck, hi_ = (np.median(cp, 0), np.percentile(cp, 88, axis=0)) if len(cp) > 50 else ((.4, .3, .22), (.5, .4, .3)); hk = np.median(crop[hh], 0) / 255. if hh.sum() > 30 else np.array([.09, .07, .06]); hk = np.minimum(hk, .4); ck, hi_ = np.array(ck), np.array(hi_)
    ph = np.arctan2(V[:, 0], V[:, 2] - zs); nz = noise3(V + 5, .035, 11); ny = V[:, 1] - ey; hair_ = bool(look.get('long_hair') or look.get('hair'))
    if hair_: t = (np.arctan2(V[:, 0], ny + .03) * 13 if not look.get('long_hair') else ph * 14) + nz * 1.6; prof = np.abs(np.sin(np.pi * t)); amp, base_, hi_ = .0022, np.maximum(hk * .75, [.055, .047, .040]), np.maximum(hk * 1.5, [.17, .145, .12]); low_ = np.zeros(len(V))
    elif look.get('hood'): t = ph * 1.6 + nz * .5 + ny * 1.8 * np.sign(ph); prof = gaussian_free(np.abs(np.sin(np.pi * t)), m3.edges_unique, 4); amp, base_ = .0040, ck * .86; low_ = np.zeros(len(V))
    else: t = (ny + .030 * np.sin(ph * 1. + .6) + .012 * np.sin(ph * 2.3)) / .040 + nz * 1.5 + .5 * np.sin(ph * 1.7 + ny * 30); prof = gaussian_free(np.abs(np.sin(np.pi * t)) ** .7, m3.edges_unique, 2); amp, base_ = .0034, ck * .82; low_ = sm(-.022, -.030, ny + .012 * np.abs(np.cos(ph / 2))) * (0 if look.get('nape') == 'cloth' else 1)
    rule = np.where(low_[:, None] > .5, hk * (.7 + .7 * np.abs(np.sin(np.pi * (ph * 16 + nz * 3))))[:, None], base_ + (hi_ * 1.04 - base_) * prof[:, None]) * (1 + .16 * noise3(V, .004, 12))[:, None] * (1 if hair_ else 1 - .30 * sm(.03, -.05, V[:, 2] - zs))[:, None] if not hair_ else np.where(low_[:, None] > .5, hk, base_ + (hi_ * 1.04 - base_) * prof[:, None]) * (1 + .3 * noise3(V, .004, 12))[:, None]; unseen = sm(.52, .26, gaussian_free(N0[:, 2], m3.edges_unique, 14)) * (V[:, 1] > ey - (.115 if not (look.get('hood') or hair_) else 1)); unseen[nV:] = np.maximum(unseen[nV:], sm(.0, .006, zs - V[nV:, 2])) if len(V) > nV else unseen[nV:]
    if not look.get('hood') and not hair_: tp = (.35 * sm(-.02, -.045, ny) + .65 * sm(-.03, -.12, ny)) * sm(-.02, .02, zs - V[:, 2] + .012); V[:, 0] *= 1 - .30 * tp; V[:, 2] = zs - .03 + (V[:, 2] - zs + .03) * (1 - .42 * tp)
    unseen = unseen * (1 - sm(-.055, -.080, ny) * (V[:, 2] > zs + .012) * sm(.075, .055, np.abs(V[:, 0])))
    ci_ = cat[np.clip((GY[M8] - y0).astype(int), 0, cat.shape[0] - 1), np.clip((GX[M8] - x0).astype(int), 0, cat.shape[1] - 1)] == 1; ci_ = (ci_ & ((Y[M8] > ey - .01) | (np.abs(X[M8]) > .058))).astype(float); hy_ = np.maximum(np.r_[ci_, np.ones(nV)], unseen > .5) * 1. ; head_of.hairy = gaussian_free(hy_, m3.edges_unique, 2)
    V = V + N0 * ((prof * (1 - low_) - low_ * .8) * amp * unseen)[:, None]; bk = np.r_[np.zeros(nV), np.ones(nV)].astype(bool); az = V[:, 2] - zs; front = np.r_[col[M8], col[M8]]; col2 = front * (1 - unseen)[:, None] + rule * unseen[:, None]
    sk_ = np.median(pic[np.clip(P[[50, 280, 205, 425, 101, 330], 1].astype(int), 0, H - 1), np.clip(P[[50, 280, 205, 425, 101, 330], 0].astype(int), 0, W - 1)], 0)
    if not look.get('hood') and not hair_ and look.get('nape') != 'cloth': nb = sm(-.060, -.076, ny + .006 * np.sin(ph * 9)) * sm(.034, .016, V[:, 2] - zs); hb = sm(-.026, -.036, ny) * sm(.040, .022, V[:, 2] - zs); col2 = col2 * (1 - hb)[:, None] + (hk * (.75 + .6 * np.abs(np.sin(np.pi * (ph * 16 + nz * 3))))[:, None]) * hb[:, None]; col2 = col2 * (1 - nb)[:, None] + sk_ * .92 * (1 + .12 * noise3(V, .012, 14))[:, None] * nb[:, None]      # behind the beard: short hair, then the bare neck
    M = np.c_[(P[:, 0] - P[4, 0]) * s, ey - (P[:, 1] - eye[1]) * s, -P[:, 2] * s]; skin = np.median(pic[np.clip(P[[50, 280, 205, 425, 101, 330], 1].astype(int), 0, H - 1), np.clip(P[[50, 280, 205, 425, 101, 330], 0].astype(int), 0, W - 1)], 0); full = np.zeros((H, W), bool); full[y0:y1, x0:x1] = m > 0; return V, Fa, col2, M, skin, full, np.where((unseen > .5) & (low_ < .5) & (not hair_), 1.45, 2.)


def gaussian_free(x, E, n=5):
    deg = np.bincount(E.ravel(), minlength=len(x)) + 1.
    for _ in range(n): x = (x + np.bincount(E[:, 0], x[E[:, 1]], len(x)) + np.bincount(E[:, 1], x[E[:, 0]], len(x))) / deg
    return x


def near_fill(im, mask):
    """Every pixel outside the mask takes the colour of the nearest one inside; also how far away that was."""
    d, lb = cv2.distanceTransformWithLabels((~mask).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(mask); mp_ = np.zeros(lb.max() + 1, int); mp_[lb[ys, xs]] = np.arange(len(ys)); return im[ys[mp_[lb]], xs[mp_[lb]]], d


class Photo:
    """One portrait lined up with the body, cut into what is head, neck, tunic and outer cloth."""
    def __init__(p, path, look, eyey, headmask=None, full=False):
        im = shot(path); a = np.array(im); p.P = P = head.landmarks(im); fh = P[152, 1] - P[10, 1]; p.s = .176 * (look['h'] / 1.72) ** .6 / fh; p.cx, p.ey, p.y0 = P[4, 0], (P[33, 1] + P[263, 1]) / 2, eyey; H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; chin = P[152, 1]
        C = cv2.resize(segment(a), (W, H)).argmax(-1); f = a.astype(np.float32) / 255; l = gaussian_filter(f.mean(-1), fh / 60); th, side = look.get('split', (None, None)); outer = np.ones((H, W), bool) if th is None else np.zeros((H, W), bool) if th == 'T' else (l < th if side == 'dark' else l > th); garm = ((C == 4) | ((C == 3) & (np.abs(xx - p.cx) > fh * .3) & outer) | ((C == 5) & (yy > chin + fh * .4))) & (yy > chin - fh * .1)
        if headmask is not None and headmask.shape == garm.shape and not look.get('hood') and not look.get('tail'): garm &= ~headmask
        p.full = full
        if full: fgp = np.nonzero((C != 0) & (np.abs(xx - p.cx) < fh * 1.6))[0]; p.s = eyey / (np.percentile(fgp, 99.95) - p.ey) * 1.025; garm &= yy > chin - fh * .1
        er = lambda m: cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=max(1, int(fh / (60 if not full else 18)))).astype(bool); p.lay = {}; bs = er((C == 2) & (yy > chin + fh * .3)); p.body = np.median(f[bs], 0) if bs.sum() > 400 else None
        for nm, m in dict(head=headmask, neck=(C == 2) & (yy > chin) & (np.abs(xx - p.cx) < fh * .55), tunic=garm & ~outer, cloak=garm & outer, shawl=garm & outer).items():
            if m is None: continue
            m = er(m)
            if m.sum() > 300: q, d = near_fill(f, m); p.lay[nm] = (q, d * p.s, np.median(f[m], 0))
        p.H, p.W, p.fh = H, W, fh
    def at(p, nm, q, n):
        """Colour and how far to trust it, for points q with normals n."""
        if nm not in p.lay: return None
        f, d, med = p.lay[nm]; x, y = q[:, 0] / p.s + p.cx, p.ey - (q[:, 1] - p.y0) / p.s; c = np.stack([map_coordinates(f[..., k], [y, x], order=1, mode='nearest') for k in range(3)], -1); far = map_coordinates(d, [y, x], order=1, mode='nearest'); m = 12 * p.s * p.fh / 90
        w = sm(.32, .62, n[:, 2]) * sm((.018 + .03 * sm(.07, .12, np.abs(q[:, 0]))) if not p.full else .075, .005 if not p.full else .04, far) * sm(0, m, np.minimum(np.minimum(x, p.W - x) * p.s, (p.H - y) * p.s)); return c, w, med


def _pc(x): return np.percentile(x, 85) if len(x) else np.nan


def rope(T, y, r=.0052, lim=.2):
    """A cord round the waist with two hanging ends."""
    b = T[np.abs(T[:, 1] - y) < .012]; b = b[np.abs(b[:, 0]) < lim]; az = np.arctan2(b[:, 0], b[:, 2]); n = 72; th = np.linspace(-np.pi, np.pi, n, endpoint=False); rr = np.array([_pc(np.hypot(b[:, 0], b[:, 2])[np.abs((az - t + np.pi) % (2 * np.pi) - np.pi) < .16]) for t in th]); ok = np.isfinite(rr); rr = np.interp(th, th[ok], rr[ok], period=2 * np.pi); rr = gaussian_filter(np.maximum(rr, gaussian_filter(rr, 3, mode='wrap')), 1.2, mode='wrap') + r * .55
    paths = [np.c_[np.sin(th) * rr, y + np.sin(th * 2) * .003, np.cos(th) * rr]]; paths.append(paths[0] + [0, .0098, 0]); f = np.array([.012, y, np.interp(0, th, rr) + .004])
    for dx, ln in ((-.018, .20), (.022, .165)): t = np.linspace(0, 1, 22); paths.append(np.c_[f[0] + dx * np.sqrt(t), f[1] - t * ln, f[2] + .007 * np.sin(t * 3)])
    t = np.linspace(0, 2 * np.pi, 16, endpoint=False); paths.append(np.c_[f[0] + .030 + .028 * np.cos(t), f[1] - .036 + .034 * np.sin(t), f[2] + .004 + 0 * t]); V, F = [], []; o = 0
    for k, p in enumerate(paths):
        cl = k in (0, 1, 4); d = np.roll(p, -1, 0) - np.roll(p, 1, 0) if cl else np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); u = np.cross(d, [0, .3, 1.]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(d, u); m = 6; a = np.linspace(0, 2 * np.pi, m, endpoint=False); ring = (p[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None])).reshape(-1, 3); V.append(ring); L = len(p)
        for i in range(L if cl else L - 1): j = (i + 1) % L; F += [[o + i * m + q, o + j * m + q, o + j * m + (q + 1) % m] for q in range(m)] + [[o + i * m + q, o + j * m + (q + 1) % m, o + i * m + (q + 1) % m] for q in range(m)]
        o += len(ring)
    return np.vstack(V), np.array(F)


def band_(T, y, hw, thick, lim=.3):
    """A flat woven band drawn round whatever is there."""
    b = T[np.abs(T[:, 1] - y) < .02]; b = b[np.abs(b[:, 0]) < lim]; az = np.arctan2(b[:, 0], b[:, 2]); n = 72; th = np.linspace(-np.pi, np.pi, n, endpoint=False); rr = np.array([_pc(np.hypot(b[:, 0], b[:, 2])[np.abs((az - t + np.pi) % (2 * np.pi) - np.pi) < .14]) for t in th]); ok = np.isfinite(rr); rr = np.interp(th, th[ok], rr[ok], period=2 * np.pi); rr = gaussian_filter(np.maximum(rr, gaussian_filter(rr, 2, mode='wrap')), 1., mode='wrap'); V = []
    prof = [(-1, -.8), (-1, .7), (-.5, 1), (0, .8), (.5, 1), (1, .7), (1, -.8)]; m = len(prof)
    for a, o in prof: r_ = rr + thick * o; V.append(np.c_[np.sin(th) * r_, np.full(n, y + a * hw) + .003 * np.sin(th * 3 + a), np.cos(th) * r_])
    V = np.stack(V, 1).reshape(-1, 3); F = [f for i in range(n) for q in range(m - 1) for f in ([i * m + q, ((i + 1) % n) * m + q, i * m + q + 1], [i * m + q + 1, ((i + 1) % n) * m + q, ((i + 1) % n) * m + q + 1])]; return V, np.array(F)


def thrown(layers, L, h, colour, stripe, N3, off=0.):
    """The end of the wrap: from the right hip up across the breast, over the left shoulder, and down the back, loose and frayed."""
    m = trimesh.util.concatenate([trimesh.Trimesh(l[1], l[2], process=False) for l in layers if l[0] in ('tunic', 'shawl', 'cloak', 'neck' if not off else '-')]); ray = trimesh.ray.ray_pyembree.RayMeshIntersector(m); sy = L['shoulder'][1]; sx = L['shoulder'][0]; nz = L['neck'][2]
    K_ = np.array([[-.155, sy - .30 * h, .0, -.55, .0, 1.], [-.09, sy - .22 * h, .0, -.25, .0, 1.], [.0, sy - .125 * h, .0, .0, .10, 1.], [sx * .42, sy - .045 * h, .0, .05, .45, 1.], [sx * .56, sy - .035 * h, nz, .05, 1., .15], [sx * .56, sy - .05 * h, nz, .05, .55, -1.], [sx * .50, sy - .14 * h, .0, .0, .05, -1.], [sx * .42, sy - .27 * h, .0, .0, .0, -1.], [sx * .36, sy - .40 * h, .0, .0, .0, -1.]]); w_ = np.array([.085, .095, .085, .066, .060, .066, .085, .10, .105]) * h / 1.7
    if off: K_[3:7, 0] += off * np.array([.55, 1., 1., .5]); w_[3:6] *= .92
    from scipy.interpolate import CubicSpline
    nu, nv = 110, 34; k0 = np.linspace(0, 1, len(K_)); u = np.linspace(0, 1, nu); K2 = CubicSpline(k0, K_)(u); hw = np.interp(u, k0, w_); hw = gaussian_filter(hw, 4); D = K2[:, 3:] / np.linalg.norm(K2[:, 3:], axis=1, keepdims=True); T = np.gradient(K2[:, :3] + D * .13, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(D, T); S /= np.linalg.norm(S, axis=1, keepdims=True); v = np.linspace(-1, 1, nv)
    C = K2[:, None, :3] + S[:, None] * (v[None, :] * hw[:, None])[..., None]; Dg = np.repeat(D[:, None], nv, 1); O = (C + Dg * .6).reshape(-1, 3); hit = ray.intersects_first(O, -Dg.reshape(-1, 3)); loc = np.full(len(O), np.nan); ok = hit >= 0; tr = m.triangles[hit[ok]]; nn = m.face_normals[hit[ok]]; loc[ok] = np.sum((tr[:, 0] - O[ok]) * nn, 1) / (np.sum(-Dg.reshape(-1, 3)[ok] * nn, 1) + 1e-9); r = .6 - loc.reshape(nu, nv); r[~np.isfinite(r) | (r < .0) | (r > .4)] = np.nan
    good = np.isfinite(r); fill = gaussian_filter(np.where(good, r, 0), 4) / (gaussian_filter(good.astype(float), 4) + 1e-6); r = np.where(good, r, fill); big = gaussian_filter(np.maximum(r, gaussian_filter(r, (5, 3))), (3, 1.6)); r = np.maximum(big, r + .002)
    uu, vv = np.meshgrid(u, v, indexing='ij'); n1 = noise3(np.stack([uu * 2.2, vv * .25, uu * 0], -1).reshape(-1, 3) + 2, .3, 21).reshape(nu, nv); tight = np.interp(uu, [0, .35, .5, .65, 1], [.8, 1.05, .42, .9, .8]); wv = vv + .22 * np.sin(vv * 3.1 + 1.1 + uu * 1.7) + n1 * .55 + uu * .16; pl = 1 - 2 * np.abs(np.sin(np.pi * wv * 1.45)) ** 1.8; r = r + .012 + tight * (.0085 * pl * (.75 + .5 * np.sin(vv * 2.3 + 2)) + .0012 * (1 - 2 * np.abs(np.sin(np.pi * (vv * 6.1 + n1 * 3.))))) - .006 * np.abs(vv) ** 6
    V = C + Dg * r[..., None]; low = sm(.86, 1., uu) * .035 * n1 * 2; V[..., 1] += low - sm(.8, 1, uu) * .02 * vv; V = V.reshape(-1, 3); i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); a = (i * nv + j).ravel(); F = np.vstack([np.c_[a, a + nv, a + 1], np.c_[a + 1, a + nv, a + nv + 1]]); N = head.normals(V, F)
    if np.sum(N * Dg.reshape(-1, 3)) < 0: F = F[:, ::-1]
    C_ = colour * N3(V, .10, .07, 3); e0 = ((1 - uu) * 1.05 * h).ravel()
    if stripe: st = sum(sm(w + .003, w, np.abs(e0 - o - .02)) for o, w in stripe[2]); C_ = C_ * (1 - st[:, None]) + np.array(stripe[1]) * N3(V, .15, .012, 5) * st[:, None]
    edge = np.maximum(np.clip(1 - (1 - uu) * h * 1.05 / .035, 0, 1), np.clip(1 - (1 - np.abs(vv)) * hw[:, None] / .014, 0, 1) * .8).ravel(); edge = np.maximum(edge, np.clip(1 - uu.ravel() * h / .03, 0, 1)); src = np.vstack([l[1] for l in layers if l[0] in ('shawl', 'cloak')]); am = np.concatenate([l[6] for l in layers if l[0] in ('shawl', 'cloak')]); arm = am[cKDTree(src).query(V)[1]] * .8 * sm(sy - .20, sy - .08, V[:, 1])
    return ['end', V, F, C_, 2600, 1 + .39 * edge, arm]


def shade(V, F, N, all_mesh, n=28, far=.16):
    """How open each point is to the sky and room: folds and overlaps stay darker."""
    rng = np.random.default_rng(2); d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); hit = np.zeros(len(V)); tot = np.zeros(len(V)); ray = trimesh.ray.ray_pyembree.RayMeshIntersector(all_mesh)
    # distance matters: count only near walls
    for q in d:
        q2 = np.where((N @ q)[:, None] < 0, -q, q); w = np.sum(N * q2, 1); a = V + N * .0022; h = ray.intersects_first(a, q2); hitp = h >= 0; tri = all_mesh.triangles[np.maximum(h, 0)]; nn = all_mesh.face_normals[np.maximum(h, 0)]; t = np.abs(np.sum((tri[:, 0] - a) * nn, 1) / (np.sum(q2 * nn, 1) + 1e-9)); hit += w * np.where(hitp & (t < far), 1 - t / far * .7, 0); tot += w
    return 1 - hit / np.maximum(tot, 1e-6)


def sleeves(V, F, L):
    """How much of each point belongs to an arm (+ left, - right), measured along the cloth itself so that a sleeve never sticks to the robe it hangs beside."""
    from scipy.sparse.csgraph import dijkstra
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0); G = sp.csr_matrix((np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1), (e[:, 0], e[:, 1])), (len(V), len(V))); G = G + G.T; gb = dijkstra(G, indices=np.flatnonzero(np.abs(V[:, 0]) < .05), min_only=True); out = np.zeros(len(V))
    for k in (1, -1):
        S_, E, W = [np.array(L[n]) * [k, 1, 1] for n in ('shoulder', 'elbow', 'wrist')]; ax = (W - S_) / np.linalg.norm(W - S_); t = (V - S_) @ ax; q = V - S_ - t[:, None] * ax; near = (np.linalg.norm(q, axis=1) < .13) & (V[:, 0] * k > S_[0] * k + .03)
        if not near.any() or t[near].max() < .03: continue
        te = np.percentile(t[near], 99.5); seed = np.flatnonzero(near & (t > te - .025)); ga = dijkstra(G, indices=seed, min_only=True); c = te * .95 - (.23 if te > .25 else .17); d = ga - gb - c; d = np.where(np.isfinite(d), d, 1); a = sm(.05, -.07, d); out += k * np.where(V[:, 0] * k > .08, a, 0)
    return out


def cinch(V, y, h, k, arm):
    """The rope pulls the cloth in at the waist; above it the cloth blouses a little."""
    d = V[:, 1] - y; b = 1 - np.clip(np.abs(arm) * 1.4, 0, 1); w = np.exp(-(d / np.where(d > 0, .045, .13)) ** 2) * b; up = np.exp(-((d - .085) / .05) ** 2) * b; s = 1 - (1 - k) * w + .035 * up; V = V.copy(); V[:, 0] *= s; V[:, 2] *= s; return V


def slope(V, L, drop=.034):
    y = L['shoulder'][1]; V = V.copy(); V[:, 1] -= drop * sm(.055, .18, np.abs(V[:, 0])) * sm(y - .16, y + .04, V[:, 1]); return V


def mend(V, F, C=None):
    """Closes the small holes a fall can leave in a cloth. Its real edges stay."""
    d = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); k = np.sort(d, 1); un, inv, cn = np.unique(k, axis=0, return_inverse=True, return_counts=True); b = d[cn[inv.ravel()] == 1]
    if not len(b): return V, F
    from scipy.sparse.csgraph import connected_components
    n, lab = connected_components(sp.coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), (len(V), len(V))), False); add, nf = [], []
    for l in np.unique(lab[b[:, 0]]):
        e = b[lab[b[:, 0]] == l]
        if len(e) > 46 or np.ptp(V[e.ravel()], axis=0).max() > .11: continue
        nf.append(np.c_[e[:, 1], e[:, 0], np.full(len(e), len(V) + len(add))]); add.append(V[np.unique(e)].mean(0))
    return (np.vstack([V, add]), np.vstack([F] + nf)) if add else (V, F)


def trim(V, F, n=30, reach=.022):
    """Evens the edge of a cloth: no spikes and no saw teeth, only a slow wave."""
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); un, cn = np.unique(e, axis=0, return_counts=True); b = un[cn == 1]
    if not len(b): return V
    ids, inv = np.unique(b, return_inverse=True); inv = inv.reshape(-1, 2); m = len(ids); A = sp.csr_matrix((np.ones(2 * len(inv)), (np.r_[inv[:, 0], inv[:, 1]], np.r_[inv[:, 1], inv[:, 0]])), (m, m)); A = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A; P = V[ids].copy()
    for _ in range(n): P = P * .5 + (A @ P) * .5; P = P + .0 * P
    D = P - V[ids]; d, i = cKDTree(V[ids]).query(V, 6); w = np.exp(-(d / reach) ** 2) + 1e-9; return V + np.einsum('ij,ijk->ik', w, D[i]) / w.sum(1, keepdims=True) * np.exp(-(d[:, :1] / reach) ** 2)


def covered(V, F, cloths, nr, reach=.026, always=None):
    """Which pieces of skin no eye can ever see: from none of the ways a person may stand, with room for the head to turn."""
    N = head.normals(V, F); g = np.arange(90) + .5; el = np.arcsin(np.interp(g / 90, [0, 1], [-.55, .85])); az = g * 2.39996; D = np.c_[np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)]; ray = trimesh.ray.ray_pyembree.RayMeshIntersector(trimesh.util.concatenate(cloths)); seen = np.zeros(len(V), bool) if always is None else always.copy(); seen[:nr] = True; a = V + N * .002
    for d in D: k = np.flatnonzero(~seen & (N @ d > .05)); seen[k] |= ~ray.intersects_any(a[k], np.tile(d, (len(k), 1)))
    keep = cKDTree(V[seen]).query(V)[0] < reach; return ~keep[F].any(1)


def tuck(V, F, over, gap, top):
    """What is worn or grown beneath stays beneath: points near the cloths go in under them, softly."""
    wv, wn = [np.vstack(x) for x in zip(*[(l[1], head.normals(l[1], l[2])) for l in over])]; wt = cKDTree(wv); E = trimesh.Trimesh(V, F, process=False).edges_unique
    for _ in range(5): ds, i_ = wt.query(V, 4); sd = np.einsum('ijk,ijk->ij', V[:, None] - wv[i_], wn[i_]).max(1); bad = np.where(ds[:, 0] < .030, np.clip(gap + sd, 0, .03), 0) * sm(top, top - .035, V[:, 1]); bad = np.maximum(bad, gaussian_free(bad, E, 3)); V = V - wn[i_[:, 0]] * bad[:, None]
    return V


def locks_(HV, L, hk, top_=None, low_=0., from_=58, seed=5):
    """Loose hair to the shoulders: tapering locks that start by the parting, lie on the head and then fall free, no two alike."""
    g = np.random.default_rng(seed); cz = float(np.median(HV[:, 2])); az = np.arctan2(HV[:, 0], HV[:, 2] - cz); rr = np.hypot(HV[:, 0], HV[:, 2] - cz); y0, y1 = L['eyey'] - .06, HV[:, 1].max(); na, ny = 48, 30; R = np.zeros((na, ny)); ia = ((az + np.pi) / 2 / np.pi * na).astype(int) % na; iy = np.clip((HV[:, 1] - y0) / (y1 - y0) * (ny - 1), 0, ny - 1).astype(int); np.maximum.at(R, (ia, iy), np.where(HV[:, 1] >= y0 - .01, rr, 0)); w = gaussian_filter((R > 0).astype(float), (1.2, 1.), mode=('wrap', 'nearest')); R = gaussian_filter(R, (1.2, 1.), mode=('wrap', 'nearest')) / (w + 1e-6)
    end = L['shoulder'][1]; Vs, Fs, Cs, n = [], [], [], 0
    for s_ in (1, -1):
        for i in range(31):
            f = i / 30; a0 = np.radians(from_ + (182 - from_) * f + g.uniform(-3, 3)); top = (y1 - .012 - .010 * f if top_ is None else L['eyey'] + top_) - .016 * g.random(); bot = end + low_ + .035 - .075 * g.random() - .02 * np.sin(np.pi * f); nr = 11; t = np.linspace(0, 1, nr); y = top + (bot - top) * t ** .92; aa = a0 * np.interp(t, [0, .25, .55, 1], [.55 + .45 * f, .92, 1., 1.02]) + .10 * np.sin(t * 8 + i * 1.7) * sm(.25, .8, t); out = g.uniform(.002, .010)
            ay = np.clip((y - y0) / (y1 - y0) * (ny - 1), 0, ny - 1); rad = map_coordinates(R, [((s_ * aa + np.pi) / 2 / np.pi * na - .5) % na, ay], order=1, mode='wrap'); k_ = int(np.argmin(np.abs(y - (L['eyey'] - .03)))); hang = rad[k_] * (1 - .10 * np.clip((y[k_] - y) / .12, 0, 1)) + .016 * sm(end + .07, end, y); rad = np.where(y < y[k_], hang, rad) + out + .006 * np.sin(t * 11 + i) * sm(.45, 1, t)
            c = np.c_[s_ * np.sin(aa) * rad, y, cz + np.cos(aa) * rad]; T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); O = np.c_[s_ * np.sin(aa), y * 0, np.cos(aa)]; O -= T * (O * T).sum(1, keepdims=True); O /= np.linalg.norm(O, axis=1, keepdims=True); S = np.cross(T, O); wd = g.uniform(.011, .025) * np.interp(t, [0, .12, .5, .85, 1], [.45, 1, 1, .7, .08]); th = np.radians([90, 18, -18 - 72, 198 - 36]); P = np.stack([c + S * (np.cos(q) * wd)[:, None] + O * (np.sin(q) * wd * .42)[:, None] for q in th], 1)
            m = len(th); I, J = np.meshgrid(np.arange(nr - 1), np.arange(m), indexing='ij'); a, b, c_, d = I * m + J, I * m + (J + 1) % m, (I + 1) * m + J, (I + 1) * m + (J + 1) % m; F = np.vstack([np.c_[a.ravel(), c_.ravel(), b.ravel()], np.c_[b.ravel(), c_.ravel(), d.ravel()]]); Q = P.reshape(-1, 3); fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); F = F if (fn * (Q[F].mean(1) - np.repeat(c, m, 0)[F[:, 0]])).sum() > 0 else F[:, ::-1]
            Vs.append(Q); Fs.append(F + n); n += len(Q); Cs.append(np.tile(hk * g.uniform(.75, 1.3), (len(Q), 1)) * np.repeat(.75 + .55 * np.sin(np.pi * t) , m)[:, None] * np.tile([1.35, 1., .6, 1.], nr)[:, None])
    return np.vstack(Vs), np.vstack(Fs), np.clip(np.vstack(Cs), 0, 1)


def folds(V, F, q, L, belt, hem, h, arm, seed, amp=1., pleat=1., wrap=False):
    """Cloth that is gathered: pleats from under the belt, long folds down the skirt, creases at the inside of the elbow, a shawl that hangs in curves from the neck. Pushes the cloth in and out by millimetres."""
    N = head.normals(V, F); az = np.arctan2(V[:, 0], V[:, 2]); y = V[:, 1]; low = V * [1, .22, 1]; n1, n2, n3 = noise3(low + 3, .16, seed), noise3(low + 7, .07, seed + 1), noise3(V + 5, .09, seed + 2); hem_c = True if q == 'C' else None; ridge = lambda t, p=.7: 1 - 2 * np.abs(np.sin(np.pi * t)) ** p; body_ = 1 - np.clip(np.abs(arm) * 1.5, 0, 1); d = np.zeros(len(V))
    if wrap and q != 'T':                                        # a wrap hangs from the left shoulder: its folds fan out from there, across the breast and round the hip, and fall straight at the back
        LS = np.array(L['shoulder']) * [.62, 1, 1]; r_ = np.hypot(V[:, 0] - LS[0], y - LS[1]); fan = np.arctan2(LS[0] - V[:, 0] + .02, LS[1] - y + .05); bk = sm(.02, -.06, V[:, 2]); grow = sm(.03, .22, r_)
        d += body_ * grow * (1 - bk) * (.0100 * ridge(fan * 3.4 + n1 * 2.2 + n2 * .5, 1.2) * (.5 + 1.1 * (n3 + .5)) + .0022 * ridge(fan * 8 + n1 * 2.8, .9)) + body_ * bk * sm(L['shoulder'][1] + .02, L['shoulder'][1] - .25, y) * .0085 * ridge(az * 13 / 6.283 + n1 * 1.6, 1.1) * (.6 + .9 * (n3 + .5))
    elif q in 'TC':
        b = y - belt; w = np.exp(-(b / np.where(b > 0, .075, .17)) ** 2) * sm(.004, .022, np.abs(b)); d += body_ * w * .0062 * ridge(az * round(23 * pleat) / 6.283 + n1 * 2.6 + n2 * 1.1) * (.55 + 1.1 * (n3 + .5))
        d += body_ * sm(belt - .10, belt - .42, y) * .0095 * ridge(az * round(10 * pleat) / 6.283 + n1 * 2.2 + n2 * .7, 1.1) * (.6 + .9 * (n3 + .5))
        if q == 'C' and hem_c is not None: d += body_ * sm(belt - .02, belt - .16, y) * .013 * ridge(az * 19 / 6.283 + n1 * 1.4, 1.2)
        d += body_ * sm(belt + .06, belt + .2, y) * .0055 * ridge((np.abs(V[:, 0]) * 1.0 + (y - belt) * .42) / .062 + n1 * 2 + n3 * 1.2, 1.2)
    if q == 'S' and not wrap:
        nk = np.array(L['neck']); r = np.linalg.norm((V - nk) * [.75, 1., 1.], axis=1); d += .0058 * ridge(r / .052 + n3 * 1.7 + n1 * 1.2, .9) * sm(.09, .15, r) * (.6 + .9 * (n2 + .5))
    for s_ in (1, -1):
        m = np.array([s_, 1, 1]); S, E, W = (np.array(L[k]) * m for k in ('shoulder', 'elbow', 'wrist')); a_ = np.clip(arm * s_, 0, 1); ax = (W - S) / np.linalg.norm(W - S); t = (V - E) @ ax; rad = V - E - t[:, None] * ax; inn = .45 + .55 * sm(-.02, .03, rad[:, 2]); around = np.arctan2(rad[:, 0], rad[:, 2])
        d += a_ * np.exp(-(t / .085) ** 2) * inn * .0055 * ridge(t / .038 + .35 * np.sin(around + 1) + n3 * 1.5, .8) + a_ * sm(.07, .2, t) * .0045 * ridge(around * 5 / 6.283 + n1 * 2 + t * 2, 1.) + a_ * sm(-.09, -.2, t) * .0022 * ridge((t + .06 * np.sin(around)) / .07 + n3 * 2, 1.)
    V = V + N * (d * amp * h / 1.7)[:, None]; edge = sm(hem + .06, hem, y) if q == 'T' else 0; V[:, 1] += edge * .012 * n1 * 2; return V


def noise3(P, sc, seed):
    rng = np.random.default_rng(seed); g = rng.random((32, 32, 32)); return map_coordinates(g, ((P / sc) % 31).T, order=3, mode='wrap') - .5


def make(id_):
    look = LOOKS[id_]; Z = np.load(f"{TMP}/w_{look['set']}.npz"); L = json.loads(str(Z['L'])); kind = str(Z['kind']); k = look['h'] / MQ.KIND[kind]['h']; h0 = MQ.KIND[kind]['h']
    figure = f'{R}/art/raw/figures/{id_}.png'; crop_ = f'{TMP}/{id_}.crop.png'
    if os.path.exists(figure) and not os.path.exists(f'{R}/art/raw/figures/{id_}_face.png'): im_ = Image.open(figure).convert('RGB'); P_ = head.landmarks(im_); f_ = P_[152, 1] - P_[10, 1]; x_, y_ = P_[4, 0], P_[4, 1]; b_ = f_ * 1.5; im_.crop((int(x_ - b_), int(y_ - b_ * .95), int(x_ + b_), int(y_ + b_ * 1.05))).resize((896, 896), Image.LANCZOS).save(crop_)
    por = next(p for p in (f'{R}/art/raw/figures/{id_}_face.png', crop_, f'{R}/art/cast/figures/{id_}.png', f'{R}/art/cast/shepherd/{id_}.png') if os.path.exists(p)); por = BU.gentle(por, f'{TMP}/{id_}.gentle.png') if look.get('gentle') else por; portrait = shot(por); portrait.save(f'{TMP}/{id_}.flat.png'); L['eyey'] = .938 * h0
    bu = look.get('bust')
    if bu:                                                       # a real head: see bust.py
        raw_ = Image.open(por).convert('RGB'); P_ = head.landmarks(raw_); cls = cv2.resize(segment(np.array(raw_)), raw_.size).argmax(-1); clean = Image.fromarray((BU.unlit(raw_, P_, cls) * 255 + .5).astype(np.uint8)); M, s_, ey_, cam = BU.place(P_, L, h0, look.get('size', 1.), look.get('drop', 0.), look.get('back', 0.)); L['eyey'] = ey_; look = dict(look); look.setdefault('hairc', BU._hairc(np.asarray(raw_, np.float32) / 255, cls, P_).tolist()); SV, SF, BS = BU.solid(M, L, kind, .1 * h0 * look.get('size', 1.) / .175, look); SV, SF = fast_simplification.simplify(SV.astype('f4'), SF.astype('i4'), target_count=7400, agg=3); SV, SF = np.asarray(SV, float), np.asarray(SF, int); HV, HF, HC, HK, HY, strips, skin = SV, SF, np.full((len(SV), 3), .5), 2., None, {}, np.array([.72, .52, .39]); hmask = None; zc = 0; shots = []; figp = fullp = ''
    else: HV, HF, HC, M, skin, hmask, HK = head_of(shot(f'{R}/art/cast/figures/{id_}.png') if look.get('headpic') else portrait, L, look); zc = L['head'][2] + .012 - np.median(M[[234, 454], 2]) + .0; HY = head_of.hairy; strips = {}; HV += [0, .034, zc]; M += [0, .034, zc]; L['eyey'] += .034; figp = f'{R}/art/cast/figures/{id_}.png'; two = os.path.exists(figp) and figp != por and look.get('plain') is not True; hp = bool(look.get('headpic')); fullp = f'{R}/art/raw/figures/{id_}.png'; shots = [Photo(por, look, L['eyey'], None if hp else hmask)] + ([Photo(figp, look, L['eyey'], hmask if hp else None)] if two else [])
    limb = None
    if os.path.exists(fullp) and look.get('plain') is not True: shots.append(Photo(fullp, look, L['eyey'], None, True)); limb = shots[-1].body
    for q, nm in (('T', 'tunic'), ('S', 'shawl'), ('C', 'cloak')):
        got = [p.lay[nm][2] for p in shots[::-1] if nm in p.lay]
        if look.get(q) and got and nm + 'V' != '' and not look.get('own', ''): look[q] = tuple(np.array(got[0]) * .96)
    print(id_, {q: np.round(look[q], 2).tolist() for q in 'TSC' if look.get(q)}); layers = []
    skin = np.array(skin) * .92; limb_ = skin if limb is None else np.array(limb) * .6 + skin * .4; N3 = lambda V, amp, sc=.03, sd=1: 1 + amp * (noise3(V, sc, sd) + .5 * noise3(V, sc / 3, sd + 1))[:, None]
    BV, BF = Z['BV'], Z['BF']; keepb = (BV[:, 1] > L['neck'][1] - .09) & (BV[:, 1] < M[152, 1] + .012) & (np.abs(BV[:, 0]) < .12)
    if look.get('hood'): keepb &= BV[:, 1] < M[152, 1]
    def sub(V, F, keep): f = F[keep[F].all(1)]; u = np.unique(f); re = -np.ones(len(V), int); re[u] = np.arange(len(u)); return V[u], re[f]
    V, F = sub(BV, BF, keepb) if not bu else BU._pack(SV, SF[(SV[SF][:, :, 1] < BS['jy']).all(1)]); V = V if bu else V - head.normals(V, F) * (.012 * sm(L['neck'][1] - .01, L['neck'][1] - .06, V[:, 1]) + .022 * sm(.066, .088, np.abs(V[:, 0])))[:, None]; layers.append(['neck', V, F, np.tile(skin * .9, (len(V), 1)) * N3(V, .14), 500, 0])
    belt = float(Z['belt']); hem = L['hem']; short = hem > .3
    lim = np.array(L['elbow']); arms_bare = look['set'] in ('shimon', 'giant'); Zs = MQ.KIND[kind]['limb']
    palms = {}; hs_ = 1.13 * (h0 / 1.72) * (.93 if kind == 'woman' else 1); grown_ = hs_ > 1.0
    for V, F, C in MQ.hands(L, Zs, hs_ * .92, .92 if kind == 'woman' else 1.06 if kind in ('giant', 'heavy') else 1., palms):
        if not arms_bare: s = np.sign(V[:, 0].mean()); W = np.array(L['wrist']) * [s, 1, 1]; E = np.array(L['elbow']) * [s, 1, 1]; V, F = sub(V, F, (V - (E + (W - E) * .12)) @ (W - E) > 0) if True else (V, F); C = np.tile([.5, .5, .5], (len(V), 1))
        C = limb_ * N3(V, .16, .02); layers.append(['hand', V, F, C, 2500, 0])
    if arms_bare: k2 = (np.abs(BV[:, 0]) > .15) & (BV[:, 1] > .7) & ((BV - np.array(L['wrist'])) @ (np.array(L['wrist']) - L['elbow']) < 0) if False else (np.abs(BV[:, 0]) > .175) & (BV[:, 1] > np.array(L['wrist'])[1] + .03); k2 = k2 & (by_arm(BV, L) if look['set'] == 'giant' else True); V, F = sub(BV, BF, k2); Nk = head.normals(V, F); V = slope(V, L); sh_ = np.array(L['shoulder']); sg = np.sign(V[:, :1]); t_ = np.sum((V * np.c_[sg, sg * 0 + 1, sg * 0 + 1] - sh_) * ((np.array(L['elbow']) - sh_) / np.linalg.norm(np.array(L['elbow']) - sh_)), 1); V = V - Nk * (.030 * sm(.15, .07, t_))[:, None]; layers.append(['arms', V, F, np.tile(limb_, (len(V), 1)) * N3(V, .16), 1300, 0])
    if arms_bare: k4 = (np.abs(BV[:, 0]) < .175) & (BV[:, 1] > belt + .05) & (BV[:, 1] < np.array(L['shoulder'])[1] - (.13 if look['set'] == 'giant' else .015)); V, F = sub(BV, BF, k4); V = V - head.normals(V, F) * (.040 if look['set'] == 'giant' else .017); h_ = trimesh.convex.convex_hull(V[np.abs(V[:, 0]) < .158]); V, F = trimesh.remesh.subdivide_to_size(h_.vertices, h_.faces, .035); m_ = trimesh.Trimesh(V, F, process=True); V, F = np.asarray(m_.vertices, float), np.asarray(m_.faces); layers.append(['under', V, F, np.tile(np.array(look['T']) * .95, (len(V), 1)) * N3(V, .16), 700, 1])      # a shirt, seen through the open side of the tunic when he bows
    ftop = min(MQ.foot(L, s, h0 / 1.72 * (.92 if kind == 'woman' else 1))[0][:, 1].max() for s in (1, -1))
    if short: k3 = (BV[:, 1] < hem + (.09 if look['set'] == 'giant' else .05)) & (BV[:, 1] > .125); V, F = sub(BV, BF, k3); V = V + head.normals(V, F) * .0022; V[:, [0, 2]] = V[:, [0, 2]] - (V[:, [0, 2]] - np.c_[np.sign(V[:, 0]) * np.array(L['hip'])[0], V[:, 1] * 0 + np.array(L['hip'])[2]]) * (.34 * sm(hem - .04, hem + .08, V[:, 1]) * (look['set'] == 'giant'))[:, None]; gr_ = (V[:, 1] > .135) & (V[:, 1] < L['knee'][1] + .035 + .03 * sm(.0, .06, V[:, 2])) & bool(look.get('greaves')); V = V + head.normals(V, F) * (.0075 * gr_)[:, None]; layers.append(['legs', V, F, np.tile(limb_ * .95, (len(V), 1)) * N3(V, .16), 900 if not look.get('greaves') else 1500, np.where(gr_, 3., 0.) if look.get('greaves') else 0])
    for s in (1, -1): V, F, le = MQ.foot(L, s, h0 / 1.72 * (.92 if kind == 'woman' else 1)); C = np.where(le[:, None] & (not look.get('bare')), np.array([.20, .125, .075]), limb_ * .92) * N3(V, .2, .015); C = C * (1 - .25 * sm(.05, .0, V[:, 1]))[:, None]; layers.append(['foot', *((V, F, C) if False else (lambda k_: (*sub(V, F, k_), C[np.unique(F[k_[F].all(1)])]))(V[:, 1] < (.155 if short else hem + .09))), 900, 0])
    for q, nm in (('T', 'tunic'), ('S', 'shawl'), ('C', 'cloak')):
        if q + 'V' in Z and look.get(q):
            V, F = Z[q + 'V'].astype(float), Z[q + 'F'].astype(int)
            V, F = mend(V, F)
            if bu: V = CL.settle(V, h0); y_ = BS['ny']; nl_ = (np.array(look.get('neck' + q, dict(T=(-.006, .040, .050), C=(-.040, .044, .056), S=(.004, .050, .066))[q])) + y_); V, F, _ = CL.neckline(V, F, BS, *nl_)
            arm = sleeves(V, F, L)
            if bu: arm = CL.one_sleeve(V, F, arm, L['wrist'][1] - .14)
            if look['set'] == 'giant': S_ = L['shoulder']; arm = np.sign(V[:, 0]) * sm(S_[0] - .045, S_[0] + .030, np.abs(V[:, 0])) * sm(S_[1] - .19, S_[1] - .11, V[:, 1])      # no more than the cap of a sleeve
            if q != 'T' and look['set'] in WRAPS: S_, E_ = np.array(L['shoulder']), np.array(L['elbow']); ax_ = S_[0] + (S_[1] - V[:, 1]) * (E_[0] - S_[0]) / (S_[1] - E_[1]); arm = arm * sm(ax_ - .135, ax_ - .05, np.abs(V[:, 0])) * sm(E_[1] - (.02 if bu else .13), E_[1] + (.10 if bu else .03), V[:, 1])      # only its sleeves go with the arms
            V = slope(V, L, .044 if bu else .034); V = CL.slimmer(V, L, sm(.10, .16, np.abs(V[:, 0]))) if bu else V
            if not bu and look['set'] in WRAPS and not look.get('hood') and M[152, 1] - HV[:, 1].min() > .05: nk_ = np.array(L['neck']); V[:, 1] -= .052 * sm(.21, .08, np.hypot(V[:, 0], V[:, 2] - nk_[2])) * sm(-.03, .05, V[:, 2] - nk_[2]) * sm(nk_[1] - .17, nk_[1] - .03, V[:, 1])      # room for a long beard
            if look.get('ground') and q == 'T': t_ = sm(.62, .05, V[:, 1]); V = np.c_[V[:, 0] * (1 + .20 * t_), V[:, 1] - .050 * t_, V[:, 2] * (1 + .30 * t_) + .012 * t_]; V[:, 1] = np.maximum(V[:, 1], .006)      # his robe comes down over the feet and lies on the ground
            if look.get('belt') and (q == 'T' or (q == 'C' and look['set'] not in WRAPS)): V = cinch(V, belt, h0, look.get('waist', .84), arm)
            if bu: V = CL.lie(V, arm, L['hip'][1] - .02, L['shoulder'][1] - .20)
            V = folds(V, F, q, L, belt, hem, h0, arm, sum(map(ord, id_)) % 50, look.get('folds', 1.) if q != 'T' else .8 if look.get('ground') else min(1.15, look.get('folds', 1.)), look.get('pleat', 1.), look['set'] in WRAPS); kd = 1.
            if q != 'T':                                         # what is worn on top stays on top
                tV, tF = next(l for l in layers if l[0] == 'tunic')[1:3]; tN = head.normals(tV, tF); e_ = np.sort(trimesh.Trimesh(tV, tF, process=False).edges, 1); u_, c_ = np.unique(e_, axis=0, return_counts=True); inn_ = cKDTree(tV[np.unique(u_[c_ == 1])]).query(tV)[0] > .035; tV, tN = tV[inn_], tN[inn_]; tt = cKDTree(tV); mE = trimesh.Trimesh(V, F, process=False).edges_unique
                if look['set'] in WRAPS:                         # one smooth outward push, so that the folds of the two cloths never fight
                    wd = V - np.array(L['neck']) * [0, 0, 1]; wd[:, 1] = 0; wd /= np.linalg.norm(wd, axis=1, keepdims=True) + 1e-6; up_ = sm(L['shoulder'][1] - .09, L['shoulder'][1], V[:, 1])[:, None]; wd = wd * (1 - up_) + [0, 1, 0] * up_
                    for _ in range(4): dd_, i_ = tt.query(V, 6); sd = np.einsum('ijk,ijk->ij', V[:, None] - tV[i_], tN[i_]).min(1); need = np.where((dd_[:, 0] < .06) & (np.abs(arm) < .5), np.clip(.010 - sd, 0, .03), 0); need = np.maximum(need * .8, gaussian_free(need, mE, 30) * 1.4) * (sm(.095, .15, np.hypot(V[:, 0], V[:, 2] + .045)) if bu else 1); V = V + wd * need[:, None]
                for _ in range(3): dd_, i_ = tt.query(V, 4); sd = np.einsum('ijk,ijk->ij', V[:, None] - tV[i_], tN[i_]).min(1); need = np.where((dd_[:, 0] < .05) & ((np.abs(arm) > .3) | (look['set'] not in WRAPS)), np.clip(.0085 - sd, 0, .03), 0) * sm(L['neck'][1] + .03, L['neck'][1] - .02, V[:, 1]); need = np.maximum(need, gaussian_free(need, mE, 6)); V = V + tN[i_[:, 0]] * need[:, None]
            if bu: V, F, arm = CL.neckline(V, F, BS, *nl_, arm=arm)
            if look.get('pin') and q == 'C': nk_ = np.array(L['neck']); V, F, arm = (lambda k_: (*sub(V, F, k_), arm[np.unique(F[k_[F].all(1)])]))(~((V[:, 1] > nk_[1] - .085 + 2. * np.maximum(0, nk_[2] + .02 - V[:, 2])) & (np.hypot(V[:, 0], (V[:, 2] - nk_[2]) * .8) < .125)))
            if bu: V, F, arm = CL.patch(V, F, arm)
            if bu and q != 'T' and look['set'] in WRAPS: V, F, arm = CL.armhole(V, F, arm, L); arm = arm * np.maximum(sm(.40, .62, np.abs(arm)), sm(L['shoulder'][1] - .16, L['shoulder'][1] - .08, V[:, 1]))
            if q != 'T' and look.get('fur') != q: V = trim(V, F)
            if look.get('fur') == q: ed = trimesh.Trimesh(V, F, process=False); es = np.sort(ed.edges, 1); un, cn = np.unique(es, axis=0, return_counts=True); bv = np.unique(un[cn == 1]); bv = bv[(V[bv, 1] > hem + .25) & ((V[bv, 0] < .12) | (V[bv, 1] > L['shoulder'][1]))]; kd = 4 + (.25 + .7 * np.exp(-(cKDTree(V[bv]).query(V)[0] / .06) ** 2) + .3 * sm(.12, .0, L['shoulder'][1] + .06 - V[:, 1])) * .7
            if q != 'T' and look.get('fur') != q: es = np.sort(trimesh.Trimesh(V, F, process=False).edges, 1); un, cn = np.unique(es, axis=0, return_counts=True); bv = np.unique(un[cn == 1]); kd = 1 + .39 * np.clip(1 - cKDTree(V[bv]).query(V)[0] / .032, 0, 1) * sm(L['neck'][1] - .03, L['neck'][1] - .09, V[:, 1] - .05 * (np.abs(V[:, 0]) > .1))
            if look.get('ground'): kd = 1.
            c = np.array(look[q]); dirt = 1 - (0 if look.get('ground') else .22) * sm(hem + .45, hem, V[:, 1]) * (.7 + noise3(V, .05, 5) + noise3(V, .02, 6)) if q == 'T' else 1.; C = c * N3(V, .16 * look.get('mottle', .5), .07, 3) * N3(V, .12 * look.get('mottle', .5), .012, 8) * (np.asarray(dirt)[:, None] if np.ndim(dirt) else 1)
            if look.get('stripe') and look['stripe'][0] == q: e0 = np.percentile(V[:, 1], .5); y_ = V[:, 1] + .012 * noise3(V * [1, .3, 1], .2, 9); st = sum(sm(w_ + .003, w_, np.abs(y_ - e0 - o_)) for o_, w_ in look['stripe'][2]); C = C * (1 - st[:, None]) + np.array(look['stripe'][1]) * N3(V, .15, .012, 5) * st[:, None]
            if q == 'T' and look.get('clavi'): cc, cx_, cw_ = look['clavi']; st = sm(cw_ + .004, cw_, np.abs(np.abs(V[:, 0]) - cx_ * (1 + .35 * sm(belt, hem, V[:, 1])))) * (1 - np.clip(np.abs(arm) * 2, 0, 1)) * sm(.0, .03, np.abs(V[:, 2] - L['neck'][2])); C = C * (1 - st[:, None]) + np.array(cc) * N3(V, .2, .012, 5) * st[:, None]
            if q in look.get('figure', {}):                            # woven figures: lozenges with a dot in the heart, on the border of the wrap and round the hem of the gown
                g_ = look['figure'][q]; g_ = g_ if isinstance(g_[0], float) and len(g_) == 3 and not isinstance(g_[2], float) else (.020, .055, g_); hw_, at_, fc_ = g_; e0 = np.percentile(V[:, 1], .5); yy_ = np.abs(V[:, 1] - e0 - at_); ang = np.arctan2(V[:, 0], V[:, 2] - np.median(V[:, 2])) * .17 / (hw_ * 2.1); u_ = np.abs(ang - np.round(ang)) * 2; loz = np.abs(u_ + yy_ / hw_ - .62); st = np.maximum(sm(.26, .12, loz), sm(.22, .12, u_ + yy_ / hw_)) * (yy_ < hw_ * 1.02); C = C * (1 - st[:, None]) + np.array(fc_) * N3(V, .2, .008, 5) * st[:, None]
            if q == 'T' and look.get('mail'): V, C, kd = CL.mail(V, F, C, arm, L, look['mail'])
            layers.append([nm, V, F, C, dict(T=5200, S=4000, C=4000)[q], kd, arm])
    ti = next(i for i, l in enumerate(layers) if l[0] == 'tunic'); over = [l for l in layers if l[0] in ('shawl', 'cloak')]
    under = np.zeros(len(layers[ti][1]), bool)
    for l in over:                                               # the tunic is cut away where another cloth covers it well inside its edge, so it can never show through
        tV, tF = layers[ti][1:3]; om = trimesh.Trimesh(l[1], l[2], process=False); ray = trimesh.ray.ray_pyembree.RayMeshIntersector(om); tN = head.normals(tV, tF); es = np.sort(om.edges, 1); un_, cn_ = np.unique(es, axis=0, return_counts=True); rim_ = np.unique(un_[cn_ == 1]); a_ = tV - tN * .012; h_ = ray.intersects_first(a_, tN); hit = h_ >= 0; dist = np.linalg.norm(om.triangles_center[np.maximum(h_, 0)] - a_, axis=1); under |= hit & (dist < .09) & (cKDTree(l[1][rim_]).query(tV)[0] > .055) 
    if bu and under.any(): l = layers[ti]; hi_ = under & (l[1][:, 1] > L['hip'][1] - .10) & (l[1][:, 1] < L['shoulder'][1] - .07); pu_ = gaussian_free(hi_.astype(float), trimesh.Trimesh(l[1], l[2], process=False).edges_unique, 8); l[1] = l[1] - head.normals(l[1], l[2]) * (.015 * pu_)[:, None]; under &= ~hi_
    if under.any(): l = layers[ti]; keep_ = ~under[l[2]].all(1); f_ = l[2][keep_]; cc_ = trimesh.graph.connected_components(trimesh.Trimesh(l[1], f_, process=False).face_adjacency, nodes=np.arange(len(f_))) if bu else []; f_ = f_[np.sort(np.concatenate([c for c in cc_ if len(c) > 400]))] if bu else f_;  u_ = np.unique(f_); re_ = -np.ones(len(l[1]), int); re_[u_] = np.arange(len(u_)); layers[ti] = [l[0], l[1][u_], re_[f_], l[3][u_], l[4], l[5], l[6][u_]]
    if bu and over: l = layers[ti]; w_ = np.maximum(sm(.3, .05, np.abs(l[6])), sm(L['shoulder'][1] - .13, L['shoulder'][1] - .08, l[1][:, 1])) * sm(.45, .60, l[1][:, 1]); l[1] = l[1] + (tuck(l[1], l[2], over, .0075, 9.) - l[1]) * gaussian_free(w_, trimesh.Trimesh(l[1], l[2], process=False).edges_unique, 6)[:, None]; l[1] = CL.slimmer(l[1], L, sm(.3, .7, np.abs(l[6])), .20)
    if bu:
        for l in layers:
            if l[0] in ('tunic', 'shawl', 'cloak'): l[1] = CL.calm(CL.clear(CL.lie_down(l[1], l[2], SV, SF, BS, .012 if l[0] == 'tunic' else .024), SV, BS), l[2])
    if look.get('close'):                                         # the gown fills the wrap out behind the small of her back, so no hollow shows at the open side when she bends
        l = next(l for l in layers if l[0] == 'tunic'); t_ = next(l for l in layers if l[0] == 'shawl'); V = l[1]; tt = cKDTree(t_[1]); w_ = sm(belt - .10, belt + .02, V[:, 1]) * sm(L['shoulder'][1] - .07, L['shoulder'][1] - .13, V[:, 1]) * sm(L['shoulder'][2] + .03, L['shoulder'][2] - .02, V[:, 2]) * sm(.35, .2, np.abs(l[6])); E_ = trimesh.Trimesh(V, l[2], process=False).edges_unique; open_ = sm(.05, .10, V[:, 0])
        for _ in range(5): d_, i_ = tt.query(V, 6); g_ = t_[1][i_].mean(1) - V; n_ = np.linalg.norm(g_, axis=1); m_ = np.clip(n_ - .009, 0, .06) * w_ * open_ * (d_[:, 0] < .09); D_ = g_ / (n_[:, None] + 1e-6) * m_[:, None]; D_ = np.stack([gaussian_free(D_[:, k], E_, 10) for k in range(3)], 1); print('   close', round(float(np.percentile(m_[w_ > .5], 90)), 4)); V = V + D_ * .9
        l[1] = V
    if look.get('end'): layers.append(thrown(layers, L, h0, np.array(look['S'] if look.get('S') else look['C']), look.get('stripe'), N3, .030 if bu else 0.))
    if bu and look.get('end'): l = layers[-1]; V, F, C, kd_, arm_ = CL.clip(l[1], l[2], np.where((np.hypot(l[1][:, 0], l[1][:, 2] + .045) < .20) & (l[1][:, 1] > BS['ny'] - .03), np.hypot(l[1][:, 0], l[1][:, 2] + .045) - .074, 1.), l[3], l[5], l[6]); l[1:] = [V, F, C, l[4], kd_, arm_]
    if bu and look.get('end'):
        for l in layers[:-1]:
            if l[0] in ('shawl', 'cloak'): l[1] = CL.calm(tuck(l[1], l[2], [layers[-1]], .004, 9.), l[2])
    if bu and look.get('end'): l = layers[-1]; hi__ = sm(L['shoulder'][1] - .24, L['shoulder'][1] - .16, l[1][:, 1]); l[5] = l[5] * (1 - hi__) + np.minimum(l[5], 1.20) * hi__
    if look.get('ground') and look.get('end'): layers[-1][5] = 1.
    dyed_ = None
    if look.get('close'):                                         # and whatever of the gown lies under the wrap, or shows through the opening below the arm, has the colour of the wrap: no fold that slips can ever look like a hole
        l = next(l for l in layers if l[0] == 'tunic'); om = trimesh.util.concatenate([trimesh.Trimesh(o_[1], o_[2], process=False) for o_ in layers if o_[0] in ('shawl', 'end')]); tV = l[1]; tN = head.normals(tV, l[2]); a_ = tV - tN * .020; h_ = trimesh.ray.ray_pyembree.RayMeshIntersector(om).intersects_first(a_, tN); hit = (h_ >= 0) & (np.linalg.norm(om.triangles_center[np.maximum(h_, 0)] - a_, axis=1) < .12)
        body_ = sm(.55, .42, np.abs(l[6])) * sm(belt - .22, belt - .16, tV[:, 1]) * sm(L['neck'][1] - .05, L['neck'][1] - .09, tV[:, 1]); dyed_ = np.clip(np.maximum(gaussian_free(hit.astype(float), trimesh.Trimesh(tV, l[2], process=False).edges_unique, 2), body_), 0, 1); print('   dyed', round(float(dyed_.mean()), 2)); l[3] = l[3] * (1 - dyed_[:, None]) + np.array(look['S']) * N3(tV, .16, .07, 3) * dyed_[:, None]
    if look.get('pin'): S_ = np.array(L['shoulder']) * [-.86, 1, 1]; pm = trimesh.creation.uv_sphere(radius=1., count=[14, 14]); ck = [l for l in layers if l[0] == 'cloak'][0]; cl = ck[1]; i_ = cKDTree(cl).query(S_ + [.012, .012, .09])[1]; q_ = cl[i_]; nn_ = head.normals(cl, ck[2])[cKDTree(cl).query(q_, 30)[1]].mean(0); nn_ /= np.linalg.norm(nn_); ax_ = np.cross([0, 1, 0], nn_); ax_ /= np.linalg.norm(ax_); up_ = np.cross(nn_, ax_); pv = pm.vertices; rr_ = np.hypot(pv[:, 0], pv[:, 1]); V = q_ + (pv[:, :1] * ax_ + pv[:, 1:2] * up_) * .019 + nn_ * (pv[:, 2:] * .005 + .002); layers.append(['pin', V, pm.faces, np.array(look['pin']) * (.45 + .75 * (np.abs(rr_ - .85) < .16) + .75 * (rr_ < .42))[:, None], 0, 2, np.full(len(V), ck[6][i_])]); layers[-1][5] = 3
    if look.get('belt') and look.get('sash') and look['set'] not in ('levite', 'stout'): V, F = band_(np.vstack([l[1][np.abs(l[6]) < .3] for l in layers if l[0] == 'tunic']), belt, .030, .009); z_ = np.median(V[:, 2]); a_ = np.arctan2(V[:, 0], V[:, 2] - z_) * 17 / np.pi; plq = sm(.30, .22, np.abs(a_ - np.round(a_))) * sm(.026, .021, np.abs(V[:, 1] - belt)); layers.append(['belt', V, F, (np.array(look['belt']) * (1 - plq[:, None]) + np.array(look['plaque']) * plq[:, None] if look.get('plaque') else np.array(look['belt'])) * N3(V, .25, .008, 4), 0, 1])
    elif look.get('belt') and look['set'] not in ('mary', 'elder', 'stout', 'levite'): V, F = rope(np.vstack([l[1][np.abs(l[6]) < .3] for l in layers if l[0] in ('tunic', 'cloak')]), belt + .002, lim=.3); layers.append(['belt', V, F, np.array(look['belt']) * N3(V, .25, .012, 4), 0, 1])
    if look.get('strap'): V, F = strap_(layers, look['strap'], h0); layers.append(['belt', V, F, np.array([.17, .10, .06]) * N3(V, .25, .012, 4), 0, 1])
    if look.get('diadem'): y_ = L['eyey'] + .066; b_ = HV[np.abs(HV[:, 1] - y_ - .10 * (np.median(HV[:, 2]) - HV[:, 2])) < .012]; c_ = np.median(b_, 0); V, F = band_((b_ - c_ * [1, 0, 1]) * ([1.10, 1, 1.085] if bu else [1, 1, 1]), y_, .009 if bu else .011, .0035, .2); V = V + c_ * [1, 0, 1]; V[:, 1] += (-.10 if bu else .10) * (np.median(HV[:, 2]) - V[:, 2]) + (.004 if bu else 0); layers.append(['band', V, F, (np.array([.78, .60, .28]) if bu else np.array([.80, .77, .70])) * N3(V, .1, .01, 4), 0, 3])
    if look.get('knot'):                                          # long hair drawn back, tied with a cord, falling between the shoulders
        zb = np.percentile(HV[:, 2], 1.5); yk = L['eyey'] - .045; t = np.linspace(0, 1, 26); a = np.linspace(0, 2 * np.pi, 14, endpoint=False); cy = yk - .20 * t; cz = zb + .016 - .030 * np.sin(np.minimum(t * 3, 1) * np.pi / 2) - .012 * t; rr = np.interp(t, [0, .06, .12, .35, .8, 1], [.030, .017, .021, .025, .019, .006]); wob = 1 + .10 * np.sin(a[None] * 5 + t[:, None] * 5) + .06 * np.sin(a[None] * 9 - t[:, None] * 8)
        KV = np.stack([np.sin(a)[None] * rr[:, None] * wob, np.repeat(cy[:, None], 14, 1), cz[:, None] + np.cos(a)[None] * rr[:, None] * wob * .8], -1).reshape(-1, 3); KF = np.vstack([[[i * 14 + q, (i + 1) * 14 + q, (i + 1) * 14 + (q + 1) % 14], [i * 14 + q, (i + 1) * 14 + (q + 1) % 14, i * 14 + (q + 1) % 14]] for i in range(25) for q in range(14)]); fn = np.cross(KV[KF[:, 1]] - KV[KF[:, 0]], KV[KF[:, 2]] - KV[KF[:, 0]]); ctr = KV[KF].mean(1); KF = KF if np.sum(fn * (ctr - np.c_[ctr[:, 0] * 0, ctr[:, 1], np.interp(-ctr[:, 1], -cy, cz)])) > 0 else KF[:, ::-1]
        hk = np.minimum(np.median(HC[(HV[:, 1] > L['eyey'] + .02) & (HV[:, 2] < np.median(HV[:, 2]))], 0), .2); hk = np.array(look['hairc']) * .8 if bu else hk; KC = np.tile(hk, (len(KV), 1)) * (.8 + .5 * (wob.reshape(-1, 1) - .85) / .3); KC = KC if not look.get('cards') else KC / hk * np.array(look['cards']['colour']) * .8; cord = np.abs(KV[:, 1] - (yk - .2 * .07)) < .008; KC[cord] = [.33, .26, .18]; layers.append(['knot', KV, KF, KC, 0, 2])
    if look.get('cards'):                                         # the skull under the strips is a dark ground for them; from afar the solid locks stand in
        q_ = dict(look['cards']); col_ = np.array(q_['colour']); lum_ = HC.mean(1, keepdims=True); hv_ = HY[:, None]; HC = HC * (1 - hv_) + hv_ * np.clip(col_ * .62 * np.clip(lum_ / (np.median(lum_[HY > .6]) + .01), .5, 1.6), 0, 1); wv_, wf_ = [l for l in layers if l[0] in ('tunic', 'shawl', 'cloak')], None; wp_ = np.vstack([l[1] for l in wv_]); wn_ = np.vstack([head.normals(l[1], l[2]) for l in wv_]); L['chin'] = M[152].tolist(); strips.update(cards(HV, HF, HY, L, (cKDTree(wp_), wp_, wn_), **q_))
    if look.get('loose'): hk = np.clip(np.median(HC[(HV[:, 1] > L['eyey'] + .02) & (HV[:, 2] < np.median(HV[:, 2]))], 0), .05, .2); hk = hk if not look.get('cards') else np.array(look['cards']['colour']) * .9; layers.append(['locks' if look.get('cards') else 'knot', *locks_(HV, L, hk, *(look['loose'] if isinstance(look['loose'], tuple) else ())), 0, 2])
    if not bu and not look.get('hood') and not look.get('bound'):           # a beard lies on the clothes, never under them
        wv, wn = [np.vstack(x) for x in zip(*[(l[1], head.normals(l[1], l[2])) for l in layers if l[0] in ('tunic', 'shawl', 'cloak')])]; q_ = (HV[:, 1] < M[152, 1] + .02) & (HV[:, 2] > L['neck'][2] + .03) & (np.abs(HV[:, 0]) < .10); wt = cKDTree(wv); hE = trimesh.Trimesh(HV, HF, process=False).edges_unique
        left_ = .034
        for _ in range(4):                                       # it swings forward from the chin as one piece, just far enough to clear the cloth
            ds, i_ = wt.query(HV, 4); sd = np.einsum('ijk,ijk->ij', HV[:, None] - wv[i_], wn[i_]).min(1); w_ = sm(M[152, 1] + .012, M[152, 1] - .055, HV[:, 1]) * sm(L['neck'][2] + .0, L['neck'][2] + .05, HV[:, 2]); bad = np.where(q_ & (w_ > .05) & (ds[:, 0] < .09), np.clip(.007 - sd, 0, .035), 0)
            if not (bad > .001).any(): break
            D_ = min(left_, .022, float(np.percentile(bad[bad > .001] / w_[bad > .001], 60))); left_ -= D_; HV = HV + np.c_[w_ * 0, w_ * .10 * D_, w_ * D_]
    if bu:
        layers = [l for l in layers if l[0] != 'neck']; under = lambda V, F, gap, top, only=('tunic', 'shawl', 'cloak'): tuck(V, F, [l for l in layers if l[0] in only], gap, top)
        for l in [l for l in layers if l[0] in ('tunic', 'shawl', 'cloak', 'end')]:
            if l[0] == 'end': e_ = CL.rolled(l[1], l[2], l[3], .0042, lambda P: P[:, 1] > L['shoulder'][1] - .20, step=.010); layers += [['edge', *e_, 0, 1.45, l[6][cKDTree(l[1]).query(e_[0])[1]]]] if e_ else []; continue
            l[1] = CL.smooth_edge(l[1], l[2], where=lambda P: (P[:, 1] > BS['ny'] - .09) & (np.hypot(P[:, 0], P[:, 2] + .045) < .21) | (l[0] != 'tunic') & (P[:, 1] > L['hip'][1] - .02)); l[5] = l[5] if np.isscalar(l[5]) or l[5].max() > 3 or look.get('mail') else np.where(l[1][:, 1] > L['hip'][1] - .02, np.minimum(l[5], 1.18), l[5]); e_ = CL.rolled(l[1], l[2], l[3], .0040 if l[0] == 'tunic' else .0052, lambda P: (P[:, 1] > BS['ny'] - .06) & (np.hypot(P[:, 0], P[:, 2] + .045) < .19))
            if e_: layers.append(['edge', *e_, 0, 1.45, l[6][cKDTree(l[1]).query(e_[0])[1]]])
        if look.get('helm'): V, F, C = CL.helm(M, BS, look['helm']); layers.append(['turban', V, F, C, 5000, 3])
        if look.get('cap'): V, F, C = CL.cap(M, BS, seed=sum(map(ord, id_)) % 50, **look['cap']); layers.append(['turban', V, F, C, 3400, 1.45])
        if look.get('turban'): V, F, C = CL.turban(M, BS, look['turban'], sum(map(ord, id_)) % 50, look.get('low', 0.)); layers.append(['turban', V, F, C, 3400, 1.45])
        if look.get('veil'): V, F, C = CL.veil(M, BS, look['veil'], sum(map(ord, id_)) % 50, look.get('edge', 0.)); V = under(V, F, .008, BS['ny'] + .05); layers.append(['veil', V, F, C, 3000, 1.45]); e_ = CL.rolled(V, F, C, .0050, lambda P: P[:, 2] > -.02); layers.append(['veiledge', *e_, 0, 1.45])
        f = head.build(clean, M, None, iris=look.get('iris', (.20, .115, .06))); n_ = f['skin']; fF_ = f['F'][(f['F'] < n_).all(1)]; VV, FF = BU.sew(SV, SF, f['V'][:n_], fF_, f['rimi'], BS['tz']); nr = len(f['rimi']); keep_ = VV[nr:].copy();  vl_ = [l for l in layers if l[0] == 'veil']; VV = VV if not vl_ else VV + (tuck(VV, FF, vl_, .005, 9.) - VV) * (sm(-.045, -.065, VV[:, 2]) * sm(M[13, 1] + .02, M[13, 1] - .01, VV[:, 1]))[:, None]; VV, gone_ = CL.collar(VV, FF, nr, next(l for l in layers if l[0] == 'tunic'), BS); VV[:nr] = f['V'][f['rimi']]; cloth_ = [trimesh.Trimesh(l[1], l[2], process=False) for l in layers]; oc_ = trimesh.util.concatenate([*cloth_, trimesh.Trimesh(f['V'], f['F'], process=False), trimesh.Trimesh(VV, FF, process=False)]); hid_ = covered(VV, FF, cloth_, nr, always=(VV[:, 1] > BS['ny'] - .055) & (VV[:, 1] < BS['jy'] + .03) & (VV[:, 2] > -.055) | (bool(vl_) & (VV[:, 2] < -.035) & (VV[:, 1] > M[13, 1]))) | gone_ | ((VV[:, 1] > M[10, 1] + .050)[FF].all(1) if look.get('turban') or look.get('cap') or look.get('helm') else False); FF = FF[~hid_]; print('   skin', len(hid_), '->', len(FF)); u_ = np.unique(np.r_[np.arange(nr), FF.ravel()]); re_ = -np.ones(len(VV), int); re_[u_] = np.arange(len(u_)); VV, FF = VV[u_], re_[FF]; ao_of = lambda V, N: np.minimum(1, shade(V, None, N, oc_, 56, .16) * (.35 + .65 * shade(V, None, N, oc_, 40, .035)) * 1.12); BU.skin(f, VV, FF, nr, M, BS, clean, cls, look, s_, cam, ao_of, oc_); fm = f['tone']; mf = f['V'][:f['bust']]
        if look.get('part') and look.get('veil'): Vs_, Fs_, _ = f['far']; hy_ = sm(.001, .007, Vs_[:, 1] - BU.hairline(BS, M)(Vs_)); strips.update(cards(Vs_, Fs_, hy_, dict(L, chin=M[152].tolist()), None, style='part', n=look.get('locks', 95), length=(.070, .105), width=(.012, .022), colour=np.array(f['hairc']) * 1.25, tips=1.1, wave=.004, lift=(.0012, .0060))); vl_ = next(l for l in layers if l[0] == 'veil'); strips['V'] = CL.beneath(strips['V'], vl_[1], vl_[2]); hd_ = cKDTree(Vs_).query(strips['V'])[0]; vt_ = cKDTree(vl_[1]); dv_, iv_ = vt_.query(strips['V'], 6); nv_ = head.normals(vl_[1], vl_[2]); out_ = np.einsum('ijk,ijk->ij', strips['V'][:, None] - vl_[1][iv_], nv_[iv_]).max(1); bad_ = ((hd_ > .016) | ((out_ > -.0015) & (dv_[:, 0] < .02) & (strips['V'][:, 2] < M[127, 2] + .01))).reshape(-1, 33).any(1); strips['F'] = strips['F'][~bad_[strips['F'][:, 0] // 33]]; print('   locks', len(bad_), 'dropped', bad_.sum())
        if look.get('mane'):
            q_ = dict(look['mane']); Vs_, Fs_, _ = f['far']; high_ = q_.pop('high', 0.); hy_ = sm(high_, high_ + .006, Vs_[:, 1] - BU.hairline(BS, M)(Vs_)); wv_ = [l for l in layers if l[0] in ('tunic', 'shawl', 'cloak', 'end')]; wp_ = np.vstack([l[1] for l in wv_]); wn_ = np.vstack([head.normals(l[1], l[2]) for l in wv_])
            if q_.pop('tied', None): q_['gather'] = np.array([0, L['eyey'] - .045, float(np.percentile(HV[:, 2], 1.5)) + .012])
            strips = join(strips, cards(Vs_, Fs_, hy_, dict(L, chin=M[152].tolist()), (cKDTree(wp_), wp_, wn_), colour=np.array(look['hairc']) * q_.pop('light', 1.2), line=(lambda P, l_=BU.hairline(BS, M): l_(P) + high_) if q_.get('style') == 'short' else None, **q_))
        if look.get('nape_hair'):                                  # hair from under the turban down to the collar
            Vs_, Fs_, _ = f['far']; hy_ = sm(.000, .006, Vs_[:, 1] - BU.hairline(BS, M)(Vs_)); wv_ = [l for l in layers if l[0] in ('tunic', 'shawl', 'cloak', 'end')]; wp_ = np.vstack([l[1] for l in wv_]); wn_ = np.vstack([head.normals(l[1], l[2]) for l in wv_]); ea_ = BS['ear'][0]
            strips = join(strips, cards(Vs_, Fs_, hy_, dict(L, chin=M[152].tolist()), (cKDTree(wp_), wp_, wn_), colour=np.array(look['hairc']) * look.get('nape_light', .62), style='short', n=460 if look.get('nape_light') else 260, length=look['nape_hair'], width=(.005, .009) if look.get('nape_light') else (.010, .018), lift=(.002, .006) if look.get('nape_light') else (.002, .010), wave=.012, nr=7, tips=1.15, seed=12, keep=lambda P: (P[:, 2] < ea_[2] - .012) & (P[:, 1] < ea_[1] + .016)))
        if look.get('beard'):
            q_ = dict(look['beard']) if isinstance(look['beard'], dict) else dict(length=look['beard']); wv_ = [l for l in layers if l[0] in ('tunic', 'shawl', 'cloak', 'end')]; wp_ = np.vstack([l[1] for l in wv_]); wn_ = np.vstack([head.normals(l[1], l[2]) for l in wv_]); core_ = q_.pop('core', False); cl_ = (cKDTree(wp_), wp_, wn_); far_ = f['far']
            if core_: ground(f, M, BS, q_['tint']); strips = join(strips, beard(*far_, M, BS, cloth=cl_, tone=f['tone'], **dict(q_, length=tuple(np.array(q_['length']) * .86), n=190, width=(.022, .034), lift=(.0002, .0010), light=.80, seed=9, core=True)))
            strips = join(strips, beard(*far_, M, BS, cloth=cl_, tone=f['tone'], **(dict(q_, n=int(q_['n'] * 1.2)) if core_ else q_)))
        if look.get('hairc') or look.get('mane') or look.get('veil') or look.get('beard'): roots(f, M, BS, BU.hairline(BS, M), np.array(f['hairc']) * (1.05 if dict(look.get('mane') or {}).get('style') == 'short' else .8 if look.get('under') is None else np.array([.8, .64, .52]) * look['under'] * 1.15), 0. if kind in ('woman',) or look.get('veil') else (.066 if look.get('beard') else .030) * BS['u'])
        if look.get('mane') and not look.get('scalp', 0) > .02 or look.get('part') and look.get('veil'):
            Vs_, Fs_, _ = f['far']; ln_ = BU.hairline(BS, M); hi_ = dict(look.get('mane') or {}).get('high', 0.); ws_ = wisps(Vs_, Fs_, lambda P: ln_(P) + min(hi_, .004), BS['ear'][0][2] + .004, np.array(f['hairc']) * (.85 if look.get('mane') else .8), n=look.get('wisps', 260 if dict(look.get('mane') or {}).get('style') == 'short' else 190), **(dict(low=.0085) if dict(look.get('mane') or {}).get('style') == 'short' else {}))
            if ws_ and look.get('veil'): vl_ = next(l for l in layers if l[0] == 'veil'); was_ = ws_['V']; ws_['V'] = CL.beneath(was_, vl_[1], vl_[2]); off_ = (np.linalg.norm(ws_['V'] - was_, axis=1) > .0025).reshape(-1, 12).any(1); ws_['V'] = was_; ws_['F'] = ws_['F'][~off_[ws_['F'][:, 0] // 12]]
            if ws_: strips = join(strips, ws_)
        BM_ = mass(strips, 230, 2.0, 3 if dict(look.get('mane') or {}).get('length', (0, 1))[1] < .11 else 4) if strips else None
        tx_ = np.asarray(f['tex'], np.float32) / 255; uv_ = np.clip((f['UV'][:f['bust']] * [tx_.shape[1], tx_.shape[0]]).astype(int), 0, [tx_.shape[1] - 1, tx_.shape[0] - 1]); Fb_ = f['F'][(f['F'] >= f['bust']).all(1)]; HV, HF, HC = f['V'], f['F'], np.vstack([tx_[uv_[:, 1], uv_[:, 0]], tx_[np.clip((f['UV'][f['bust']:, 1] * tx_.shape[0]).astype(int), 0, tx_.shape[0] - 1), np.clip((f['UV'][f['bust']:, 0] * tx_.shape[1]).astype(int), 0, tx_.shape[1] - 1)]]); HK = 2.
    elif look.get('hood'):                                         # the hood goes in under the wrap at the shoulders, and the neck stays inside both
        wv, wn = [np.vstack(x) for x in zip(*[(l[1], head.normals(l[1], l[2])) for l in layers if l[0] in ('shawl', 'cloak')])]; wt = cKDTree(wv)
        def under_(V, F, gap): 
            E = trimesh.Trimesh(V, F, process=False).edges_unique
            for _ in range(3): ds, i_ = wt.query(V, 4); sd = np.einsum('ijk,ijk->ij', V[:, None] - wv[i_], wn[i_]).max(1); bad = np.where((ds[:, 0] < .035) & (V[:, 1] < M[152, 1] + .01), np.clip(gap + sd, 0, .03), 0); bad = np.maximum(bad, gaussian_free(bad, E, 3)); V = V - wn[i_[:, 0]] * bad[:, None]
            return V
        HV = under_(HV, HF, .007); ni = next(i for i, l in enumerate(layers) if l[0] == 'neck'); layers[ni][1] = under_(layers[ni][1], layers[ni][2], .016)
    if bu and BM_: layers.append(['locks', *BM_, 0, 2.])
    palms = {i: palms['L' if l[1][:, 0].mean() > 0 else 'R'] for i, l in enumerate(layers) if l[0] == 'hand'}
    layers.append(['head', HV, HF, HC, 9000 if bu else 7600 if look.get('hood') else 4400, HK]); allm = trimesh.util.concatenate([trimesh.Trimesh(l[1], l[2], process=False) for l in layers if l[0] != 'locks'])
    # soft inner shade for every layer, then samples to paint the light bodies from
    class RawL:
        def near(self, P, n=1): return self.offset + self.tree.query(P, n)[1]
    raw = RawL(); raw.strips = strips; raw.bust = BS if bu else None; raw.h = look['h']; raw.lay = []; raw.SP = raw.SC = raw.SN = None; allp, allc, alln = [], [], []
    for l in layers:
        nm, V, F, C, tris, kd = l[:6]; N = head.normals(V, F); ao = shade(V, F, N, allm) if nm != 'head' or bu else np.ones(len(V)); ao = np.clip(ao + (.45 if nm == 'belt' else 0), 0, 1); ao = np.maximum(ao, .8 * dyed_) if nm == 'tunic' and dyed_ is not None and len(dyed_) == len(ao) else ao; lo_ = look.get('least', .48 if bu else .30); C = np.clip(C * (lo_ + (1 - lo_) * ao ** 1.3)[:, None], 0, 1); l[3] = C; P, fi = trimesh.sample.sample_surface(trimesh.Trimesh(V, F, process=False), int(np.clip(len(F) * 5, 60000, 420000)), seed=1); b = trimesh.triangles.points_to_barycentric(V[F[fi]], P); sc = np.einsum('ij,ijk->ik', b, C[F[fi]]).astype('f4'); sn = np.einsum('ij,ijk->ik', b, N[F[fi]]); raw.lay.append((cKDTree(P), sc, sn)); allp.append(P); allc.append(sc); alln.append(sn)
    raw.SP, raw.SC, raw.SN = np.vstack(allp), np.vstack(allc), np.vstack(alln); raw.tree = raw.lay[-1][0]; hs, hc, hn = allp[-1], allc[-1], alln[-1]; raw.offset = len(raw.SP) - len(hs)
    ov = sorted({i for e in head.topology()[1] for i in e}) if not bu else []
    if not bu: kk = raw.tree.query(M[ov])[1]; D = hs[kk] - M[ov]; D *= np.clip(.02 / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9), 0, 1); d2 = ((M[:, None] - M[ov][None]) ** 2).sum(-1); wg = np.exp(-d2 / .012 ** 2); M += (wg @ D) / (wg.sum(1, keepdims=True) + 1e-9) * np.clip(np.exp(-d2.min(1) / .016 ** 2), 0, 1)[:, None]
    base = lambda p: hc[raw.tree.query(p, 4)[1]].mean(1); chinp = M[152]
    if not bu: f = head.build(portrait, M, base, iris=look.get('iris', (.20, .115, .06)), match=.25); chinp = M[152]
    if not bu: ft = np.asarray(f['tex'].convert('RGB'), float) / 255; uv_ = f['UV'][[50, 280, 205, 425, 101, 330, 36, 266]]; hh_, ww_ = ft.shape[:2]; fm = np.median(np.vstack([ft[max(0, int(v_ * hh_) - 14):int(v_ * hh_) + 14, max(0, int(u_ * ww_) - 14):int(u_ * ww_) + 14].reshape(-1, 3) for u_, v_ in uv_]), 0)
    for i_, l in enumerate(layers):                              # hands, feet and neck are the skin of the face
        if l[0] in ('neck', 'hand', 'arms', 'legs', 'foot'): sc_ = raw.lay[i_][1]; q_ = sc_.mean(1) > .55 * np.median(sc_.mean(1)); r_ = fm * (.95 if l[0] in ('foot', 'legs') else 1.) / (np.median(sc_[q_], 0) + 1e-3); sc_ *= np.clip(r_, .35, 2.2).astype('f4')
    if look.get('greaves'):                                       # bronze on the shins
        for i_, l in enumerate(layers):
            if l[0] == 'legs': P_ = raw.lay[i_][0].data; g_ = l[5][cKDTree(l[1]).query(P_)[1]] > 1.5; raw.lay[i_][1][g_] = np.array(look['greaves']) * N3(P_[g_], .30, .03, 4) * (1 + .25 * sm(.012, .0, np.abs(np.abs(P_[g_, :1]) - L['ankle'][0])))
    print('   face', fm.round(2), {l[0]: np.median(raw.lay[i_][1], 0).round(2).tolist() for i_, l in enumerate(layers) if l[0] in ('neck', 'hand', 'arms', 'foot')})
    L0 = {k_: np.array(L[k_], float) for k_ in ('shoulder', 'elbow')}
    L.update(face=M, chin=chinp.tolist(), jaw=[0, float((M[234, 1] + M[454, 1]) / 2 - .01), float((M[234, 2] + M[454, 2]) / 2 - .01)], beard=float(max(0, chinp[1] - HV[:, 1].min() + .01)) if not look.get('hood') else .06, eye=[0, L['eyey'], float(M[4, 2])]); L['head'] = [0, chinp[1] + .018, L['jaw'][2] - .008]; L['neck'][1] = min(L['neck'][1], chinp[1] - .055)
    if bu: L['beard'] = 0.; h_ = h0; L['neck'] = [0, .842 * h_, -.046]; L['head'] = [0, float(M[132, 1]) - .010, -.022]; L['jaw'] = [0, float(M[234, 1]) - .012, float(M[234, 2]) - .008]
    names = [l[0] for l in layers]
    def paint(q, n, li, c):
        nm = names[li]
        if bu and nm in ('head', 'neck'): return c
        if nm == 'hand': return HD.marks(q, n, c, palms[li], BU.vnoise, .55 if kind == 'woman' else 1.)
        if nm == 'tunic' and look.get('mail'):                     # every scale drawn at the fineness of the picture, not of the cloth
            l = layers[li]; i_ = cKDTree(l[1]).query(q)[1]; c_, on_ = CL.bronze(q, l[6][i_], L0, look['mail']); s_ = np.clip(l[3].mean(1) / (np.array(look['mail']['colour']).mean() * .85), .35, 1.1); s_ = gaussian_free(s_, trimesh.Trimesh(l[1], l[2], process=False).edges_unique, 14)[i_]; return np.where((on_ & (l[5][i_] > 2))[:, None], c_ * s_[:, None], c)
        if nm not in ('head', 'neck', 'tunic', 'shawl', 'cloak') or (look.get('plain') and nm in (('tunic', 'shawl', 'cloak') if look['plain'] is True else look['plain'])): return c
        lum = c.mean(1, keepdims=True); base_ = look.get(dict(tunic='T', shawl='S', cloak='C').get(nm, ''), None)
        for p in shots[::-1]:
            g = p.at(nm, q, n)
            if g is None: continue
            pc, w, med = g
            if p.full and nm in ('head', 'neck'): continue
            if nm in ('tunic', 'shawl', 'cloak'): pc = pc * (1 if look.get('own') else np.clip(np.array(base_) / (med + 1e-3), .6, 1.6)); w = w * (np.where(q[:, 1] > belt, sm(.03, .06, q[:, 1] - belt), sm(.15, .20, belt - q[:, 1])) if p.full else sm(belt + .04, belt + .12, q[:, 1])) * sm(.30, .22, np.abs(q[:, 0]))
            if nm == 'head': w = w * (q[:, 2] > zc - .03 + np.median(HV[:, 2]) - np.median(HV[:, 2]))
            c = c * (1 - w[:, None]) + pc * w[:, None]
        return c
    y0_ = L['shoulder'][1] - .16
    def stretch(V):                                              # more of the picture for what you see up close: chest and head
        y = V[:, 1]; k_ = 1 + 1.5 * sm(y0_ - .12, y0_ + .06, y); o = np.argsort(y); yy = y[o].copy(); yy[1:] = yy[0] + np.cumsum(np.diff(y[o]) * (k_[o][1:] + k_[o][:-1]) / 2); Y = np.empty_like(yy); Y[o] = yy; out = np.c_[V[:, 0] * k_, Y, V[:, 2] * k_]
        if getattr(raw, 'small', False): return out
        for li, m_ in palms.items():
            p_ = (V - m_['W']) @ m_['B'] / m_['s']; u = (cKDTree(layers[li][1]).query(V)[0] < .003) & (p_[:, 1] > -.05); g_ = 1.7 * sm(-.05, .0, p_[:, 1]); out[u] += (V[u] - m_['W']) * g_[u, None]
        return out
    raw.stretch = stretch; raw.paint = paint; B.finish(id_, L, raw, layers, f, k, por)
def strap_(layers, strap, h0):
    """A leather strap from the right shoulder to the left hip, lying on whatever he wears, as the tightest cord round that section would."""
    a_, b_, w_ = strap; a_, b_ = np.array(a_) * h0 / 1.72, np.array(b_) * h0 / 1.72; c_ = (a_ + b_) / 2; u_ = (a_ - b_) / np.linalg.norm(a_ - b_); n_ = np.cross(u_, [0, 0, 1.]); n_ /= np.linalg.norm(n_); f_ = np.cross(n_, u_); P_ = np.vstack([l[1][np.abs(l[6]) < .4] for l in layers if l[0] in ('tunic', 'shawl', 'cloak', 'end') and len(l) > 6]) - c_
    P_ = P_[(np.abs(P_ @ n_) < .02)]; X_, Y_ = P_ @ u_, P_ @ f_;
    from scipy.spatial import ConvexHull; hp_ = np.c_[X_, Y_]; hp_ = hp_[ConvexHull(hp_).vertices]; e_ = np.linalg.norm(np.roll(hp_, -1, 0) - hp_, axis=1); s_ = np.r_[0, np.cumsum(e_)]; q_ = np.linspace(0, s_[-1], 57)[:-1]; ring = np.c_[np.interp(q_, s_, np.r_[hp_[:, 0], hp_[:1, 0]]), np.interp(q_, s_, np.r_[hp_[:, 1], hp_[:1, 1]])]; ring = (ring + np.roll(ring, 1, 0) + np.roll(ring, -1, 0)) / 3; o_ = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); o_ = np.c_[o_[:, 1], -o_[:, 0]]; o_ /= np.linalg.norm(o_, axis=1, keepdims=True); o_ *= np.sign((o_ * ring).sum(1).mean())
    V = np.vstack([c_ + (ring[:, :1] + o_[:, :1] * d_) * u_ + (ring[:, 1:] + o_[:, 1:] * d_) * f_ + n_ * k_ for k_, d_ in ((-w_, .001), (-w_, .006), (w_, .006), (w_, .001))]); F = np.array([[j * 56 + i, j * 56 + (i + 1) % 56, ((j + 1) % 4) * 56 + (i + 1) % 56] for j in range(4) for i in range(56)] + [[j * 56 + i, ((j + 1) % 4) * 56 + (i + 1) % 56, ((j + 1) % 4) * 56 + i] for j in range(4) for i in range(56)]); fn_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F = F if ((V[F].mean(1) - c_) * fn_).sum() > 0 else F[:, ::-1]; return V, F
def by_arm(V, L):
    """Only what belongs to the arm: a broad man's ribs reach as far out as his arms begin."""
    k = np.where(V[:, :1] < 0, -1., 1.) * [1, 0, 0] + [0, 1, 1]; q = V * k; A, E, W = [np.array(L[n]) for n in ('shoulder', 'elbow', 'wrist')]; d = np.full(len(V), 9.)
    for a, b in ((A, E), (E, W + (W - E) * .3)): t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(q - a - t[:, None] * (b - a), axis=1) + .02 * (t > .35))
    return d < .100
if __name__ == '__main__':
    for i in sys.argv[1:]: make(i)
