<p align="center"><img src="assets/banner.svg" alt="Noble Telemetry | romeo-kalshi-mcp" width="100%" /></p>

**Own the metal, own the math.**

`romeo-kalshi-mcp` is a zero-custody, read-only **Kalshi MCP v2 server**, **dual Ed25519 + RSA-PSS signer**, **exact Decimal parabolic fee calculator**, and **1-second L2 CLOB tick recorder** by [Noble Telemetry](https://romeodesk.com).

## 60-Second Quickstart

### Claude Code
```bash
claude mcp add romeo-kalshi -- uvx romeo-kalshi-mcp
```

### Cursor (`~/.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "romeo-kalshi": {
      "command": "uvx",
      "args": ["romeo-kalshi-mcp"],
      "env": { "KALSHI_ENV": "prod", "KALSHI_API_KEY_ID": "", "KALSHI_PRIVATE_KEY_PATH": "" }
    }
  }
}
```

### Standalone 1-Second CLOB Recorder (Zero API Keys)
```bash
romeo-clob-record --tickers KXBTC15M-26DEC191200-00 --out ticks.csv
```

## Need Production Infrastructure?

| Kit | Pricing | Built For |
| :--- | :---: | :--- |
| **[ROMEO Replay Lab](https://romeodesk.com)** | **$49** *(one-time)* | Offline markouts, Brier calibration, 5c band audits & 2x-fee stress testing |
| **[Obsidian Cockpit](https://romeodesk.com)** | **$79** *(one-time)* | 10Hz dark-mode WebSocket HUD, FastAPI delta server & mobile PWA |
| **[ROMEO Execution Core](https://romeodesk.com)** | **$249** *(one-time)* | Headless async execution, ReadTimeout reconciliation, Order Groups & `strategy.py` contract |
| **[Sovereign Full Bundle](https://romeodesk.com)** | **$299** *(save $78)* | All three kits with complete source ownership and zero recurring fees |
| **[Sovereign Desk Setup](https://romeodesk.com)** | **$750** *(fixed-scope)* | Full Bundle + 1-on-1 async architecture handoff on your own Render/VPS host |
