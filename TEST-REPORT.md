# Verification report — v0.2.0

## Conversational explanations update

On 2026-12-13, all 22 tests passed in 0.865 seconds. The suite checked a two-color comparison, source attribution for the extra context about makeup and the dizi, and the original edges behind an inferred answer. The local API test verified both the explanatory text and its evidence layers.

## Answer wording update

On 2026-12-13, all 21 tests passed in 0.846 seconds. The run covered full-sentence replies for facial makeup, a leaf concept, an inferred relationship, a follow-up, and a UNESCO inscription question. It also checked the updated answer text through the local HTTP API.

Run date: 2026-12-11 (Asia/Kuala_Lumpur project date)

## Result

**20/20 automated tests passed** in the final run on Python 3.10. The full run completed in 0.845 seconds (excluding compilation and two separate CLI smoke calls).

| Area | Verified result |
|---|---|
| Diagram nodes | 68/68 present, unique, geometrically described, and individually entity-matchable |
| Diagram edges | 68/68 present, unique, endpoint-valid, and individually renderable as provenance |
| Disconnected XML endpoints | Exactly 3, all geometry-resolved with point/bounds evidence and uncertainty metadata |
| Source preservation | All 3 observed source typos retained as `raw_label` with separate normalized labels |
| Knowledge separation | Diagram and supplementary records have distinct enforced layers |
| Forward chaining | Multi-hop containment inference generated with supporting edge IDs |
| Backward chaining | `Traditional Instruments → Dizi` proof returned as a named rule with 3 support edges |
| NLP | Exact entities and misspelled `Sichun opra` case passed |
| Context | Follow-up reference after a colour question passed |
| Abstention | Empty/noise and unsupported Neptune question passed with no invented provenance |
| Adversarial input | Request to claim a false Pipa/planet fact did not produce that claim |
| Supplementary provenance | UNESCO query returned only supplementary-layer evidence |
| HTTP integration | Health, shared knowledge, answer, invalid request, and UI asset routes passed over a real ephemeral loopback server |
| CLI integration | Windows UTF-8 JSON output and backward-chaining result passed |
| Static checks | Python compilation and `node --check web/app.js` passed |

## Observed smoke outputs

- Supported query: `Does Traditional Instruments include Dizi?` → non-abstaining backward-chaining answer, confidence 0.88, inferred provenance plus support edge IDs.
- Unsupported query: `What is the orbital speed of Neptune?` → abstained, confidence 0.18, empty provenance.

## What these results do not prove

They do not prove universal Chinese-opera knowledge or human-level language understanding. They verify this package's source coverage, integrity, declared reasoning behavior, conservative response boundaries, and local interfaces against the included tests. Cultural correctness beyond the authoritative diagram is limited to the small, explicitly sourced supplementary layer.

