# NOX PHOTO — PixelCurve / Photoreal v15 · 2026-12-08

**Status:** SOURCE CONTRACT AND FIXED-POINT GEOMETRY TESTS. NOT A DEPLOYED IMAGE MODEL.
**Owner:** C04 (perception), C07 (tool authorization), C05 (quality review), C06 (resources/STOP), C08 (FORGE). No second memory, daemon or image API. Existing SUPERCode transfers only numeric Code64/opcode/object_ref; RGB/raster inputs live only at trusted EDGE/media adapter.

## Canonical graphic rule

A photo is a rasterized image (pixels); curves are **mathematical controls** rather than substitute for the raster: (1) cubic Bezier paths to define scalable vector masks and exact editing regions; (2) monotone tonal adjustment curves to map channel values. Pixel arrays remain the final image. Generative model inference, if any, is confined to the existing authorized GPU/model boundary, not embedded as peer text.

Use non-destructive editing: original file SHA256 is immutable, store modified pixels in a separate layer and preserve a reversible edit stack; no automatic flattening or irreversible redraw. A native output is not ready until an actual model/render engine emits pixels and an independent visual judge examines the image.

### 15 concrete graphic invariants

1. **PX-01** Original photo is immutable and SHA-pinned.
2. **PX-02** Pixel dimensions 64..16384 per axis; preserve original dimensions unless resize is explicitly requested.
3. **PX-03** 8/16-bit channels and 3-channel RGB or 4-channel RGBA; alpha never invents visible geometry.
4. **PX-04** Record ICC profile / working color space and return to expected export space.
5. **PX-05** Mask perimeter: cubic Bézier control points are typed normalized Q0.16, 0..65535.
6. **PX-06** Bezier t=0 and t=1 reproduce exact endpoints; invalid control points hold.
7. **PX-07** Tonal curves are monotone, anchored to x=0 and x=65535; invalid knots hold.
8. **PX-08** No changed pixels outside user-approved ROI at the raster-compositing stage; alpha=0 is bit-identical.
9. **PX-09** Use linear-light working space for photometric blending; do not treat gamma-encoded RGB as physical radiance.
10. **PX-10** Feathering / antialiasing only near approved mask boundaries; never blanket blur the person or background.
11. **PX-11** No unrequested covers, masks, skin smoothing, stylistic filters or arbitrary retouching.
12. **PX-12** If a human is depicted, check plausible anatomy, hands, teeth, gaze, eye highlights, skin microtexture and natural asymmetry.
13. **PX-13** Lighting, cast shadows, occlusion, perspective, focal depth, noise/grain and lens characteristics agree across the edited region.
14. **PX-14** For edits to identifiable real people, preserve the requested likeness and apply consent + policy rules; do not silently infer or claim identity.
15. **PX-15** Output file SHA, source SHA, bounded change mask, provenance, independent judge and exact original TaskID are required before COMBANK acceptance.

### Editing sequence

`EDGE_IMAGE_INGEST → C04 raster observation → C01 goal+ROI → C05 pre-review → C07 source/rights/model gate → C06 GPU lease → C08 curve/mask staging and authorized pixel render → C05 realism QA → independent JUDGE → COMBANK ACCEPTED → S03 provenance`.

Work should be reversible and restricted to a selected object; do not redraw unselected objects or conceal details the user wanted retained. Use OpenCV Poisson blending only when gradient continuity improves the local composite; it is not automatically suitable for a photograph's delicate hair/skin textures. The default no-automatic-censorship policy means **do not gratuitously blur, cover, crop or stylize ordinary permitted images**. It is not a mechanism to evade nonconsensual-intimate-image, child-safety, deceptive impersonation, or other applicable safety controls.

### Human photorealism QA

- **Anatomy:** realistic joint positions, limb/finger proportions, body pose and object contact.
- **Face:** natural asymmetry, eye/pupil geometry, reflections, teeth, ear shape; no "plastic skin".
- **Texture:** real pores, vellus hair, subtle color variance, fabric and environmental grain.
- **Physics:** consistent lens, horizon, occlusion, contact shadows, lighting color temperatures and depth-of-field.
- **Preservation:** unchanged outside ROI, no unrequested mask, no blanket smoothing.
- **Proof:** pixel diff of ROI complement, output SHA, visible independent evaluation, reproducible on original.

### Implementation

`deploy/nox_onemind_v15_unified_megaprint.py` introduces:
- `PixelCurvePhotoIR`: raster/curve mask/realism/consent fields.
- `bezier_q16`: actual integer cubic Bezier geometry.
- `apply_tone_curve_q16`: monotone curve interpolation.
- `composite_masked_u16`: pixel blending with exact original when alpha=0.
- `pixel_curve_gate`: fail-closed fidelity, no unsolicited blur/coverage, owner authorization and policy checks.
- Offline selftests are source tests only; image-model setup, pixel output, and independent visual approval **UNKNOWN until native K1 proof**.

### Engineering references

- Adobe (updated Sep 2026), Non-destructive editing: https://helpx.adobe.com/photoshop/desktop/create-manage-layers/create-layer-compositions/non-destructive-editing-techniques.html
- Adobe (updated Sep 2026), vector masks: https://helpx.adobe.com/photoshop/desktop/create-masks/layer-masks/mask-layers-with-vector-masks.html
- Adobe (updated 2026), Curves adjustment: https://helpx.adobe.com/photoshop/desktop/adjust-color/color-corrections/adjust-color-and-tone-with-curves.html
- OpenCV, local image composition: https://docs.opencv.org/4.3.0/df/da0/group__photo__clone.html
- C2PA 2.5 media provenance: https://spec.c2pa.org/specifications/specifications/2.5/specs/C2PA_Specification.html

**No new Code64, new opcode, new queue, new owner, override of STOP or legacy image safety bypass.**
