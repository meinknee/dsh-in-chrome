# Development

Per-agent browsing is now part of DeepSeek Harness itself. The `perAgent`,
`lazy`, and `deferDiscovery` modes of `mcp-client` landed upstream on `main`
(`packages/mcp/mcp-client`), so this repo no longer carries a source patch — it
ships config recipes only.

Contributions to the underlying feature belong in
[deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness),
under `packages/mcp/mcp-client`.
