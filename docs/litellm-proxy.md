# LiteLLM proxy for Claude Code

`claude-mix` starts Claude Code against a local LiteLLM proxy so one session can
switch between Claude models on the claude.ai subscription and OpenRouter models.
Plain `claude` is unaffected.

## What it routes

| Request model | Upstream | Credential |
|-|-|-|
| `claude-*`, `anthropic/*` | api.anthropic.com | your claude.ai login, forwarded by LiteLLM |
| `deepseek-v4.1-flash` | OpenRouter (`deepseek/deepseek-v4.1-flash-1017`) | Keychain item `openrouter` |

Verified:

- 2026-10-21: the subscription token is only forwarded to `anthropic/`
  deployments. An echo upstream behind the OpenRouter route received only the
  OpenRouter key.
- 2026-10-22: one session switched Haiku → DeepSeek → Haiku with context intact.
  OpenRouter's generation log confirmed DeepSeek served the middle turn.

## Pieces

| Piece | Location |
|-|-|
| LiteLLM 1.105.1 | uv tool, Python 3.12 (see Upgrading) |
| Proxy config | `litellm/.config/litellm/config.yaml` |
| Rate-limit header passthrough | `litellm/.config/litellm/ratelimit_headers.py`, loaded by `callbacks:` in the config |
| `/model` picker rows | `litellm/.config/litellm/claude-settings.json` (passed with `--settings`) |
| Launcher | `litellm/.local/bin/claude-mix` |
| launchd wrapper | `litellm/.local/bin/litellm-launchd` |
| launchd agent | `litellm/Library/LaunchAgents/com.armitage.litellm.plist` |
| Database | Docker container `litellm-postgres` (Postgres 17, pinned by digest) on `127.0.0.1:5433`, volume `litellm_litellm-postgres-data`, defined in `litellm/.config/litellm/docker-compose.yml` |
| Prisma client | `prisma==0.15.0` in the uv tool; Prisma CLI, Node and engines cached in `~/.cache/prisma-python` |
| Master key | Keychain item `litellm-master-key` (also the admin UI password) |
| Salt key | Keychain item `litellm-salt-key`. Encrypts credentials stored in the database; never change it once set |
| Database password | Keychain item `litellm-db-password` |
| OpenRouter key | Keychain item `openrouter` |
| Log | `~/Library/Logs/litellm.log` |

## Install on a new machine

`litellm` is not in the `install.sh` stow whitelist because it needs the steps
below first.

```bash
uv tool install --python 3.12 --exclude-newer 2026-10-15T00:00:00Z --with 'prisma==0.15.0' 'litellm[proxy]==1.105.1'
T=~/.local/share/uv/tools/litellm
env -i HOME="$HOME" PATH="$T/bin:/usr/bin:/bin:/usr/sbin:/sbin" prisma generate --schema "$T/lib/python3.12/site-packages/litellm/proxy/schema.prisma"
security add-generic-password -a "$USER" -s litellm-master-key -w "sk-litellm-$(openssl rand -hex 24)"
security add-generic-password -a "$USER" -s litellm-salt-key -w "sk-salt-$(openssl rand -hex 24)"
security add-generic-password -a "$USER" -s litellm-db-password -w "$(openssl rand -hex 24)"
security add-generic-password -a "$USER" -s openrouter -w   # prompts for the OpenRouter API key
cd ~/dotfiles && stow --no-folding litellm
LITELLM_DB_PASSWORD=$(security find-generic-password -s litellm-db-password -w) docker compose -f ~/.config/litellm/docker-compose.yml up -d
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.armitage.litellm.plist
```

## Use

```bash
claude-mix                                                   # then /model
open http://127.0.0.1:4000/ui/                               # user admin, password = master key
launchctl kickstart -k gui/$(id -u)/com.armitage.litellm    # after changing config or keys
```

The admin UI's logs and usage pages read from the database. Each request records
model, provider, tokens and an estimated cost; `used_client_oauth_token` in its
metadata is `true` for subscription requests, whose cost is a list-price estimate
rather than a charge. Prompt and response text is not stored.

When the database is unreachable (Docker Desktop not running), `litellm-launchd`
starts the proxy without it, so `claude-mix` still works but the UI has no data.
It checks every 30 seconds and restarts the proxy with the database once it is up.

To add a model, add a `model_list` entry to `config.yaml`, add a matching row to
`claude-settings.json`, and kickstart the agent. Claude Code assumes a 200K
window for model IDs it doesn't recognize; for a model with a window of 1M or
more, append `[1m]` to the row's `model` (Claude Code strips it before sending).
For other sizes, set `CLAUDE_CODE_MAX_CONTEXT_TOKENS` in `claude-mix`.

