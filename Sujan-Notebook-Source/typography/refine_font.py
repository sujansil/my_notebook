"""Optical redraw of Sujan's handwriting for reading on screen.

The letter constructions follow the supplied notebook photographs. They are
deliberately redrawn, rather than preserving the failed low-resolution traces.
The original font is retained for punctuation and for visual comparison.
"""
from pathlib import Path
import copy, json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
from contourpy import contour_generator
from fontTools.svgLib.path import parse_path
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.agl import UV2AGL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'typography/output'
OUT.mkdir(parents=True,exist_ok=True)
ORIGINAL=ROOT/'dist/assets/SujanNotebook-Regular.woff'
old=TTFont(ORIGINAL)

# Smooth centerlines in 1,000 units/em. Each letter has its own optical width.
# The lower-case forms keep the source's open bowls, looped ascenders/descenders,
# round arches, and restrained slant. No existing handwriting typeface is used.
PATHS={
'a': 'M402 440 C348 529 186 520 120 405 C49 278 79 105 193 53 C296 6 407 119 410 284 C412 344 410 400 402 440 M410 491 C399 357 391 220 402 92 C407 40 444 27 479 42',
'b': 'M120 41 C131 239 120 483 134 650 C144 794 222 799 221 692 C220 610 159 528 133 464 M131 317 C174 481 308 556 406 448 C511 332 428 99 311 53 C215 13 148 83 132 164',
'c': 'M415 435 C340 522 175 515 109 373 C41 230 94 83 209 45 C288 18 367 46 425 89',
'd': 'M398 440 C343 528 182 518 119 403 C51 275 83 104 195 54 C297 7 404 119 410 283 C412 342 407 398 398 440 M420 735 C413 562 399 318 407 105 C409 44 445 27 479 43',
'e': 'M108 250 C244 233 424 284 407 395 C392 500 237 523 147 423 C95 366 83 302 108 250 C70 145 129 39 251 37 C341 36 412 57 463 91',
'f': 'M333 710 C255 804 143 755 141 614 L144 -103 C145 -264 306 -279 293 -129 C285 -38 186 61 90 41 M63 367 C176 391 303 394 384 377',
'g': 'M401 438 C344 526 183 518 119 403 C50 278 82 107 196 53 C294 9 404 119 409 282 C411 342 407 397 401 438 M414 492 C403 332 410 111 404 -62 C400 -238 261 -302 177 -211 C103 -131 225 -61 404 -62',
'h': 'M124 41 C131 251 120 491 133 733 M128 221 C166 427 270 537 365 484 C449 437 407 219 421 87 C425 42 456 31 489 46',
'i': 'M153 480 C146 346 135 183 145 85 C150 39 183 28 218 45 M161 678 L161 684',
'j': 'M187 483 C182 306 189 81 182 -87 C177 -241 70 -279 33 -198 M193 681 L193 687',
'k': 'M124 40 C130 255 121 500 135 733 M410 486 C306 424 217 327 130 250 M240 346 C282 247 363 137 457 46',
'l': 'M205 45 C131 77 114 263 123 473 C132 655 145 775 215 738 C287 700 207 548 128 471 C115 300 135 89 213 49 C247 31 280 31 307 45',
'm': 'M101 481 L107 43 M106 290 C144 446 227 531 298 482 C352 443 313 208 327 70 M324 290 C366 444 466 533 536 479 C595 434 552 205 571 77 C576 39 609 31 640 47',
'n': 'M104 481 L110 43 M109 290 C153 449 278 541 373 477 C432 436 395 220 413 79 C419 38 451 30 482 47',
'o': 'M410 406 C344 529 181 526 113 391 C45 254 94 105 209 54 C343 -3 474 103 459 279 C455 333 444 377 410 406',
'p': 'M108 480 L111 -239 M110 320 C155 500 322 543 411 431 C507 310 438 115 316 61 C218 15 136 87 111 168',
'q': 'M400 438 C344 526 184 518 120 403 C50 276 83 108 197 54 C295 9 405 121 409 282 C411 341 407 397 400 438 M414 492 C405 305 407 47 407 -215 C408 -250 439 -264 470 -237',
'r': 'M108 480 L113 43 M112 295 C151 451 239 534 325 472 C353 452 371 426 382 397',
's': 'M391 423 C301 531 153 498 137 395 C119 288 309 269 371 190 C443 99 346 23 231 31 C152 36 101 60 70 98',
't': 'M229 675 C211 518 183 294 188 133 C190 4 287 -9 371 57 M76 440 C184 454 317 459 419 444',
'u': 'M115 487 C109 354 95 43 239 43 C342 43 390 237 407 480 M407 480 C397 319 393 149 408 80 C417 40 453 31 487 47',
'v': 'M93 486 C112 341 159 135 242 44 C329 150 395 328 435 487',
'w': 'M74 482 C89 327 115 107 198 46 C268 145 308 304 327 457 C339 309 373 121 442 48 C517 167 574 351 601 485',
'x': 'M97 482 C183 389 302 164 417 44 M425 486 C321 381 211 172 81 49',
'y': 'M96 485 C89 428 95 223 119 118 C150 3 265 11 329 158 L405 480 M405 480 C402 317 396 66 384 -77 C371 -237 240 -299 160 -211 C94 -135 204 -77 384 -77',
'z': 'M91 463 C187 488 315 484 410 477 L108 55 C225 34 329 36 445 59',
'A': 'M62 40 C150 250 257 555 329 729 C391 573 481 267 541 42 M152 278 C278 287 410 287 483 279',
'B': 'M125 42 C131 271 128 506 138 726 C266 750 450 708 448 581 C447 463 289 414 137 410 M139 410 C328 446 492 372 492 232 C493 74 306 24 125 42',
'C': 'M532 635 C442 757 237 773 124 597 C25 443 37 202 169 86 C278 -9 449 19 542 139',
'D': 'M121 45 C128 274 122 511 137 723 M85 722 C235 762 510 671 527 419 C542 170 346 24 121 45',
'E': 'M489 714 C389 723 251 725 129 718 L120 48 C244 38 388 37 504 57 M125 392 C231 400 347 403 432 395',
'F': 'M128 43 L136 719 C262 735 392 730 495 713 M133 405 C244 416 352 411 434 400',
'G': 'M538 633 C435 759 235 766 125 596 C23 437 47 195 172 85 C298 -22 504 44 538 188 L539 354 L356 354',
'H': 'M118 724 C130 484 115 246 125 42 M530 725 C515 473 523 242 517 43 M123 387 C250 396 397 395 521 388',
'I': 'M92 720 C209 725 336 727 443 716 M270 722 L261 45 M80 45 C205 33 329 39 445 48',
'J': 'M147 720 C281 727 432 725 535 714 M425 720 C416 529 429 253 412 140 C385 -15 161 -7 105 129',
'K': 'M124 724 L118 42 M542 725 C415 597 261 419 122 338 M295 493 C367 318 468 170 565 49',
'L': 'M140 725 C123 486 129 254 125 48 C268 39 400 39 509 57',
'M': 'M101 43 C110 263 106 498 126 725 C227 520 295 368 354 235 C410 381 490 578 578 724 C592 509 597 264 613 45',
'N': 'M124 43 L130 723 C245 537 418 226 544 42 L551 723',
'O': 'M507 635 C415 776 228 778 114 585 C25 433 66 174 185 78 C323 -34 504 49 547 246 C575 372 577 527 507 635',
'P': 'M124 42 L133 725 C304 760 506 688 498 531 C493 375 294 356 131 389',
'Q': 'M505 633 C415 774 228 776 114 585 C25 433 66 174 185 78 C324 -34 503 49 546 246 C575 372 575 526 505 633 M350 175 C420 83 515 -8 597 -67',
'R': 'M123 42 L133 725 C305 758 500 688 495 533 C492 381 294 360 133 390 M305 389 C383 265 484 111 568 45',
'S': 'M518 628 C430 758 242 766 143 645 C52 532 146 424 314 362 C490 298 568 189 450 78 C332 -34 152 27 83 124',
'T': 'M66 717 C262 730 460 725 626 716 M349 723 C341 494 349 245 336 44',
'U': 'M117 724 C119 517 91 269 147 132 C216 -30 431 18 493 159 C547 282 523 520 535 725',
'V': 'M70 724 C142 506 247 204 318 44 C392 228 492 510 557 725',
'W': 'M73 724 C113 496 165 214 218 45 C293 230 344 423 381 604 C415 419 473 216 543 45 C614 254 660 519 705 724',
'X': 'M83 721 C220 543 401 229 555 42 M552 725 C403 523 232 214 80 43',
'Y': 'M75 723 C168 573 256 429 333 327 C425 466 518 608 588 725 M333 327 L324 43',
'Z': 'M89 715 C229 726 410 724 558 716 L92 51 C252 36 425 37 577 53',
'0': 'M413 625 C348 731 176 720 116 568 C54 414 63 178 164 85 C266 -8 424 55 460 222 C489 357 471 529 413 625',
'1': 'M103 539 C194 584 266 656 309 712 L292 47 M114 43 C240 34 365 39 457 46',
'2': 'M91 581 C129 749 363 773 452 620 C551 452 337 337 223 214 L88 54 C231 37 371 38 509 54',
'3': 'M94 640 C192 749 408 759 453 606 C479 493 358 417 252 393 C397 404 502 316 465 177 C426 29 204 -16 88 112',
'4': 'M379 723 C277 568 171 412 84 276 L491 276 M391 595 L379 43',
'5': 'M472 714 L149 716 L126 426 C229 483 407 473 460 328 C528 144 352 3 191 50 C137 65 108 86 83 119',
'6': 'M428 683 C280 734 140 581 109 375 C78 171 148 47 284 44 C427 42 497 223 418 347 C345 465 185 432 111 299',
'7': 'M74 716 C218 726 360 721 506 713 C396 520 275 271 197 44 M172 365 L405 374',
'8': 'M280 407 C119 452 79 575 155 667 C250 781 428 699 428 585 C429 490 353 434 280 407 C196 380 62 280 109 157 C161 16 385 14 450 162 C509 297 385 373 280 407',
'9': 'M433 372 C338 255 152 307 115 454 C69 630 199 758 335 707 C490 648 460 390 440 244 C424 112 331 22 182 45',
}

