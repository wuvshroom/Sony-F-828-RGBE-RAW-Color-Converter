Version 21.1.4 of the Sony F-828 RGBE RAW Color Converter, the second release of the v21 interface. It brings masks (brush, linear and radial), Image Data Converter's tone curve, contrast and saturation worked out exactly as IDC does them, Lightroom-style Tone and Presence sliders, a sharper gradient demosaic, star ratings and flags, presets and copy / paste of settings, edits kept between sessions, real liquid glass that bends and splits light at its rims, and a long list of fixes. Every change since v21.0.0 is listed below.

## Download

- **f828_converter.exe**: Windows 10 and 11, no install needed. The .exe is unsigned, so SmartScreen may warn: click More info, then Run anyway.
- **Sony DSC-F828 IDC Real.dcp** and **Sony DSC-F828 IDC Standard.dcp**: camera profiles for Lightroom and Camera Raw. Copy them into `%APPDATA%\Adobe\CameraRaw\CameraProfiles`.
- **f828-lightroom-profiles-v21.1.4.zip**: both profiles plus `f828_xmp.py` and its README, for setting each shot's real as-shot white balance in Lightroom.

## New features

### Editing

- **Masks (local adjustments).** A new Masks section in Develop and a mask tool in the top bar. Brush (K) paints where a change goes, Linear (M) is a gradient you drag from full effect to none, Radial (Shift+M) is an oval dragged out from its middle. Each mask has its own Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Temperature, Tint, Saturation, Texture, Clarity and Dehaze, plus Invert, an on / off switch and delete. Up to 64 masks per image, applied in the order they were made.
- **Mask handles on the picture.** Every mask shows a pin. A linear gradient shows three lines (move, fade, turn); a radial one shows its outline, four size handles and a dashed ring where the fade starts, with Feather for softness. Esc gives up a new mask, then leaves the tool.
- **Mask brush.** Size and Feather in the section, or [ and ] for size, with an outline under the pointer showing both. Alt (or Erase) takes paint away. K starts a new brush mask.
- **Red mask overlay.** The selected mask's reach is tinted red, as in Lightroom; O or "Show overlay" turns it off. It is never in the scope, thumbnails or exports.
- **Masks stay on the scene.** They are pinned to the raw frame, so they follow rotation, mirroring, straightening and crop, in every preview size and export, in both renderings. They are saved with the edits, undoable, switch off with their section and in Before, and can be copied, pasted, synced and kept in presets (a new "Masks (local adjustments)" group, unticked at first). They are never part of the defaults. A DNG stays raw and leaves them to the raw converter.
- **Image Data Converter's tone curve.** A new Tone curve card under Colour, with Brightness, Red, Green and Blue curves, like IDC's Tone Curve palette. Click to add a point (up to seven per curve), drag to move, drag off or double-click to remove; with the graph focused, arrow keys move a point (Shift for bigger steps), [ and ] pick the previous or next point, Delete removes it. The other bent channels show faintly and the histogram sits behind the curve. The tables are made on IDC's own 0 to 511 grid exactly as IDC makes them, quirks included, and with Sony colour they are applied where IDC applies them (brightness on the luma before RGB, red, green and blue after). With Adobe-style colour they act on the finished picture.
- **Contrast and Saturation as IDC does them.** Contrast pulls the camera processor's brightness table towards Sony's S curve (+) or flat curve (-); Saturation moves its four colour-difference gains towards their maximum (+) or zero (-100 is black and white). They are worked out in IDC's own arithmetic for every slider value, so with Sony colour a full-size export with Contrast or Saturation matches IDC's own file bit for bit, and the preview follows within 0.6 to 0.8 / 255. In the Adobe-style rendering and in masks the same table and gains act on the finished picture. Both now sit in the Colour card, next to the rendering they belong to.
- **Tone sliders.** The Light section is now Tone: Exposure, Contrast, Highlights, Shadows, Whites and Blacks (-100 to +100), then the black point and switches as before. Highlights and Shadows go by the brightness around each pixel (edge-preserving), so detail stays and strong edges get no halos.
- **Presence section.** Texture (fine detail), Clarity (mid-tone local contrast, edges kept) and Dehaze (removes haze, or adds an even veil of it).
- Tone and Presence work in both renderings, every preview size and exports, after noise reduction. They are per image, sync and copy in their own groups, switch off with their section and count towards saved defaults. A DNG leaves them to the raw converter.
- **Gradient demosaic.** A fourth choice under Sensor (advanced), and the sharpest. It treats the green and emerald photosites together as one sharp brightness checkerboard and fills colour along edges from it. On nine F828 scenes with known true colour it is 1.9 dB closer than edge-aware and 6.9 dB closer than bilinear, closer on every scene, and fine brick and mortar lines are visibly crisper. About 6 seconds per full-size picture on a 4-core machine. Details in [docs/demosaic-research.md](https://github.com/wuvshroom/Sony-F-828-RGBE-RAW-Color-Converter/blob/main/docs/demosaic-research.md).

### Library and workflow

- **Edits are kept when you close the app.** Every Develop setting, crop, rotation and section switch of each edited image is saved a moment after you stop editing and when the app closes, in `%APPDATA%\F828 RGBE Converter\edits.json`. Nothing is written next to your raw files. A raw in a moved or copied folder gets its edits back when its name, size and date match. Removed images keep their edits for when they are added again. A damaged edits file opens as no edits; if the folder cannot be written to, the app says so once.
- **The library is remembered.** Folders and files you add come back on the next start, with the image you had open and the "Include subfolders" switch. Removed images stay removed, and new raws in a remembered folder show up on the next start.
- **Star ratings and flags.** Keys 0 to 5 rate (0 clears), P picks, X rejects, U clears the flag, as in Lightroom; the number pad works too. With several library rows highlighted, a rating or flag goes to all of them. Ratings and flags are kept with the edits.
- **Ratings on thumbnails.** Library rows show stars, the flag and a mark for edited images; the filmstrip shows them on each thumbnail; rejected images are dimmed; the open image's rating and flag show next to its name in the top bar.
- **Rating by clicking.** The stars and flag under a name can be clicked, but only on the open photo's row, which is the only row that shows their outlines. A click on another row just opens that photo. Clicking the same star again clears the rating.
- **Ratings can be switched off.** "Ratings and flags" in the Appearance menu hides stars and flags everywhere, turns off their keys and takes them out of Show and Sort, losing nothing. "Rate by clicking the stars" off leaves rating to the keys only.
- **Show and sort the library.** Show: all, picks, not rejected, unflagged, rejected, 1 to 5 stars and up, unrated, edited or not edited. Sort: name, date taken, rating, flag or edited first, with a reverse button. The count says how many are shown, and Tick all ticks only those. Both choices are remembered.
- **Copy and paste settings.** Ctrl+Shift+C picks which groups of the open image's settings to copy; Ctrl+Shift+V pastes them onto the open image (one undo step, switching on any section it changes) or every highlighted image. Sync and Copy remember your last choice of groups.
- **Presets.** A Presets menu at the top of Develop: save the current settings under a name with the groups it holds, apply one in a click to the open or every highlighted image, delete one with its × (with Undo for a few seconds). As-shot and auto white balance are measured again per image.
- **Export file name template.** "Name suffix" is now a template with buttons for Name, Date (taken), Time, Number (001, 002 …) and Folder, and an example of the result. An older suffix carries over (`_edit` becomes `{name}_edit`).
- **Export progress on the taskbar.** The app's taskbar button fills green as a batch exports, turns red if some images failed, and flashes when an export finishes while you are in another window.
- **Compare slider in the export preview.** "Compare with the preview" shows a slider on the picture: the preview on the left, the export file on the right (or what compression changed). Drag it, or double-click to centre it. The switch is remembered.
- **Keyboard shortcuts sheet.** F1 (or ?) lists every shortcut with keycaps. It is also in the Appearance menu.
- **Keyboard access everywhere.** F6 and Shift+F6 jump between the top bar, library, scope and Develop; Tab and Shift+Tab step through every control in reading order; Esc returns to the picture. Menus keep focus inside while open and hand it back when they close.

### Interface

- **Real liquid glass.** Each panel's rim is shaped like the rounded edge of a thick glass slab and bends the picture behind it the way such an edge would, folding over at the very rim. Red, green and blue bend by slightly different amounts, so edges fringe with colour like light through a prism, and the outer rim mirrors the picture just outside the panel, so it changes as the picture moves. "Edge refraction" in the Appearance menu sets all three (0 % turns them off).
- **Glass menus.** The export preview, quality, scope, presets, defaults and appearance menus bend the picture and panels behind them like the rest of the interface, with tint following the panel glass setting.
- **Glass drop-down lists.** Every drop-down opens a glass list: an accent bar on the current entry, one highlight for mouse and arrow keys, Enter picks, Esc closes, typing a letter jumps to an entry, unavailable entries are skipped, long lists scroll.
- **Glass message sheets.** File, export folder and export errors come up as sheets with any details under the message and a Copy details button. Enter presses the focused button in every sheet.
- **Corner radius setting.** "Corner radius" in the Appearance menu sets every rounded corner from square (0 %) to 150 %. The default is 75 % of the v21.0.0 radii (panels 15 px, cards 9, menus 10.5, buttons and fields 6). Switches, knobs and other round shapes stay round.
- **Flick the scope.** Let go of the scope while it is still moving and it glides on to the corner most nearly in the direction of the flick. A new "Moving it" part of the scope's options sets "Flick to a corner", Momentum, Glide speed and Bounce.
- **Calm, Lively or Off motion.** Calm (the new default) eases every switch, slider, card, menu and panel into place without overshooting, and buttons shrink slightly when pressed. Lively is the jelly motion of v21.0.0. An earlier "off" setting stays off.
- **Appearance gear.** A gear at the right of the top bar (or Ctrl+,) opens the Appearance menu with the shortcuts and About. Clicking "F828 Converter" still works.

## Changes

- **1:1 zoom is now Z** (Z again goes back to Fit), as in Lightroom, since 1 now rates.
- **The export preview keeps the zoom.** Turning it on or off, or changing its format or the export settings, keeps the picture where it was at the same size on screen. When the export is smaller than the picture, the zoom percentage counts the export's pixels.
- **Brightening no longer turns shadows grey.** The camera's shadow colour cut-off, which IDC raises with exposure (at +3 EV everything below about a quarter of full brightness went grey), is left out at every exposure. Tones below about 5 % now keep a little colour IDC fades out (0.02 to 0.13 / 255 RMS further from IDC's TIFFs), and brightened high-ISO shots can show more colour speckle, which Colour noise reduction smooths. The highlight colour fade and the colour kill on hard edges still work as IDC's do.
- **DNGs with the Sony look match IDC more closely.** Shots IDC renders darker than the profile expects are now darkened in the DNG's pixel values with BaselineExposure 0, instead of a negative BaselineExposure that Adobe's renderer applies by bending the curve. Against IDC's TIFFs the DNG with the IDC demosaic now misses by 0.28 RMS median and 0.61 worst (was 0.39 and 0.85). Positive offsets stay as BaselineExposure, and mosaic DNGs are unchanged.
- Thumbnails of images that are not open now show their Tone and Presence settings and masks.
- The export preview steps aside while the mask tool is on, as it does for crop.
- Copy settings, Sync and presets have a "Colour: rendering, contrast, saturation" group and a "Tone curve" group. Presets saved before still work.
- One Tick all button replaces Tick all and Untick all and says what it will do; with a filter typed it ticks only the images shown.
- Quieter Export button: no coloured glow or gloss, just the accent colour with one neutral shadow.
- Neutral surround: ambient light keeps the picture's brightness but only a trace of its colour.
- Even spacing on a 4 px grid: panels 8 px from the window edge, cards 8 px apart, rows 32 px, top bar 40 px.
- A real type scale: titles larger, notes smaller, two weights instead of three, three text colours instead of seven near-whites. Quiet buttons use the secondary text colour until hovered.
- Section titles in sentence case ("White balance", "Lens corrections").
- Folded sections say what they hold in a few words that fit ("3287 × 2460", "Edge-aware"). "Off" only means the section's switch is off.
- Highlight soft roll-off says "Adobe-style only" while a Sony colour mode is on, instead of a greyed switch.
- The colour pipeline in the export sheet reads as two lines with arrows; status lines use commas instead of dots.
- Preview quality has a gauge icon (the half-filled circle read as a contrast control).
- The library says when the filter matches no file names; the empty window's text is shorter.
- The top bar fits narrow windows and the export preview: it drops button labels, then the picture size, then the app name, instead of squeezing groups together.

