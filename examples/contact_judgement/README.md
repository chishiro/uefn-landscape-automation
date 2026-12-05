# Contact judgement samples

These files are small, synthetic examples of the `contact_judgement` configuration used by the offline validator. Each sample is a complete schema-valid config with the relevant `contact_judgement` fragment included, so it can be loaded through `load_config`.

The available method switches are:

- `contact_judgement.methods.aabb.enabled`: enables bounds-based contact judgement.
- `contact_judgement.methods.render.enabled`: enables render-measurement-based contact judgement.

At least one method must remain enabled; disabling both switches is a
validation error. AABB uses bounds minimum Z, except that an enabled
`crowd_volume_override` uses the actor origin Z for labels containing
`CrowdVolume`. Render uses a human- or agent-transcribed visible-bottom
measurement; the tool does not inspect PNG pixels.

When render judgement is enabled, `contact_judgement.render_measurements_path` may point to a JSON or CSV measurement file. The JSON sample format is an object keyed by label, where each value includes `visible_bottom_z_cm`, for example:

```json
{
  "ExampleLabel": {
    "visible_bottom_z_cm": 123.4
  }
}
```

## PNG-based measurements

The render method does not analyze PNG pixels. A person or agent reads the
visible bottom from a rendered PNG and transcribes the estimate into a JSON or
CSV measurement file. Each row has `label` and `visible_bottom_z_cm`, with
optional `notes` and optional `image_path`. `image_path` is evidence only; the
tool records it but does not open or inspect the image. The sample estimates
use a low side view, resolution 1024, FOV 40, and shadows off.

For `Apollo_BigBush` foliage, the special measurement replaces the AABB base:
use the lowest observed foliage Z minus 60 cm, based on horizontal traces from
the sides at Z minus 40 cm and Z minus 60 cm. This is a measurement rule, not a
submersion exception. A disagreement or deep burial may be accepted as an
exception only after visual checking; record that visual-check acceptance in
the notes/evidence rather than changing the measurement sample's numeric value.

## Sample types

- `sample_aabb_only.json`: AABB/bounds method enabled and render method off.
- `sample_render_only.json`: render measurements enabled and AABB method off.
- `sample_both.json`: both methods enabled, using the JSON measurement file.
- `sample_both_off_invalid.json`: intentional configuration error; both methods
  are off and it must be rejected by the validator with `ValueError`.
- `sample_crowdvolume_override.json`: shows the same CrowdVolume example with
  the AABB actor-origin override on and off; the `variants` entries are the two
  switch settings to compare.
- `render_measurements_sample.json`: JSON measurement form.
- `render_measurements_sample.csv`: CSV measurement form with the same two
  labels, `SampleDock_A` and `SampleRock_B`.
- `sample_render_disagree_example.md`: explains how a `DISAGREE` result is
  interpreted when AABB and render classifications differ.

The samples are examples only. They are not island-specific judgement results, and their measurement labels and values are made up.

Per-label policy lists are optional: `exceptions` entries are `{label, reason, enabled}` and report `EXCEPTION` while preserving the computed value; `special_measurements` entries are `{label, base_z_cm, method, enabled}` and replace only that label's AABB base; `excluded_labels` entries are `{label, reason, enabled}` and report `EXCLUDED` without judging. Labels are unique within each list, reasons and labels are required, and unknown keys or non-finite bases are rejected.
