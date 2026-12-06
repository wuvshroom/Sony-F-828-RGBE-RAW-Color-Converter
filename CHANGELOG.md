# Changelog

## v21.1.4 (2026-12-06)

The second release of the v21 interface. It collects the work of the development builds v21.0.1 to v21.0.14 listed below, which were not released on their own. The release notes on GitHub group every change since v21.0.0 by kind.

### Build v21.0.14 (2026-12-06)

No more accidental ratings, a corner radius setting, and a scope you can flick into a corner.

- **Clicking a photo never rates it.** In the library, the stars and the flag under a name only take clicks on the open photo's row. A click anywhere on another row, stars included, just opens that photo; click its stars again once it is open to rate it. Only the open row shows the star and flag outlines, so it is clear where a click rates. Double-clicks never rate.
- **Ratings can be switched off.** Two new switches in the Appearance menu. "Ratings and flags" off hides the stars and flags everywhere (library, filmstrip, top bar), makes the keys 0 to 5, P, X and U do nothing, and takes the rating and flag choices out of Show and Sort. Nothing is lost: turned on again, every rating, flag and your Show choice come back. "Rate by clicking the stars" off leaves rating to the keys only. Reset appearance leaves both as they are.
- **Corner radius setting.** Corners are back to their original roundness less 25 % (v21.0.13 had halved them): panels 15 px, cards 9, menus 10.5, buttons and fields 6. "Corner radius" in the Appearance menu sets them all from square (0 %) to rounder than the original (150 %); 100 % is the original. Switches, knobs and other round shapes stay round.
- **Flick the scope.** Drag the floating scope and let go while it is still moving: it glides on, from the speed you flicked it at, to the corner that lies most nearly in the direction of the flick, even if a nearer corner is closer to where you let go. A drag that comes to rest before you let go still goes to the nearest corner. A new "Moving it" part of the scope's options (right-click it) sets this up: "Flick to a corner" on or off, Momentum (how gentle a flick still counts), Glide speed (how quickly it settles) and Bounce (how far it overshoots and springs back). The settings are kept with the scope's other options.

### Build v21.0.13 (2026-12-06)

Image Data Converter's tone curve, glass menus and lists everywhere, tighter corners, and Contrast and Saturation with the colour rendering.

- **Tone curve, as in IDC.** A new Tone curve card under Colour, with a curve for Brightness, Red, Green and Blue, like IDC's Tone Curve palette. Click the line to add a point (up to seven per curve, ends included), drag a point to move it, drag it off the graph or double-click it to remove it. With the graph focused, the arrow keys move the selected point (Shift for bigger steps), [ and ] pick the previous or next point and Delete removes it. The other bent channels show faintly, and the picture's histogram sits behind the curve. Points live on IDC's own 0 to 511 grid, and the 16-bit tables are made exactly as IDC makes them: its smooth curve through the points, sampled 32 times per segment and joined with straight lines, in IDC's double-precision arithmetic and rounding (checked entry by entry). That includes IDC's quirks: the straight line is one level short at some entries in its upper half, and a curve whose first point is moved up starts from that level. With Sony colour the camera processor renders the tables where IDC does: the brightness table on the 16-bit luma before the conversion to RGB, the red, green and blue tables on its result. The preview applies them at the same two places. With Adobe-style colour, which has no camera processor, the same tables act on the finished picture (brightness table on its luma, then red, green and blue).
- **Contrast and Saturation moved into the Colour card,** next to the rendering they belong to, as in IDC. Copy settings, Sync and presets have a "Colour: rendering, contrast, saturation" group and a "Tone curve" group. Presets saved before still work: they change only what they hold.
- **Menus are glass.** The export preview, quality, scope, presets, defaults and appearance menus showed a flat black body, because the picture behind them was taken from the wrong place. They now bend the picture and panels behind them like the rest of the interface, with their tint following the Appearance menu's panel glass and their shadow fading in with them.
- **Drop-down lists are glass menus.** Every drop-down (white balance, demosaic, export format, scope type, library show and sort, everything in Export settings) opens a glass list instead of the system's plain one: the current entry carries an accent bar, the mouse and arrow keys move one highlight, Enter picks, Esc closes, typing a letter jumps to an entry, entries that cannot be chosen are skipped, and long lists scroll. A list opened in a menu or a sheet opens over it.
- **Messages are glass sheets.** "Could not open the file", export folder errors and export problems now come up as sheets like Export settings, with any details under the message and a Copy details button. Enter now presses the focused button in every sheet.
- **Tighter corners.** Every rounded corner is half as round as before: panels 10 px, cards 6, menus 7, buttons and fields 4. Round things (switches, slider knobs, pills) stay round.

