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
| `/model` picker rows | `litellm/.config/litellm/claude-settings.json` (passed with `--settings`) |
| Launcher | `litellm/.local/bin/claude-mix` |
| launchd wrapper | `litellm/.local/bin/litellm-launchd` |
| launchd agent | `litellm/Library/LaunchAgents/com.armitage.litellm.plist` |
| Master key | Keychain item `litellm-master-key` |
| OpenRouter key | Keychain item `openrouter` |
| Log | `~/Library/Logs/litellm.log` |

## Install on a new machine

`litellm` is not in the `install.sh` stow whitelist because it needs the steps
below first.

```bash
uv tool install --python 3.12 --exclude-newer 2026-10-15T00:00:00Z 'litellm[proxy]==1.105.1'
security add-generic-password -a "$USER" -s litellm-master-key -w "sk-litellm-$(openssl rand -hex 24)"
security add-generic-password -a "$USER" -s openrouter -w   # prompts for the OpenRouter API key
cd ~/dotfiles && stow --no-folding litellm
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.armitage.litellm.plist
```

## Use

```bash
claude-mix                                                   # then /model
launchctl kickstart -k gui/$(id -u)/com.armitage.litellm    # after changing config or keys
```

To add a model, add a `model_list` entry to `config.yaml`, add a matching row to
`claude-settings.json`, and kickstart the agent.

Quirks:

- In `/model`, `Enter` saves the choice as the default for every Claude Code
  session, `s` switches this session only. Plain `claude` can't serve proxy-only
  models, so when `claude-mix` exits and the saved default is one of them, it
  resets the default to what it was at launch.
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
uv tool install --python 3.12 --exclude-newer <date a week ago> 'litellm[proxy]==<version>'
launchctl kickstart -k gui/$(id -u)/com.armitage.litellm
```

`uv tool upgrade litellm` keeps the `==1.105.1` pin, so it never changes the
version on its own.

## Revert

Each step undoes one change from the setup:

```bash
launchctl bootout gui/$(id -u)/com.armitage.litellm
cd ~/dotfiles && stow -D litellm && rmdir ~/.config/litellm
uv tool uninstall litellm
security delete-generic-password -s litellm-master-key
security delete-generic-password -s openrouter
rm -f ~/Library/Logs/litellm.log
git log --oneline -- litellm docs/litellm-proxy.md   # then git revert those commits
```

The tracked files as they were before the setup, uncommitted changes included,
are saved at `refs/snapshots/pre-litellm-2026-10-21`:

```bash
git diff refs/snapshots/pre-litellm-2026-10-21                       # compare
git restore --source=refs/snapshots/pre-litellm-2026-10-21 --worktree -- .
git update-ref -d refs/snapshots/pre-litellm-2026-10-21               # drop the snapshot
```
