# Installation Guide

This guide covers installing RudderStack agent skills for various coding agents.

## Prerequisites

### Rudder CLI

Install `rudder-cli` from the [rudder-iac releases](https://github.com/rudderlabs/rudder-iac/releases). On macOS and Linux, the install script attached to the latest release picks the archive for your OS and CPU, checks it against the release's checksums file, and puts `rudder-cli` in `~/.local/bin` without `sudo`:

```bash
d=$(mktemp -d) && curl -fsSL https://github.com/rudderlabs/rudder-iac/releases/latest/download/install.sh -o "$d/install.sh" && sh "$d/install.sh"
```

If the download fails with `The requested URL returned error: 404`, a release came out in the last few minutes and its files are still uploading. Wait a minute and run the command again. From 0.29.0 on, each release carries its own copy of the script, which installs that release. To install 0.29.0, replace `latest/download` with `download/v0.29.0` in the URL.

If `~/.local/bin` is not on your `PATH`, add `export PATH="$HOME/.local/bin:$PATH"` to your shell profile and open a new terminal. On Windows, download the `.zip` for your CPU from the [latest release](https://github.com/rudderlabs/rudder-iac/releases/latest). No npm package or Homebrew tap ships rudder-cli; the npm package named `rudder-cli` belongs to someone else.

### RudderStack Authentication

Run `rudder-cli auth login`. It prints a confirmation code such as `K7QM-3XPD` and opens your browser. Sign in, pick a workspace, type the code and click Authorize. rudder-cli stores a personal access token for that workspace in your OS keychain. Your agent can run the command for you. The token never goes through the chat.

`rudder-cli auth login --no-browser` prints the URL without opening a browser, and you open it on the same machine. A browser on another machine cannot finish the sign-in, so use a token over SSH or in a container. `rudder-cli auth logout` removes the token and tries to revoke it.

Browser sign-in is experimental, off by default and not in rudder-cli v1.4.0. It needs `RUDDERSTACK_CLI_EXPERIMENTAL=true` and `RUDDERSTACK_X_BROWSER_LOGIN=true` in your environment. Without them, `rudder-cli auth login` prompts for a token instead.

For CI, or a host with no keychain or browser, create a token under **Settings → Access Tokens** with Read-Write access, then export it as `RUDDERSTACK_ACCESS_TOKEN`, or in a release that has `--with-token` run `printf '%s' "$TOKEN" | rudder-cli auth login --with-token`. Take the token from a secret store, and never paste it into an agent chat.

Verify authentication:

```bash
rudder-cli workspace info
```

## Installing Skills

### Option 1: Skills CLI (Recommended)

The [Skills CLI](https://github.com/vercel-labs/skills) is the universal package manager for agent skills. It works with 40+ coding agents including Claude Code, Cursor, Cline, OpenCode, Codex, and more.

#### Pre-release Installation

Until this repository is published under `rudderlabs/rudder-agent-skills`, clone and install from local:

```bash
# Clone the repository
git clone https://github.com/rudderlabs/rudder-agent-skills.git ~/rudder-agent-skills

# Install skills from local clone
npx skills add ~/rudder-agent-skills --list              # List available skills
npx skills add ~/rudder-agent-skills                     # Interactive install
npx skills add ~/rudder-agent-skills -g --all            # Install all globally
```

To update:

```bash
cd ~/rudder-agent-skills && git pull
npx skills update
```

#### After Release

Once published to GitHub:

```bash
# List available skills
npx skills add rudderlabs/rudder-agent-skills --list

# Interactive installation (prompts for agents and skills)
npx skills add rudderlabs/rudder-agent-skills

# Install specific skills to specific agents
npx skills add rudderlabs/rudder-agent-skills -a claude-code --skill rudder-cli-workflow --skill rudder-data-catalog

# Install all skills globally (available across all projects)
npx skills add rudderlabs/rudder-agent-skills -g --all

# Non-interactive CI/CD installation
npx skills add rudderlabs/rudder-agent-skills -g -y --skill rudder-cli-workflow -a claude-code
```

#### Skills CLI Options

| Option | Description |
|--------|-------------|
| `-g, --global` | Install to user directory instead of project |
| `-a, --agent <agents...>` | Target specific agents (e.g., `claude-code`, `cursor`) |
| `-s, --skill <skills...>` | Install specific skills by name |
| `-l, --list` | List available skills without installing |
| `--copy` | Copy files instead of symlinking |
| `-y, --yes` | Skip all confirmation prompts |
| `--all` | Install all skills to all agents |

#### Updating Skills

```bash
# Update all installed skills
npx skills update

# Update specific skill
npx skills update rudder-cli-workflow

# List installed skills
npx skills list
```

### Option 2: Claude Code Plugin System

For Claude Code specifically, you can use the native plugin system.

#### Pre-release / Manual Installation

```bash
# Clone to the marketplaces directory (directory name must be "rudder-agent-skills")
git clone https://github.com/rudderlabs/rudder-agent-skills.git \
  ~/.claude/plugins/marketplaces/rudder-agent-skills

# Then in Claude Code, install the plugins:
/plugin install rudder-core@rudder-agent-skills
/plugin install rudder-cli@rudder-agent-skills
```

To update:

```bash
cd ~/.claude/plugins/marketplaces/rudder-agent-skills && git pull
```

#### After Release

```bash
# Add marketplace and install plugins
/plugin marketplace add rudderlabs/rudder-agent-skills
/plugin install rudder-core@rudder-agent-skills
/plugin install rudder-cli@rudder-agent-skills
```

Or non-interactively:

```bash
claude plugin marketplace add rudderlabs/rudder-agent-skills
claude plugin install rudder-core@rudder-agent-skills
claude plugin install rudder-cli@rudder-agent-skills
```

### Option 3: Manual Symlink

For maximum control, symlink skills directly:

```bash
# Clone once
git clone https://github.com/rudderlabs/rudder-agent-skills.git ~/rudder-agent-skills

# Create symlinks for Claude Code
mkdir -p ~/.claude/skills
ln -s ~/rudder-agent-skills/plugins/rudder-core/skills/rudder-data-catalog ~/.claude/skills/
ln -s ~/rudder-agent-skills/plugins/rudder-cli/skills/rudder-cli-workflow ~/.claude/skills/

# Create symlinks for Cursor
mkdir -p .cursor/skills
ln -s ~/rudder-agent-skills/plugins/rudder-core/skills/rudder-data-catalog .cursor/skills/
ln -s ~/rudder-agent-skills/plugins/rudder-cli/skills/rudder-cli-workflow .cursor/skills/
```

### Option 4: Copy

Copy skills directly into your project:

```bash
git clone https://github.com/rudderlabs/rudder-agent-skills.git /tmp/rudder-agent-skills

mkdir -p .claude/skills
cp -r /tmp/rudder-agent-skills/plugins/rudder-core/skills/* .claude/skills/
cp -r /tmp/rudder-agent-skills/plugins/rudder-cli/skills/* .claude/skills/
```

### Option 5: Git Submodule

Add as a submodule for version-controlled dependency:

```bash
# Add submodule
git submodule add https://github.com/rudderlabs/rudder-agent-skills.git .rudder-skills

# Create symlinks
mkdir -p .claude/skills
ln -s ../.rudder-skills/plugins/rudder-cli/skills/rudder-cli-workflow .claude/skills/
```

## Verifying Installation

### With Skills CLI

```bash
npx skills list
```

### With Claude Code

```bash
claude

# Ask about available skills
You: What RudderStack skills do you have available?
```

Claude should list skills like `rudder-cli-workflow`, `rudder-data-catalog`, etc.

## Project Structure (after installation)

```
your-project/
├── .claude/
│   └── skills/
│       ├── rudder-cli-workflow/
│       │   └── SKILL.md
│       ├── rudder-data-catalog/
│       │   └── SKILL.md
│       └── ...
├── transformations/          # Your transformation specs
│   ├── my-lib.yaml
│   └── javascript/
│       └── my-lib.js
└── ...
```

## Supported Agents

Skills can be installed to any of these agents via the Skills CLI:

| Agent | `--agent` flag | Project Path | Global Path |
|-------|----------------|--------------|-------------|
| Claude Code | `claude-code` | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `cursor` | `.agents/skills/` | `~/.cursor/skills/` |
| Cline | `cline` | `.agents/skills/` | `~/.agents/skills/` |
| OpenCode | `opencode` | `.agents/skills/` | `~/.config/opencode/skills/` |
| Codex | `codex` | `.agents/skills/` | `~/.codex/skills/` |
| Windsurf | `windsurf` | `.windsurf/skills/` | `~/.codeium/windsurf/skills/` |

See the [Skills CLI documentation](https://github.com/vercel-labs/skills#supported-agents) for the full list of 40+ supported agents.

### Codex CLI and access tokens

This section applies when you use `RUDDERSTACK_ACCESS_TOKEN`. A browser sign-in with `rudder-cli auth login` stores the token in the keychain and needs no environment override.

`rudder-cli` reads `RUDDERSTACK_ACCESS_TOKEN`, not `RUDDER_ACCESS_TOKEN`. Export it in the terminal that starts Codex, then ask Codex to run `test -n "$RUDDERSTACK_ACCESS_TOKEN"` without printing the value. If the check succeeds, no environment override is needed. If it fails while the variable is set in that terminal, start Codex with a fresh process and shell environment inheritance:

```bash
codex --no-daemon -c shell_environment_policy.inherit=all
```

After installing the plugin or signing in to MCP, resume from the same terminal with `codex --no-daemon -c shell_environment_policy.inherit=all resume --last`. Run the check once after resuming. If it still fails, do not repeat the restart: `inherit=all` does not override `shell_environment_policy.exclude` or `include_only`. Inspect those filters in `~/.codex/config.toml`, the project's `.codex/config.toml` and any managed policy, then make only an approved adjustment that allows `RUDDERSTACK_ACCESS_TOKEN`. If the filter cannot be changed, run `rudder-cli auth login` in your terminal and confirm `rudder-cli workspace info --json` reaches the intended workspace. A saved CLI login also works without the environment override. Never put the token value on a command line, in Codex config or in chat. `inherit=all` passes every environment variable to Codex shell commands, so use it only when the token check needs it.

If `rudder-cli --version` fails because it cannot open `~/.rudder/cli.log`, the Codex sandbox has denied the CLI's home log write. Restart with `codex --no-daemon --add-dir "$HOME/.rudder" resume --last`, adding `-c shell_environment_policy.inherit=all` before `resume --last` only if the token check also failed. This grants the CLI write access to its log and saved login directory. Do not copy CLI credentials into the project or ask the agent to read that directory.

## Optional: Claude Code Settings

You can add project-specific Claude Code settings in `.claude/settings.local.json`:

```json
{
  "permissions": {
    "allow": [
      "Bash(rudder-cli validate -l ./)",
      "Bash(rudder-cli apply --dry-run -l ./)",
      "Bash(rudder-cli transformations test --all -l ./)"
    ]
  }
}
```

This pre-approves common Rudder CLI commands. Note: Do not commit `settings.local.json` to version control (it's user-specific).

## Troubleshooting

### Skills not detected

1. Verify the directory structure: `<agent>/skills/<skill-name>/SKILL.md`
2. Check file permissions
3. Restart your coding agent
4. Run `npx skills list` to see installed skills

### "rudder-cli not found"

1. Ensure Rudder CLI is installed: `which rudder-cli`
2. Check your PATH includes the CLI location
3. Try the full path: `~/.local/bin/rudder-cli`, where the install above puts it

### Authentication errors

```bash
# Sign in again through the browser
rudder-cli auth login

# Verify
rudder-cli workspace info
```

### Skills CLI issues

```bash
# Clear npx cache and retry
npx clear-npx-cache
npx skills add rudderlabs/rudder-agent-skills --list
```
