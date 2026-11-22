import sys, numpy as np, onnxruntime as ort
from PIL import Image, ImageOps, ImageFilter
U='/root/.claude/uploads/30a7b273-6306-55c3-bec0-ca5f0409b214/'
S=sys.argv[1]
names={'pool3': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9382.jpg', 'pool3b': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9384.jpg', 'facade_low': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9366.jpg', 'front': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9353.jpg', 'front2': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9357.jpg', 'close': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9364.jpg', 'mid': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9358.jpg', 'woman': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9346.jpg', 'poolpair': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9376.jpg', 'lobby': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9320.jpg', 'stairs': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9291.jpg', 'balc_mtn': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9310.jpg', 'balc_pool': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9309.jpg', 'balc_pool2': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9306.jpg', 'food': '/tmp/claude-0/-home-user-automation/30a7b273-6306-55c3-bec0-ca5f0409b214/scratchpad/gh/jpg/IMG_9282.jpg'}
sess=ort.InferenceSession(S+'/src/u2net_human_seg.onnx',providers=['CPUExecutionProvider'])
def seg(im):
    w,h=im.size
    x=np.asarray(im.convert('RGB').resize((320,320),Image.LANCZOS)).astype(np.float32)/255.
    x=(x-[0.485,0.456,0.406])/[0.229,0.224,0.225]
    x=x.transpose(2,0,1)[None].astype(np.float32)
    o=sess.run(None,{sess.get_inputs()[0].name:x})[0][0,0]
    o=(o-o.min())/(o.max()-o.min()+1e-8)
    m=Image.fromarray((o*255).astype(np.uint8)).resize((w,h),Image.LANCZOS)
    return m
for k,v in names.items():
    im=ImageOps.exif_transpose(Image.open(v)).convert('RGB')
    # cover 1080x1920 at 1.0, store at 1.3x for zoom
    W,H=1080*1.3,1920*1.3
    s=max(W/im.width,H/im.height)
    im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    im.save(f'{S}/gprep/{k}.jpg',quality=95)
    m=seg(im).filter(ImageFilter.GaussianBlur(1.5))
    m.save(f'{S}/gprep/{k}_m.png'); print(k,im.size)
