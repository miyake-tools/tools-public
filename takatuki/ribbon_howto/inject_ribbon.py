"""xlam に customUI/customUI14.xml を入れ、_rels/.rels に関係を足す（ほかの部品はそのまま）"""
import shutil
import sys
import xml.dom.minidom
import zipfile

xlam, ui_path = sys.argv[1], sys.argv[2]
REL_TYPE = 'http://schemas.microsoft.com/office/2007/relationships/ui/extensibility'
REL = f'<Relationship Id="rIdTakatukiUI" Type="{REL_TYPE}" Target="customUI/customUI14.xml"/>'
ui = open(ui_path, encoding='utf-8').read()
xml.dom.minidom.parseString(ui.encode('utf-8'))  # XML として正しいか確かめる
tmp = xlam + '.tmp'
with zipfile.ZipFile(xlam) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
    names = zin.namelist()
    if 'customUI/customUI14.xml' in names:
        raise SystemExit('customUI14.xml already exists')
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == '_rels/.rels':
            t = data.decode('utf-8')
            assert REL_TYPE not in t
            t = t.replace('</Relationships>', REL + '</Relationships>')
            data = t.encode('utf-8')
        zout.writestr(item, data)
    zout.writestr('customUI/customUI14.xml', ui.encode('utf-8'))
shutil.move(tmp, xlam)
print('injected')
