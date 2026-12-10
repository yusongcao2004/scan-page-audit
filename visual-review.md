# Reading the two contact sheets

I start with the sheet for order and orientation. For fine strokes I open the numbered PNGs at 100%. The thumbnail is itself a resized JPEG and can hide fine lines even on a good page.

| Page | What I saw in the faulty selection | What I chose for the corrected map |
| --- | --- | --- |
| 1 | The top rule slopes up to the right. Gray wedges show at the edge. The canvas is still 480 by 640, so there is no size warning. | In `p1-retake.png` the base sits level and the box at lower right keeps its blue tick. |
| 2 | The cut edge slices through the hinge pin label and the footer. The blue tick beside the detail strip is missing. | In `p2-full.png` I can follow the leader to its dot and read the complete page number. |
| 3 | There is an empty slot between the hinge and the indicator. | I inserted `p3-full.png` at page 3. The dial illustration and printed footer identify the page. |
| 4 | Letters around “Read the strip” have blocky edges. The faint vertical lines below the diagram lose definition. | I chose `p4-sideways.png` and set `rotate_cw` to 90. The heading now reads across the top and the detail strip is intact. |

When I change a candidate I check its two neighbors as well. A valid row can point to the wrong printed page. The program can confirm that a path was used once, but only the drawing and footer confirm which page it shows.
