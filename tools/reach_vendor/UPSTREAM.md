# Public research modules

Only these pinned MIT code modules are included. Verify exact source bytes with `sha256sum -c files.sha256` from this directory.

| Module | Source commit | Official source archive SHA-256 |
| --- | --- | --- |
| Agent Reach 1.6.2 | 3bf3f00078d32d023b3ee150906e7cd006312e8a | e9ada1dcdecb32ec0252a20e685383c3a3041f33d106c9baff4135cd16f16b0e |
| Last30Days 4.10.0 | 4e163138160f538ed4b2d13b0342d17df128ed87 | 56972c2304ad19bd893b825478c94c80dd7db100b949e9b91a0cb377f7281317 |

Agent Reach source: https://github.com/Panniantong/Agent-Reach/tree/3bf3f00078d32d023b3ee150906e7cd006312e8a
Last30Days source: https://github.com/mvanhorn/last30days-skill/tree/4e163138160f538ed4b2d13b0342d17df128ed87

Only Agent Reach's keyless public indexed search and URL validation are invoked. Queries use a fixed public topic, no project content or credentials. Last30Days supplies the date confidence and recency functions. Provider output is treated as data. No auto-install, browser cookies, proxy, login, paid enrichment, platform retry rotation or video download is invoked.

Native search test returned five index rows, including a YouTube video dated 2018-01-19 and an undated TikTok post. Both fail the current 30-day evidence gate. The provider later returned its free MCP rate-limit message. See `checks/reach-native.json` for the resulting explicit rate-limit status. Last30Days processed the actual dated Google News and Google Trends rows in the studio cache.