## Speed

- Zooming and dragging the picture respond at once: the scroll wheel and zoom slider no longer glide, a click on the picture no longer redraws the window, and each frame of a zoom or drag takes about 40 % less time. Zoom buttons, Fit and 1:1 glide in about 0.2 s instead of 0.6 s.
- Sliders keep up with the mouse: drafts and the scope are worked out on threads of their own, so the window never freezes while you drag, and a draft no longer waits behind a full-size render.
- Moving the scope or a panel redraws only what changed. The histogram's sums are about twice as fast.
- With masks on, moving a mask or its sliders only redoes the masks.
- The new glass is worked out on the small blurred copy and compiled with Numba, so it costs nothing while panning.

## Bug fixes

- Switch knobs did not move when clicked, although the setting changed.
- Panels slid in as a still picture of themselves, with the photo behind frozen and dark square corners; they now move live with their glass working the whole way.
- Dragging the scope away from a corner left copies of its shadow along its path.
- Menus showed a flat black body because the picture behind them was taken from the wrong place.
- Clicking a photo's row in the library could rate it by accident; double-clicks could too.
- Leaving a value box without typing rounded its value (5509.7 K became 5510 K and white balance became Custom).
- Tab in the "Filter by name" box or a value box hid the library instead of moving on.
- Focus rings were missing on switches, the library list and accent buttons, and showed after mouse clicks.
- The picture size in the top bar was pale yellow instead of grey.
- A disabled Export button was dim blue with unreadable text; it is now plain grey.
- A stylesheet rule forced every label to 13 px, so titles and notes looked alike.
- Files that could not be opened showed a code such as `b'Unsupported file format or not RAW file'` instead of a plain reason.
- The open image's thumbnail stayed blank when opened with Before, the export preview or the crop tool on.
- Drop shadows were a few pixels off on large panels.
- The export sheet left large gaps around the file type notes, and the sync sheet had an empty band above its buttons.
- The zoom readout showed a stray dash before a picture was open.
- Two images of one export could get the same file name with "Replace files that already exist" on.
- Contrast and Saturation were applied to the finished picture with a curve through ten of IDC's 80 points: 0.5 to 3.4 / 255 RMS off, and up to 100 / 255 on very saturated colours at +100.
- Turning the export preview on or off jumped back to Fit.
- Negative-exposure DNG shots had highlights about 1/255 too bright in Adobe's renderer.

## Lightroom profiles

- The two .dcp profiles are unchanged: rebuilt from scratch they come out byte-identical, and bigger tables or more fitting passes did not get closer to IDC.
- `f828_dcp.py` always fits with IDC's colour fade in deep shadows, which the converter's own rendering leaves out since this release.
- `dcp_validate.py --dng` checks the converter's DNG export end to end.
- The profile README explains where the remaining error comes from.

The build-by-build history is in [CHANGELOG.md](https://github.com/wuvshroom/Sony-F-828-RGBE-RAW-Color-Converter/blob/main/CHANGELOG.md).

## Known issues

- The camera profiles for Lightroom Classic are very much a work in progress and not recommended for use.
- Various UI and visual consistency bugs, as well as some features not applying.
- Dark-to-mid flat areas are 0.2 to 0.5 / 255 low in the dominant colour on some strongly red or blue shots.
- The gradient and edge-aware demosaics do not match IDC's own files exactly with Sony colour; the IDC demosaic does.
- HEIF export is not in the .exe (the HEIF library's binaries are GPL). It works when running from source with `pillow-heif` installed.

## License

Free for noncommercial use under PolyForm Noncommercial 1.0.0. Selling it, a modified version, or paid support is not permitted. Not affiliated with Sony.
