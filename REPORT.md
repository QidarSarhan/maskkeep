# MaskKeep v3 verification

The English and Arabic pages use a centered, single-column hero with a serif headline, animated redaction bars, and one highlighted word outside the bars. The catch stacks the original fictional ticket above the recorded masked output. Graduated redaction bars frame the hero, and ruled rows carry the workflow and evidence. The Arabic page mirrors the navigation and bars and sets the fixture and commands left to right.

## Contrast

WCAG sRGB luminance ratios, rounded to two decimals. All 24 tested combinations meet the 4.5:1 AA threshold for normal text. The motif row uses the solid motif color, which is lighter than its rendered blend over the canvas.

| Surface | Body | Muted | Link | Primary | Verify green | Error red |
|---|---:|---:|---:|---:|---:|---:|
| Canvas `#190c16` | 17.38:1 | 10.57:1 | 9.13:1 | 6.59:1 | 9.84:1 | 6.36:1 |
| Panel `#251326` | 16.01:1 | 9.74:1 | 8.41:1 | 6.08:1 | 9.07:1 | 5.86:1 |
| Terminal `#120a14` | 17.80:1 | 10.83:1 | 9.35:1 | 6.76:1 | 10.08:1 | 6.52:1 |
| Motif `#30172e` | 14.92:1 | 9.08:1 | 7.84:1 | 5.66:1 | 8.45:1 | 5.46:1 |

Primary buttons and selected tabs use canvas-colored text on violet at 6.59:1.

## Sibling comparison

HSL hue and lightness are computed from the v3 canvas tokens and the approved LockShield v2 canvas. Layout names describe the hero compositions checked in the sibling HTML and the v3 brief. MaskKeep differs from each sibling in both measured HSL components and hero composition.

| Product | Canvas | Hue | Lightness | Hero composition |
|---|---|---:|---:|---|
| MaskKeep | `#190c16` | 313.85° | 7.25% | Centered redaction reveal with stacked records |
| LockShield | `#080c18` | 225.00° | 6.27% | Side-by-side copy and terminal |
| Archwright | `#0b3a8f` to `#0a2f73` | 218.64° to 218.86° | 30.20% to 24.51% | Full-width blueprint sheet with stage pipeline |
| MENA PayOps | `#f4ecd8` | 42.86° | 90.20% | Arabic-forward ledger |
| SchemaProof | `#080a07` | 100.00° | 3.33% | Full-width split diff |
| SheetMorph | `#fbf7f2` | 33.33° | 96.67% | Morphing spreadsheet table |

## Package and evidence checks

- On each page, all 9 input lines and 9 recorded output lines match the source fixtures after line-ending normalization and trimming the final newline. The output has 7 recorded tokens. The five displayed command lines match the product README, and the three product counts match `product.json`. The fixture comparison did not rerun the Python demo or engine suite.
- On each page, 29 IDs are unique. Internal fragments, language switches, reciprocal hreflang, JSON-LD, and the inline favicon were checked. SVGs parsed as XML. The icon uses the 76 × 84 grid and the social card measures 1200 × 630.
- Each page has 10 paired tabs and panels. The inline script passed five simulated interaction cases per language in Node using DOM stand-ins: Left, Right, Home, End, and click. Focus movement, directional navigation, selection, and panel visibility were checked. The stylesheet includes focus outlines and reduced-motion handling.
- Browser rendering was unverified. The headless Chrome run encountered a GPU startup failure in this environment.
- The README records 36 passing engine tests across five Python versions on Linux and a historical discovery run of 96 tests. Live registry installation, hook operation and agent adherence remain untested in the reviewed evidence.

## Sources

- `_brief/design-brief.md`, `_brief/design-brief-v3.md`, `LockShield/site-v2/index.html`, sibling canvas tokens, and both `maskkeep/site-v2` pages.
- Product `README.md`, `product.json`, `examples/sample-input.txt`, and `docs/demo/maskkeep-output.txt`.