class FlattenPen(BasePen):
    def __init__(self):super().__init__(None);self.paths=[];self.points=[];self.last=None
    def _finish(self):
        if self.points:self.paths.append(self.points);self.points=[]
    def _moveTo(self,p):self._finish();self.points=[p];self.last=np.array(p,float)
    def _lineTo(self,p):self.points.append(p);self.last=np.array(p,float)
    def _curveToOne(self,a,b,c):
        p=self.last.copy();a,b,c=[np.array(v,float) for v in [a,b,c]]
        steps=max(12,math.ceil((np.linalg.norm(a-p)+np.linalg.norm(b-a)+np.linalg.norm(c-b))/3))
        for t in np.linspace(0,1,steps+1)[1:]:self.points.append(tuple((1-t)**3*p+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*c))
        self.last=c
    def _qCurveToOne(self,a,b):
        p=self.last.copy();a,b=np.array(a,float),np.array(b,float)
        for t in np.linspace(0,1,max(12,math.ceil((np.linalg.norm(a-p)+np.linalg.norm(b-a))/3)))[1:]:self.points.append(tuple((1-t)**2*p+2*(1-t)*t*a+t*t*b))
        self.last=b
    def _closePath(self):
        if self.points:self.points.append(self.points[0])
        self._finish()
    def _endPath(self):self._finish()

