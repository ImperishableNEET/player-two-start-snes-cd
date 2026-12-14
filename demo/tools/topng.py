import sys, json, numpy as np
from PIL import Image
for p in sys.argv[1:]:
    w=json.load(open(p.replace('.rgba','.json')))['w']
    a=np.frombuffer(open(p,'rb').read(),dtype=np.uint8).reshape(224,w,4)
    Image.fromarray(a[:,:,:3]).resize((w*3,224*3),Image.NEAREST).save(p.replace('.rgba','.png'))
