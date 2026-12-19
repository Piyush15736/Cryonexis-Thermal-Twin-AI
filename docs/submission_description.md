# Cryonexis — Thermal Twin AI

**Predict the cold. Protect the vulnerable. Optimize every rupee.**

Team Cryonexis · Piyush Bhor · Solo · AI for Social Good · AWS Winter Hacks 2026

A household facing a cold night and a limited budget needs to know which improvements could make the biggest difference indoors. Two rooms on the same street can cool at different rates because of their roofs, glazing and drafts.

Cryonexis turns an anonymous room description and hourly weather into a twelve-hour indoor temperature estimate. A single-zone heat balance accounts for fabric losses, air exchange, effective thermal mass and occupants. Families can compare an untreated room, a cheapest-first shopping list and an optimized package. The solver simulates every affordable, compatible combination, including doing nothing, and minimizes accumulated temperature deficits below a configurable reference. It accounts for overlapping effects and breaks ties by cost.

In the synthetic Delhi example, a ₹4,200 cap admits 19 packages. The solver selects a door sweep, window seals and roof lining for ₹4,050. Estimated exposure falls from 83.42 to 73.93 °C·h, compared with 78.11 °C·h for cheapest first. This is a simulated reduction of 9.49 °C·h from baseline. The dashboard also shows sensitivity, a live Open-Meteo option with offline fallback, explainable calculations and CSV and HTML reports.

A community view explores a different question. How could a relief group share one fund across homes? Dynamic programming maximizes the total modeled improvement. With ₹6,000 across three fictional homes, it allocates ₹5,850 and avoids 17.90 °C·h in aggregate. Fairness and local priorities require human review.

**AWS status** The shared solver is packaged for private AWS Lambda execution with Boto3 invocation and local result verification. The handler passed local tests. An expired AWS session prevented deployment and live invocation. No managed AI inference was used. The optional Amazon Bedrock integration can prioritize verified facts when separately configured.

This experimental model uses illustrative prices and parameters. The reference is an analytical comparison point. Real buildings require measurement and professional review. No field impact or medical protection has been established.

**Development tools** OpenAI Codex assisted with engineering, interface design, testing and documentation.

**GitHub** [insert verified public repository URL]

**Demo** [insert verified video URL]
