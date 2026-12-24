"""Recolour the exported class rasters for the dark figures. No resampling, no smoothing."""
import numpy as np
from PIL import Image
P=lambda h:tuple(int(h[i:i+2],16) for i in (1,3,5))+(255,)
CLEAR=(0,0,0,0);LAND='#282d38';BUILT='#5c6372';PUR='#a97df5';GRN='#2f9a72';AMB='#c98a2e';NEAR='#3c5a50'
def paint(src,dst,table,crop=940):
    a=np.array(Image.open(f'd/{src}.png'))[:, :crop]
    lut=np.zeros((256,4),'uint8')
    for k,v in table.items(): lut[k]=v
    Image.fromarray(lut[a]).save(f'{dst}.png')
cls={0:CLEAR,1:P(BUILT),2:P(LAND),3:P(LAND),4:P(LAND),5:P('#b993ff'),6:P(GRN)}
paint('classes','m_now',cls)
paint('july','m_july',{0:CLEAR,1:P(LAND),2:P('#b993ff')})
paint('noclim','m_gap',{0:CLEAR,1:P(LAND),2:P(AMB)})
zc={0:P('#12151d'),1:P(BUILT),2:P(LAND),3:P(AMB),4:P(NEAR),5:P(PUR),6:P(GRN)}
for z in '123': paint(f'z{z}c',f'm_z{z}',zc)
lo=np.array([40,45,56]);mid=np.array([118,78,190]);hi=np.array([240,226,255]);ramp={}
for i in range(101):
    t=i/100; c=lo+(mid-lo)*t*2 if t<.5 else mid+(hi-mid)*(t-.5)*2
    ramp[i]=tuple(int(x) for x in c)+(255,)
ramp[254]=P('#4a505e');ramp[255]=CLEAR
paint('rob','m_rob',ramp)
