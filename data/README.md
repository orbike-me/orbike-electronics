# LED positions

Positions come from the 3D model, in metres from the centre of each sphere: x forward, y left, z up.

| File | Columns |
| --- | --- |
| `front.csv`, `rear.csv` | `id,x,y,z` |
| `front_lines.csv`, `rear_lines.csv` | `line,position,id,x,y,z`: 16 lines, in wiring order |

| Vehicle | Front | Rear | Longest line |
| --- | --- | --- | --- |
| `v6` (current) | 1,965 | 1,959 | 123 |
| `v5` | 1,821 | 1,697 | 114 |

To compute the lines again: `build/lines data/v6/front.csv data/v6/front_lines.csv`
