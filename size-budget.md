# Size budget for the sample selection

I allowed 100 KiB (102,400 bytes) for four selected source images. This example budget excludes the rejected candidates, the contact sheet and the PNG review copies. I measured the files as supplied.

| Page | Selected file | Bytes |
| --- | --- | ---: |
| 1 | p1-retake.png | 22,357 |
| 2 | p2-full.png | 22,736 |
| 3 | p3-full.png | 22,647 |
| 4 | p4-sideways.png | 30,147 |
| **Total** | | **97,887** |

That leaves 4,513 bytes. For page four alone, `p4-low.jpg` would take 9,300 bytes and save 20,847. At full size the labels break up around their strokes. I kept the sideways PNG. Turning it for the review copy costs no source detail.

I check sharpness at full size before accepting a smaller file. The audit reports coarse JPEG quantization as a prompt to inspect a page. It does not recompress the inputs or enforce this example budget.
