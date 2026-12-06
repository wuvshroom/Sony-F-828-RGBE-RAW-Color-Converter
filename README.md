# Sony F-828 RGBE RAW Color Converter

Windows app that converts Sony DSC-F828 RGBE `.SRF` raw files into TIFFs and other formats. It re-implements Sony's discontinued Image Data Converter SR pipeline, including its four-colour demosaic and REAL colour, matching IDC output to within 0.64/255 per pixel. It also ships DCP camera profiles so Lightroom can open F828 raws with accurate colour, not yet recommended due to colour shifts.

![Sony F-828 RGBE RAW Color Converter](docs/screenshot.jpg)

> **Not affiliated with or endorsed by Sony.** "Sony", "DSC-F828" and "Image Data Converter" are trademarks of Sony Group Corporation and are used here only to describe compatibility. This project contains no Sony software.

## Download

Get **`f828_converter.exe`** from the [latest release](https://github.com/wuvshroom/Sony-F-828-RGBE-RAW-Color-Converter/releases/latest). It runs on Windows 10 and 11 without installing anything.

The .exe is not code-signed, so Windows SmartScreen may warn the first time. Click **More info**, then **Run anyway**.

## Features

### Key features

- **Sony REAL and Standard colour, matched to the pixel:** full-size exports reproduce Image Data Converter SR's output to 0.64/255 RMS over every pixel.
- **IDC's own RGBE demosaic:** recreated four-colour demosaic with the least colour noise and no fringes on fine lines.
- **True as-shot white balance:** read from the per-shot camera data, which other raw converters never see.
- **IDC's white-balance presets:** daylight, cloudy, shade, tungsten, fluorescent and flash with Sony's exact gains.
- **Lightroom and Camera Raw profiles:** two DCP profiles fitted to IDC's REAL and Standard looks.
- **DNG export with the Sony look embedded:** Lightroom opens the DNG with IDC's colour, white balance and exposure already set.
- **Export preview:** shows the picture exactly as the saved file will hold it, with its file size, and an optional compare slider to set it against the uncompressed picture.

### Interface

- **The picture fills the window:** clear glass panels float over it, with the library on the left, Develop on the right and the tools along the top. Tab and Shift+Tab hide the side panels; F6 moves the keyboard focus into the panels, where Tab steps from control to control.
- **Appearance menu** (the gear at the top right, or Ctrl+,): accent colour, glass tint, blur, rim strength, corner radius, ambient light, filmstrip and motion, ratings on or off, or a standard Windows title bar.
- **Motion:** switches, sliders, cards, menus and panels ease into place (Calm), move like jelly (Lively) or stay still (Off); follows Windows' animation setting. F1 lists every keyboard shortcut.
- **Your own starting settings:** save the current settings as the defaults for new images, or go back to the built-in ones.
- **Develop sections:** each folds away with a summary and has its own on / off switch and reset.
- **Undo and redo** per image, and a **Before** view of the starting settings.
- **Edits are kept between sessions:** every edited image opens with its settings when you start the app again. They are stored in the app's own data folder (`%APPDATA%\F828 RGBE Converter\edits.json`), never next to your raw files, and follow a folder you move or copy.

### Development

- **Default rendering:** an Adobe-style colour matrix and sRGB curve, as an alternative to Sony colour.
- **White balance:** temperature and tint sliders, presets, auto, and a click-to-pick white point.
- **Colour:** Sony Real, Sony Standard or Adobe-style rendering, with Contrast and Saturation. Both are Image Data Converter's own (Sony's S curve on brightness only, and the camera's colour-difference gains), in IDC's own arithmetic.
- **Tone curve:** Image Data Converter's point curve, for brightness and for red, green and blue: up to seven points per curve on IDC's 0 to 511 grid, drawn over the picture's histogram. The tables it makes are IDC's own, entry for entry, and the camera processor renders them where IDC does.
- **Tone:** exposure, highlights, shadows, whites and blacks, plus a black point and an optional soft highlight roll-off.
- **Presence:** texture, clarity and dehaze.
- **Masks (local adjustments):** a brush, linear gradients and radial gradients, each with its own exposure, contrast, highlights, shadows, whites, blacks, temperature, tint, saturation, texture, clarity and dehaze, as in Lightroom. Drawn and edited on the picture, with a red overlay (O) to see what each one covers.
- **Highlight reconstruction:** rebuilds clipped highlights from the channels that did not clip.
- **Demosaic choice:** gradient (the sharpest), edge-aware (the starting setting), IDC, or bilinear. Choose IDC for exports that match IDC's own files exactly.
- **Black level source:** the level the camera recorded in the file (as IDC uses), a level measured from the masked border, or a fixed value.
- **IR false colour:** an Aerochrome-style false-colour look for infrared shots.

### Corrections

- **Chromatic aberration:** automatic or manual lateral CA correction for red/cyan and blue/yellow.
- **Defringe:** removes purple and green fringes on high-contrast edges.
- **Colour noise reduction:** smooths colour blotches, especially in the shadows.
- **Hot and dead pixels:** finds and removes stuck photosites.
- **Crop, straighten, rotate and flip:** with a live crop frame.

### Viewing

- **Zoom and pan viewer:** fit, 1:1 (Z) and any zoom, with drag-to-pan.
- **Movable scope:** a live histogram (RGB, luma or both, linear or log, with clipping markers), waveform, RGB parade or vectorscope. Drag it to any corner, or flick it toward one and it glides there; right-click for its options, including its momentum, glide speed and bounce.
- **Clipping overlay:** shows blown highlights and blocked shadows.
- **Preview quality:** 100 %, 50 % or 25 % previews, with a quick draft while you drag a slider.
- **Image info:** sensor size, camera settings and EXIF from the raw file.

### Library and batch

- **Thumbnail library:** add files or whole folders (optionally with subfolders) by button or drag and drop.
- **Filter by name:** narrows the library as you type.
- **Ratings and flags:** 0 to 5 stars and pick / reject flags (keys 0 to 5, P, X and U, as in Lightroom, or click them under the open image's name in the library), kept between sessions and shown on every thumbnail. Both can be switched off in the Appearance menu.
- **Show and sort:** show only picks, rejects, rated, unrated, edited or unedited images; sort by name, date taken, rating, flag or edits.
- **Copy and paste settings** (Ctrl+Shift+C / Ctrl+Shift+V) onto the open image or every highlighted one, and **presets**: named settings applied in one click from the Presets menu in Develop.
- **Sync edits:** copies chosen edits from one image to all ticked images.
- **Filmstrip:** thumbnails along the bottom while the library is hidden.
- **Batch export:** exports every ticked image in the background, using every CPU core, with its progress on the Windows taskbar button.

### Export

- **Formats:** TIFF, DNG, PNG, JPEG, WebP, AVIF, JPEG XL, JPEG 2000, OpenEXR and BMP (HEIF when running from source).
- **Bit depth and quality:** 8, 16 or 32-bit where the format allows, with per-format quality and compression settings.
- **Colour spaces:** sRGB, Display P3, Adobe RGB, ProPhoto RGB, Rec. 2020 and linear spaces, with an embedded ICC profile.
- **Resize:** by long edge, short edge, width, height or percent, with Lanczos, bicubic or area resampling.
- **Output sharpening:** for screen, matte or glossy prints.
- **File-size targets:** the highest quality that fits a size you set.
- **Metadata:** EXIF and GPS copied from the raw, with an option to leave out the location.
- **Presets:** ready-made settings for archiving, print, web and small shares.
- **File names:** a template with the raw's name, the date and time taken, a running number and the folder name.

## How it recreates Sony's look

### What IDC actually does

Image Data Converter SR has no colour science of its own for the F828. It reproduces the camera's own colour processor in software, configured from a block of camera settings that the F828 writes, encrypted, into every `.SRF`. This converter recreates that processor and matches its output. In outline, for every pixel:

1. **Sensor to 12-bit:** subtract the per-file black level, apply a per-shot digital gain, and scale the 14-bit sensor values into the processor's 12-bit range.
2. **Demosaic:** soft, low-pass colour planes for R, G, B and Emerald, plus a sharp luminance taken from the green and emerald checkerboard.
3. **4x3 colour matrix:** one fixed RGBE-to-RGB matrix, the same in every file.
4. **White balance after the matrix:** the as-shot R and B gains are applied to the matrix *output*, not to the raw channels.
5. **Tone curve:** a 97-point segmented curve stored in each file. REAL and Standard differ only here.
6. **Luma and colour difference:** `Y = (19 R' + 38 G' + 7 B') / 64` with a contrast gain, and colour differences `R' - G'` and `B' - G'`.
7. **The REAL colour stage:** each colour difference gets a cross term from the other and a gain, and both are chosen by sign. That makes it a different linear map in each quadrant of the colour plane, with coefficients recorded per shot.
8. **Chroma suppression and kill:** colour is reduced in bright highlights and removed on the very steepest edges. The thresholds are re-mapped through the tone curve on every render. IDC also fades colour out of the deepest shadows and raises that cut-off as exposure goes up, which turns brightened shadows grey. Since v21.1.4 the converter leaves the shadow fade out.
9. **Output:** 8-bit luma and chroma, 4:2:2 chroma pairs, a 3x3 luma filter, then 8 to 16 bits and YCbCr to RGB. The final scale is exactly 255.5/257. IDC's own tone curve, when you set one, acts here: its brightness table on the 16-bit luma before YCbCr to RGB, its red, green and blue tables on the result.

Every step runs in the same integer arithmetic, with the same rounding and clipping, so a full-size export comes out as IDC's own TIFF does, apart from the shadow fade left out above.

### Why earlier attempts fell short

Other ways of handling F828 raws, such as general-purpose raw converters and custom camera profiles built from a colour chart, all share the same assumptions. The F828 breaks each one.

- **One matrix for every shot.** Standard raw pipelines describe a camera with a single linear matrix. REAL colour is a quadrant-dependent map, applied after a tone curve, with coefficients that change from shot to shot. No single matrix, and no single chart-based profile, can reproduce it.
- **White balance in the wrong place.** Standard raw pipelines balance the raw channels *before* the matrix. IDC balances *after* it. On saturated colours the two orders give different results that no later correction can undo.
- **The wrong as-shot white balance.** The white-balance values that ordinary raw decoders read from an `.SRF` are identical in every file. The real ones sit only in the encrypted per-shot camera data, so "As Shot" elsewhere is always the same guess.
- **The emerald channel handled like Bayer data.** Demosaics built for Bayer sensors either treat emerald as a second green, which causes maze patterns and false colour because its spectral response differs, or interpolate four colours generically, which does not match how IDC builds its picture from soft colour planes and a sharp green/emerald luminance.
- **A missing tone curve.** Each file carries its own curve, and the REAL/Standard choice lives only there. Generic curves change contrast and, through the colour stage, saturation.
- **Small steps that add up.** Shadow and highlight chroma suppression, the re-mapped thresholds, 8-bit intermediates, 4:2:2 chroma and the 255.5/257 output scale are each worth only fractions of a level. Together they separate "close" from "identical". An earlier version of this converter that fitted a matrix and curve to IDC's output was off by up to 30/255 on saturated colours.

### How close it gets

Tested against IDC SR 1.1's own 16-bit TIFF exports of 11 shots, covering natural scenes and a colour chart, REAL and Standard, under five white-balance settings:

| Measure | Result |
|---|---|
| Every pixel, RMS | 0.64 / 255 |
| Flat colour, RMS | 0.10 / 255 |
| Live preview (faster floating-point path), flat colour | 0.2 / 255 |
| DNG with the REAL profile embedded, rendered by Adobe's DNG SDK | 20 / 255 median, 65 / 255 worst shot |

These figures include IDC's shadow colour fade, which the converter leaves out since v21.1.4. Without it, tones below about 5 % brightness keep colour that IDC removes. On the three shots re-measured, that adds 0.02 to 0.13 / 255 over every pixel, and up to 0.5 / 255 on dark flat colour.

## Lightroom and Camera Raw profiles

The [`lightroom-profile`](lightroom-profile) folder has two DNG camera profiles fitted to IDC's colour:

- `Sony DSC-F828 IDC Real.dcp`
- `Sony DSC-F828 IDC Standard.dcp`

Copy both into `%APPDATA%\Adobe\CameraRaw\CameraProfiles` and restart Lightroom. Then either:

- run `python lightroom-profile/f828_xmp.py <folder of .SRF files>` to write sidecars that set each shot's real as-shot white balance and the matching profile, or
- export a DNG from the app with **Look: Sony 'Real'**, which embeds the profile, white balance and exposure in the file.

A profile can only approximate the REAL colour stage, because DCP profiles are not per-shot. For exact colour, export from the app. See [lightroom-profile/README.md](lightroom-profile/README.md) for details.

## Run from source

Python 3.11 or newer.

```
pip install -r requirements.txt
pip install -r requirements-optional.txt   # optional: JPEG XL, OpenEXR and more
python f828_converter.py [files or folders]
```

## Speed

The colour processor, its output step and IDC's demosaic are compiled with [Numba](https://numba.pydata.org); the first launch compiles them in the background (about 15 seconds) and keeps them on disk for later launches. Without Numba installed the same steps run in numpy, about 4x slower, with identical output. Setting the environment variable `F828_NO_NUMBA=1` forces the numpy path, for comparing the two.

## Known issues

- Dark-to-mid flat areas are 0.2-0.5/255 low in the dominant colour on some strongly red or blue shots.
- The camera profiles for Lightroom Classic are very much a work in progress and not recommended for use.
- Various UI and visual consistency bugs, as well as some features not applying.

## License

**Free for noncommercial use** under the [PolyForm Noncommercial License 1.0.0](LICENSE). This is source-available software, not OSI "open source".

- You may use, study, modify and share it, and build new projects from it, for any noncommercial purpose.
- You may **not** sell it, sell a modified version, or charge for support or services around it.
- Modified or redistributed versions must keep the `Required Notice` lines from [LICENSE](LICENSE) and link to the official repository, https://github.com/wuvshroom/Sony-F-828-RGBE-RAW-Color-Converter, in their documentation.

Third-party components and their licenses are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
