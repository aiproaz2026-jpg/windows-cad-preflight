# v240: pump catalogue (published curves only)

v240 fixes two harness faults found by the v239 run, both in my own test wiring, not in the catalogue:

1 the test wrote its result file to C:/seed/pumpcat238, a path left over from the v238 copy, while the
  workflow looked for it in C:/seed/pumpcat239, so a real failure was reported as "no result file written".
  The output folder now comes from one value, PUMPCAT_OUT, that the workflow sets, so the two cannot drift.
2 one assertion demanded that a pump with no published curve carry no 'points' key at all. The shipped
  module returns 'points': [] with curve_status 'none' and the Arabic note, which is the same guarantee
  stated differently. The assertion now checks the empty list, and the detail records its length.
  Nothing about the shipped data or module changed in v240.

The v239 run itself proved the build, the install and eight of the nine gate steps; only that assertion and
the result path failed. v239's files and its run are left in place as evidence.


v239 fixes one harness failure from v238: git writes CRLF on a Windows checkout, so the shipped data file's
raw bytes no longer matched the sha256 the manifest recorded. The check now normalises CRLF to LF before
hashing (both in the module and in the workflow), and the manifest says so. The data file itself is
unchanged and byte-identical to v238's. v238's files and its failed run are left in place as evidence.


What this adds: a shipped pump catalogue whose curves are published data from a licence-permitted source,
a reader module, an Arabic command that browses it and places a pump, and a gate that proves the whole path
inside the installed application.

## Files

| File | What it is |
| --- | --- |
| `pump_catalogue_data.json` | the catalogue: 18 Wilo pumps with published curves plus one generic pump with no curve |
| `pump_catalogue_manifest.json` | provenance: source URLs, licence, retrieved date, counts, exclusions, the sha256 of the data file |
| `LICENSE-Buildings-BSD-3-Clause.txt` | the licence of the curve data, reproduced unchanged with its copyright notice |
| `pump_catalogue.py` | reader and placement module (no GUI) |
| `pump_catalogue_commands.py` | Arabic commands: browse, read a curve, select for a duty, place in the drawing |
| `initgui_append_pumpcat.txt` | registration appended to InitGui.py |
| `pump_catalogue_test.py` | the gate, run inside the installed app by `gate-pumpcat-v238.yml` |

## Where the curves come from

Modelica Buildings Library (Lawrence Berkeley National Laboratory), folder
`Buildings/Fluid/Movers/Data/Pumps/Wilo`, 3-clause BSD licence, fetched 2026-12-06:

    https://github.com/lbl-srg/modelica-buildings/tree/master/Buildings/Fluid/Movers/Data/Pumps/Wilo

Every flow, pressure and power value was compared against the same record in AixLib (RWTH Aachen, also
3-clause BSD) and the two copies print identical arrays. Both records cite the Wilo product datasheet the
numbers were transcribed from.

## What is stored and what is derived

Stored, exactly as published: flow in m3/s, pressure in Pa, shaft power in W.
Derived, and labelled as derived in the program: head in metres, `h_m = dp_pa / (998.2 * 9.81)`, and
efficiency `eta = q * dp / P` computed at read time. Neither is stored as published data.

No point was added, removed, interpolated or smoothed. A pump with no published curve in a permitted source
is stored with `curve_status: "none"` and no points; the generic pump entry is the example, and the program
labels it in Arabic instead of drawing a curve it does not have.

## Coverage, stated plainly

The permitted source carries small and medium in-line circulators and booster pumps only: published flow
ranges run from 0 to 28.24 litres per second and published maximum head is 26.08 m. Nothing here is a
large pump-station pump. No NPSHr curve is published in either source, so no NPSHr value is stored for any
pump and the NPSH check will say so rather than guess.

## Rebuilding the data file

The data file is generated from the fetched source records; nothing in it was typed by hand. To regenerate,
fetch the 18 `.mo` records from the URL above, parse the `pressure(V_flow=..., dp=...)` and
`power(V_flow=..., P=...)` arrays, convert pressure to head with the formula above, and rewrite the sha256
in the manifest.
