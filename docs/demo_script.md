# Cryonexis · 2 minute 45 second recording

Use the [recording checklist](checklist.md). Use local mode throughout. Before recording, open the [earlier verified AWS response](../assets/aws-verified.png) in a second tab. Label this capture as prior evidence in the recording. The sequence requires no new cloud requests.

## 0:00–0:18 · The choice

**Show** Overview with the Delhi demo and ₹1,500 selected. Point to the architectural cutaway, calculated watt labels, price and recommended purchases.

**Say** “A cold night is coming. Should a family spend its limited budget on curtains, draft protection or the roof? Knowing the outdoor low doesn’t tell us how fast this room will cool, or where the money would make the most difference.”

## 0:18–0:40 · One household

**Show** Start Assessment. Show the room dimensions. Click Next · Building fabric and point to single glazing. Click Next · Night settings and point to high drafts. Leave the live weather box unchecked and click Run assessment.

**Say** “I’m Piyush Bhor from Cryonexis. This is a synthetic Delhi household with three occupants, brick walls and a concrete roof. We can fetch a live forecast from Open-Meteo. Today I’m holding the weather constant so every spending decision faces exactly the same night.”

## 0:40–1:06 · Interactive thermal twin

**Show** Select Baseline and move the timeline from 18:00 to 06:00. Switch to Optimized. Highlight the watt labels, W/K bars and before-and-after temperatures.

**Say** “The color shows the magnitude of modeled heat flow. Watch the watts change through the roof, walls, windows and air leaks. The model balances these flows against heat from occupants and the room’s thermal mass. We add up how far and how long indoor temperatures fall below eighteen degrees. That’s an adjustable comparison benchmark.”

## 1:06–1:47 · What the budget buys

**Show** Open Intervention Optimizer. Select ₹0, then ₹1,500. Drag the slider and finish with the ₹4,200 shortcut. Trace the stepped cost curve, then scroll down to the strategy comparison bars. Keep the reference at 18 °C.

**Say** “With zero rupees the baseline stands. At fifteen hundred the model picks seals and curtains. Each step here is a spending threshold that unlocks a better result. At forty-two hundred we have nineteen feasible packages. Each gets its own simulation because products can overlap. Cheapest first buys curtains too early to afford the roof work. Our optimizer chooses a door sweep, window seals and roof lining for four thousand fifty rupees. Exposure drops from 83.42 to 73.93 degree-hours. That’s 9.49 avoided, with 150 rupees left.”

## 1:47–2:18 · Evidence of signed Lambda execution

**Show** AWS Integration. Point to the signed request and result check without clicking Test AWS Connection. Switch to the previous verification screenshot, clearly labeled “Earlier signed invocation · 19 Dec 2026”. Show the timestamp, 19 packages, ₹4,050 and 73.933 °C·h. Return to the dashboard.

**Say** “The interface is running locally for this recording. We also deployed the same solver as a private AWS Lambda in Mumbai. Here’s the earlier signed verification, captured before the interface redesign. Boto3 sent twelve temperatures and the anonymous room data. The dashboard checked the response against the local calculation. The same nineteen combinations gave the same plan and the same exposure.”

## 2:18–2:45 · Community and limits

**Show** Community Impact at ₹6,000. Point to allocated funding, the household bars and avoided degree-hours. End on Reports with the download options visible.

**Say** “A relief group can also compare spending across households. With six thousand rupees and three fictional homes, this allocation avoids about eighteen modeled degree-hours. The distribution still needs a fairness review. Our prices and building assumptions are illustrative. We need real indoor measurements and local quotes before anyone relies on these estimates. That’s Cryonexis.”