### Build v21.0.12 (2026-12-06)

Contrast and saturation exactly as Image Data Converter does them, and a compare slider in the export preview.

- **Contrast and Saturation in IDC's own arithmetic.** IDC changes two things in the camera's colour processor: Contrast pulls the processor's 80-entry brightness table towards Sony's S curve (+) or flat curve (-), and Saturation moves its four colour-difference gains towards 255 (+) or towards 0 (-), each step in IDC's single-precision maths with its truncation. The converter now works out the same table and gains, for every slider value (checked against IDC for all 201 values of each), and with Sony colour the processor renders the picture with them. So a full-size export with Contrast or Saturation is IDC's own result, bit for bit like the rest of the processor, and the preview's faster version follows it (0.6 to 0.8 / 255 apart). Before, both were applied afterwards to the finished picture with a curve through ten of IDC's 80 points: 0.5 to 3.4 / 255 RMS off, and up to 100 / 255 on very saturated colours at +100.
- **The same maths elsewhere.** In the Adobe-style rendering and in masks, where there is no camera processor to give the registers to, the same table and gains act on the finished picture in the processor's own terms (its sRGB-encoded brightness and colour differences). On Sony colour that lands within 0.4 to 1.1 / 255 of the processor's result.
- **The export preview keeps the zoom.** Turning the export preview on or off, or changing its format or the export settings, no longer jumps back to Fit: the picture stays where it was, at the same size on screen. When the export is smaller than the picture, the zoom percentage counts the export's pixels, so it reads higher while the picture looks the same.
- **Compare slider.** "Compare with the preview" in the export preview menu shows a slider on the picture while the export preview is on: the preview on its left, the export file on its right (or what the compression changed, with that view). Drag it anywhere, or double-click it to centre it. The left side is the export's own pixels before compression, so the only difference is what the file format does. The switch is remembered.

### Build v21.0.11 (2026-12-06)

Local adjustments: change part of a picture with a brush, a linear gradient or a radial gradient.

- **Masks.** A new Masks section in Develop and a mask tool in the top bar. Brush (K) paints where the change goes; Linear (M) is a gradient you drag from where the change is full to where it fades out; Radial (Shift+M) is an oval you drag out from its middle. Each mask has its own Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Temperature, Tint, Saturation, Texture, Clarity and Dehaze, an Invert switch, its own on / off switch and a delete button. An image can hold up to 64 masks; they apply in the order they were made.
- **On the picture.** With the mask tool, every mask shows a pin; click one to select it. A linear gradient shows its three lines: drag the pin to move it, an outer line to change how far it fades, the middle line to turn it. A radial one shows its outline, four handles and a dashed ring where the fade starts: drag the pin or the inside to move it, a handle to change its size, the outline between handles to turn it, and set the softness with Feather. Esc gives up drawing a new mask, then leaves the tool.
- **Brush.** Size and Feather in the section, or [ and ] for the size; the outline under the pointer shows both. Hold Alt (or choose Erase) to take paint away. Strokes go into the selected brush mask; K starts a new one.
- **The red overlay.** The selected mask's reach is tinted red, as in Lightroom; O or "Show overlay" turns it off. It is only on screen: the scope, the thumbnail and exports never see it.
- **Where masks live.** Masks are pinned to the raw frame, so they stay on the same part of the scene when you turn, mirror, straighten or crop the picture, and in every preview size and export. They are worked out after the whole-picture Develop settings, on the finished picture, in both renderings.
- **Everywhere edits go.** Masks are kept between sessions, take part in undo and redo, switch off with their section and in the Before view, and can be copied, pasted, synced and kept in presets through a new "Masks (local adjustments)" group (left unticked at first, like Crop). They are never part of the defaults for new images. A DNG stays raw and leaves them to the raw converter, like the other sliders.
- **Faster mask changes.** With masks on, the preview keeps the picture from before the masks, so moving a mask or its sliders only redoes the masks.
- **Thumbnails** for images that are not open now show their Tone and Presence settings and masks too.
- The export preview steps aside while the mask tool is on, as it does for the crop tool.

