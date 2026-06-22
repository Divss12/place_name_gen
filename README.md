# Place Name Generator

A fully static, client-side web app that generates fictional place names using a character-level n-gram model trained on real geography data.

## Quick start

### 1. Run the data pipeline (once)

```bash
cd data-pipeline
pip install -r requirements.txt
cd ..
python data-pipeline/preprocess.py
```

This reads `archive/names.csv` (GeoNames data, not committed) and writes shards + manifest to `web/public/data/`.

### 2. Run the web app

```bash
cd web
npm install
npm run dev        # development server at localhost:3000
npm run build      # static export to web/out/
```

## Project structure

```
namegen.py              Original Python n-gram script (reference + future model training)
data-pipeline/
  feature_map.py        GeoNames feature class/code → friendly place-type labels
  preprocess.py         CSV → gzipped per-(country,type) shards + manifest.json
web/
  app/
    page.tsx            Generator page (main UI)
    explainer/page.tsx  How-it-works + future models writeup
  src/
    core/               Framework-agnostic model engine (types, ngram, sampling)
    workers/            Web Worker: training & generation off the main thread
    data/               Manifest + shard loader (lazy-fetched)
    components/         UI components + visualizations
    hooks/              useNgramWorker (worker ↔ React bridge)
  public/data/          Generated shards (gitignored, run pipeline to produce)
```

## Adding to a portfolio

1. Uncomment `basePath: "/place-name-gen"` in `web/next.config.mjs`.
2. Run `npm run build` — output is in `web/out/`.
3. Copy `web/out/` to your portfolio's static output or reference it as a sub-path.

## Data attribution

Place name data from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
