# Sujan's notebook — editable source

This is a portable copy of the portfolio source, including its active custom
handwriting webfont, project content, trained digit model, and assets.

## Run locally

From this extracted folder, run:

```sh
python3 -m http.server 8080 --directory dist
```

Then open http://localhost:8080 in your browser. No npm installation or build
is needed. Use the local server instead of opening index.html directly, since
the site loads content and model data with fetch.

## Where to edit

| File | What it controls |
| --- | --- |
| dist/content/portfolio.json | Your introduction, project selection, order, text, links, and notebook entries |
| dist/styles.css | Paper tint, grain, handwriting sizes, spacing, responsive layout, and underlines |
| dist/app.js | Page layouts, routing, interactions, and illustrations |
| dist/index.html | Page shell, title, description, font preload, and navigation |
| dist/model.js | Browser preprocessing and inference for the digit recognizer |
| dist/assets/ | Fonts, model weights, underline SVGs, and favicon |
| typography/ | Font construction scripts and the alphabet crop manifest |
| tests/ | Checks and Python-reference fixtures for the browser inference port |

The active font is SujanNotebook-Alphabet.woff. Earlier font experiments are
retained as references; the CSS selects the active version. The raw handwriting
photographs are not part of the site source; font regeneration needs your
original alphabet image as described in the script.

For a new project, copy an existing project object in portfolio.json, give it a
unique id, and edit its fields. Set featured to true for the homepage and visible
to false to hide it. Array order controls the work index.

## Checks

Node.js is only needed if you want to run the existing checks:

```sh
node tests/check.mjs
```

## Hosting and live edits

Publish the dist folder as a static site.

For GitHub Pages: create a public repository named sujansil.github.io and upload
all contents of dist/ directly into its root, including assets/ and content/.
Then choose Settings > Pages > Deploy from a branch > main > /(root) > Save.
Your portfolio will be available at https://sujansil.github.io.
For later changes, edit this source and upload the updated dist/ contents again. Fragment routes do not need server
rewrite rules. Local edits do not automatically change the hosted ChatGPT Site.
This export intentionally excludes its deployment identity and Git configuration.
No account credentials or hosting tokens are required to run this copy.


---

# Sujan's notebook

A buildless portfolio using Sujan's own digitized handwriting, warm paper, fine rules, and restrained grain. The handwriting is loaded locally at weight 400; synthetic bold is disabled, including on the masthead.

## Edit the collection

All project and notebook content lives in `dist/content/portfolio.json`.

- Change the order of `projects` to reorder the index.
- Set `featured: true` to include an entry on the homepage.
- Set `visible: false` to remove a project from the public-facing collection.
- Edit `links`, `sections`, and `tags` without touching layout code.
- Add notebook pages to `notes`; their `related` value links to a project ID.
- Update the profile, about text, and contact link in `profile`.

The current selection is provisional. It is based on the publicly accessible repositories at `github.com/sujansil`, reviewed on 20 December 2026. The projects' `sources` fields identify their supporting documents. Repository descriptions are not independent audits of those projects. The site does not claim that old deployment URLs are still live.

## Local preview

Serve `dist` with a static web server, for example:

```sh
python3 -m http.server 8080 --directory dist
```

Open the displayed local address. Routing uses fragments, so project and note links work without server rewrites. No npm installation or build is required.

## Recognizer

The model asset is the user's public checkpoint from `sujansil/HandWritten_Digit_Recognizer/model_full_best.json`, blob SHA `5f2d4cc02480ad4c6d6cbcf8cc6f224407bb059e`. It is packaged locally and fetched only when a prediction is requested. Drawings and inference stay inside the browser. No API, telemetry, or third-party model service is used.

`dist/model.js` ports the original area-resampling, centering, and forward pass. It preserves Python's ties-to-even rounding and grouped mass sum. The check suite compares the JavaScript results with fixtures generated from the original Python preprocessing and direct Python inference.

The checkpoint's reported MNIST accuracy is attributed to the repository. This site does not re-run the full MNIST evaluation or imply that benchmark accuracy applies to every visitor's drawing.

## Checks

```sh
node --check dist/app.js
node --check dist/model.js
node tests/check.mjs
```

## Handwriting and authorship

`SujanNotebook-Alphabet.woff` is the active typeface. Its 52 letters, ten digits and five punctuation marks are traced from the isolated alphabet sheet supplied by Sujan on 20 December 2026. The crossed-out samples and commas between the digits are excluded. The 0 is taken from the final written 10. Other symbols retain the earlier font's coverage.

Continuous-tone contour tracing preserves the shape of each pen mark with light edge smoothing. The letter's aspect ratio is preserved when setting its typesetting size; there is no standardized redraw. Natural irregularity and loop shapes remain visible. `typography/alphabet_glyphs.json` records the source crops, and `typography/alphabet_font.py` rebuilds the font from an upright 1280 × 720 source copy. That private source photo is not included among the website assets.

The notebook heading style uses restrained single and double underline strokes inspired by the user's earlier handwritten notes. It is implemented as page styling rather than baked into letter glyphs.

Earlier typeface experiments remain as source references and are no longer loaded. Handwriting remains the default; the optional reading font still works for long paragraphs.

The website, the explanatory notebook pages, and the font were prepared with AI assistance. The source projects belong to the repositories linked from each entry. The notebook pages are new project-based explanations, not invented historical journal entries.

The Site deployment is private to its owner until its audience is explicitly changed. The original GitHub repositories are read-only inputs to this build.