### Build v21.0.10 (2026-12-05)

Rate and flag your shots, sort and filter the library by them, copy settings between images and keep favourite settings as presets.

- **Star ratings and flags.** Keys 0 to 5 rate the open image (0 clears), P picks it, X rejects it and U clears the flag, as in Lightroom; the number pad works too. With the library open and several rows highlighted, a rating or flag goes to all of them. You can also click the stars and the flag under each name in the library: clicking the same star again clears the rating. Ratings and flags are kept between sessions with the edits.
- **Show and sort.** Two choices under the name filter. Show: all images, picks, not rejected, unflagged, rejected, 1 to 5 stars and up, unrated, edited or not edited. Sort: by name, date taken, rating, flag, or edited first, with a button that reverses the order. The library count says how many are shown, and Tick all ticks only those, so "Picks" then Tick all then Export exports your picks. Both choices are remembered.
- **Marks on thumbnails.** Library rows show the stars, the flag and a small mark for edited images; the filmstrip shows them on each thumbnail. Rejected images are dimmed. The open image's rating and flag also show next to its name in the top bar.
- **Copy and paste settings.** Ctrl+Shift+C asks which parts of the open image's settings to copy (the same groups as Sync, crop left out at first); Ctrl+Shift+V pastes them onto the open image, or onto every highlighted image. A paste onto the open image is one undo step, and switches on any Develop section it changes. Sync and Copy remember your last choice of groups.
- **Presets.** A new Presets menu at the top of Develop: "Save current settings as a preset…" asks for a name and what the preset holds; click a preset to apply it to the open image or every highlighted image. Delete one with its ×, with Undo for a few seconds. As-shot and auto white balance are measured again for each image.
- **Export file names.** "Name suffix" is now a file name template, with buttons that add Name, Date (taken), Time, Number (001, 002 … through each export) and Folder, and an example of the result. An older suffix carries over (`_edit` becomes `{name}_edit`). Two images of one export never get the same name, even with "Replace files that already exist" on.
- **Export progress on the taskbar.** The app's taskbar button fills green as a batch exports, turns red if some images failed, and flashes when an export finishes while you are in another window.
- **1:1 zoom is now Z** (as in Lightroom; Z again goes back to Fit), since 1 now rates. F1 lists every shortcut.

### Build v21.0.9 (2026-12-05)

Edits are kept when you close the app.

- **Every edited image opens with its settings next time.** Until now the library came back on restart but each image started again from the defaults. The settings of every image you change (all Develop sliders and choices, crop, rotation, and which sections are switched off) are saved a moment after you stop editing, and again when the app closes.
- They live in one file in the app's own data folder, `%APPDATA%\F828 RGBE Converter\edits.json`. Nothing is written next to your raw files.
- A raw found in another folder (a folder you moved or copied) gets its edits back when its name, size and date match. A different file with the same name does not.
- Images you remove from the library keep their saved edits, so adding them again brings them back. Undo history starts fresh each session.
- A damaged edits file opens as no edits and is replaced on the next save; if the folder cannot be written to, the app says so once.

### Build v21.0.8 (2026-11-28)

DNGs with the Sony look match Image Data Converter more closely.

