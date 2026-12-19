# Recording plan · 2 minutes 50 seconds

Prepare the app at desktop width. Load the demo, open Compare strategies, and select ₹4,200. Hide account details, notifications and terminal profiles. Record the cloud segment only after authorization and successful deployment. Use the fallback narration if still blocked.

## 0:00–0:20 · The decision

**Show** the ₹4,200 comparison. Point to the baseline and optimized cold degree-hours.

**Say** “If a family has forty-two hundred rupees to prepare one room for a cold night, should they spend it on curtains, draft protection, or the roof? The outdoor low alone cannot answer that question. Here, the order in which we spend changes the result.”

## 0:20–0:40 · The twin

**Show** Overview, click Load Demo Scenario, pause on the simulated label, then point at the cyan and amber lines.

**Say** “I’m Piyush Bhor from Cryonexis. This is Thermal Twin AI. It builds a simplified digital model of one room. The dotted line shows outdoor conditions, cyan is the room today, and amber shows what the proposed improvements might change.”

## 0:40–1:15 · Inputs and overnight physics

**Show** Start Assessment. Highlight the 4 × 3 m footprint, concrete roof, single glazing and high drafts. Leave forecast unchecked. Click Run assessment. Show the loss bars and scroll to sensitivity.

**Say** “This synthetic Delhi room starts at nineteen degrees with three occupants. I can use a city forecast from Open-Meteo, but I’m keeping the same winter night for a repeatable test. Each hour, heat leaves through the walls, roof, glazing and air exchange. Occupants add heat. The room’s effective mass slows the change. We add up the temperature shortfall below eighteen degrees over time. That reference is adjustable. Here’s how the result changes if heat loss is twenty percent lower or higher.”

## 1:15–1:55 · Optimization

**Show** Intervention Optimizer. Select ₹0, then ₹1,500. Drag the slider and use the ₹4,200 shortcut for precision. Pause over the comparison, then expand All feasible packages.

**Say** “At zero, there’s no purchase. With fifteen hundred rupees, seals and curtains fit. Now watch what happens when we increase the budget. At forty-two hundred, the optimizer tries nineteen feasible packages. It checks which items apply and rejects conflicts. It runs the heat model again for each combination because savings can overlap. Cheapest first buys curtains and leaves too little for roof work. Cryonexis chooses a door sweep, seals and roof lining. That costs four thousand fifty rupees, leaving one hundred fifty. Exposure falls to seventy-three point nine three degree-hours.”

## 1:55–2:25 · Cloud evidence

**Show if deployed** AWS Integration. Click Test AWS Connection once. Keep the actual verification time and returned cost visible. Switch to Lambda for the same inputs. Avoid showing the AWS console or identifiers.

**Say only after success** “This control sends the room and twelve outdoor temperatures through a signed Boto3 call to a private AWS Lambda function. The function validates the inputs, runs the same physics and search, and returns the calculation. The app compares that response against its local computation. Here’s the verification time and the actual package returned for this room.”

**If blocked** Show the real unverified status, then the local handler test and package allowlist. Say “I’ve packaged the solver for private AWS Lambda execution and tested the handler locally. The cloud client checks every returned calculation before using it. I haven’t verified a live invocation. This demonstration uses local Python, including the exact same room simulation and budget search.” This fallback leaves the AWS evidence requirement open.

## 2:25–2:50 · Impact and limits

**Show** Community Impact at ₹6,000, then Reports with the selected household plan.

**Say** “For this room, the plan avoids about nine and a half modeled degree-hours. For a community fund, we can compare packages across three fictional homes. The allocation needs a fairness review. These are estimates with illustrative prices. Our next step is to compare them with measured room temperatures and local quotes before anyone relies on them.”
