# Execution and data flow

1. Streamlit holds an anonymous room and budget in session state. No database or user login is required. Changing presets resets cloud mode and weather to the offline demo.
2. The weather adapter sends predefined city coordinates to [Open-Meteo](https://open-meteo.com/en/docs). It requests three local days, selects the next 18:00 start, checks timestamps and values and falls back to synthetic data on failure. Cache lifetime is 30 minutes. The demo uses the same temperatures across dates.
3. The local engine validates exact fields, types, ranges and glazing area. It returns baseline, cheapest-first and optimized simulations, alternatives and sensitivity. See [the model](methodology.md).
4. Cloud mode sends only the home object and temperature list through Boto3. The dashboard accepts a successful synchronous Lambda result only after a local structural and numerical comparison. The session reuses it until inputs change. Failed calls fall back locally. The community calculation and lower-budget explanatory comparison always run locally.
5. Local facts are deterministic. A configured Bedrock model can order those facts on explicit request. Any response other than a complete permutation of integer indices is discarded. No generated prose is displayed.
6. Reports are generated in memory. The browser stores downloads. Avoid sharing sensitive inputs. No public HTTP endpoint, persistent home store or analytics service is required.

See [deployment](aws_deployment.md) for the JSON contract and permissions. The repository screenshots use synthetic households. The AWS response was captured during a genuine invocation. The viewer starts in local mode and verification is per session. The sensitivity curve enumerates local packages once and retains the best result as each new cost becomes affordable.
