# Portfolio publishing and search

The public site stays on https://babasahi.github.io. No custom domain or blog is configured.

## Editing and publishing

- Edit homepage text and translations in `templates/home.html`. The project descriptions, engineering notes, store links, and screenshots there also supply the app pages.
- App slugs, contribution summaries, and factual feature lists live in `scripts/build_site.py`.
- Run `python3 scripts/build_site.py` after edits to regenerate the English and Arabic homepages, 16 app pages, sitemap, robots file, and 404 page.
- Run `python3 -m unittest discover -s tests` to validate page identity, translation links, local assets, author attribution, structured data, and cache keys.
- For local preview: `python3 -m http.server 4173`, then open http://localhost:4173.
- CI repeats the build and validation and uploads only `_site/`. Source templates, scripts, and tests are excluded from the deployed website.
- CSS and JavaScript URLs use content hashes on every generated page. Editing assets updates their cache keys on the next build.

## Search setup requiring the owner's account

Verify the URL-prefix property `https://babasahi.github.io/` in Google Search Console. Submit `https://babasahi.github.io/sitemap.xml` and inspect the English and Arabic homepages and representative app URLs. Bing Webmaster Tools can use the same sitemap. Verification tokens have not been invented or added.

The site is public and permits crawlers, including Googlebot, Bingbot, and OAI-SearchBot. Search engines decide whether and when to crawl, index, rank, or cite a page; publishing metadata and a sitemap does not guarantee placement.

Structured data identifies Saleh Dahi / صالح داهي and the existing professional profiles. Each app links to Saleh as a contributor. Estaraht alone additionally identifies him as its solo creator. No app-store publisher ownership, ratings, pricing, business addresses, or endorsements are invented.

The profile stays compact. Each app has a separate page with a clear role, existing engineering evidence, screenshots, and original store links. Arabic content is present in the initial HTML, without a JavaScript click or saved browser preference.

Social previews are committed PNGs under `assets/img/social/`, rendered from the portfolio's real app screenshots and the visual template in `templates/social.html`. Update those images if the public project identity changes.
