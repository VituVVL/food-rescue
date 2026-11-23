#!/bin/sh
# Constrói o deck, limpa pastas do zip, valida, exporta PDF (PowerPoint) e renderiza PNGs.
S="C:/Users/vitim/AppData/Local/Temp/claude/0f24a96c03378b0e/917ba9ac-c71c-4893-8357-3cba7b798c80/scratchpad"
D="$S/deck"
export SKILL_DIR="C:/Users/vitim/.claude/skills/synced/f0546893-b092-471c-995a-4d1214fc91d1_fa809346-5de8-4ee3-810d-4d11dc63964b/pptx"
NOME="${1:-apresentacao}"
cd "$D" && NODE_PATH="$D/node_modules" node "${2:-build.js}" "$D/$NOME.pptx" || exit 1
"$S/toolsenv/Scripts/python.exe" - "$D/$NOME.pptx" <<'EOF'
import sys, zipfile, shutil
src = sys.argv[1]; tmp = src + ".tmp"
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        if not it.filename.endswith("/"):
            zo.writestr(it, zi.read(it.filename))
shutil.move(tmp, src)
EOF
PYTHONIOENCODING=utf-8 "$S/toolsenv/Scripts/python.exe" "$SKILL_DIR/scripts/office/validate.py" "$D/$NOME.pptx" | tail -2
WIN=$(cygpath -w "$D" 2>/dev/null || echo "$D")
powershell.exe -NoProfile -Command "\$pp = New-Object -ComObject PowerPoint.Application; \$p = \$pp.Presentations.Open('$WIN\\$NOME.pptx', \$true, \$false, \$false); \$p.SaveAs('$WIN\\$NOME.pdf', 32); \$p.Close(); \$pp.Quit()"
"$S/toolsenv/Scripts/python.exe" - "$D/$NOME.pdf" "$D" <<'EOF'
import sys, pymupdf
d = pymupdf.open(sys.argv[1])
for i, p in enumerate(d):
    p.get_pixmap(dpi=100).save(f"{sys.argv[2]}/s{i+1:02d}.png")
print("páginas:", len(d))
EOF
