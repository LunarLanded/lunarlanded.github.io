# Fodo Doto Studio Docs — site source

Static site built with [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/),
deployed to GitHub Pages by GitHub Actions.

## Local development

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
mkdocs serve
```

Open <http://127.0.0.1:8000>. The server live-reloads on save.

## First-time setup checklist

- [ ] Replace `<handle>` (Instagram) in `mkdocs.yml` and `docs/about/contact.md`
- [ ] Add the `docs` CNAME DNS record (see Domain below)
- [ ] Confirm `support@fododoto.com` is a real inbox (it's used in a few places)
- [ ] Drop a real `docs/assets/images/favicon.png`
- [ ] Write the real copy in `docs/in-the-margins/usage.md` and `changelog.md`

## Push it to GitHub

This folder is already a git repo with `origin` set to
`https://github.com/LunarLanded/lunarlanded.github.io`. Everything is staged but
not committed, so:

```bash
cd ~/Claude/GitPage
git commit -m "Initial site"
git branch -M main
git push -u origin main
```

If the remote already has commits, `git pull --rebase origin main` first.

The `ci` workflow runs on push, builds with `--strict`, and pushes the built HTML
to a `gh-pages` branch. **Source stays on `main`; only the output goes to
`gh-pages`.** Don't hand-edit `gh-pages` — it's regenerated every deploy.

Then in **Settings → Pages**, set the source to **Deploy from a branch →
`gh-pages` / `(root)`**. The branch only exists after the first successful
workflow run, so if it's not in the dropdown yet, wait for the Action to finish.

### A note on this being the user-site repo

`lunarlanded.github.io` is a *user site*, which serves at the root of your Pages
domain rather than under a subpath. Two consequences:

- Once you set the custom domain below, **every** project repo under
  `LunarLanded` with Pages enabled will also be served from it, at
  `docs.fododoto.com/<repo-name>/`. Harmless, just slightly odd naming.
- User sites can publish from any branch, `gh-pages` included, so the workflow
  here works as-is.

## Domain — docs.fododoto.com

The main site (fododoto.com) is on Framer, so a `/docs` subpath isn't available: one domain
can't point at two hosts. This is set up for a **subdomain** instead, which is
the cleaner arrangement anyway — it's completely independent of the main site,
so nothing here breaks if the main site changes host.

### DNS

At whoever holds DNS for `fododoto.com`, add one record:

| Type | Host / Name | Value |
| ---- | ----------- | ----- |
| `CNAME` | `docs` | `lunarlanded.github.io` |

That's it. This record only affects the `docs.` subdomain — your existing Framer
records for the apex and `www` are untouched, and the main site keeps working
throughout.

Some DNS panels want a trailing dot (`lunarlanded.github.io.`); some add it for
you. Both are correct.

### GitHub

1. Push this repo (see above) and let the `ci` workflow finish.
2. **Settings → Pages** → source = **Deploy from a branch** → `gh-pages` / `(root)`.
3. **Settings → Pages → Custom domain** → `docs.fododoto.com` → Save.
4. Wait for the certificate to issue, then tick **Enforce HTTPS**. Usually
   minutes; occasionally up to 24 hours.

### Why `docs/CNAME` exists

`gh-deploy --force` rebuilds the `gh-pages` branch from scratch on every deploy.
A `CNAME` file that GitHub's UI wrote directly to that branch would be deleted
on the next push, and your custom domain would silently unset itself.

Keeping `CNAME` in `docs/` means MkDocs copies it into the build output every
time, so it survives. Don't move it.

## Checks that run on every push

The `ci` workflow runs these on every push to `main` (Obsidian's vault
backups included) and on every pull request. It takes about a minute, and
GitHub only emails you when something fails. The site is only published if
all of them pass.

| Check | What it catches |
| ----- | --------------- |
| Site builds | `mkdocs build --strict`: a broken link between pages, a link to a heading that doesn't exist, or a page under `docs/` that isn't in `nav:` |
| Secrets | gitleaks looks for passwords, tokens and keys in the new commits |
| Big files | anything over 1 MB (usually a full-size export by mistake) |
| Stray files | anything at the top of the repo that isn't part of the site, such as a loose Obsidian note |
| Email addresses | any address in the site's files other than `support@fododoto.com` |
| Commit emails | a warning (not a failure, yet) when a new commit carries a personal email address |

To run the same checks yourself before pushing:

```bash
mkdocs build --strict
python3 tools/check_safe.py --commits origin/main..HEAD
```

Links to *other* sites (Instagram, GitHub) aren't checked: those sites often
block automated checkers, which would make the check fail for no real reason.

### Keeping your email private

Every commit records an email address, and on a public repo anyone can read
it. To use GitHub's private stand-in address for this vault, run this once
inside the vault folder:

```bash
git config user.email "310479016+LunarLanded@users.noreply.github.com"
```

Then, on GitHub, **Settings → Emails**, tick **Keep my email addresses
private** and **Block command line pushes that expose my email**. Once the
warning has stopped appearing, set `STRICT_COMMIT_EMAILS = True` in
`tools/check_safe.py` to make it a failure.

## Adding a page

1. Create the `.md` file under `docs/`
2. Add it to `nav:` in `mkdocs.yml` — the build runs with `--strict`, so an
   unlisted file or a broken link will fail CI rather than deploy quietly

## Layout

```
.
├── mkdocs.yml              # all site config
├── requirements.txt        # pinned deps, used by CI and locally
├── .github/workflows/ci.yml
├── overrides/main.html     # theme template overrides
└── docs/
    ├── index.md
    ├── CNAME               # docs.fododoto.com
    ├── in-the-margins/
    ├── hello-world/
    ├── contact.md
    └── assets/
        ├── images/
        └── stylesheets/extra.css
```
