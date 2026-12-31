<div align="center">

<img src="docs/icon.png" width="128" alt="Google AI Mode MCP icon" />

# Google AI Mode MCP

**Google AI Mode for Claude and any MCP client — cited AI answers from your own browser, in about three seconds, with no tabs, no API keys and no quotas of its own.**

[![Stars](https://img.shields.io/github/stars/timoncool/google-ai-mode-mcp?style=flat-square)](https://github.com/timoncool/google-ai-mode-mcp/stargazers)
[![License](https://img.shields.io/github/license/timoncool/google-ai-mode-mcp?style=flat-square)](LICENSE)
[![Last Commit](https://img.shields.io/github/last-commit/timoncool/google-ai-mode-mcp?style=flat-square)](https://github.com/timoncool/google-ai-mode-mcp/commits/main)
[![Issues](https://img.shields.io/github/issues/timoncool/google-ai-mode-mcp?style=flat-square)](https://github.com/timoncool/google-ai-mode-mcp/issues)

**[English](README.md)** · **[Русский](README_RU.md)**

</div>

Google AI Mode reads dozens of pages and writes one answer with sources. This MCP server hands that answer to your agent: Claude asks a question, a small browser extension asks Google in your own Chrome, signed in as you, and the answer comes back as clean Markdown with citations. One call replaces reading five to ten pages, at a fraction of the tokens.

## Features

- **Fast** — about 3 s per answer on average in our tests (6.2 s → 3.2 s against the extension this grew from): the answer is taken the moment Google marks it finished, and the extension gets each query instantly over a long-poll.
- **Invisible** — in Chrome every search runs in a hidden offscreen frame: no tab, no window, nothing flashes on screen.
- **Follow-ups** — keep asking in the same Google conversation; it is reopened from its link even after the frame is gone, for 30 minutes.
- **Parallel** — `search_many` sends up to 10 questions at once, about as fast as one.
- **Local results** — `gl="us"` (or any country) for prices, availability and local news.
- **Any UI language** — works with Google in English, Russian or any other language.
- **Clean answers** — no interface leftovers in the text, non-Latin text stays as text (no `\uXXXX` token bloat).
- **Clear errors** — a CAPTCHA, a sleeping extension or a used-up quota come back with a hint for the agent.
- **Your account, your machine** — no API keys, no paid proxy, nothing leaves your computer except the search itself.

## Install

You need [uv](https://docs.astral.sh/uv/) and Chrome (Firefox works too, with background tabs instead of hidden frames).

**1. MCP server — one command:**

```bash
claude mcp add google-ai-mode -- uvx --from git+https://github.com/timoncool/google-ai-mode-mcp#subdirectory=server google-ai-mode-mcp
```

Claude Desktop, Cursor and other clients — the same command in their config:

```json
{
  "mcpServers": {
    "google-ai-mode": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/timoncool/google-ai-mode-mcp#subdirectory=server", "google-ai-mode-mcp"]
    }
  }
}
```

**2. Browser extension.** It is not in any store: you load it into the browser yourself, once.

*Chrome, Brave, Vivaldi, Opera and other Chromium browsers:*

1. Copy the extension out of the package:

   ```bash
   uvx --from git+https://github.com/timoncool/google-ai-mode-mcp#subdirectory=server google-ai-mode-mcp --extension
   ```

   It prints the folder it copied to:

   | OS | Folder |
   |---|---|
   | Windows | `%LOCALAPPDATA%\google-ai-mode-mcp\extension` |
   | macOS | `~/Library/Application Support/google-ai-mode-mcp/extension` |
   | Linux | `~/.local/share/google-ai-mode-mcp/extension` |

2. Open the extensions page (`chrome://extensions`, `brave://extensions`, …), turn on **Developer mode** in the top right corner, click **Load unpacked** and pick that folder.
3. Keep the folder where it is: the browser loads the extension from it, and deleting or moving it removes the extension.
4. Be signed in to Google in this browser; searches run in your account. AI Mode must be available for it: `https://www.google.com/search?udm=50&q=test` should open an AI Mode answer.
5. Check the connection: with the MCP server running, the extension's popup says **Server & extension connected**, and the `health` tool reports `extension_connected: true`.

To update, run the command from step 1 again and press the reload arrow on the extension's card. Without uv: clone the repository (or **Code → Download ZIP**) and load its `extension/` folder.

*Firefox 128+* (searches run in background tabs instead of hidden frames). The Firefox build is in the repository, not in the package:

1. `git clone https://github.com/timoncool/google-ai-mode-mcp` or **Code → Download ZIP** and unpack it.
2. Open `about:debugging`, click **This Firefox** → **Load Temporary Add-on** and pick `firefox-extension/manifest.json`.
3. Firefox removes temporary add-ons when it restarts, so repeat step 2 after each restart. To keep it installed, use Firefox Developer Edition or Nightly:
   - set `xpinstall.signatures.required` to `false` in `about:config`;
   - zip the contents of `firefox-extension/`;
   - install the zip from `about:addons` → gear menu → **Install Add-on From File**.

**3. Skill (recommended)** — copy [`skills/google-ai-mode`](skills/google-ai-mode/SKILL.md) to `~/.claude/skills/` so Claude knows when to search and how to ask. Measured on the same 25 questions ([before/after](benchmarks/2026-11-07-skill/README.md)):

| | Without the skill | With the skill |
|---|---|---|
| Official or primary source cited | 13/24 | **22/24** |
| Answers without any source | 2 | **0** |
| Closing "Would you like…" offers | 23 | **0** |
| Median answer length | 1,085 chars | **532 chars** |
| Median time | 3.0 s | 3.2 s |

## Tools

| Tool | What it does |
|---|---|
| `search(query, mode, authuser, hl, gl, images)` | One question → answer, `citations`, `thread_id`. `mode="fast"` for quick facts, `gl` for a country |
| `search_many(queries, …, images, images_by_query)` | Up to 10 independent questions in parallel, results in the same order |
| `follow_up(query, thread_id, images)` | Next question in the same conversation |
| `generate_image(prompt, save_path)` | Image from Google's generator in AI Mode |
| `health()` | Server and extension status, with a hint if something is off |

Ask in the language you want the answer in: the answer follows the language of the question (`hl` only switches Google's interface).

## Ask about screenshots

Pass **up to 10 images per question**, in order. A follow-up can discuss the same images without uploading them again, or add new ones. For parallel reviews `images` goes to **every** question; `images_by_query` adds one list per question, **10 combined**. Use `[]` for no extras. Excess images are rejected, not truncated.

```python
search(query="Compare hierarchy in A and B. Which action stands out?", images=["D:/shots/a.png", "D:/shots/b.png"])
follow_up(query="Did C fix the issue?", thread_id="…", images=["D:/shots/c.png"])
search_many(queries=["Check legibility in A", "Compare A with B"],
            images=["D:/shots/a.png"], images_by_query=[[], ["D:/shots/b.png"]])
```

Use absolute local paths, stdio and a local HTTP relay. PNG, JPEG and WebP stills up to 32 MP and 20 MiB each (also after lossless PNG conversion). Only send images you can share with Google. The selected Google account receives pixels, not local paths or original metadata. No public host, system clipboard or temporary image files. Google may save the conversation. The bridge does not replay uploads under another account.

**Upgrade both ends:** update the server and reload the unpacked extension (2.13 or later). Restart your MCP client to refresh tool schemas. If an older relay is still serving conversations, restart after they expire. Check `health()` for `image_input: true`. [Timing and live checks](benchmarks/2026-12-31.md).

## Benchmark

25 questions with fixed answers, three search tools, one blind AI judge (Claude Opus 5.5) that saw only random ids:

| | Google AI Mode MCP | Claude Code WebSearch | Exa |
|---|---|---|---|
| Best answer (of 25) | **10** | 5 | **10** |
| Mean rank (1 = best) | **1.76** | 2.36 | 1.88 |
| Fully correct | **23/25** | 19/25 | **23/25** |
| Median time | 3.1 s | 5.1 s | **0.95 s** |
| Text handed to the assistant, 25 answers | 31k chars | 21k chars | 433k chars |

AI Mode gives the best answers overall at a fraction of Exa's text; Exa is fastest and has the best sources, WebSearch is right least often. Asked the way the [skill](skills/google-ai-mode/SKILL.md) teaches, AI Mode cites an official or primary source in 22 of 24 answers instead of 13, with half the text ([before/after](benchmarks/2026-11-07-skill/README.md)). Full report, every raw output and verdict, and a procedure to benchmark any search tool: [benchmarks/](benchmarks/README.md).

## How it works

```
Claude ──MCP──▶ google-ai-mode-mcp ──HTTP──▶ local relay :15551 ◀──long-poll── browser extension
                                                                                  │
                                         hidden offscreen frame: google.com/search?udm=50
```

- The MCP server starts a small local relay. The extension holds an open request to it and receives each query the moment it arrives.
- In Chrome the query opens in an iframe of an offscreen document. Google forbids framing its pages, so a session rule lifts the framing headers only for requests that belong to no tab; your normal browsing is untouched.
- The answer is read when Google renders its rating buttons under it, hidden interface text is dropped, and the conversation link is kept for follow-ups.

Settings (extension options): where searches run — hidden frames (default) or background tabs. Environment: `GOOGLE_AI_SCRAPER_URL` (relay address), `GOOGLE_AI_SCRAPER_CLOSE_AFTER_SEARCH=0` to keep tabs open between follow-ups in tab mode.

**Limits.** This uses Google Search like a person does, through your browser; Google may show a CAPTCHA — open Google once, solve it, and retry. Hidden frames need Chrome (or any Chromium); Firefox uses background tabs.

Inspired by [balakumardev/google-ai-scraper](https://github.com/balakumardev/google-ai-scraper).

## Other Projects by [@timoncool](https://github.com/timoncool)

| Project | Description |
|---------|-------------|
| [telegram-api-mcp](https://github.com/timoncool/telegram-api-mcp) | Full Telegram Bot API as an MCP server |
| [civitai-mcp-ultimate](https://github.com/timoncool/civitai-mcp-ultimate) | Civitai API as an MCP server — models, images, prompts |
| [trail-spec](https://github.com/timoncool/trail-spec) | TRAIL — cross-MCP content tracking protocol |
| [ACE-Step Studio](https://github.com/timoncool/ACE-Step-Studio) | AI music studio — songs, vocals, covers, videos |
| [VideoSOS](https://github.com/timoncool/videosos) | AI video production in the browser |
| [Bulka](https://github.com/timoncool/Bulka) | Live-coding music platform |

## Authors

- **Nerual Dreming** — [Telegram](https://t.me/nerual_dreming) | [neuro-cartel.com](https://neuro-cartel.com) | [ArtGeneration.me](https://artgeneration.me)

## Support the Author

I build open-source software and do AI research. Most of what I create is free and available to everyone. Your donations help me keep creating without worrying about where the next meal comes from =)

<!-- donate:start -->
<p>
<a href="https://app.lava.top/products/b2b5622d-76aa-4f3f-a551-863974877dc5/46fa7e6f-7a34-4c7c-b171-fab47d03eae0?currency=USD"><img src=".github/donate/en-lava-button-7bb523e7.svg" alt="From any country, including China. One-time donation · Monthly support. Visa · Mastercard · Apple Pay · PayPal · JCB · Diners Club · Discover · PIX · SEPA · iDEAL / Wero · Bancontact · MB WAY · Mir · SBP" width="450"></a>&nbsp;&nbsp;<a href="https://boosty.to/neuro_art"><img src=".github/donate/en-boosty-button-024a53dd.svg" alt="From Russia, Belarus or CIS. Monthly subscription. Visa / Mastercard from any country (USD, EUR) · Russian cards (Mir) · SBP · SberPay" width="370"></a>
</p>
<p>
<a href="DONATE.md"><b>All the ways to support, with instructions</b></a> · <a href="https://timoncool.github.io/YuE2-Studio/donate.html">on the site</a>
</p>
<!-- donate:end -->

## Star History

<a href="https://github.com/timoncool/google-ai-mode-mcp/stargazers">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="docs/stars-dark.svg" />
   <source media="(prefers-color-scheme: light)" srcset="docs/stars-light.svg" />
   <img alt="Star History Chart" src="docs/stars-light.svg" />
 </picture>
</a>

## License

MIT