def simplify(points,tol=.45):
    def rdp(p):
        if len(p)<3:return p
        vec=p[-1]-p[0];length=np.linalg.norm(vec)
        distances=np.linalg.norm(p-p[0],axis=1) if length<1e-8 else np.abs(vec[0]*(p[:,1]-p[0,1])-vec[1]*(p[:,0]-p[0,0]))/length
        k=int(np.argmax(distances))
        if distances[k]<=tol:return p[[0,-1]]
        return np.vstack([rdp(p[:k+1])[:-1],rdp(p[k:])])
    if np.allclose(points[0],points[-1]):points=points[:-1]
    k=len(points)//2
    return np.vstack([rdp(points[:k+1])[:-1],rdp(np.vstack([points[k:],points[:1]]))[:-1]])

def outline(path,weight=51):
    pen=FlattenPen();parse_path(path,pen);pen._finish()
    paths=[np.array(p,float) for p in pen.paths]
    # A slight forward lean echoes the source without exaggerating its variation.
    for p in paths:p[:,0]+=.023*p[:,1]
    allp=np.vstack(paths)
    lo=allp.min(0)-65;hi=allp.max(0)+65;unit=1.5
    image=Image.new('L',(math.ceil((hi[0]-lo[0])/unit)+1,math.ceil((hi[1]-lo[1])/unit)+1),0)
    draw=ImageDraw.Draw(image);radius=weight/(2*unit)
    for p in paths:
        q=(p-lo)/unit
        draw.line([tuple(v) for v in q],fill=255,width=round(weight/unit),joint='curve')
        for x,y in [q[0],q[-1]]:draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=255)
    smooth=gaussian_filter(np.asarray(image,dtype=float)/255,.8)
    contours=[]
    for line in contour_generator(z=smooth).lines(.5):
        p=simplify(line)*unit+lo
        if len(p)>3:contours.append(p)
    bounds=np.vstack(contours);xmin=bounds[:,0].min();xmax=bounds[:,0].max()
    bearing=48 if xmax-xmin<260 else 54
    for p in contours:p[:,0]+=bearing-xmin
    advance=round(xmax-xmin+2*bearing)
    gp=TTGlyphPen(None)
    for p in contours:
        gp.moveTo(tuple(np.round((p[-1]+p[0])/2).astype(int)))
        for i in range(len(p)):
            gp.qCurveTo(tuple(np.round(p[i]).astype(int)),tuple(np.round((p[i]+p[(i+1)%len(p)])/2).astype(int)))
        gp.closePath()
    return gp.glyph(),(advance,bearing)

