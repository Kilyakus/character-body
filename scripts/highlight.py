from pathlib import Path
from PIL import Image,ImageChops
p=Path(__file__).resolve().parents[1]/'reference/models/body/Textures/1 Source/Calibration'
r,g,b=Image.open(p/'Accents.png').split();a=Image.open(p/'Protection.png')
def smooth(x):
 x=max(0,min(1,x));return round(255*x*x*(3-2*x))
mask=ImageChops.multiply(ImageChops.darker(r,ImageChops.darker(g,b)).point(lambda x:smooth((x-224)/24)),a.point(lambda x:smooth(x/210)))
mask.resize((1024,1024),Image.Resampling.BILINEAR).save('Highlight.png')
