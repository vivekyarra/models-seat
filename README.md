# The Model's Seat

Do an AI agent's job. You get the same question, the same tool and the same plain text back. Sentry records your run the same way it records the AI.

* [Try it](https://models-seat.vercel.app)
* [See what happened](https://models-seat.vercel.app/results) (this gives away the answer)

## What is in here

* `public`, `api` and `lib`: the page, and my JavaScript copy of the `git_log` tool from the official [`mcp-server-git`](https://github.com/modelcontextprotocol/servers)
* `agent/run.py`: the agent. It uses the real tool
* `agent/fixed_server.py`: the same tool, but it tells you the total and the dates it used
* `scripts/parity.py`: checks that my copy gives the same text as the real tool. It runs on every pull request
* `results/agent_runs.json`: every agent run, with its Sentry trace ID
* `results/human_runs.json`: every human run, with its Sentry trace ID

## Run the page

```sh
npm install
echo "SENTRY_DSN=..." > .env
node --env-file=.env dev.mjs
```

## Run the agent

Add `GEMINI_API_KEY` to `.env`. Then get a copy of `modelcontextprotocol/servers` and run:

```sh
pip install -r requirements.txt
python agent/run.py --repo /path/to/servers --runs 3
```

Add `--server fixed` to use the changed tool.

`data/commits.json` is the public commit history of that project.
