# What can we infer from the kitchen bench?

**Pilot plan, 26 December 2026.** No hardware results yet. The first question is whether a local observer can distinguish two preparations that look identical on the appliance display. Each pilot can run without an appliance API.

## 1. Characterise the MEATER+ on its own

Start with the original MEATER+ on a dry, stable surface at room temperature. Record ten minutes undisturbed, gently warm the metal shaft between fingers without touching the point, then let it return to room temperature. Repeat three times. This checks the sign, continuity and repeatability of a response. Hand warming has no known step amplitude.

- Keep raw frames, host receipt times and decoded values. Report duration, median and 95th percentile of intervals between reads, longest gap, fraction of identical successive frames and smallest observed nonzero temperature increment.
- A repeated value could mean a stable temperature, quantisation or a cached reading. The polling interval alone cannot establish the sensor update rate. Estimate drift and, for sufficiently long evenly sampled stretches, Allan deviation separately from the warm-up.
- [MEATER specifies](https://support.meater.com/hc/en-us/articles/36498541512475-MEATER-Plus-Support-Guide) 0.5 °C accuracy for the internal channel and 5 °C for ambient. Neither channel establishes a bath temperature to 0.1 K. To estimate bias or response time, compare with an independent calibrated reference under controlled conditions.

**Keep the probe out of the TM7.** It is water-resistant. Keep the dock dry and use a separate immersion-rated thermometer for baths. Follow [MEATER care guidance](https://support.meater.com/hc/en-us/articles/36528990318235-How-do-I-take-care-of-my-Alpha-Collection-MEATER) and the [TM7 manual](https://assets.vorwerk.com/content/dam/general/zendesk-guide/manuals/tm7_2025-04/user%20manual_TM7_11012_V1.0_GB.pdf). Operate the appliance in person with its normal safeguards.

## 2. Can a phone detect a change of mixing speed?

Mark a fixed position and orientation on the dry worktop clear of the appliance. Use [phyphox](https://phyphox.org/remote-control/) on a trusted network to export acceleration and audio spectra to the Mac. Use separate runs if the experiments cannot record simultaneously.

1. With 1,000 g of room-temperature water and heating off, record a motor-off baseline and 30 s at each permitted setting from 1 to 5. Repeat three times, varying the order. Record the direction and actual transition times.
2. Compare spectra over equal steady portions. Check time stamps for gaps and exclude frequencies above the Nyquist limit of each sampled channel. A peak at frequency *f* could be the *k*th harmonic of a shaft rotating at $60 f/k$ rpm.
3. Try to identify settings in the third run using only the first two. Repeat after shifting the phone. Peaks that change strongly with phone placement may reflect the worktop. Require an independent speed reference before claiming absolute rpm.

A separate thermal pilot can compare displayed heating and passive cooling curves for 500 and 1,000 g of water at selectable settings between 37 and 50 °C. Log requested and displayed values separately. Display lag, rounding and a product temperature gradient can all affect this comparison.

## 3. Does chocolate retain a measurable thermal history?

[Vorwerk](https://www.vorwerk.com/de/de/c/dam-home/newsroom/downloads/thermomix/hintergrundinformation_thermomix-zahlen-daten-fakten.pdf) gives a regular heating range of 37–120 °C. [Callebaut 811](https://www.callebaut.com/en/guide-different-tempering-methods) calls for melting at 45–50 °C, cooling to 27 °C and rewarming to 31–32 °C. Use the TM7 to prepare a common melt. The two lower stages require separate temperature control.

For a **Kovacs-inspired pilot**, divide one melt into thin sealed samples of equal geometry and mass. Randomise assignments within each batch. Use separate baths and a matched instrumented sample to measure thermal lag. Candidate temperatures for screening are 50 → 25 → 31 °C, with variable waiting time at 25 °C. Repeat across independent melts.

Measure a fixed image region relative to a stable grey patch, with illumination, angle, exposure and white balance locked. Call this intensity ratio *X*. Avoid condensation. A change in *X* alone cannot identify a [cocoa butter polymorph](https://doi.org/10.1146/annurev-food-070620-022551).

**Decision rule.** Establish a reproducible stationary reference at the final temperature. Use pilot data to choose a waiting time that matches *X* to that reference at the first thermally settled time. Fix the settling criterion, matching tolerance, observation window and uncertainty band before testing fresh batches. Look for a reproducible departure outside the band followed by a return while sample temperature stays constant.

Include direct cooling to 31 °C, a sham transfer between 31 °C baths and a fixed optical target. If the reference drifts, the initial match fails, or the feature follows bath equilibration or camera drift, report the limitation. Even a reproducible excursion could arise from partial melting and recrystallisation. A stationary reference alone does not establish the equilibrium condition of the [classical Kovacs protocol](https://arxiv.org/abs/cond-mat/0306089).

## Run record

Keep the protocol revision, batch and run IDs, masses, firmware and app versions, operator actions, UTC start, monotonic elapsed time and clock alignment uncertainty alongside each raw export. Preserve failed runs. Keep recordings, device identifiers and credentials private.

## From observations to a model

For the water pilot start with a lumped energy balance,

$$C_{\mathrm{eff}} \dot T = P_{\mathrm{in}} - K(T-T_{\mathrm{room}}) - L_v \dot m_{\mathrm{loss}}.$$

In a passive, approximately well mixed, low-evaporation interval, the decay time estimates $C_{\mathrm{eff}}/K$. Estimating both parameters separately requires additional information. Compare masses and residuals before using a single time constant. If electrical power is eventually measured, account for motor and electronics consumption independently. A change in the sound spectrum with sugar concentration could motivate a viscosity study, but it needs calibration at controlled temperature and mixing speed.

A fixed camera on the appliance display could provide time-stamped readings where app data are missing. Check recognition against manually transcribed frames, preserve ambiguous values as missing, and estimate rounding and display delay. Align phone and Mac recordings with common start and end events to estimate clock drift. Retain spectra where possible to avoid storing incidental conversations.