Quirks:

- In `/model`, `Enter` saves the choice as the default for every Claude Code
  session, `s` switches this session only. Plain `claude` can't serve proxy-only
  models, so `claude-mix` records the last default that isn't one of them in
  `~/.local/state/claude-mix/default-model` and restores it on exit.
- Resuming a session restores its model only if the ID still matches a picker
  row. Renaming a row (as when `[1m]` was added on 2026-10-22) strands sessions
  saved under the old ID; they come back on the default model until you pick
  the row again in `/model`.
- `claude-mix -p` prints `[claude-code:unrecognized_model]` for non-Claude
  models. Silencing it would need a `modelOverrides` entry that remaps a real
  Claude model, so leave it.
- Non-Claude models follow Claude Code's system prompt and call themselves
  Claude. Check OpenRouter's activity page to see what served a request.
- A missing or wrong master key returns 500 or 400 rather than 401, because no
  database is configured. The request is still rejected.
- OpenRouter picks the upstream host. Restrict providers and data retention in
  OpenRouter's privacy settings.

## Upgrading

LiteLLM's PyPI and Docker releases were compromised twice in 2026: 1.82.7 and
1.82.8 in March, and 1.107.0 on 2026-10-21 through stolen release-workflow
credentials. Hold upgrades until LiteLLM publishes its post-mortem for the
October incident. After that, install only an exact version at least a week old,
and apply the same cooldown to dependencies:

```bash
gh api repos/BerriAI/litellm/security-advisories --jq '.[0:5][] | "\(.published_at[:10]) \(.severity) \(.summary)"'
uv tool install --python 3.12 --exclude-newer <date a week ago> --with 'prisma==0.15.0' 'litellm[proxy]==<version>'
T=~/.local/share/uv/tools/litellm
env -i HOME="$HOME" PATH="$T/bin:/usr/bin:/bin:/usr/sbin:/sbin" prisma generate --schema "$T/lib/python3.12/site-packages/litellm/proxy/schema.prisma"
launchctl kickstart -k gui/$(id -u)/com.armitage.litellm   # applies database migrations on start
```

`uv tool upgrade litellm` keeps the `==1.105.1` pin, so it never changes the
version on its own.

After an upgrade, check that the status line still shows `5h`/`7d` in a
`claude-mix` session. LiteLLM sends upstream headers back as
`llm_provider-<name>`, and Claude Code reads its plan usage only from the bare
`anthropic-ratelimit-unified-*` names, so `ratelimit_headers.py` copies those
back. It depends on `async_post_call_response_headers_hook` and
`_hidden_params["additional_headers"]`, both internal. Delete the callback once
LiteLLM forwards these headers itself (open upstream as BerriAI/litellm#37764).

## Revert

To remove only the database, revert the commit that added it (`git log --oneline
-- litellm/.config/litellm/docker-compose.yml`), restow, then:

```bash
docker compose -f ~/.config/litellm/docker-compose.yml down -v   # before restowing: deletes container and data volume
docker image rm postgres:17-alpine
launchctl kickstart -k gui/$(id -u)/com.armitage.litellm
security delete-generic-password -s litellm-db-password
security delete-generic-password -s litellm-salt-key
uv tool install --python 3.12 --exclude-newer 2026-10-15T00:00:00Z 'litellm[proxy]==1.105.1'   # drops prisma
rm -rf ~/.cache/prisma-python
```

To remove everything, each step undoes one change from the setup:

```bash
launchctl bootout gui/$(id -u)/com.armitage.litellm
docker compose -f ~/.config/litellm/docker-compose.yml down -v
docker image rm postgres:17-alpine
cd ~/dotfiles && stow -D litellm && rmdir ~/.config/litellm
uv tool uninstall litellm
rm -rf ~/.cache/prisma-python
for s in litellm-master-key litellm-salt-key litellm-db-password openrouter; do security delete-generic-password -s "$s"; done
rm -f ~/Library/Logs/litellm.log
rm -rf ~/.local/state/claude-mix
git log --oneline -- litellm docs/litellm-proxy.md   # then git revert those commits
```

The tracked files as they were before each stage, uncommitted changes included,
are saved as snapshot refs:

```bash
git for-each-ref refs/snapshots                                      # pre-litellm-2026-10-21, pre-litellm-db-2026-10-22
git diff refs/snapshots/<name>                                       # compare
git restore --source=refs/snapshots/<name> --worktree -- .
git update-ref -d refs/snapshots/<name>                              # drop a snapshot
```
