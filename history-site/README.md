# SpaceSV History

A standalone, static, trilingual history website for SpaceSV (Russian, Armenian, English).

## Deploy as a separate Cloudflare Pages site

Create a **new** Cloudflare Pages project and connect the GitHub repository `seryojahm-art/SpaceSV`.

Use these settings:
- Production branch: `main`
- Root directory: `history-site`
- Framework preset: `None`
- Build command: leave empty
- Build output directory: `.`

Cloudflare will assign a separate `*.pages.dev` address. The suggested project name is `spacesv-history`, if available.

The existing SpaceSV site and SpaceSV AI News project are not changed by this separate Pages deployment.

## Languages

The language selector switches all page text between Russian, Armenian and English. The selected language is saved in the visitor's browser.

## Content accuracy

The current timeline intentionally uses broad stages rather than invented dates. Add exact dates only after they are confirmed from project archives or release records. Planned features must remain clearly labeled as plans until released.