- **Darker shots stay darker in the highlights.** Some shots are rendered darker by IDC than the look's profile expects: IDC's digital gain is under 1 (0.969 on DSC00675), or its green brightness for that white balance is lower. The DNG used to carry this as a negative BaselineExposure, but for negative exposure Adobe's renderer keeps white at white and bends the curve instead, so those shots' highlights came out about 1/255 too bright. The linear DNG now darkens such shots in its pixel values, as IDC does, with BaselineExposure 0. Against IDC's TIFFs (smooth areas, 11 shots), the DNG with the IDC demosaic now misses by 0.28 RMS median and 0.61 worst, down from 0.39 and 0.85; DSC00675 by 0.25, down from 0.85. Positive offsets stay as BaselineExposure, and mosaic DNGs are unchanged.
- **Lightroom profiles.** Unchanged: rebuilt from scratch they come out byte-identical, and bigger tables or more fitting passes did not get closer to IDC. `f828_dcp.py` now always fits with IDC's colour fade in deep shadows, which the converter's own rendering has left out since v21.0.6. `dcp_validate.py --dng` checks the converter's DNG export end to end. The profile README explains where the remaining error comes from.

### Build v21.0.7 (2026-11-27)

A sharper demosaic, and Lightroom's basic tone and presence sliders.

- **Gradient demosaic.** A fourth choice under Sensor (advanced), and the sharpest. The green and emerald photosites sit diagonally in every 2x2 cell, so together they cover a checkerboard like green on an ordinary sensor. With the (smooth, median-filtered) difference between green and emerald taken out, that checkerboard becomes one sharp brightness, filled in at the red and blue photosites along the flatter of horizontal and vertical, never beyond its four neighbours (so fine red texture such as brick cannot print dark dots). Every colour is then fitted to it over small neighbourhoods, and whatever the fit misses is filled in along the flatter direction too. On nine F828 scenes with known true colour it comes out 1.9 dB closer than edge-aware and 6.9 dB closer than bilinear, and closer on every scene; fine brick and mortar lines are visibly crisper than with IDC's demosaic. How it was chosen: docs/demosaic-research.md. It takes about 6 seconds per full-size picture on a 4-core machine (2 for edge-aware). With Sony colour, exports no longer match IDC's own files exactly, as with edge-aware.
- **Tone sliders.** The Light section is now Tone: Exposure, then Contrast, Highlights, Shadows, Whites and Blacks (-100 to +100), then the black point and the switches as before.
  - Contrast is Image Data Converter's: brightness is pulled towards Sony's own S curve (+) or flat curve (-), with the colour differences left alone, so darkened tones keep their colour.
  - Highlights and Shadows go by the brightness of the area around each pixel (an edge-preserving blur), so detail inside bright or dark areas stays and strong edges get no halos.
  - Whites and Blacks move the two ends of the tone range.
- **Presence section.** Texture, Clarity, Dehaze and Saturation (-100 to +100).
  - Texture brings out (or smooths) fine detail between noise and edges; Clarity adds mid-tone local contrast with edges kept; Dehaze removes haze using the dark-channel prior, or adds an even veil of it.
  - Saturation is Image Data Converter's: the camera's four colour-difference gains move towards their maximum (+) or towards zero (-100 is black and white). As in IDC, + is strong: +10 is about a quarter more colour.
- The sliders work in both renderings, in every preview size and in exports, after noise reduction. They are per image, sync with the Sync dialog (two new groups), switch off with their section and count towards saved defaults. A DNG leaves them to the raw converter, like exposure.

### Build v21.0.6 (2026-11-27)

Shadows keep their colour when you brighten a picture in the Sony rendering.

- **No more grey shadows at high exposure.** The F828 fades colour out of its darkest tones to hide colour noise, and IDC raises that cut-off as exposure goes up. Brightening a picture therefore turned it grey from the shadows up: at +3 EV everything below about a quarter of full brightness, and at +5 EV most of the picture. The converter no longer applies the shadow cut-off at any exposure, in the preview or in exports.
- **The darkest tones differ slightly from IDC at 0 EV.** Tones below about 5 % brightness now keep the colour IDC fades out. Over every pixel, exports move 0.02 to 0.13 / 255 RMS further from IDC's own TIFFs on the three shots re-measured. The highlight colour fade and the colour kill on hard edges still work as IDC's do.
- Brightened high-ISO shots can show more colour speckle in the shadows than before. Colour noise in the Noise reduction section smooths it.
- The default rendering and the Lightroom profiles are unchanged.

