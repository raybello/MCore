# A wafer through TV-1

Use the [TV-1 step sequence](../recipes/tv1.md) to follow one wafer. The route revisits the precision station because the same chuck supports scanning, patterning, assembly and test.

```mermaid
flowchart TD
    Cassette --> Align[Prealign and scan]
    Align --> Coat[Spin coat and soft bake]
    Coat --> Scribe[Realign and scribe]
    Scribe --> Wet[Wet processing]
    Wet --> Inspect[Realign and inspect]
    Inspect --> Place[Dispense and place]
    Place --> Cure[Return to hotplate for cure]
    Cure --> Probe[Realign and probe]
    Probe --> Return[Return to cassette]
```

## Follow the recipe segments

1. **Front.** `WIO-CAS → WIO-PAL → PRS-CHK → CTS-SPN → CUR-HOT`. The arm takes a wafer from WIO-CAS to WIO-PAL. PRS-CHK holds it for a scan. CTS-SPN applies resist and CUR-HOT soft-bakes the coating.
2. **Mid.** `CUR-HOT → WIO-PAL → PRS-CHK → WET-BNC`. The wafer returns through prealignment. The precision station docks the scribe tool and patterns the resist. The arm then carries the wafer to WET-BNC for etching and stripping.
3. **Back 1.** `WET-BNC → WIO-PAL → PRS-CHK → CUR-HOT`. After alignment and inspection, the dispenser deposits adhesive and the nozzle places components. The arm takes the populated wafer to CUR-HOT. The [shared hotplate decision](../program/decisions/ADR-0021-one-hotplate-soft-bake-and-cure.md) explains why soft bake and cure compete for the same resource.
4. **Back 2.** `CUR-HOT → WIO-PAL → PRS-CHK → WIO-CAS`. A final alignment brings the test pads under the probe card. The engine records the test results and the arm returns the wafer to its cassette slot.

![TV-1 transfers calculated from the recipe and cell layout](../assets/generated/recipes/tv1_path.png)

Compare the [smoke run](../recipes/e2e-smoke.md) with [TV-1](../recipes/tv1.md) before interpreting results. A transfer exercise checks routing. TV-1 adds process steps and electrical tests. The [M4 gate](../program/gates/M4.md) specifies the evidence and operator presence required for the physical demonstration.
