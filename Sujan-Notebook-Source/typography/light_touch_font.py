"""Light cleanup of the original traced font, without redrawing its letters.

Keep original proportions, baselines, slant, irregular forms and advances.
Blend only 20% of gentle, local outline smoothing into the original contours.
"""
from pathlib import Path
import copy, json, math, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'typography/light-output'
OUT.mkdir(parents=True,exist_ok=True)
ORIGINAL=ROOT/'dist/assets/SujanNotebook-Regular.woff'
base=TTFont(ORIGINAL)
BLEND=.20
MAX_SHIFT=3.0  # 0.3% of an em; preserve the actual contour closely.

class FlatPen(BasePen):
    def __init__(self):super().__init__(None);self.paths=[];self.points=[];self.last=None
    def _moveTo(self,p):
        if self.points:self.paths.append(np.array(self.points))
        self.points=[p];self.last=np.array(p,float)
    def _lineTo(self,p):self.points.append(p);self.last=np.array(p,float)
    def _qCurveToOne(self,a,b):
        p=self.last;a,b=np.array(a,float),np.array(b,float)
        n=max(3,math.ceil((np.linalg.norm(a-p)+np.linalg.norm(b-a))/4))
        for t in np.linspace(0,1,n+1)[1:]:self.points.append(tuple((1-t)**2*p+2*t*(1-t)*a+t*t*b))
        self.last=b
    def _curveToOne(self,a,b,c):
        p=self.last;a,b,c=[np.array(v,float) for v in (a,b,c)]
        n=max(4,math.ceil((np.linalg.norm(a-p)+np.linalg.norm(b-a)+np.linalg.norm(c-b))/4))
        for t in np.linspace(0,1,n+1)[1:]:self.points.append(tuple((1-t)**3*p+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*c))
        self.last=c
    def _closePath(self):
        if self.points:self.paths.append(np.array(self.points));self.points=[]
    def _endPath(self):self._closePath()

def signed_area(p):return np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))/2

def resample(p):
    p=np.array(p,float)
    if np.linalg.norm(p[0]-p[-1])<1e-8:p=p[:-1]
    delta=np.roll(p,-1,axis=0)-p;lengths=np.linalg.norm(delta,axis=1)
    keep=lengths>1e-8;p=p[keep]
    delta=np.roll(p,-1,axis=0)-p;lengths=np.linalg.norm(delta,axis=1)
    cumulative=np.r_[0,np.cumsum(lengths)]
    count=max(16,math.ceil(cumulative[-1]/5))
    distance=np.linspace(0,cumulative[-1],count,endpoint=False)
    edge=np.clip(np.searchsorted(cumulative,distance,side='right')-1,0,len(p)-1)
    t=(distance-cumulative[edge])/lengths[edge]
    return p[edge]+delta[edge]*t[:,None],cumulative[-1]

glyphs={n:copy.deepcopy(base['glyf'][n]) for n in base.getGlyphOrder()}
metrics={n:base['hmtx'][n] for n in base.getGlyphOrder()}
cmap=base.getBestCmap().copy()
report={};glyphset=base.getGlyphSet()
for ch in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789':
    name=cmap[ord(ch)];pen=FlatPen();glyphset[name].draw(pen)
    areas=[signed_area(p) for p in pen.paths]
    biggest=max(range(len(areas)),key=lambda i:abs(areas[i]));outer_sign=np.sign(areas[biggest]);max_area=abs(areas[biggest])
    cleaned=[];removed=0;largest_move=0
    for path,area in zip(pen.paths,areas):
        if ch not in 'ij' and np.sign(area)==outer_sign and abs(area)<max_area*.004:
            removed+=1;continue
        raw,perimeter=resample(path)
        if perimeter<180:
            result=raw  # Keep small counters and the dots of i/j intact.
        else:
            sigma=min(7,35/(perimeter/len(raw)))
            smooth=gaussian_filter1d(raw,sigma,axis=0,mode='wrap')
            movement=BLEND*(smooth-raw)
            distance=np.linalg.norm(movement,axis=1)
            movement*=np.minimum(1,MAX_SHIFT/np.maximum(distance,1e-8))[:,None]
            result=raw+movement;largest_move=max(largest_move,float(np.linalg.norm(movement,axis=1).max()))
        cleaned.append(result)
    gp=TTGlyphPen(None)
    for path in cleaned:
        gp.moveTo(tuple(np.round((path[-1]+path[0])/2).astype(int)))
        for i in range(len(path)):
            gp.qCurveTo(tuple(np.round(path[i]).astype(int)),tuple(np.round((path[i]+path[(i+1)%len(path)])/2).astype(int)))
        gp.closePath()
    glyph=gp.glyph()
    # Track the new contour's bearing so the font engine does not shift it.
    # Its actual curves and advance stay in the original coordinate system.
    original=base['glyf'][name]
    new_xmin=min(p[0] for p in glyph.coordinates)
    old_advance,old_lsb=metrics[name]
    metrics[name]=(old_advance,int(new_xmin+old_lsb-original.xMin))
    glyphs[name]=glyph
    report[ch]={'smoothing_blend':BLEND,'maximum_outline_displacement':round(largest_move,3),'removed_tiny_outer_fragments':removed,'original_advance_preserved':True}

# Give words slightly more breathing space; do not standardize individual letters.
for ch in [' ','\u00a0']:metrics[cmap[ord(ch)]]=(330,0)

fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(base.getGlyphOrder());fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics)
h=base['hhea'];o=base['OS/2']
fb.setupHorizontalHeader(ascent=h.ascent,descent=h.descent,lineGap=h.lineGap)
fb.setupNameTable({'familyName':'Sujan Notebook Light Touch','styleName':'Regular','fullName':'Sujan Notebook Light Touch Regular','psName':'SujanNotebookLightTouch-Regular','uniqueFontIdentifier':'SujanNotebookLightTouch-0.3-20261220','version':'Version 0.300; original forms with light cleanup','copyright':'Based on the original handwriting supplied by Sujan Kumar Sil. Original traced forms retained; AI-assisted light cleanup.'})
fb.setupOS2(sTypoAscender=o.sTypoAscender,sTypoDescender=o.sTypoDescender,sTypoLineGap=o.sTypoLineGap,usWinAscent=o.usWinAscent,usWinDescent=o.usWinDescent,sxHeight=o.sxHeight,sCapHeight=o.sCapHeight,fsSelection=0x40,usWeightClass=400,usWidthClass=5)
fb.setupPost();fb.setupMaxp();fb.font.recalcTimestamp=False
ttf=OUT/'SujanNotebook-LightTouch.ttf';fb.save(ttf)
web=TTFont(ttf);web.flavor='woff';web.save(OUT/'SujanNotebook-LightTouch.woff')

# Raster overlap check: ensure cleanup stays close to the original glyphs.
oldttf=OUT/'_original.ttf';base.flavor=None;base.save(oldttf)
oldfont=ImageFont.truetype(str(oldttf),400);newfont=ImageFont.truetype(str(ttf),400)
for ch in report:
    masks=[]
    for font in [oldfont,newfont]:
        im=Image.new('L',(650,650),0);ImageDraw.Draw(im).text((60,470),ch,font=font,fill=255,anchor='ls')
        masks.append(np.asarray(im)>127)
    overlap=np.logical_and(*masks).sum()/np.logical_or(*masks).sum()
    report[ch]['ink_overlap_with_original']=round(float(overlap),4)
    assert overlap>.86,(ch,overlap)
    name=cmap[ord(ch)];assert fb.font['hmtx'][name][0]==base['hmtx'][name][0]
(OUT/'light-cleanup-report.json').write_text(json.dumps(report,indent=2))

# Actual font rendering: identical text, size and page width in each column.
im=Image.new('RGB',(1500,1460),'#f7f0d9');draw=ImageDraw.Draw(im)
ui='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
label=ImageFont.truetype(ui,21);small=ImageFont.truetype(ui,18)
draw.text((60,32),'SUJAN NOTEBOOK  /  A LIGHTER TOUCH',font=label,fill='#a83c2b')
heading=ImageFont.truetype(str(ttf),97)
draw.text((60,85),'Sujan Kumar Sil',font=heading,fill='#292d27')
draw.line((60,248,1440,248),fill='#b5ab8f')
sample='A handwritten digit recognizer, built from the mathematics up. Plain Python, including the matrix operations. Some questions turn into projects. Others stay questions.'
def wrap(text,font,width):
    result=[];line=''
    for word in text.split():
        nxt=(line+' '+word).strip()
        if line and draw.textlength(nxt,font=font)>width:result.append(line);line=word
        else:line=nxt
    return result+([line] if line else [])
for x,path,title in [(60,oldttf,'ORIGINAL TRACING'),(800,ttf,'LIGHT CLEANUP — ORIGINAL SHAPES')]:
    draw.text((x,280),title,font=label,fill='#a83c2b')
    font=ImageFont.truetype(str(path),29)
    for i,line in enumerate(wrap(sample,font,640)):draw.text((x,329+i*53),line,font=font,fill='#292d27')
draw.line((750,275,750,750),fill='#b5ab8f')
draw.line((60,793,1440,793),fill='#b5ab8f')
draw.text((60,825),'YOUR IRREGULAR FORMS, WIDTHS, LOOPS AND BASELINES RETAINED',font=label,fill='#a83c2b')
f=ImageFont.truetype(str(ttf),52)
draw.text((60,875),'abcdefghijklmnopqrstuvwxyz',font=f,fill='#292d27')
draw.text((60,970),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',font=f,fill='#292d27')
draw.text((60,1070),'0123456789',font=f,fill='#292d27')
draw.line((60,1170,1440,1170),fill='#b5ab8f')
for y,size in [(1205,26),(1290,32)]:
    draw.text((60,y),f'{size}px',font=small,fill='#77725d')
    draw.text((150,y),'Things I build. Questions I follow.',font=ImageFont.truetype(str(ttf),size),fill='#292d27')
draw.text((60,1400),'20% smoothing blend. Same letter construction; slightly wider spaces between words.',font=small,fill='#77725d')
im.save(OUT/'SujanNotebook-LightTouch-Comparison.png')
oldttf.unlink()
print(json.dumps({'redrawn_letters':0,'cleaned_original_letters':len(report),'minimum_ink_overlap':min(v['ink_overlap_with_original'] for v in report.values()),'mean_ink_overlap':sum(v['ink_overlap_with_original'] for v in report.values())/len(report),'removed_tiny_fragments':sum(v['removed_tiny_outer_fragments'] for v in report.values())},indent=2))
