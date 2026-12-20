// Browser port of sujansil/HandWritten_Digit_Recognizer's preprocessing and forward pass.
// The original model and training remain in that repository; inference uses its saved weights.
export function pythonRound(x){const f=Math.floor(x),d=x-f;return d===.5?(f%2===0?f:f+1):Math.round(x)}

export function prepareDigit(ink,size=112){
  if(ink.length!==size*size)throw new Error('Incorrect raster dimensions');
  let left=size,right=-1,top=size,bottom=-1;
  for(let i=0;i<ink.length;i++)if(ink[i]>0){const x=i%size,y=Math.floor(i/size);left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y)}
  if(right<left)return null;
  const width=right-left+1,height=bottom-top+1,scale=20/Math.max(width,height);
  const w=Math.max(1,pythonRound(width*scale)),h=Math.max(1,pythonRound(height*scale));
  const digit=Array.from({length:h},()=>Array(w).fill(0));
  for(let r=0;r<h;r++){
    const y0=r*height/h,y1=(r+1)*height/h;
    for(let c=0;c<w;c++){
      const x0=c*width/w,x1=(c+1)*width/w;let total=0;
      for(let sy=Math.floor(y0);sy<Math.min(height,Math.ceil(y1));sy++){
        const wy=Math.min(y1,sy+1)-Math.max(y0,sy);
        for(let sx=Math.floor(x0);sx<Math.min(width,Math.ceil(x1));sx++){
          const wx=Math.min(x1,sx+1)-Math.max(x0,sx);
          total+=ink[(top+sy)*size+left+sx]*wx*wy;
        }
      }
      digit[r][c]=Math.min(1,Math.max(0,total/((x1-x0)*(y1-y0))));
    }
  }
  let mass=0,cx=0,cy=0;
  for(let r=0;r<h;r++)mass+=digit[r].reduce((sum,p)=>sum+p,0);
  for(let r=0;r<h;r++)for(let c=0;c<w;c++){const p=digit[r][c];cx+=c*p;cy+=r*p}
  if(mass===0)return null;
  cx/=mass;cy/=mass;
  const ox=Math.max(0,Math.min(28-w,pythonRound(13.5-cx))),oy=Math.max(0,Math.min(28-h,pythonRound(13.5-cy)));
  const result=Array(784).fill(0);
  for(let r=0;r<h;r++)for(let c=0;c<w;c++)result[(oy+r)*28+ox+c]=digit[r][c];
  return result;
}

export function validateModel(model){
  const shape=(m,r,c)=>Array.isArray(m)&&m.length===r&&m.every(row=>Array.isArray(row)&&row.length===c&&row.every(Number.isFinite));
  if(!shape(model.W1,32,784)||!shape(model.W2,10,32)||!Array.isArray(model.b1)||model.b1.length!==32||!model.b1.every(Number.isFinite)||!Array.isArray(model.b2)||model.b2.length!==10||!model.b2.every(Number.isFinite))throw new Error('The checkpoint has unexpected dimensions');
  return model;
}

export function infer(x,model){
  if(x.length!==784||!x.every(Number.isFinite))throw new Error('Invalid model input');
  const h=model.W1.map((row,i)=>Math.max(0,row.reduce((s,w,j)=>s+w*x[j],0)+model.b1[i]));
  const logits=model.W2.map((row,i)=>row.reduce((s,w,j)=>s+w*h[j],0)+model.b2[i]);
  const maximum=Math.max(...logits),exp=logits.map(z=>Math.exp(z-maximum)),sum=exp.reduce((a,b)=>a+b,0);
  const probabilities=exp.map(p=>p/sum);
  if(!probabilities.every(Number.isFinite))throw new Error('Non-finite model output');
  return {prediction:probabilities.indexOf(Math.max(...probabilities)),probabilities};
}

export function stamp(ink,x,y,size=112,brush=4.5){
  for(let r=Math.max(0,Math.floor(y-brush));r<Math.min(size,Math.ceil(y+brush)+1);r++)
    for(let c=Math.max(0,Math.floor(x-brush));c<Math.min(size,Math.ceil(x+brush)+1);c++)
      if((c-x)**2+(r-y)**2<=brush**2)ink[r*size+c]=1;
}

export function drawSegment(ink,a,b,size=112){
  const dx=b[0]-a[0],dy=b[1]-a[1],steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)));
  for(let i=1;i<=steps;i++)stamp(ink,a[0]+dx*i/steps,a[1]+dy*i/steps,size);
}
