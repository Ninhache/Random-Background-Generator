# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`linkedin-automatize` is a local CLI (binary name: `linkedin`) for managing a LinkedIn presence with AI assistance — generating/publishing posts, commenting, reading comments, and generating images. UI strings and prompts are in French.

A separate, self-contained Python subproject (`generate_bg.py` + `app.py`) generates abstract geometric background images and is unrelated to the TypeScript CLI — they share only the repo, not code.

## Commands

```bash
npm run dev -- <cmd>     # Run CLI from source via tsx (e.g. npm run dev -- post -t "topic")
npm run build            # tsc → dist/, then scripts/add-shebang.mjs adds shebang + chmod 755
npm run link:cli         # build + npm link → exposes `linkedin` globally

# Python image generator (separate)
python app.py            # Flask web UI on http://localhost:5001
```

There is **no test suite, linter, or formatter configured.** Verify changes by running the CLI directly.

### CLI subcommands
`auth`, `post`, `comment <url>`, `read <url>`, `parse [file]`, `image <prompt>`. See `src/index.ts` for the full option list.

## Architecture

Two-layer TypeScript ESM app:

- **`src/commands/*`** — one file per CLI subcommand. Owns all user interaction (chalk output, ora spinners, `@inquirer/prompts` editor/confirm). Thin handlers that call into lib.
- **`src/lib/*`** — core logic, no terminal UI:
  - `linkedin.ts` — OAuth flow, token refresh, and all official LinkedIn REST calls (posts, comments). Versioned via the `LinkedIn-Version` header constant.
  - `voyager.ts` — fallback comment scraper: fetches a post's public HTML with the `li_at` session cookie and walks embedded `<code>` JSON blocks. Used when the official API can't read comments.
  - `claude.ts` — Anthropic SDK; generates post/comment drafts (model from `CLAUDE_MODEL`).
  - `config.ts` — token persistence in `~/.linkedin-tool/config.json` (chmod 600).
  - `env.ts` — **must be the first import in `src/index.ts`.** Loads `~/.linkedin-tool/.env` (global) then local `.env` (override).

### Key patterns to preserve

- **Dual-mode commands (human vs. agent).** `post` and `comment` support a "Claude Code agent" mode: `--text` supplies pre-written content (bypasses Claude generation), `--no-edit` skips the editor, `--yes` skips the publish confirmation. Keep these escape hatches working when editing those commands — they let an outer agent drive the CLI non-interactively.

- **Two-strategy comment reading.** `read` tries the official REST API (`fetchCommentsViaApi` via `extractPostUrn`) first, then falls back to HTML scraping (`fetchPostComments`). Both return the same shape.

- **OAuth callback server.** `authenticate()` starts a local HTTP server on `LINKEDIN_CALLBACK_PORT` (default 3000) *before* opening the browser, validates `state`, and resolves the auth code. Person ID is resolved through a 4-strategy cascade (userinfo → /v2/me → introspection → manual input) because available scopes vary per LinkedIn app.

- **ESM + NodeNext.** Relative imports use `.js` extensions even though sources are `.ts` (e.g. `import './lib/env.js'`). Match this. Lazy `await import(...)` is used to defer loading heavy/optional deps (Claude, Gemini) until a command actually needs them.

## Configuration (env vars)

Required per feature, never hardcode — set in `.env` (see `.env.example`):
- `LINKEDIN_CLIENT_ID` / `LINKEDIN_CLIENT_SECRET` — OAuth app credentials (required for `auth`/`post`/`comment`).
- `ANTHROPIC_API_KEY` — required when generating text. `CLAUDE_MODEL` optional override.
- `GEMINI_API_KEY` — required for `image` (Gemini image gen needs a billing-enabled GCP account). `GEMINI_IMAGE_MODEL` optional.
- `LI_AT` — LinkedIn `li_at` session cookie; required for the `read` HTML-scraping fallback.
- `LINKEDIN_SCOPES` (default `w_member_social`), `LINKEDIN_CALLBACK_PORT` (default 3000) — optional.
