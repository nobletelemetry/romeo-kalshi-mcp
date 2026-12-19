<p align="center"><img src="assets/banner.svg" alt="Noble Telemetry | romeo-kalshi-mcp" width="100%" /></p>

<p align="center">
  <a href="https://github.com/justindrouthier-svg/romeo-kalshi-mcp/actions"><img src="https://github.com/justindrouthier-svg/romeo-kalshi-mcp/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/MCP-v2-10F5A8" alt="MCP v2" />
  <img src="https://img.shields.io/badge/license-MIT-F5B731" alt="MIT License" />
</p>

**Own the metal, own the math.**

`romeo-kalshi-mcp` is a zero-custody, read-only **Kalshi MCP v2 server**, **dual Ed25519 + RSA-PSS signer**, **exact Decimal parabolic fee calculator**, and **1-second L2 CLOB tick recorder** by [Noble Telemetry](https://romeodesk.com).

## 60-Second Quickstart

### Claude Code
```bash
claude mcp add romeo-kalshi -- uvx --from git+https://github.com/justindrouthier-svg/romeo-kalshi-mcp romeo-kalshi-mcp
```

### Cursor (`~/.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "romeo-kalshi": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/justindrouthier-svg/romeo-kalshi-mcp", "romeo-kalshi-mcp"],
      "env": { "KALSHI_ENV": "prod", "KALSHI_API_KEY_ID": "", "KALSHI_PRIVATE_KEY_PATH": "" }
    }
  }
}
```

### Standalone 1-Second CLOB Recorder (Zero API Keys)
```bash
uvx --from git+https://github.com/justindrouthier-svg/romeo-kalshi-mcp romeo-clob-record --tickers KXBTC15M-26DEC191200-00 --out ticks.csv
```

## Need Production Infrastructure?

| Kit | Pricing | Built For |
| :--- | :---: | :--- |
| **[ROMEO Replay Lab](https://romeodesk.com)** | **$49** *(one-time)* | Offline markouts, Brier calibration, 5c band audits & 2x-fee stress testing |
| **[Obsidian Cockpit](https://romeodesk.com)** | **$79** *(one-time)* | 10Hz dark-mode WebSocket HUD, FastAPI delta server & mobile PWA |
| **[ROMEO Execution Core](https://romeodesk.com)** | **$249** *(one-time)* | Headless async execution, ReadTimeout reconciliation, Order Groups & `strategy.py` contract |
| **[Sovereign Full Bundle](https://romeodesk.com)** | **$299** *(save $78)* | All three kits with complete source ownership and zero recurring fees |
| **[Sovereign Desk Setup](https://romeodesk.com)** | **$750** *(fixed-scope)* | Full Bundle + 1-on-1 async architecture handoff on your own Render/VPS host |
