# The Model's Seat

Do an AI agent's job with exactly what it gets: one question, one tool, raw text back. Your session is traced in Sentry with the same spans as the agent's.

- `public/`, `api/`, `lib/`: the page, and a JavaScript port of `git_log` from the official [`mcp-server-git`](https://github.com/modelcontextprotocol/servers)
- `agent/run.py`: the agent, open-weight Gemma 4 on the real, unmodified MCP server
- `scripts/parity.py`: checks the port against the real server, byte for byte. It runs in CI

## Run it

```sh
npm install
echo "SENTRY_DSN=..." > .env
node --env-file=.env dev.mjs
```

The agent also needs `GEMINI_API_KEY` in `.env`, `pip install -r requirements.txt`, and a clone of `modelcontextprotocol/servers`:

```sh
python agent/run.py --repo /path/to/servers --runs 3
```

`data/commits.json` holds the public commit history of that repository.
