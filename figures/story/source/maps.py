"""Prepare the inputs of figs.html from results/: dark versions of the maps (no resampling, no smoothing) and data.js.

Run from any folder: python figures/story/source/maps.py
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
HERE=Path(__file__).resolve().parent;RES=HERE.parents[2]/'results'
P=lambda h:tuple(int(h[i:i+2],16) for i in (1,3,5))+(255,)
CLEAR=(0,0,0,0);LAND='#282d38';BUILT='#5c6372';PUR='#a97df5';GRN='#2f9a72';AMB='#c98a2e';NEAR='#3c5a50'
def paint(src,dst,table,crop=940):
    a=np.array(Image.open(RES/f'maps/{src}.png'))[:, :crop]
    lut=np.zeros((256,4),'uint8')
    for k,v in table.items(): lut[k]=v
    Image.fromarray(lut[a]).save(HERE/f'{dst}.png')
cls={0:CLEAR,1:P(BUILT),2:P(LAND),3:P(LAND),4:P(LAND),5:P('#b993ff'),6:P(GRN)}
paint('classes','m_now',cls)
paint('july_top','m_july',{0:CLEAR,1:P(LAND),2:P('#b993ff')})
paint('no_climate','m_gap',{0:CLEAR,1:P(LAND),2:P(AMB)})
zc={0:P('#12151d'),1:P(BUILT),2:P(LAND),3:P(AMB),4:P(NEAR),5:P(PUR),6:P(GRN)}
for z in '123': paint(f'zone{z}_classes',f'm_z{z}',zc)
lo=np.array([40,45,56]);mid=np.array([118,78,190]);hi=np.array([240,226,255]);ramp={}
for i in range(101):
    t=i/100; c=lo+(mid-lo)*t*2 if t<.5 else mid+(hi-mid)*(t-.5)*2
    ramp[i]=tuple(int(x) for x in c)+(255,)
ramp[254]=P('#4a505e');ramp[255]=CLEAR
paint('robustness','m_rob',ramp)
T=lambda n:pd.read_csv(RES/f'deeper/{n}.csv')
data=dict(A=T('A_maps').priority_km2.tolist(),                                                    # area of each of the 1,024 maps
          B=T('B_main')[['from_km','to_km','pct_high_need','pct_low','pct_high']].values.tolist(),  # need by distance
          C=T('C_need_by_distance_km2').iloc[:,1:].values.tolist(),                                # need (rows) by distance (columns)
          F=T('F_species_auc_by_block')[['climate','block','auc']].values.tolist(),                # species model
          S=T('A_sobol')[['choice','total']].values.tolist())                                      # what moves the total
(HERE/'data.js').write_text('const D='+json.dumps(data)+';\n',encoding='utf-8')
