"""Offline asset optimization for the autonomous TON Storage page."""
import base64
import io
import re
import sys
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from PIL import Image

PATTERN = re.compile(r'data:image/([^;]+);base64,([A-Za-z0-9+/=]+)')

def data_uri(body, kind='webp'):
    return f'data:image/{kind};base64,' + base64.b64encode(body).decode()

def background(raw):
    root=ET.fromstring(raw)
    canvas=Image.new('RGBA',(int(root.attrib['width']),int(root.attrib['height'])))
    for node in root:
        a=node.attrib
        assert node.tag.endswith('image')
        href=a['{http://www.w3.org/1999/xlink}href']
        image=Image.open(io.BytesIO(base64.b64decode(href.split(',',1)[1]))).convert('RGBA')
        w,h=int(a['width']),int(a['height']); image=image.resize((w,h),Image.Resampling.LANCZOS)
        image.putalpha(image.getchannel('A').point(lambda v:round(v*float(a['opacity']))))
        angle=float(re.search(r'rotate\((-?[\d.]+)',a['transform'])[1]);image=image.rotate(-angle,resample=Image.Resampling.BICUBIC,expand=True)
        x=round(float(a['x'])+w/2-image.width/2);y=round(float(a['y'])+h/2-image.height/2)
        canvas.alpha_composite(image,(x,y))
    out=io.BytesIO();canvas.save(out,'WEBP',quality=78,method=6);return data_uri(out.getvalue())

@lru_cache(maxsize=32)
def optimize(kind,payload):
    raw=base64.b64decode(payload)
    if kind=='svg+xml':return background(raw)
    image=Image.open(io.BytesIO(raw)); n=getattr(image,'n_frames',1)
    limit=96 if image.width>150 else 56
    frames=[]; durations=[]
    for i in range(n):
        image.seek(i); frame=image.convert('RGBA');frame.thumbnail((limit,limit),Image.Resampling.LANCZOS)
        duration=max(20,int(image.info.get('duration',60) or 60))
        if n>1 and i%2 and durations:durations[-1]+=duration;continue
        frames.append(frame);durations.append(duration)
    output=io.BytesIO()
    if n>1:frames[0].save(output,'WEBP',save_all=True,append_images=frames[1:],duration=durations,loop=0,quality=69,method=4,alpha_quality=78,lossless=False)
    else:frames[0].save(output,'WEBP',quality=78,method=6)
    return data_uri(output.getvalue())

if __name__=='__main__':
    source=Path(sys.argv[1]); dest=Path(sys.argv[2]);text=source.read_text()
    result=PATTERN.sub(lambda m:optimize(m[1],m[2]),text)
    dest.write_text(result);print(f'{len(text.encode()):,} -> {len(result.encode()):,} bytes')
