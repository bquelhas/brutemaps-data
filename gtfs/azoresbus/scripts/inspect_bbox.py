import sys, re
from lxml import etree
NS={'x':'http://www.w3.org/1999/xhtml'}
def parse(fn):
    t=etree.parse(fn)
    pages=[]
    for p in t.findall('.//x:page',NS):
        words=[]
        for w in p.findall('.//x:word',NS):
            words.append((float(w.get('yMin')), float(w.get('xMin')), float(w.get('xMax')), w.text or ''))
        words.sort()
        lines=[]
        for y,x0,x1,txt in words:
            if lines and abs(y-lines[-1][0])<2.0:
                lines[-1][1].append((x0,x1,txt))
            else:
                lines.append([y,[(x0,x1,txt)]])
        out=[]
        for y,ws in lines:
            ws.sort()
            out.append((y,ws))
        pages.append(out)
    return pages
if __name__=='__main__':
    fn=sys.argv[1]; pg=int(sys.argv[2]) if len(sys.argv)>2 else 0
    for y,ws in parse(fn)[pg]:
        print(f"{y:6.1f}", ' '.join(f"{t}@{x0:.0f}" for x0,x1,t in ws))
