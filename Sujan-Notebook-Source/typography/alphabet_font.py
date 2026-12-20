"""Trace a user's isolated alphabet sheet with restrained optical cleanup.

Pass an upright, 1280 x 720 analysis copy of the supplied image as --source.
The source photograph is intentionally not included in the website assets.
"""
from pathlib import Path
import argparse,copy,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,label,binary_dilation
from contourpy import contour_generator
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.agl import UV2AGL

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--inspect-only',action='store_true');parser.add_argument('--ink-level',type=float,default=42);args=parser.parse_args()
OUT=args.out;OUT.mkdir(parents=True,exist_ok=True)
spec=json.loads((ROOT/'typography/alphabet_glyphs.json').read_text())
if ', ' in spec:spec[',']=spec.pop(', ')
source=Image.open(args.source).convert('RGB');gray=np.asarray(source,dtype=float).mean(2)
contrast=gaussian_filter(gray,8)-gray

def extract(ch):
    x0,y0,x1,y1,group=spec[ch]
    z=contrast[y0:y1,x0:x1].copy()
    if ch=='5':
        z[max(0,440-y0):,max(0,525-x0):]=0  # Exclude the separating comma, not the long top stroke.
    labs,n=label(z>22,np.ones((3,3)));sizes=np.bincount(labs.ravel());sizes[0]=0
    mask=np.isin(labs,np.where(sizes>=3)[0]);mask &= labs>0
    if not mask.any():raise ValueError('No ink for '+repr(ch))
    # Only exclude unrelated background fragments; preserve disconnected dots.
    allowed=binary_dilation(mask,iterations=1)
    z[~allowed]=0
    yy,xx=np.where(mask)
    bounds=[x0+int(xx.min()),y0+int(yy.min()),x0+int(xx.max())+1,y0+int(yy.max())+1]
    return z,mask,bounds

extracts={ch:extract(ch) for ch in spec}
sheet=Image.new('RGB',(8*180,9*145),'#f4efdf');draw=ImageDraw.Draw(sheet)
for i,(ch,(z,mask,bounds)) in enumerate(extracts.items()):
    x=(i%8)*180;y=(i//8)*145
    crop=Image.fromarray(np.uint8(~mask)*255).convert('RGB')
    crop.thumbnail((135,105));crop=crop.resize((min(135,crop.width*2),min(110,crop.height*2)),Image.Resampling.NEAREST)
    sheet.paste(crop,(x+12,y+28));draw.text((x+12,y+6),ch+' '+str(bounds),fill='black')
sheet.save(OUT/'alphabet-selections.png')
(OUT/'source-bounds.json').write_text(json.dumps({ch:b for ch,(_,_,b) in extracts.items()},indent=2))
if args.inspect_only:
    print(json.dumps({ch:b for ch,(_,_,b) in extracts.items()},indent=2))
    raise SystemExit(0)

base=TTFont(ROOT/'dist/assets/SujanNotebook-Regular.woff')
cmap=base.getBestCmap().copy()
glyphs={n:copy.deepcopy(base['glyf'][n]) for n in base.getGlyphOrder()}
metrics={n:base['hmtx'][n] for n in base.getGlyphOrder()}
provenance={}

def rdp(p,tol=.12):
    if len(p)<3:return p
    v=p[-1]-p[0];length=np.linalg.norm(v)
    distances=np.linalg.norm(p-p[0],axis=1) if length<1e-8 else np.abs(v[0]*(p[:,1]-p[0,1])-v[1]*(p[:,0]-p[0,0]))/length
    k=int(np.argmax(distances))
    if distances[k]<=tol:return p[[0,-1]]
    return np.vstack([rdp(p[:k+1],tol)[:-1],rdp(p[k:],tol)])

def simplify(p):
    if np.allclose(p[0],p[-1]):p=p[:-1]
    k=len(p)//2
    return np.vstack([rdp(p[:k+1])[:-1],rdp(np.vstack([p[k:],p[:1]]))[:-1]])

def pen_outline(paths):
    gp=TTGlyphPen(None)
    for p in paths:
        gp.moveTo(tuple(np.round((p[-1]+p[0])/2).astype(int)))
        for i in range(len(p)):
            gp.qCurveTo(tuple(np.round(p[i]).astype(int)),tuple(np.round((p[i]+p[(i+1)%len(p)])/2).astype(int)))
        gp.closePath()
    return gp.glyph()

def placement(ch,bounds):
    x0,y0,x1,y1=bounds;height=y1-y0
    # Normalize typesetting size without changing the letter's aspect ratio.
    # Retain a little of the sample's natural size variation.
    if ch.isupper():
        target=700*(.8+.2*height/26);scale=target/height;baseline=y1
    elif ch.isdigit():
        target=680*(.8+.2*height/28);scale=target/height;baseline=y1
    elif ch in 'fgjpqy':
        baselines={'f':303,'g':295,'j':284,'p':270,'q':263,'y':379}
        totals={'f':1050,'g':900,'j':960,'p':780,'q':720,'y':1050}
        scale=totals[ch]/height;baseline=baselines[ch]
    elif ch in 'bdhikl':
        target=690*(.8+.2*height/27);scale=target/height;baseline=y1
    elif ch=='t':
        target=610;scale=target/height;baseline=y1
    elif ch.islower():
        target=485*(.8+.2*height/21);scale=target/height;baseline=y1
    else:
        top,bottom={'?':(715,0),'.':(65,0),',':(65,-145),';':(480,-95),':':(480,45)}[ch]
        scale=(top-bottom)/height;baseline=y1+bottom/scale
    return scale,baseline

for ch,(z,mask,bounds) in extracts.items():
    x0,y0,x1,y1,group=spec[ch]
    # Continuous-tone tracing preserves subpixel pen edges. It avoids the
    # stair-step artifacts caused by tracing a low-resolution binary bitmap.
    z=np.pad(gaussian_filter(z,.28),2)
    # Pillow's float mode preserves the local-contrast values while resizing.
    image=Image.fromarray(z.astype('float32'),'F').resize((z.shape[1]*12,z.shape[0]*12),Image.Resampling.BICUBIC)
    curves=contour_generator(z=np.asarray(image)).lines(args.ink_level)
    scale,baseline=placement(ch,bounds);paths=[]
    for curve in curves:
        p=simplify(curve/12)
        if len(p)<4:continue
        p[:,0]=(p[:,0]-2+x0)*scale
        p[:,1]=(baseline-(p[:,1]-2+y0))*scale
        area=abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))/2
        if area>20:paths.append(p)
    if not paths:raise ValueError('No outline for '+ch)
    allp=np.vstack(paths);xmin=allp[:,0].min();xmax=allp[:,0].max()
    bearing=50
    for p in paths:p[:,0]+=bearing-xmin
    name=cmap[ord(ch)];glyph=pen_outline(paths)
    glyphs[name]=glyph
    advance=int(round(xmax-xmin+2*bearing));lsb=min(x for x,y in glyph.coordinates)
    metrics[name]=(advance,lsb)
    provenance[ch]={'source':'Supplied alphabet sheet, 20 December 2026','upright_crop':spec[ch][:4],'ink_bounds':bounds,'scale':round(scale,5),'source_baseline':round(baseline,4),'method':'Continuous-tone contour tracing; light edge smoothing; aspect ratio preserved','crossed_out_samples_used':False,'ink_contour_level':args.ink_level}

