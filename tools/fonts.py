# Subset the two OFL fonts to the characters the game uses. Run again after changing any text.
import glob,re,os
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib import instancer
ch=set(chr(c) for c in range(32,127))|set('　、。，！？：；「」『』（）—…·×→←↑↓％＋－／～°')
for f in glob.glob('src/**/*.js',recursive=True)+['index.html']: ch|={c for c in open(f,encoding='utf-8').read() if ord(c)>0x2000}
def go(src,out,limit=None):
    f=TTFont(src)
    miss=[c for c in ch if ord(c) not in f.getBestCmap() and ord(c)>0x3000]
    o=subset.Options(); o.layout_features=['kern','palt','vert','tnum','liga']; s=subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in ch]); s.subset(f)
    if limit: f.save('assets/fonts/web/tmp.ttf'); f=instancer.instantiateVariableFont(TTFont('assets/fonts/web/tmp.ttf'),limit); os.remove('assets/fonts/web/tmp.ttf')
    f.flavor='woff2'; f.save(out); print(out,os.path.getsize(out)//1024,'KB missing:',''.join(miss))
os.makedirs('assets/fonts/web',exist_ok=True)
go('assets/fonts/WDXLLubrifontTC-Regular.ttf','assets/fonts/web/display.woff2'); go('assets/fonts/NotoSansTC-VF.ttf','assets/fonts/web/body.woff2',{'wght':(400,600)}); print(len(ch),'chars')
