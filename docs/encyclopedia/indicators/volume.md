# Volume, auction and order-flow measures

Read [notation and evidence](README.md) first. Each convention is an example. A trading use is E0 unless explicitly linked to an eligible empirical comparison. Sources and access are in the [bibliography](../sources.md).

<a id="in-025"></a>

### IN-025 · Session VWAP / anchored VWAP

**Definition and timing.** Σpᵢqᵢ/Σqᵢ from session start or an explicitly timestamped event. For bars, TP×volume is an approximation to trade-weighted value.

**Interpretation and application.** Average *transacted* price weighted by size, useful for benchmarks or a reference after an event. Does not identify any holder's current basis.

**Sensitivity and rivals.** Late-session VWAP moves slowly after much volume. Reset or anchor changes the feature. Hindsight anchors leak. Quote counts are not share/contract volume. Compare TWAP. **Source:** [D01](../sources.md#d01); [D05](../sources.md#d05).

<a id="in-026"></a>

### IN-026 · On-balance volume (OBV)

**Definition and timing.** OBVₜ=OBVₜ₋₁+sgn(ΔC) Vₜ; unchanged close adds zero.

**Interpretation and application.** Signed bar-volume accumulation by closing direction. Compare slope to price slope as an explicit divergence feature.

**Sensitivity and rivals.** No intrinsic lookback, arbitrary start; use changes over fixed bars. One large volume day dominates. Every trade on an up bar receives the same sign. Compare actual aggressor delta. **Source:** [D01](../sources.md#d01).

<a id="in-027"></a>

### IN-027 · Accumulation/distribution line and Chaikin money flow

**Definition and timing.** m=(2C−H−L)/(H−L). ADL=ΣmV; CMFₙ=ΣₙmV/ΣₙV. Set m=0 or exclude zero-range bars consistently.

**Interpretation and application.** Measures where bars close within their ranges weighted by volume. CMF removes dependence on arbitrary cumulative origin.

**Sensitivity and rivals.** 20/21 bars common. Ignores close-to-close gaps. A down gap closing near its high counts positively. Cannot identify accumulation by institutions. Compare OBV. **Source:** [D01](../sources.md#d01).

<a id="in-028"></a>

### IN-028 · Money Flow Index (MFI)

**Definition and timing.** TP=(H+L+C)/3; sum TP×V for bars with rising and falling TP separately over n; MFI=100 positive/(positive+negative); ties excluded.

**Interpretation and application.** Volume-weighted bar pressure oscillator, often read as paired price/volume exhaustion.

**Sensitivity and rivals.** 14 bars and 80/20 conventional. Single high-volume bar persists until it falls out. Mechanically related to RSI and CMF; classification uses bar direction, not trader initiation. **Source:** [D01](../sources.md#d01).

<a id="in-029"></a>

### IN-029 · Volume profile, volume POC and value area

**Definition and timing.** V(p)=Σqᵢ 1{priceᵢ in bin p}; POC=argmax V(p). One VA algorithm expands from POC toward higher adjacent volume until e.g. 70% included. Document ties and bin increments.

**Interpretation and application.** Describes where quantity changed hands in a specified session; HVN/LVN are local peaks/troughs with specified bin neighborhood. Used for auction references.

**Sensitivity and rivals.** Changing tick bins, session or VA algorithm changes levels. Single-bar volume has no unique price allocation. Developing profiles use only trades to date. A POC does not predict magnetism. **Source:** [D06](../sources.md#d06).

<a id="in-030"></a>

### IN-030 · TPO / Market Profile

**Definition and timing.** T(p)=Σₖ1{bin p visited in time bracket k}; time POC=argmax T. Specify tie rules and whether bars approximate visits. Initial balance commonly first two 30-minute brackets.

**Interpretation and application.** Time-price opportunities count visits in distinct intervals. Thin-volume prices can have many TPOs; TPO is neither continuous dwell time nor volume.

**Sensitivity and rivals.** 30 minutes and 70% value area are conventions. Session and bracket boundaries matter. A final profile leaks into earlier decisions. Compare volume POC and unconditional clock baselines. **Source:** [D06](../sources.md#d06); [D07](../sources.md#d07).

<a id="in-031"></a>

### IN-031 · Footprint delta and cumulative volume delta (CVD)

**Definition and timing.** For aggressive buy/sell executed size A(p), B(p), delta(p)=A−B. Bar delta sums price levels; CVD cumulates delta since specified reset.

**Interpretation and application.** Distinguishes trade initiation from both-sided executed volume. Useful for studying impact per unit signed volume, on one classified venue.

**Sensitivity and rivals.** Exchange aggressor flags preferable. Inferred classifications degrade with asynchronous quotes. Cumulative starting point and venue fragmentation affect divergence. No dark or hidden inventory observable. **Source:** [D08](../sources.md#d08); L2 S06–07.

<a id="in-032"></a>

### IN-032 · Depth imbalance / microprice

**Definition and timing.** At best quotes b,a with sizes Qb,Qa, I=(Qb−Qa)/(Qb+Qa), microprice proxy=(a Qb+b Qa)/(Qb+Qa). Snapshot only.

**Interpretation and application.** Size-weighted touch tilts toward ask when bid depth dominates. Candidate short-horizon state feature, distinct from signed executed trades.

**Sensitivity and rivals.** Flickering quotes, hidden liquidity and cancellations break naive fill predictions. No natural n. Quote latency matters more than smoothing at short horizons. Midpoint if sizes equal. **Source:** L2 T01, S07.

<a id="in-033"></a>

### IN-033 · Order-flow imbalance (OFI)

**Definition and timing.** Per best-quote change e=1[bₜ≥b₋]Qbₜ−1[bₜ≤b₋]Qb₋−1[aₜ≤a₋]Qaₜ+1[aₜ≥a₋]Qa₋; sum e over a fixed interval. Minus subscripts denote previous event.

**Interpretation and application.** Measures changes in best displayed supply/demand including cancellations and repricing. Contemporaneous price impact can be partly mechanical.

**Sensitivity and rivals.** Bucket length and message loss matter. OFI differs from delta and snapshot imbalance. Forecast target must begin after last input/latency. Tested historically on US equities only in cited card. **Source:** L2 S07.

<a id="in-034"></a>

### IN-034 · Amihud illiquidity proxy

**Definition and timing.** Mean of abs(daily return)/(price×share volume) over a defined window, in inverse currency units if return fractional. Exclude zero-dollar volume explicitly.

**Interpretation and application.** Describes realized movement per dollar traded when detailed depth unavailable. Candidate liquidity control for stock cross-sections.

**Sensitivity and rivals.** Slow monthly averages can hide event illiquidity. Moves driven by news also raise the ratio. Nominal currency, splits and venue volume matter. It does not give executable spread or impact curve. **Source:** [D16](../sources.md#d16).