cmap=old.getBestCmap().copy()
glyphs={n:copy.deepcopy(old['glyf'][n]) for n in old.getGlyphOrder()}
metrics={n:old['hmtx'][n] for n in old.getGlyphOrder()}
for ch,path in PATHS.items():
    name=cmap[ord(ch)];glyphs[name],metrics[name]=outline(path,weight=51 if ch.islower() else 52)
for ch in [' ','\u00a0']:metrics[cmap[ord(ch)]]=(332,0)

fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(old.getGlyphOrder());fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=900,descent=-330,lineGap=100)
fb.setupNameTable({'familyName':'Sujan Notebook Refined','styleName':'Regular','uniqueFontIdentifier':'SujanNotebookRefined-Regular-0.2-20261220','fullName':'Sujan Notebook Refined Regular','psName':'SujanNotebookRefined-Regular','version':'Version 0.200; optical redraw','copyright':'Based on handwriting supplied by Sujan Kumar Sil. AI-assisted optical redraw, December 2026.'})
fb.setupOS2(sTypoAscender=900,sTypoDescender=-330,sTypoLineGap=100,usWinAscent=1000,usWinDescent=400,sxHeight=500,sCapHeight=740,fsSelection=0x40,usWeightClass=400,usWidthClass=5)
fb.setupPost();fb.setupMaxp()
pairs={('T','a'):-24,('T','e'):-20,('T','o'):-26,('T','h'):-16,('T','r'):-16,('A','v'):-20,('A','w'):-14,('V','a'):-22,('V','o'):-20,('W','a'):-18,('Y','a'):-24,('Y','o'):-28,('L','T'):-20,('F','o'):-16,('P','a'):-14,('r','t'):-10}
feature='feature kern {\n'+''.join(f'pos {cmap[ord(a)]} {cmap[ord(b)]} {v};\n' for (a,b),v in pairs.items())+'} kern;'
addOpenTypeFeaturesFromString(fb.font,feature)
fb.font.recalcTimestamp=False
fb.save(OUT/'SujanNotebook-Refined.ttf')
web=TTFont(OUT/'SujanNotebook-Refined.ttf');web.flavor='woff';web.save(OUT/'SujanNotebook-Refined.woff')
(OUT/'redrawn-letterforms.json').write_text(json.dumps(PATHS,indent=2))