for ch in [' ','\u00a0']:metrics[cmap[ord(ch)]]=(330,0)
fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(base.getGlyphOrder());fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=950,descent=-680,lineGap=100)
fb.setupNameTable({'familyName':'Sujan Notebook Alphabet','styleName':'Regular','fullName':'Sujan Notebook Alphabet Regular','psName':'SujanNotebookAlphabet-Regular','uniqueFontIdentifier':'SujanNotebookAlphabet-0.4-20261220','version':'Version 0.400; isolated alphabet sheet','copyright':'Digitized from Sujan Kumar Sil\'s supplied alphabet sheet. AI-assisted tracing, December 2026.'})
fb.setupOS2(sTypoAscender=950,sTypoDescender=-680,sTypoLineGap=100,usWinAscent=1050,usWinDescent=720,sxHeight=485,sCapHeight=700,fsSelection=0x40,usWeightClass=400,usWidthClass=5)
fb.setupPost();fb.setupMaxp();fb.font.recalcTimestamp=False
ttf=OUT/'SujanNotebook-Alphabet.ttf';fb.save(ttf)
web=TTFont(ttf);web.flavor='woff';web.save(OUT/'SujanNotebook-Alphabet.woff')
(OUT/'glyph-provenance.json').write_text(json.dumps(provenance,indent=2))

# The specimen renders the actual TTF, not generated approximation lettering.
im=Image.new('RGB',(1600,1530),'#f7f0d9');draw=ImageDraw.Draw(im)
ui='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
label=ImageFont.truetype(ui,22);small=ImageFont.truetype(ui,18)
draw.text((65,32),'SUJAN NOTEBOOK / FROM YOUR ALPHABET SHEET',font=label,fill='#a83c2b')
f=ImageFont.truetype(str(ttf),105);draw.text((65,95),'Sujan Kumar Sil',font=f,fill='#292d27')
draw.line((65,290,1535,290),fill='#b5ab8f')
draw.text((65,325),'THE ACTUAL LETTERS, LIGHTLY TRACED',font=label,fill='#a83c2b')
f=ImageFont.truetype(str(ttf),58)
draw.text((65,375),'abcdefghijklmnopqrstuvwxyz',font=f,fill='#292d27')
draw.text((65,520),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',font=f,fill='#292d27')
draw.text((65,665),'0123456789  . , ; : ?',font=f,fill='#292d27')
draw.line((65,800,1535,800),fill='#b5ab8f')
def wrapped(text,font,width):
    lines=[];line=''
    for word in text.split():
        nxt=(line+' '+word).strip()
        if line and draw.textlength(nxt,font=font)>width:lines.append(line);line=word
        else:line=nxt
    return lines+([line] if line else [])
draw.text((65,835),'A PAGE FROM THE NOTEBOOK',font=label,fill='#a83c2b')
f=ImageFont.truetype(str(ttf),40)
for i,line in enumerate(wrapped('Things I build. Questions I follow. A handwritten digit recognizer, built from the mathematics up. Plain Python, including the matrix operations.',f,1430)):
    draw.text((65,890+i*78),line,font=f,fill='#292d27')
f=ImageFont.truetype(str(ttf),28)
draw.text((65,1290),'Work / Notebook / About / Contact',font=f,fill='#292d27')
draw.text((65,1375),'minimum / recognition / learning / loops / typography',font=f,fill='#292d27')
draw.text((65,1470),'62 letters and digits, plus five punctuation marks, traced from the new sheet. Crossed-out attempts excluded.',font=small,fill='#77725d')
im.save(OUT/'SujanNotebook-Alphabet-Specimen.png')
print(json.dumps({'characters_from_sheet':len(provenance),'total_mapped_characters':len(cmap),'output':str(ttf)},indent=2))
