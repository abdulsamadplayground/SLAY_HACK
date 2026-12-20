# ATTRIBUTIONS

Every model, dataset, map source and 3D/font/audio asset used by FixFirst must have a row here before it ships (see the `licence-check` skill). Keep replaced rows with a "replaced by" note rather than deleting history.

| Asset / model / dataset | Version or revision | Source URL | Licence | How used | Status |
|---|---|---|---|---|---|
| Open Repair Alliance data | v0.3, aggregate 202607 (eee) | https://github.com/openrepair/data | CC BY-SA 4.0 | core data bank: similar-case retrieval + outcome-prediction training/eval | **adopted** |
| OpenStreetMap / Overpass / Nominatim | live service | https://www.openstreetmap.org | ODbL (data) | nearby repair-business listings (Should) | planned |
| _(candidate)_ paraphrase-multilingual-MiniLM-L12-v2 | revision pinned at adoption | https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | Apache-2.0 | sentence embeddings for retrieval | candidate |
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

Notes:
- Derived artefacts (cleaned ORA subset, embeddings, trained model) are adaptations of CC BY-SA 4.0 data → publish only with attribution under the same licence; raw data stays out of git.
- Prefer MIT/Apache-2.0. Non-commercial or research-only licences are blockers for the public demo — flag before adoption.
