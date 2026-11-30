# Removes <w:highlightCs/> (written by docx-js) so the .docx passes strict OOXML validation.
# Usage: python3 postprocess_docx.py file.docx [more.docx ...]
import sys,zipfile,re,shutil,os
for p in sys.argv[1:]:
    t=p+'.tmp'
    with zipfile.ZipFile(p) as zi, zipfile.ZipFile(t,'w',zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            d=zi.read(it.filename)
            if it.filename=='word/document.xml':
                d=re.sub(rb'<w:highlightCs [^>]*/>',b'',d)
            zo.writestr(it,d)
    os.replace(t,p)
