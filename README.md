# Cryonexis — Thermal Twin AI

**Predict the cold. Protect the vulnerable. Optimize every rupee.**

Piyush Bhor · Team Cryonexis · Solo · AI for Social Good · AWS Winter Hacks 2026

A weather forecast cannot tell a family which draft or insulation improvement to buy. Cryonexis estimates how one room cools overnight and tests affordable packages against that room's heat balance. A community view explores how a relief organization might distribute a shared fund across synthetic homes.

[Open Cryonexis on Posit Connect Cloud](https://01a293a7-47c7-f1f8-5540-0a26f6525171.share.connect.posit.cloud/)

The public app runs the Python model on Posit without signing in. AWS invocation is disabled. The AWS page shows archived verification evidence.

**Verified on AWS** · Private Lambda in Mumbai · 34 passing tests · Local Streamlit interface

![Dashboard with a synthetic Delhi night, budget slider and calculated plan](assets/overview.png)

## Try it on Windows

From the repository root in PowerShell, using Python 3.13 and no activation script:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [the local dashboard](http://127.0.0.1:8501). Use Ctrl+C to stop. Choose **Load Demo Scenario → Compare strategies → ₹4,200**. The default synthetic forecast works offline after installation. No AWS account is required for local use.

## Start with a room

Choose **Start Assessment**, then move through Room, Fabric and Night. The draft preserves edits when you go back to a previous step. **Run assessment** applies the draft to the twin. Selecting a sample home instead loads its offline scenario immediately.

![Guided household assessment](assets/assessment.png)

## What changes with the budget?

The Delhi demo has a 4 × 3 × 2.8 m brick room, concrete roof, 2.5 m² of single glazing, a loose door, high drafts, no added insulation, three occupants, a 19 °C start and an 18 °C comparison reference. Outdoor inputs run from 18:00 through 05:00 IST with a low of 4 °C. The end state is at 06:00.

| Strategy | Cap | Spend | Minimum | Mean | Cold degree-hours |
|---|---:|---:|---:|---:|---:|
| Baseline | ₹4,200 | ₹0 | 6.29 °C | 11.09 °C | 83.42 |
| Cheapest first | ₹4,200 | ₹1,800 | 6.65 °C | 11.53 °C | 78.11 |
| Optimized | ₹4,200 | ₹4,050 | 6.97 °C | 11.88 °C | 73.93 |

With ₹1,500 the solver picks window seals and curtains for ₹1,450. At ₹4,200 it tests 19 feasible packages and chooses a door sweep, window seals and professional roof lining. The reduction is **9.49 °C·h** from baseline. Greedy buys curtains early and cannot fit the roof work. Select **Preview ₹4,650 budget** to inspect the next improvement above ₹4,200. This action changes the active budget. The next threshold is computed from the feasible package costs. Sometimes the two strategies tie. All figures are simulated and rounded independently.

![Budget sensitivity and alternative strategies](assets/optimizer.png)

## Explore the thermal twin

On Overview or Thermal Digital Twin, move the hourly selector between 18:00 and 06:00 and switch between baseline and optimized. The house is a fixed architectural illustration. Its geometry and finishes are illustrative across all profiles. The overlay, timeline, conductance chart and watt labels reflect the selected simulation. The colors show modeled heat-flow magnitudes on a shared scale. The labels show signed watts. Because a warmer room can lose heat faster, compare the conductance bars to isolate the effect of a retrofit.

![Thermal twin with hourly comparison and conductance](assets/twin.png)

## How it works

```mermaid
flowchart LR
  A[Room and budget] --> S[Streamlit]
  W[Open-Meteo or synthetic night] --> S
  S --> L[Local Python engine]
  S -->|Optional signed Boto3 invoke| F[Private Lambda]
  F --> M[Same model and exhaustive search]
  L --> M
  M --> R[Charts, facts and reports]
  L --> K[Community knapsack]
```

- **Assessment** supports six Indian cities, three presets and anonymous room inputs. [Open-Meteo](https://open-meteo.com/en/docs) supplies local forecast temperatures, humidity and wind with a labeled fallback.
- **Twin** solves a first-order energy balance analytically for each hour. Heat flow depends on exposed area, fabric properties and air exchange. Internal gains and effective heat capacity slow cooling.
- **Optimizer** enumerates applicable compatible subsets within budget. Each gets a fresh simulation. The lowest integrated temperature deficit wins, then the lowest spend. Inspect sensitivity at ±20% heat loss.
- **Community** computes a multiple-choice knapsack over household packages. **Reports** exports CSV and printable HTML.
- **AWS** includes a private Lambda package and a signed client that cross-checks returned calculations. The deployed function was invoked from the dashboard and matched the local engine for both the ₹1,500 and ₹4,200 caps. Bedrock is optional and can only prioritize calculated facts. No Bedrock request was made during development.

See [architecture](docs/architecture.md), [model and assumptions](docs/methodology.md) and [AWS deployment, permissions, costs and cleanup](docs/aws_deployment.md). [.env.example](.env.example) records the fixed SDK profile and region and the optional model variable. The app does not load .env files. Keep credentials in AWS-managed profiles.

![Fresh local session on the AWS integration page](assets/aws.png)

The [earlier signed verification screenshot](assets/aws-verified.png) records the genuine Lambda result in the previous interface. The frontend redesign used local calculations and stubbed cloud tests with no new AWS invocations.

The local UI starts without invoking AWS. Invocations may incur costs. For an authorized private session with approved AWS costs, set `$env:CRYONEXIS_PRIVATE_AWS="1"` in PowerShell before starting the local server. Keep this setting unset on public deployments. In the private session, open AWS Integration and use Test AWS Connection. New sessions show their own verification state. The existing role and named profile are described in the deployment guide. Public code does not include AWS access.

![Community allocation](assets/community.png)

[Report preview](assets/reports.png) · [Model details](assets/method.png)

## Verification

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m pip check
```

34 tests passed on Windows with Python 3.13.17. Tests cover validation, analytic behavior, exhaustive comparisons, weather fallback, allocation, dashboard state, reports, handler and stubbed SDK responses, all sensitivity breakpoints, hourly heat-flow rendering, form validation, guided steps, budget previews, accessible heat-flow labels and cloud failover. An additional live Delhi forecast check returned 12 hours. For optional browser QA with Edge and the server running, install Playwright separately and run the script below. It exercises the two thermal layers, guided workflow, downloads, mobile layout and local font loading, then refreshes the dashboard screenshot.

```powershell
.\.venv\Scripts\python -m pip install playwright==1.66.1
.\.venv\Scripts\python tests/browser_smoke.py
```

## Scope and next steps

Experimental decision support. Costs and coefficients are illustrative. The reference is an analytical benchmark only. No measured building validation, medical guidance or emergency assessment is provided. Preserve ventilation, combustion air and exits. Have qualified installers review products and fire, moisture and structural risks. See [HSENI ventilation precautions](https://www.hseni.gov.uk/articles/managing-your-appliances).

Next steps include consent-based temperature logging, regional installer quotes, multi-zone calibration and community-defined allocation constraints.

## Credits and project materials

Team Cryonexis used OpenAI Codex for implementation, testing, interface design and writing, and OpenAI image generation for the illustration in `static/house.png`. The thermal overlay is generated in Python from model values. DM Sans is bundled for offline use under the [SIL Open Font License](static/OFL.txt). [MIT license](LICENSE) applies to project code and original artwork. Dependencies retain their own licenses, including Streamlit, Plotly.py, pandas, Requests, Boto3 and pytest. Forecast data by [Open-Meteo](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), subset to overnight hours. Synthetic home and weather examples are fictional.

[Submission text](docs/submission_description.md) · [Recording script](docs/demo_script.md) · [Judging review and checklist](docs/checklist.md)
