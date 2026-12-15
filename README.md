# Post Tracer UI

A clean terminal user interface for [Post Tracer](../post-tracer), built with
[Textual](https://textual.textualize.io/) on top of the generated
`post_tracer_api_client`.

## Features

- **Dashboard** — aggregate latest / 24h / 48h metrics, campaign filtering, and a
  sortable-by-recency view of tracked posts.
- **Campaigns** — search, create, edit, and delete campaigns; jump from a campaign
  straight to its filtered posts.
- **Posts** — filter by campaign and platform, add/edit/delete posts, and inspect
  live metrics for a post URL before saving it.
- **Post analytics** — latest metrics with deltas, 24h and 48h window breakdowns,
  a views sparkline, and the full snapshot timeline.
- **Resilient** — connection indicator, inline loading/error states, validation
  errors shown inside forms without losing input, and confirmation dialogs for
  destructive actions.

## Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- A running Post Tracer API (by default `http://localhost:8000`)

Start the backend API from the `post-tracer` repository:

```bash
uv run uvicorn api.app:app --app-dir src --port 8000
```

## Setup and run

```bash
uv sync
uv run src/main.py
```

Point the UI at a different API with `--api-url` or the `POST_TRACER_API_URL`
environment variable:

```bash
uv run src/main.py --api-url http://localhost:8000
POST_TRACER_API_URL=http://localhost:8000 uv run src/main.py
```

The generated client in `post-tracer-api-client/` is wired in as an editable
path dependency, so regenerate it and changes are picked up immediately.

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| `d` | Dashboard |
| `c` | Campaigns |
| `p` | Posts |
| `r` | Refresh the current view or screen |
| `Enter` | Open the selected table row / submit a form |
| `Esc` | Close a modal or go back from post analytics |
| `?` | Show the in-app shortcut reference |
| `q` | Quit |

Buttons and form fields also work with the mouse.

## Screens

### Dashboard

Shows total tracked posts and how many have captured metrics, five summary metric
cards, 24h/48h window totals, and a table of posts. Use the campaign selector to
scope the dashboard to one campaign. Select a row and press `Enter` to open post
analytics.

### Campaigns

Search campaigns by name (server-side, debounced), create new campaigns, edit
names/descriptions, delete campaigns with confirmation, or press `Enter` /
**View Posts** to open the posts view filtered to that campaign.

### Posts

Filter by campaign and platform. Use **Inspect URL** to fetch live metrics for a
URL without saving it; after a successful lookup you can add it straight to the
post form. **New** adds a post by URL under a campaign. **Edit** updates the
campaign, URL, or uploaded-at timestamp (ISO 8601); **Delete** removes the post
and its snapshots after confirmation.

### Post analytics

Displays the post's metadata, latest metrics with deltas versus the previous
snapshot, 24h and 48h window samples (including sample error from the target
time), a sparkline of views over time, and a timeline table of all snapshots.

## Tests

The test suite uses the standard-library `unittest` runner and an in-memory fake
API, so it does not require a running backend:

```bash
uv run python -m unittest -v
```

## Project layout

```
src/
  main.py                       # CLI entry point
  post_tracer_ui/
    app.py                      # App shell, navigation, connection state
    api.py                      # Async facade + error handling over generated client
    config.py                   # API URL resolution
    formatting.py               # Numbers, dates, deltas, platform labels
    widgets.py                  # Reusable stat cards and metric panels
    post_tracer.tcss            # Textual CSS theme
    views/
      dashboard.py
      campaigns.py
      posts.py
    screens/
      modals.py                 # Help, confirm, campaign/post forms, URL inspector
      post_detail.py            # Post analytics screen
tests/                          # Unit and Textual Pilot UI tests
post-tracer-api-client/         # Generated OpenAPI client (editable dependency)
```
