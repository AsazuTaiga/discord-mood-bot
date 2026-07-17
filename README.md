# Mood Bot for Discord

Mood Bot is a small, self-hosted Discord bot for recording a daily mood score from 0 to 10. It posts a daily prompt, stores one score per user per day, and replies with a 30-day PNG chart and summary statistics.

The default messages use neutral English. Thirteen locales are included, and every user-facing message can be overridden without editing Python code.

## Discord preview

The following fictional demo shows the daily prompt, score buttons, and the chart response without exposing a real server or user account.

![Mood Bot interaction in Discord](docs/discord-example.png)

## Example

The chart below is generated from a [30-day sample mood log](examples/sample_mood_log.json) using the same chart code as the bot.

![Example 30-day mood chart](docs/mood-chart-example.png)

Regenerate it after installing the dependencies:

```bash
python examples/generate_example_chart.py
```

## Requirements

- Python 3.10 or later
- A Discord bot token
- A Discord channel or thread ID

## Setup

### Docker Compose

Docker is the simplest way to run the bot as a persistent service:

```bash
cp .env.example .env
# Edit .env and set the Discord token and channel ID.
docker compose up -d
```

Mood data is stored in the named `mood-bot-data` volume. Upgrade a registry image with `docker compose pull && docker compose up -d` after replacing the local `build` setting with `image: ghcr.io/asazutaiga/discord-mood-bot:latest`.

### Published container

After the first GitHub Release, the image is available from GitHub Container Registry:

```bash
docker run -d \
  --name discord-mood-bot \
  --restart unless-stopped \
  --env-file .env \
  -e MOOD_BOT_DATA_DIR=/data \
  -v mood-bot-data:/data \
  ghcr.io/asazutaiga/discord-mood-bot:latest
```

### Python

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python mood_bot.py
```

On Windows, activate the virtual environment with `.venv\Scripts\activate`.

Enable the Message Content intent only if you extend the bot with message-based commands. The mood buttons themselves do not require it.

## Configuration

Copy `.env.example` to `.env`, set `MOOD_BOT_ENV_FILE` to another path, or export the variables in your process environment.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DISCORD_BOT_TOKEN` | Yes | — | Discord bot token |
| `DISCORD_HOME_CHANNEL` | Yes* | — | Channel ID for the daily prompt |
| `DISCORD_HOME_CHANNEL_THREAD_ID` | Yes* | — | Thread ID; takes precedence over the channel ID |
| `DISCORD_ALLOWED_USERS` | No | all users | Comma-separated Discord user IDs |
| `MOOD_BOT_LOCALE` | No | `en` | Built-in locale code listed below |
| `MOOD_BOT_MESSAGES_FILE` | No | — | Path to a JSON message override file |
| `MOOD_BOT_TIMEZONE` | No | `UTC` | IANA time zone, such as `Asia/Tokyo` |
| `MOOD_BOT_PROMPT_TIME` | No | `19:00` | Daily prompt time in `HH:MM` format |
| `MOOD_BOT_DATA_DIR` | No | `~/.local/share/mood-bot` | Directory for data, state, and chart files |
| `MOOD_BOT_LOG_PATH` | No | data directory | Override the mood log path |
| `MOOD_BOT_STATE_PATH` | No | data directory | Override the scheduler state path |
| `MOOD_BOT_CHART_PATH` | No | data directory | Override the generated chart path |

*Set either the channel ID or thread ID.

### Included locales

| Code | Language |
| --- | --- |
| `en` | English |
| `ja` | Japanese |
| `zh-CN` | Simplified Chinese |
| `zh-TW` | Traditional Chinese |
| `ko` | Korean |
| `es` | Spanish |
| `fr` | French |
| `de` | German |
| `pt-BR` | Brazilian Portuguese |
| `it` | Italian |
| `ru` | Russian |
| `hi` | Hindi |
| `id` | Indonesian |

## Custom messages

Set `MOOD_BOT_MESSAGES_FILE` to a UTF-8 JSON file. You can override any subset of these keys:

```json
{
  "prompt": "Rate today from 0 to 10.",
  "recorded": "Saved.",
  "updated": "Replaced today's score.",
  "today_mood": "Score: {score}"
}
```

Available keys are `prompt`, `unauthorized`, `recorded`, `updated`, `today_mood`, `no_records`, and `stats`. The `stats` template supports `{count}`, `{latest}`, `{latest_date}`, `{average_7}`, `{average}`, `{low}`, and `{high}`.

Unknown keys are rejected at startup to catch configuration mistakes.

## Test

From the repository root:

```bash
python -m unittest tests.test_mood_chart
```

## Publishing a container release

The included GitHub Actions workflow publishes multi-platform `linux/amd64` and `linux/arm64` images to GHCR. Create a GitHub Release with a semantic version tag such as `v0.1.0`. The workflow publishes version, major/minor, major, commit SHA, and `latest` tags and generates a build provenance attestation.

After the first publication, make the package public in its GitHub package settings if it is not already public.

## License

MIT. See [LICENSE](LICENSE).
