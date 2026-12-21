# Preview the site

Build the site on your own machine and look at it in a browser, before a change to a recipe, a template or the stylesheet is merged. You need Python 3.11 or later and nothing else. The [build script](../components/build-script.md) is what the Pages workflow runs, so what you see is what will be published.

## 1. Build

Run this from the repository root:

```bash
python3 tools/build_site.py
```

It ends with `build_site: OK` and the number of pages, and the site is in `_site/`. Git ignores that folder, so it is never committed. When it ends with `nothing built` instead, each line above names one problem: see [troubleshooting](../operations/troubleshooting.md#build-script).

## 2. Serve it

Open a second terminal, and serve the folder with Python's own web server:

```bash
python3 -m http.server 8000 --directory _site
```

Then open `http://localhost:8000/` in a browser. Stop the server with Ctrl+C when you are done.

Opening `_site/index.html` as a file does not work. A link to a recipe is the address of its folder, and only a web server answers that with the page inside.

After a change, build again and reload the page. The server can stay running.

## 3. Check the start page

No test runs the start page's script, so check it by hand when you change `site/static/language.js` or `site/templates/start.html`:

1. Open `http://localhost:8000/`. You land on the index in your browser's language, or in the first site language when the browser asks for none of them.
2. Open a recipe, and choose another language in the language switcher. You stay on the same recipe.
3. Open `http://localhost:8000/` again. You land on the index in the language you chose.
4. Switch scripts off in the browser and open the address once more. The start page lists the languages as links.

The browser keeps the choice for `localhost:8000`, apart from what it keeps for the published site.

## 4. Check it under the site's path

The published site is served under `/recipes/`, not at the root ([ADR 0005](../adr/0005-publish-from-a-public-repository-to-a-public.md)). The build already fails on a link that would break there. To see it for yourself, build into a folder called `recipes` and serve its parent:

```bash
python3 tools/build_site.py --out /tmp/preview/recipes
```

```bash
python3 -m http.server 8000 --directory /tmp/preview
```

Then open `http://localhost:8000/recipes/`.
