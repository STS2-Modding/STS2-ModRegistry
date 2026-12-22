# Web サイト / Website

`web/` is a static site (Vue 3 + TypeScript + Vite) for browsing and searching `registry.json`.
It is an unofficial community project and is not affiliated with Mega Crit.

- Site: https://sts2-modding.github.io/STS2-ModRegistry/
- **Fixed data path**: https://sts2-modding.github.io/STS2-ModRegistry/registry.json
  (the build copies the repository-root `registry.json` to `dist/registry.json`; tools such as DPS should fetch this URL)

The page itself fetches `./registry.json` at runtime, so the file served next to it is always what is shown.
No external service (CDN, fonts, analytics) is used at runtime.

## Develop / test / build

```
cd web
npm install
npm run dev       # dev server; serves ../registry.json at /registry.json
npm test          # vitest (search, filters, links, i18n, locale parity, rendering)
npm run build     # type check + build into web/dist (base is relative: ./)
npm run preview   # serve dist
```

Routes use the hash (`#/`, `#/mod/<id>`, `#/contribute`) so GitHub Pages needs no rewrite rules.
The repository name used by the contribution links is the single constant `REPO` in `web/src/config.ts`.

## Add a language

1. Copy `web/src/locales/en.json` to `web/src/locales/<code>.json` (for example `fr.json`).
2. Translate the values. Keep every key and every `{placeholder}`; set `meta.name` to the language's own name.
3. Run `npm test`. The locale test fails if keys or placeholders differ from `en.json`.

That is all: languages are discovered from the files in `src/locales/` (no code change). UI text falls back
selected language -> registry `baseLanguage` -> `en`; the localized text inside `registry.json` (`reason`) uses the same order.
The first visit picks the browser language (`navigator.language`) if a locale exists; the choice is remembered in `localStorage`.

## Deployment

`.github/workflows/pages.yml` runs `tools/validate.py`, `npm test` and the build on every push and Pull Request.
Only a push to `main` deploys (configure-pages, upload-pages-artifact, deploy-pages). The deploy job needs the build job,
so a failed run leaves the previous deployment untouched. In the repository settings, set Pages > Source to "GitHub Actions".
