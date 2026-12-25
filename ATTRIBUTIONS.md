# ATTRIBUTIONS

Every model, dataset, map source and 3D/font/audio asset used by FixFirst must have a row here before it ships (see the `licence-check` skill). Keep replaced rows with a "replaced by" note rather than deleting history.

| Asset / model / dataset | Version or revision | Source URL | Licence | How used | Status |
|---|---|---|---|---|---|
| Open Repair Alliance data | v0.3, aggregate 202607 (eee) | https://github.com/openrepair/data | CC BY-SA 4.0 | core data bank: similar-case retrieval + outcome-prediction training/eval | **adopted** |
| OpenStreetMap / Overpass / Nominatim | live service (keyless, free) | https://www.openstreetmap.org/copyright | ODbL (data) | live "repair shops near me" lookup (`GET /api/nearby`): Nominatim geocodes the postcode (one cached call/request, descriptive User-Agent per its [usage policy](https://operations.osmfoundation.org/policies/nominatim/), no autocomplete/bulk); Overpass returns nearby repair places. Additive only — core diagnosis never depends on it. UI credits "© OpenStreetMap contributors, ODbL". | **adopted** |
| OpenStreetMap standard tile layer | live service (keyless) | https://operations.osmfoundation.org/policies/tiles/ | ODbL (data) / tile usage policy | base map tiles for the nearby-shops map (`ShopMap`), light demo use only (no bulk/offline caching); each map shows the required "© OpenStreetMap contributors" credit. Additive only. | **adopted** |
| Leaflet | ^1.9.4 | https://leafletjs.com | BSD-2-Clause | interactive map widget rendering the nearby-shop markers (`apps/web` `ShopMap`); dynamically imported so it stays out of the initial bundle. Additive only. | **adopted** |
| sentence-transformers/all-MiniLM-L6-v2 | revision pinned at adoption | https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 | Apache-2.0 | sentence embeddings for similar-case retrieval (S2, production) | **adopted** |
| _(candidate)_ paraphrase-multilingual-MiniLM-L12-v2 | revision pinned at adoption | https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | Apache-2.0 | multilingual embeddings | not adopted (English-only MVP → replaced by all-MiniLM-L6-v2) |
| _(candidate)_ multilingual-e5-small | revision pinned at adoption | https://huggingface.co/intfloat/multilingual-e5-small | MIT (VERIFY on card) | alternative embeddings | candidate |
| _(candidate)_ LLM (OpenAI-compatible hosted) | provider + model id at adoption | provider dependent | VERIFY (terms + data-use) | report explanation only (numbers injected by code) | candidate |
| _(candidate)_ CLAP | laion/clap-htsat-* revision | https://huggingface.co/laion/clap-htsat-fused | VERIFY before adoption | zero-shot audio sound-type labels (Could) | not adopted |
| _(candidate)_ ESC-50 (audio test clips) | — | https://github.com/karolpiczak/ESC-50 | CC BY-NC (per-clip) | non-commercial audio sanity-set test use only | not adopted |
| React + ReactDOM | ^18.3 | https://react.dev | MIT | web app UI framework | **adopted** |
| Vite + @vitejs/plugin-react | ^5.4 / ^4.3 | https://vitejs.dev | MIT | web app build tool + dev server | **adopted** |
| TypeScript | ^5.6 | https://www.typescriptlang.org | Apache-2.0 | web app language | **adopted** |
| Tailwind CSS + autoprefixer + PostCSS | ^3.4 / ^10.4 / ^8.4 | https://tailwindcss.com | MIT | web app styling | **adopted** |
| react-router-dom | ^6.26 | https://reactrouter.com | MIT | web app client-side routing | **adopted** |
| ESLint + typescript-eslint | ^9.13 / ^8.10 | https://eslint.org | MIT | web app linting | **adopted** |
| Vitest + jsdom | ^2.1 / ^25.0 | https://vitest.dev | MIT | web app unit tests | **adopted** |
| scikit-learn | 1.7.2 | https://scikit-learn.org | BSD-3-Clause | TF-IDF + logistic-regression outcome model, calibration, metrics (S2/S3) | **adopted** |
| sentence-transformers | 5.1.2 | https://www.sbert.net | Apache-2.0 | loads the embedding model for retrieval (S2) | **adopted** |
| SciPy | 1.16.2 | https://scipy.org | BSD-3-Clause | numerical support for the model stack | **adopted** |
| NumPy | 2.5.5 | https://numpy.org | BSD-3-Clause | arrays + exact-cosine retrieval index | **adopted** |
| pandas | 3.1.2 | https://pandas.pydata.org | BSD-3-Clause | data cleaning + ingestion (S1) | **adopted** |
| PyArrow | 26.0.1 | https://arrow.apache.org | Apache-2.0 | Parquet I/O for the cleaned case bank | **adopted** |
| FastAPI | 0.115.6 | https://fastapi.tiangolo.com | MIT | diagnosis API (S0/S5) | **adopted** |
| Uvicorn | 0.34.0 | https://www.uvicorn.org | BSD-3-Clause | ASGI server for the API | **adopted** |
| Pydantic | 2.10.4 | https://docs.pydantic.dev | MIT | request/report schema validation | **adopted** |
| PyYAML | 6.0.2 | https://pyyaml.org | MIT | loads the deterministic safety rules/actions (S4) | **adopted** |
| httpx | 0.28.1 | https://www.python-httpx.org | BSD-3-Clause | OpenAI-compatible LLM client (explanation only) | **adopted** |
| python-multipart | 0.0.20 | https://github.com/Kludex/python-multipart | Apache-2.0 | multipart form / file-upload parsing (intake) | **adopted** |
| Pillow | 13.0.0 | https://python-pillow.github.io | MIT-CMU (HPND) | EXIF-safe image load + metadata/GPS strip (ml/vision photo evidence) | **adopted** |
| librosa | 0.11.0 | https://librosa.org | ISC | CPU spectral features → audio descriptor flags (ml/audio) | **adopted** |
| numba + llvmlite | pulled by librosa 0.11.0 | https://numba.pydata.org | BSD-2-Clause | JIT compilation underlying librosa's feature extraction | **adopted** |
| SoundFile (PySoundFile) | 0.13.1 | https://github.com/bastibe/python-soundfile | BSD-3-Clause | wav/flac audio decode backend for librosa | **adopted** |
| libsndfile | bundled by SoundFile wheel | https://libsndfile.github.io/libsndfile/ | LGPL-2.1-or-later | native audio I/O used by SoundFile (dynamically linked) | **adopted** |
| imageio-ffmpeg | 0.6.0 | https://github.com/imageio/imageio-ffmpeg | BSD-2-Clause | bundles an ffmpeg binary for mp3/m4a decode (no system ffmpeg on this machine) | **adopted** |
| ffmpeg (binary, via imageio-ffmpeg) | LGPL build shipped in imageio-ffmpeg 0.6.0 | https://ffmpeg.org | LGPL-2.1-or-later | decodes compressed audio clips to PCM for librosa | **adopted** |

Notes:
- Derived artefacts (cleaned ORA subset, embeddings, trained model) are adaptations of CC BY-SA 4.0 data → publish only with attribution under the same licence; raw data stays out of git.
- Prefer MIT/Apache-2.0. Non-commercial or research-only licences are blockers for the public demo — flag before adoption.
