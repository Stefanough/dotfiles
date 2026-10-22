# LiteLLM proxy for Claude Code

`claude-mix` starts Claude Code against a local LiteLLM proxy so one session can
switch between Claude models on the claude.ai subscription and OpenRouter models.
Plain `claude` is unaffected.

## What it routes

| Request model | Upstream | Credential |
|-|-|-|
| `claude-*`, `anthropic/*` | api.anthropic.com | your claude.ai login, forwarded by LiteLLM |
| `deepseek-v4.1-flash` | OpenRouter (`deepseek/deepseek-v4.1-flash-1017`) | Keychain item `openrouter` |

The subscription token is only forwarded to `anthropic/` deployments. This was
verified on 2026-10-21 against an echo upstream: the OpenRouter route received
only the OpenRouter key.

## Pieces

| Piece | Location |
|-|-|
| LiteLLM 1.105.1 | `uv tool install --python 3.12 --exclude-newer 2026-10-15T00:00:00Z 'litellm[proxy]==1.105.1'` |
| Proxy config | `litellm/.config/litellm/config.yaml` |
| `/model` picker rows | `litellm/.config/litellm/claude-settings.json` (passed with `--settings`) |
| Launcher | `litellm/.local/bin/claude-mix` |
| launchd wrapper | `litellm/.local/bin/litellm-launchd` |
| launchd agent | `litellm/Library/LaunchAgents/com.armitage.litellm.plist` |
| Master key | Keychain item `litellm-master-key` |
| OpenRouter key | Keychain item `openrouter` |
| Log | `~/Library/Logs/litellm.log` |

## Use

```bash
security add-generic-password -a "$USER" -s openrouter -w   # prompts for the key
launchctl kickstart -k gui/$(id -u)/com.armitage.litellm    # reload secrets/config
claude-mix                                                   # then /model
```

To add a model, add a `model_list` entry to `config.yaml`, add a matching row to
`claude-settings.json`, and kickstart the agent.

## Revert

Each step undoes one change from the setup:

```bash
launchctl bootout gui/$(id -u)/com.armitage.litellm
cd ~/dotfiles && stow -D litellm && rmdir ~/.config/litellm
uv tool uninstall litellm
security delete-generic-password -s litellm-master-key
security delete-generic-password -s openrouter
rm -f ~/Library/Logs/litellm.log
git checkout master && git branch -D feat/litellm-proxy
```

The tracked files as they were before the setup, uncommitted changes included,
are saved at `refs/snapshots/pre-litellm-2026-10-21`:

```bash
git diff refs/snapshots/pre-litellm-2026-10-21                       # compare
git restore --source=refs/snapshots/pre-litellm-2026-10-21 --worktree -- .
git update-ref -d refs/snapshots/pre-litellm-2026-10-21               # drop the snapshot
```