# Compare identical text and sizes. This is actual font rendering, not imagegen.
regular=ImageFont.truetype(str(OUT/'SujanNotebook-Refined.ttf'),29)
oldpath=OUT/'_original-for-comparison.ttf';old.flavor=None;old.save(oldpath)
oldregular=ImageFont.truetype(str(oldpath),29)
ui='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
small=ImageFont.truetype(ui,18);label=ImageFont.truetype(ui,22)
W,H=1500,1560
im=Image.new('RGB',(W,H),'#f7f0d9');d=ImageDraw.Draw(im)
d.text((60,32),'SUJAN NOTEBOOK  /  OPTICAL REFINEMENT',font=label,fill='#a83c2b')
heading=ImageFont.truetype(str(OUT/'SujanNotebook-Refined.ttf'),100)
d.text((60,85),'Sujan Kumar Sil',font=heading,fill='#292d27')
d.line((60,245,1440,245),fill='#b5ab8f',width=1)
def wrap(text,font,width):
    lines=[];line=''
    for word in text.split():
        nxt=(line+' '+word).strip()
        if line and d.textlength(nxt,font=font)>width:lines.append(line);line=word
        else:line=nxt
    if line:lines.append(line)
    return lines

sample='A handwritten digit recognizer, built from the mathematics up. Plain Python, including the matrix operations. Some questions turn into projects. Others stay questions.'
for x,font,title in [(60,oldregular,'BEFORE — noisy tracing'),(800,regular,'AFTER — redrawn for reading')]:
    d.text((x,278),title,font=label,fill='#a83c2b')
    for i,line in enumerate(wrap(sample,font,640)):d.text((x,330+i*49),line,font=font,fill='#292d27')
d.line((750,275,750,745),fill='#b5ab8f',width=1)
d.line((60,780,1440,780),fill='#b5ab8f',width=1)
d.text((60,810),'SAME LETTER FAMILY, CLEANER SHAPES',font=label,fill='#a83c2b')
letters=ImageFont.truetype(str(OUT/'SujanNotebook-Refined.ttf'),47)
d.text((60,857),'abcdefghijklmnopqrstuvwxyz',font=letters,fill='#292d27')
d.text((60,943),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',font=letters,fill='#292d27')
d.text((60,1032),'0123456789   . , : ; ! ? ( ) + = /',font=letters,fill='#292d27')
d.line((60,1138,1440,1138),fill='#b5ab8f',width=1)
d.text((60,1163),'AT WEBSITE READING SIZES',font=label,fill='#a83c2b')
for y,size in [(1200,24),(1270,27),(1350,32)]:
    f=ImageFont.truetype(str(OUT/'SujanNotebook-Refined.ttf'),size)
    d.text((60,y),f'{size}px',font=small,fill='#77725d')
    d.text((145,y),'Things I build. Questions I follow. Learning by building.',font=f,fill='#292d27')
d.text((60,1490),'AI-assisted redraw based on the original handwriting. Regular weight; no synthetic bold.',font=small,fill='#77725d')
im.save(OUT/'SujanNotebook-Refined-Comparison.png')
oldpath.unlink()
print(json.dumps({'glyphs':len(cmap),'redrawn_alphanumerics':len(PATHS),'files':[p.name for p in OUT.iterdir()]},indent=2))
