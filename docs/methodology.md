# From a room to a spending decision

## Boundaries and units

The 12 hourly temperatures are held constant on successive intervals. All times are IST. Thirteen room states include both endpoints. The outdoor line repeats the last forcing through the final interval. Forecast humidity and wind are contextual. Draft class supplies infiltration independently.

For floor area A = length × width and volume V = A × height, exposed opaque wall area is 2 × (length + width) × height minus glazing area. The door is represented through air leakage and its conductive area is treated as wall. All walls and roof face outdoor air. Floor conduction, solar radiation, active heating, moisture, neighboring rooms, variable occupancy and wind-driven pressure are omitted.

| Illustrative parameter | Values |
|---|---|
| Wall U, W/(m² K) | brick 2.1, stone 2.6, block 1.6 |
| Roof U, W/(m² K) | concrete 3.2, sheet metal 5.6 |
| Glazing U, W/(m² K) | single 5.7, double 2.8 |
| Wall and roof U multiplier | none 1, partial 0.7, full 0.4 |
| Air changes per hour | low 0.6, medium 1.2, high 2.4, plus 0.5 for a loose door |
| Effective mass | 120,000 J/(m² K) of floor plus air at 1,200 J/(m³ K) |
| Occupancy | steady sensible gain of 65 W per person |

## Equation

```text
H = sum(U × area) + 1200 × V × ACH / 3600         W/K
C = 1200 × V + 120000 × A                         J/K
C dT/dt = H (Tout − T) + 65 N
E = Tout + 65 N / H
T(next) = E + (T(current) − E) exp(−3600 H/C)
```

The exponential keeps each step between its start and equilibrium. Compute the average by trapezoidal integration divided by 12 hours. Integrate max(reference − T, 0) on the hourly grid with the same rule. A crossing within an hour is approximate. Minima include the starting state. Repeat baseline and the fixed selected package at 80%, 100% and 120% of total H. This is a stress test, without statistical confidence bounds.

## Interpreting the twin

At a selected time, component heat flow in watts is H_component × (T_indoor − T_outdoor). Positive means outward. The displayed net is the sum of envelope and air flows, before occupant gains. A rising indoor temperature can increase the flow through unchanged surfaces. Compare the W/K bars to see changes in conductance alone. The 06:00 display holds the final outdoor forcing for that endpoint. The overview starts at 18:00 and shares the selected hour and layer with the detailed twin. The house is a fixed illustration. Its dimensions, finish and furnishings are not a reconstruction of the entered room.

Colors interpolate from ice blue to thermal orange by absolute watts, scaled to the maximum component magnitude across both runs and all hours with a 1 W floor. This is a modeled schematic. It contains no camera or sensor measurements. The budget curve sorts packages by spend and retains each newly attainable minimum deficit. Percentage reduction is undefined for a zero baseline, which gets a text label instead.

## Search and safety

[Catalog](../data/interventions.json) costs assume one small-room installation per item irrespective of area. A factor multiplies the named component's W/K. For example, two air products multiply their remaining fractions, then the engine applies a floor equivalent to 0.5 ACH. The floor is a numerical assumption only and cannot establish adequate ventilation. Window seals and film are assumed to need the same frame space. Keep these product names consistent with the optimizer exclusion.

Enumerate all 2^n subsets of applicable products, including doing nothing. Reject incompatible or over-budget subsets. Rank by cold degree-hours then INR, preserving enumeration order on a double tie. The greedy comparison adds affordable compatible items by ascending cost. Recalculation captures overlapping effects and diminishing benefits. A very warm night can make doing nothing optimal.

For the community example, each synthetic home receives the same weather and reference and can choose any one feasible package under the shared pool. At each home retain the largest cumulative reduction for every exact integer spend, then pick the maximum across affordable states. This is exact for independent homes and additive improvements. It can concentrate funds and overlooks installation logistics, occupancy weighting and urgency.

No measured calibration, health outcome inference or price guarantee. Keep required airflow paths unobstructed. See [appliance and ventilation precautions](https://www.hseni.gov.uk/articles/managing-your-appliances). Use professional assessments before acting.