### Build v21.0.5 (2026-11-27)

Smoother motion, a faster window and an easier way to find Appearance. The processing and the output are unchanged.

- **Panels slide in live.** The library, Develop panel and filmstrip used to slide in as a still picture of themselves, with the photo behind them frozen and dark corners outside their rounded edges, and only came alive once they stopped. They now move as themselves: the glass bends and reflects the photo behind it the whole way, with its rounded corners. The scope fades in the same way when you show it again, and so do menus, messages and sheets (with Lively motion they still pop open with a wobble).
- **No more trail behind the scope.** Dragging the scope away from a corner and letting go left copies of its shadow along the path it glided back on, until the photo was touched. Every shadow is now redrawn where it was and where it is on each step.
- **Appearance is easier to find.** A gear button at the right of the top bar (or Ctrl+,) opens the Appearance menu with the shortcuts and About. Clicking "F828 Converter" still works.
- **Sliders keep up with the mouse.** The quick 25 % draft shown while you drag used to be made on the window's own thread, so every slider step froze the window for about a tenth of a second. Drafts and the scope's histogram, waveform or vectorscope are now worked out on threads of their own; the slider, its readout and the rest of the window answer at once, and the picture follows as fast as the computer can make it. A draft no longer waits behind a full-size render either.
- **Less redrawing.** Moving the scope or a panel used to redraw every panel's shadow and every button over them on each step; only what changed is redrawn now, so dragging the scope and sliding a panel take a fraction of the work. The histogram's own sums are about twice as fast.

### Build v21.0.4 (2026-11-26)

A second design pass: calmer motion, quieter chrome and a real type scale. The processing and the output are unchanged.

- **Calm motion by default.** Motion in the Appearance menu is now Calm, Lively or Off. Calm eases every switch, slider, card, menu and panel into place without overshooting, and buttons shrink slightly when pressed instead of squashing. Lively is the jelly motion of v21.0 to v21.0.3. A setting of "off" from an earlier version stays off.
- **Keyboard shortcuts sheet.** F1 (or ?) lists every shortcut with its keys drawn as keycaps. It is also in the Appearance menu.
- **One Tick all button.** The library's Tick all and Untick all are one button that says what it will do; with a filter typed it ticks only the images shown.
- **Text sizes now apply.** A stylesheet rule forced every label to the same 13 px, so panel titles, sheet titles and notes all looked alike. Titles are larger again and notes smaller. The interface uses two weights (regular and medium) instead of three.
- **Quieter Export button.** The coloured glow and glossy shine under the primary button are gone; it is the accent colour with one neutral shadow.
- **Neutral surround.** Ambient light keeps the picture's brightness around it but only a trace of its colour, since a coloured surround shifts how the picture's own colours are judged.
- **Even spacing.** Margins, gaps and heights sit on a 4 px grid: the panels sit 8 px from the window edge, cards 8 px apart with 12 px corners, rows 32 px tall, and the top bar is 40 px.
- Preview quality has a gauge icon (the half-filled circle read as a contrast control).
- Quiet buttons (Reset edits, Tick all, Remove, segment labels) use the secondary text colour until hovered; text uses three colours instead of seven near-whites.

### Build v21.0.3 (2026-11-26)

A design polish of the interface. The processing and the output are unchanged.

