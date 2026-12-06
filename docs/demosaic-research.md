# Demosaicing the F828's RGBE mosaic: what is sharpest

Notes behind the Gradient demosaic added in v21.0.7.

## The problem

The F828's sensor has a 2x2 pattern of four colours, E R / B G. Each colour covers a quarter of the
pixels, so no channel dominates. On a Bayer sensor, green covers half the pixels, and most good
demosaics rebuild green first because it carries most of the detail. Nothing here has that role
on its own.

What helps: G and E sit diagonally in every cell, so together they cover a checkerboard, exactly
where green sits on a Bayer sensor. Their colours are close (emerald is a bluish green). Once the
smooth difference between them is taken out, the checkerboard behaves like Bayer green.

## What the literature says

- **Classical methods.** The best non-learning family is residual interpolation (RI). Each colour
  is fitted to a guide image with a local linear model, and only the leftover ("residual") is
  interpolated. Adaptive Residual Interpolation (ARI, Monno et al., Sensors 2017) adds
  direction-aware windows and picks the number of iterations per pixel. ARI is the best
  interpolation method in its own tables, on both Bayer images and 5-band multispectral mosaics.
  An independent IPOL study (Jin, Guo, Morel and Facciolo, 2021) confirms it: ARI averaged
  39.8 dB CPSNR, against about 38.4 to 38.9 dB for GBTF, RI and MLRI. GBTF is the classic
  gradient-based method.
- **Learned methods.** Deep networks are sharper again. In the same IPOL study, two CNNs
  averaged 41.4 to 41.5 dB, about 1.6 dB above ARI. The gap grows with noise.
- **Four-band mosaics.** Methods built for 4-band multispectral mosaics (BTES, PPID, LMMSE with
  kernel regression) score below residual interpolation in the published comparisons.

## What was measured here

The test set is nine real F828 raws (DSC00067, 00098, 00670, 00671, 00673, 00675, 00686, 00687
and 00767). Each colour's own photosites were interpolated, low-pass filtered and averaged down
4x, giving a 615 x 821 picture with all four colours known at every pixel. Those pictures were
mosaicked again in the F828's pattern and demosaicked. Scores are CPSNR over R, G, B and E,
white-balanced and with a 2.2 gamma. Higher is closer to the truth.

| method | mean CPSNR | vs bilinear |
|---|---|---|
| Bilinear (v15) | 41.9 dB | |
| Gradient, plain Hamilton-Adams / GBTF on the G/E checkerboard | 44.1 dB | +2.2 |
| Edge-aware (residual interpolation, luminance guide) | 46.9 dB | +5.0 |
| Edge-aware with balanced input and gradient-directed fill | 47.5 dB | +5.6 |
| Gradient, without the neighbour limit in step 4 | 48.6 dB | +6.7 |
| **Gradient (v21.0.7), as shipped** | **48.8 dB** | **+6.9** |

The Gradient demosaic is better than Edge-aware on all nine scenes, by 0.85 to 3.1 dB. With
simulated sensor noise added, it still leads (41.9 against 41.2 dB). On grey test edges its
average error is 4 DN across vertical and horizontal edges and 6 DN across a diagonal one, against
30 and 38 DN for bilinear.

IDC's own demosaic was not scored this way, because it outputs at cell centres, half a pixel off
this grid. At 100 % it is visibly the softest of the three. It produces smooth colour planes with
one sharp luminance, which is what keeps its colour so clean.

## How the Gradient demosaic works

1. **Balance the colours.** The four colours are balanced so that grey reads the same in each.
   The balance comes from the brighter half of the picture and is taken out again at the end.
2. **First estimate.** Every colour is fitted to a luminance over small neighbourhoods, with
   colour = a x luminance + b, as Edge-aware does. Whatever the fit misses is filled in along
   the flatter direction: diagonals first, then horizontal or vertical, with weights of
   1 / gradient^2.
3. **G minus E.** From that estimate, take G - E, average it per 2x2 cell, apply a 5 x 5 median
   and a light blur. The median removes the spikes the first estimate leaves along hard edges.
   Without it, a grey vertical edge came out worse than bilinear.
4. **Sharp luminance.** Take G - E out of the G/E checkerboard. It is now one luminance. Fill it
   in at the R and B pixels with Hamilton-Adams (neighbours' mean plus the pixel's own
   curvature) in both directions, weighted towards the flatter one, and keep the result within
   the range of the four neighbours. Without that limit, red brick printed dark red dots: R has
   fine texture of its own there, and its curvature pulled the luminance down at single R
   photosites. The limit removed about 85 % of those dots and scored 0.2 dB higher.
5. **Final pass.** Repeat step 2 guided by that luminance, with larger neighbourhoods
   (radius 3 on each colour's half-size lattice). Steps 2 and 5 each run two passes, each pass
   guided by the mean of the last one's colours.

Every measured photosite is kept exactly. It takes about 6 seconds per full-size picture on a
4-core machine in numpy (Edge-aware takes about 2).

## How much sharper could it get?

- **Classical methods.** Going further gains little. A fully adaptive ARI-style fusion over
  three window sizes scored no better than the single window shipped (48.1 to 48.6 dB, measured
  before the neighbour limit), for three times the time.
- **A trained network** is where the next real step is: the literature suggests about 1.5 dB,
  and more on noisy shots. For the F828 it would have to be trained on F828 data. The same
  averaged-down raws used for these tests can serve as training pairs, and there are about 270
  raws in the archive. That means a training run (hours on a GPU) and either a bundled inference
  runtime or a slow numpy implementation. It would suit an "Ultra (slow)" setting for final
  exports.
