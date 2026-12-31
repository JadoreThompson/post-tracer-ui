# Post Tracer UI

Terminal UI for [Post Tracer](../post-tracer), built with [Textual](https://textual.textualize.io/).

The UI talks to a running Post Tracer API through the generated client in
`post-tracer-api-client/`.

> **Web UI:** the UI is being rebuilt for the browser with Next.js and bun in
> [`web/`](web/README.md), with the same pages and look.

```bash
uv sync
uv run post-tracer-ui                          # uses the base URL from Settings
uv run post-tracer-ui --base-url http://host:8000   # this run only, not saved
uv run post-tracer-ui --mock                   # built-in sample data, no API needed
uv run pytest
```

Start the API from the `post-tracer` repository
(`uv run uvicorn api.app:app --app-dir src --port 8000`).

### API base URL

Set it in **Settings → API → Base URL** (`3`). The field shows the saved value,
or a greyed-out `http://localhost:8000` placeholder when it's empty; empty means
use that default. Press `enter` to save and reconnect. The header shows the
current host with a connected, offline or not-checked indicator.

Data loads in the background, so the UI never blocks on the network. If the API
can't be reached, each view shows why: press `ctrl+r` to retry, or fix the URL in
Settings. Server errors (for example an unsupported post URL) appear inline in
the form, so your input is kept.

## Navigation

Everything is reachable from the **command palette** (`ctrl+p`), inspired by
opencode: a fuzzy search box over commands grouped by category. Contextual
categories (Campaign, Post, Filter, Palette) appear first when the current view
provides them; Navigate, Appearance and System follow. Title matches rank above
category matches.

| Key            | Action                                      |
| -------------- | ------------------------------------------- |
| `ctrl+p`       | Command palette                             |
| `ctrl+q`       | Quit (works everywhere, including dialogs)  |
| `pgup` / `pgdn`| Scroll the current view / page lists        |
| `1` `2` `3`    | Campaigns, Posts, Settings                  |
| `ctrl+r`       | Reload the current view from the API        |
| `esc`          | Back / close dialog                         |
| `?`            | Keybindings                                 |

Each view shows its own keys in the status bar. On a post, the views-over-time
line graph (textual-plot) marks the 24h and 48h windows; tab into it to zoom
(`+`/`-`) and pan (arrow keys), `r` resets.

## Layout

```
◆ post tracer  Campaigns › Summer Launch                  ● localhost:8000
 <view: campaigns · campaign · posts · post · settings · palette>
enter open  a add  esc back                       ctrl+p commands  ctrl+q quit
```

## Badges and pills

`widgets/chips.py` renders HTML-style labels as Rich text, so they work in any
widget or table cell:

- **badge**: compact rectangle (`24H`, counts, `MOCK DATA`)
- **pill**: rounded label (`● Active`, `TikTok`, filter chips)

All chips share one geometry: one cell of padding either side on a full-cell
background, with icons before the label. That keeps them the same height and on
the same grid as the surrounding text. Settings: badge style `soft` (tinted,
default) or `solid`; pill end caps `none` (default, any font) or `round` (Nerd
Font).

Stat cards keep everything in the regular font. Headline values are bold and
full-brightness on their own line, units are muted, and labels are muted
throughout. Numeric table columns are right-aligned, headers included.

## Settings and palettes

Settings live in `settings.json` in the user config dir (override with
`POST_TRACER_UI_HOME`). Scrollbars are **off by default**; turn them on in
Settings or with *Show scrollbars* in the palette.

Every colour comes from a palette of tokens (interface, status and platform
colours). Ways to customise it:

1. **Switch palette…**: built-ins `midnight`, `ember`, `paper`, with live
   preview as you move through the list (esc reverts).
2. **Edit palette colours**: pick a token, type a hex or colour name, and the
   whole UI updates immediately. Overrides are saved per palette; `r` resets
   one token, `R` resets them all.
Chart colours are tokens too (`chart-background`, `chart-line`, `chart-marker`,
`chart-axis`, `chart-axis-focus`, `chart-ticks`, `chart-labels`, `legend-text`,
`legend-border`, `legend-background`). Each one follows an interface colour (for
example `chart-line` follows `primary`) until you set it. Jump straight to them
with *Edit chart colours* in the palette. The legend can be turned off in
Settings.

3. **Palette files**: drop `{"name", "dark", "colors": {token: "#hex"}}`
   JSON into `<config>/palettes/`. `x` in the editor exports the current
   palette there as a starting point.
