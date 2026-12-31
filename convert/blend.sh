#!/bin/bash
# Blender without a window: convert/blend.sh art/models/foliage.py [args]  |  convert/blend.sh view OUT.png [options] A.glb ...
cd "$(dirname "$0")/.."; B=/c/Users/blake/Documents/Blender/blender-5.3.1-windows-x64/blender.exe; s=$1; shift; [ "$s" = view ] && s=art/models/view.py
"$B" -b --factory-startup --python-exit-code 1 -P "$s" -- "$@" 2>&1 | grep -vE "INFO|^Blender 5|^$|Saved|Draco|quit|^Fra|TIFF|^Warning: Gen" ; exit ${PIPESTATUS[0]}
