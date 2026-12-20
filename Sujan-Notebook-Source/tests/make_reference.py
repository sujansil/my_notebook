"""Regenerate the browser-port fixtures against the original Python implementation."""
from pathlib import Path
import json, math
from reference_draw_digit import prepare_digit

ROOT=Path(__file__).resolve().parents[1]
model=json.loads((ROOT/'dist/assets/digit-model.json').read_text())

def stamp(ink,x,y):
    for r in range(max(0,math.floor(y-4.5)),min(112,math.ceil(y+4.5)+1)):
        for c in range(max(0,math.floor(x-4.5)),min(112,math.ceil(x+4.5)+1)):
            if (c-x)**2+(r-y)**2<=4.5**2: ink[r*112+c]=1

def make_ink(case):
    ink=[0.0]*(112*112)
    if case['kind']=='full':return [1.0]*(112*112)
    if case['kind']=='pattern':
        for y in range(29,78):
            for x in range(31,82):ink[y*112+x]=((x*17+y*31)%101)/100
    for points in case.get('strokes',[]):
        stamp(ink,*points[0])
        for a,b in zip(points,points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            steps=max(1,math.ceil(math.hypot(dx,dy)))
            for i in range(1,steps+1):stamp(ink,a[0]+dx*i/steps,a[1]+dy*i/steps)
    return ink

def forward(x):
    hidden=[max(0,sum(w*v for w,v in zip(row,x))+b) for row,b in zip(model['W1'],model['b1'])]
    logits=[sum(w*v for w,v in zip(row,hidden))+b for row,b in zip(model['W2'],model['b2'])]
    m=max(logits);exp=[math.exp(z-m) for z in logits];total=sum(exp)
    return [p/total for p in exp]

cases=[
    {'name':'blank','kind':'strokes','strokes':[]},
    {'name':'single mark','kind':'strokes','strokes':[[[57,39]]]},
    {'name':'sample seven','kind':'strokes','strokes':[[[27,25],[40,24],[58,24],[82,23],[72,39],[60,57],[50,75],[43,91]]]},
    {'name':'sample three','kind':'strokes','strokes':[[[29,28],[43,22],[61,24],[77,32],[74,43],[59,53],[45,54],[62,54],[78,66],[77,80],[63,90],[46,90],[31,81]]]},
    {'name':'narrow vertical','kind':'strokes','strokes':[[[55,20],[55,90]]]},
    {'name':'boundary strokes','kind':'strokes','strokes':[[[0,0],[111,0],[111,111]],[[0,111],[0,0]]]},
    {'name':'grayscale area resampling','kind':'pattern'},
    {'name':'uniform full raster','kind':'full'},
]
for case in cases:
    x=prepare_digit(make_ink(case));case['expected_features']=x
    case['expected_probabilities']=forward(x) if x is not None else None
(ROOT/'tests/reference-cases.json').write_text(json.dumps(cases,separators=(',',':'))+'\n')
print('Generated',len(cases),'reference cases from the original Python preprocessing.')
