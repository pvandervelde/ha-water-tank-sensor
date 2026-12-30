# 3D models

| File | Source | License |
|---|---|---|
| `ESP32-C6-WROOM-1.stpZ` | [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries) `3dmodels/espressif.3dshapes/ESP32-C6-WROOM-1.STEP`, commit `d5b68fd`, gzip-compressed (`gzip -9 -n`) | CC-BY-SA 4.0 with the KiCad library exception (see the upstream `LICENSE.md`) |

KiCad reads `.stpZ` (gzip-compressed STEP) directly. Compressing the 8 MB STEP to
1.3 MB keeps it out of Git LFS. To add another model:

    gzip -9 -n -c Model.step > Model.stpZ

and reference it from the footprint as `${KIPRJMOD}/3dmodels/Model.stpZ`.