- **Keyboard access everywhere.** F6 and Shift+F6 jump between the top bar, the library, the scope and the Develop panel; from there Tab and Shift+Tab step through every control in reading order, and Esc returns to the picture (where Tab hides the library again, as before). Tab in the "Filter by name" box or in a value box now moves to the next control instead of hiding the library. Menus keep the focus inside while open and hand it back to their button when they close.
- **Focus rings show for the keyboard only**, never after a click, and they show on every control: the switches (theirs was never drawn), the library list and the accent buttons (an accent ring on an accent button was invisible).
- Leaving a value box without typing no longer rounds the value: tabbing through the temperature turned 5509.7 K into 5510 K and white balance into Custom.
- The picture size in the top bar is grey again (a colour typo made it pale yellow).
- Section titles use sentence case like the rest of the app ("White balance", "Lens corrections").
- Folded sections say what they hold in a few words that fit ("3287 × 2460", "Edge-aware", "None") instead of dot-separated lists cut off with "...". "Off" now only means the section's switch is off.
- Highlight soft roll-off says "Adobe-style only" while a Sony colour mode is on, instead of showing a greyed switch with no reason.
- A disabled Export button turns plain grey instead of a dim blue with unreadable text.
- The export sheet no longer leaves large gaps around the file type notes, and the sync sheet has no empty band above its buttons.
- The colour pipeline in the export sheet reads as two lines with arrows instead of a monospaced list, and other status lines use commas instead of dots.
- The library says when the filter matches no file names; the empty window's text is shorter, and the zoom readout no longer shows a stray dash before a picture is open.

### Build v21.0.2 (2026-11-26)

Liquid glass. The processing and the output are unchanged.

- **The glass now bends light like real glass.** Each panel's rim is shaped like the rounded edge of a thick glass slab, and the picture behind it is bent the way such an edge would bend it: pulled in and curved around the corners, folding over at the very rim.
- **Colours split at the rim.** Red, green and blue bend by slightly different amounts, so edges in the picture fringe with colour where they cross the rim, like light through a prism.
- **The edges reflect what is around them.** The outer rim mirrors the picture just outside the panel, brightest at the top left and the bottom right, so it changes as you move the picture instead of being a drawn border.
- "Edge refraction" in the Appearance menu now sets all three (0 % turns the bending and colour split off).
- Panning and zooming stay as fast as in v21.0.1: the new glass is worked out on the small blurred copy and, with Numba installed (as in the .exe), compiled.

### Build v21.0.1 (2026-11-26)

Fixes for v21. The processing and the output are unchanged.

- **The library is remembered.** The folders and files you add come back the next time the app starts, with the image you had open, and so does the "Include subfolders" switch. Images you remove stay removed, and new raws dropped into a remembered folder show up on the next start.
- **Switches move when clicked.** The knob of every switch (the section switches and the ones in Develop and Export) stayed where it was although the setting changed.
- **Zooming and moving the picture respond at once.** The scroll wheel and the zoom slider no longer glide to each step, a click on the picture no longer redraws the window, and each frame of a zoom or a drag takes about 40 % less time (the backdrop, shadows, glass and scope curves are drawn once and reused, and panels the picture is not under are left alone). The zoom buttons, Fit and 1:1 still glide, in about 0.2 s instead of 0.6 s.
- The top bar no longer squeezes its groups into each other in narrow windows or with the export preview on: it drops the button labels, then the picture size, then the app name, until everything fits.
- A file that cannot be opened now says why in plain words (moved or deleted, empty, or not an F828 raw) instead of a code such as b'Unsupported file format or not RAW file'.
- The open image's thumbnail no longer stays blank when it is opened with Before, the export preview or the crop tool on.
- Drop shadows sit exactly under their panels (they were a few pixels off on large panels).

## v21.0.0 (2026-11-16)

A new interface. The processing and the output are unchanged from v20.1.

