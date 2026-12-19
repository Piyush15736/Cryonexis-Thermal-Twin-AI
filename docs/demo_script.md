# Cryonexis · 2 minute 45 second recording

Use the [recording checklist](checklist.md). Begin in local mode to avoid repeated AWS calls while changing the budget. This sequence uses one signed invocation near the end. Keep the browser on the dashboard.

## 0:00–0:18 · The choice

**Show** Overview with the Delhi demo and ₹1,500 selected. Highlight the outdoor low, indoor low and recommended purchases.

**Say** “A cold night is coming. Should a family spend its limited budget on curtains, draft protection or the roof? Knowing the outdoor low doesn’t tell us how fast this room will cool, or where the money would make the most difference.”

## 0:18–0:40 · One household

**Show** Start Assessment. Point to room dimensions, single glazing and high drafts. Leave the live weather box unchecked and click Run assessment.

**Say** “I’m Piyush Bhor from Cryonexis. This is a synthetic Delhi household with three occupants, brick walls and a concrete roof. We can fetch a live forecast from Open-Meteo. Today I’m holding the weather constant so every spending decision faces exactly the same night.”

## 0:40–1:06 · Interactive thermal twin

**Show** Select Baseline and move Hour from 18:00 to 06:00. Switch to Optimized. Highlight the watt labels, W/K bars and before-and-after temperatures.

**Say** “The color shows the magnitude of modeled heat flow. Watch the watts change through the roof, walls, windows and air leaks. The model balances these flows against heat from occupants and the room’s thermal mass. We add up how far and how long indoor temperatures fall below eighteen degrees. That’s an adjustable comparison benchmark.”

## 1:06–1:47 · What the budget buys

**Show** Open Intervention Optimizer. Select ₹0, then ₹1,500. Drag the slider and finish with the ₹4,200 shortcut. Trace the stepped cost curve and the three strategy cards. Keep the reference at 18 °C.

**Say** “With zero rupees the baseline stands. At fifteen hundred the model picks seals and curtains. Each step here is a spending threshold that unlocks a better result. At forty-two hundred we have nineteen feasible packages. Each gets its own simulation because products can overlap. Cheapest first buys curtains too early to afford the roof work. Our optimizer chooses a door sweep, window seals and roof lining for four thousand fifty rupees. Exposure drops from 83.42 to 73.93 degree-hours. That’s 9.49 avoided, with 150 rupees left.”

## 1:47–2:18 · Signed Lambda invocation

**Show** Open AWS Integration and click Test AWS Connection once. Wait for the actual timestamp, matched status and ₹4,050 response. Select Use Lambda for household changes with the same inputs. Show AWS Lambda as execution mode, then switch back to local.

**Say** “Now I’m sending the same anonymous room inputs and twelve outdoor temperatures to our private AWS Lambda in Mumbai. Boto3 signs the request. The function runs the physics and package search and returns the calculations. The dashboard checks the complete response against the local solver. Here’s the actual verification time and the same package from Lambda.”

If verification fails, pause recording and restore access. Never substitute a screenshot for a live success.

## 2:18–2:45 · Community and limits

**Show** Community Impact at ₹6,000. Point to allocated funding, the household bars and avoided degree-hours. End on Reports with the download options visible.

**Say** “A relief group can also compare spending across households. With six thousand rupees and three fictional homes, this allocation avoids about eighteen modeled degree-hours. The distribution still needs a fairness review. Our prices and building assumptions are illustrative. We need real indoor measurements and local quotes before anyone relies on these estimates. That’s Cryonexis.”
