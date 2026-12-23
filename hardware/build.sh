#!/bin/sh
# SPDX-FileCopyrightText: 2026 Visaroy
# SPDX-License-Identifier: GPL-3.0-only
# Rebuilds the schematics and everything in export/, then checks them. Needs KiCad 10 and Python 3.
# Usage: sh hardware/build.sh [KiCad symbols folder]
set -e
cd "$(dirname "$0")"
SYMBOLS=${1:-/usr/share/kicad/symbols}
SCH=kicad/orbike-electronics.kicad_sch
python3 generate.py "$SYMBOLS"
kicad-cli sch erc --severity-error --exit-code-violations -o export/erc-report.txt $SCH
kicad-cli sch erc --severity-all -o export/erc-report.txt $SCH
kicad-cli sch export netlist --format kicadxml -o export/netlist.xml $SCH
python3 check_netlist.py export/netlist.xml
kicad-cli sch export pdf -o export/orbike-electronics.pdf $SCH
kicad-cli sch export bom --fields 'Reference,Value,Description,${QUANTITY},${DNP}' \
  --labels 'Reference,Value,Note,Quantity,Not fitted' --group-by 'Value,${DNP}' \
  --sort-field Reference --ref-range-delimiter '' -o export/parts-list.csv $SCH