- **The picture fills the window.** Clear glass panels float over it: the library on the left, Develop on the right, the tools along the top. The glass bends the picture at its rim like a drop of water and lays a light smoke tint over the middle, with no border. Tab hides the library, Shift+Tab the Develop panel.
- **Appearance menu** (click "F828 Converter"): accent colour, panel and toolbar glass, card shade, blur, rim strength, the ambient light behind the picture, the filmstrip and motion. A standard Windows title bar is one switch away.
- **Everything moves on springs.** Switches, buttons, section cards, menus, panels and the scope bounce into place, and a slider's knob is a droplet that stretches as you drag it and settles when you let go. The Appearance menu or Windows' own animation setting turns motion off.
- **New starting settings:** Sony Real colour, As shot white balance, the edge-aware demosaic, the camera's black level, and everything else off or neutral (highlight roll-off off). For exports that match IDC's own files exactly, choose the IDC demosaic under Sensor (or save it as your default). The "..." button in Develop saves your current settings as the starting settings for new images, or goes back to the built-in ones. Crop and straighten are never saved.
- **The preview opens at 100 %** with "draft while adjusting" on.
- **A movable scope.** The histogram floats over the picture: drag it anywhere and it springs into the nearest corner. Right-click it (or select it and press Enter) for its size, channels, linear or log scale, resolution and clipping markers, or switch it to a waveform, RGB parade or vectorscope. H shows and hides it.
- **Develop sections** fold open and shut, show a summary when folded, and each has its own on / off switch (to compare without losing the values) and reset.
- **Undo and redo** per image (Ctrl+Z, Ctrl+Y or Ctrl+Shift+Z), and **Before** (\\) shows the starting settings with your crop.
- **Filmstrip:** with the library hidden, thumbnails run along the bottom, with sync and export for ticked images.
- Export and sync open as sheets over the window. Export progress and results appear in a small card at the bottom with Cancel, Open folder and Details.

## v20.1.0 (2026-10-19)

Faster, with exactly the same output.

- **About 4x faster full-size exports with Sony colour** (4.8 s to 1.2 s for an F828-sized frame on a 4-core machine). IDC's colour processor, its 16-bit output step and its demosaic are compiled with Numba. The numpy versions stay as the reference: every export and preview variant tested is identical to v20 byte for byte.
- **Faster opening and previews.** IDC's demosaic is about 3x faster, and the preview's downsizing, black subtraction and curve encoding now run on every core.
- The first launch compiles the fast paths in the background (about 15 s) and keeps them on disk. Without Numba (running from source) the app works as before, at v20's speed.

## v20.0.0 (2026-10-18)

First public release. Versions 1 to 19 were private.

- **IDC's own demosaic**, recreated and now the default. In the default rendering it gives about 40 % less colour noise in the shadows than the edge-aware demosaic and no colour fringes on fine lines.
- **Sony colour in IDC's own arithmetic.** Full-size exports and their export preview run IDC's colour processor bit for bit: integer steps, 8-bit luma and chroma, 4:2:2 chroma, the luma noise filter and the 16-bit output step. They match IDC SR's own TIFFs to 0.64/255 RMS over every pixel of 11 test shots and 0.10/255 on flat colour. The live preview keeps a faster floating-point version (0.2/255 on flat colour).
- IDC re-maps four of the colour processor's thresholds on every render; the converter now does too, which gives deeper shadow colour. The output factor is exactly 255.5/257.
- **IDC's white-balance presets** with Sony colour: daylight, cloudy, shade, tungsten, fluorescent and flash.
- **Edge-aware demosaic fixed.** It had fallen back to bilinear on every F828 file. It is also 2.5x faster.
- **Export preview:** shows the picture exactly as the export file will hold it (format, quality or target size, bit depth, colour space, resize, output sharpening), with its file size and what compression changed.
- **New export dialog** with presets, JPEG XL, JPEG 2000, OpenEXR and BMP alongside TIFF, DNG, PNG, JPEG, WebP and AVIF, resizing, output sharpening, file-size targets and metadata choices.
- **Lightroom / Camera Raw camera profiles** fitted to IDC's Real and Standard. A DNG can embed one with the shot's exposure, so Lightroom renders it as IDC does (within about 0.4/255 on smooth areas in Adobe's DNG SDK renderer).
- **Lens and cleanup tools:** lateral chromatic aberration correction, purple and green fringe removal, colour noise reduction, hot and dead pixel removal. The slow tools use every core.
- **License and packaging:** released under PolyForm Noncommercial 1.0.0. The interface moved from PyQt6 (GPL) to PySide6 (LGPL) so it can carry that license. The release .exe leaves out HEIF export, because the HEIF library's binaries are GPL.
