"""Local media operations; no external provider calls or automatic rendering."""
import io, shutil
from fastapi import APIRouter, HTTPException, UploadFile, File, Response
from PIL import Image
import numpy as np
api=APIRouter(prefix='/api/media')
@api.get('/capabilities')
def capabilities():
 return {'chroma_key':'local','resize':'local_non_ai','motion_presets':'parameters_only','ffmpeg':bool(shutil.which('ffmpeg')),'lip_sync':'not_connected','ai_video':'not_connected','ai_upscale':'not_connected'}
@api.get('/motion')
def motion():
 return [{'id':'slow_zoom','start':1,'end':1.12},{'id':'zoom_out','start':1.12,'end':1},{'id':'static','start':1,'end':1}]
def load(data):
 if len(data)>12000000:raise HTTPException(413)
 try:
  im=Image.open(io.BytesIO(data))
  if im.width*im.height>16000000:raise ValueError()
  return im.convert('RGBA')
 except Exception:raise HTTPException(422,'Invalid or oversized image') from None
def png(im):
 b=io.BytesIO();im.save(b,format='PNG');return Response(b.getvalue(),media_type='image/png')
@api.post('/chroma')
async def chroma(file:UploadFile=File(...)):
 im=load(await file.read(12000001));a=np.array(im);rgb=a[:,:,:3].astype(np.int16);r,g,b=rgb.transpose(2,0,1);mask=(g>85)&(g-r>45)&(g-b>45);a[:,:,3][mask]=0
 return png(Image.fromarray(a))
@api.post('/resize')
async def resize(file:UploadFile=File(...),width:int=1080):
 if not 16<=width<=3840:raise HTTPException(422)
 im=load(await file.read(12000001));height=max(1,round(im.height*width/im.width))
 if height>7680 or width*height>16000000:raise HTTPException(422)
 return png(im.resize((width,height),Image.Resampling.LANCZOS))
