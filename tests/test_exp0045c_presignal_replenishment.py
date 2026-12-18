# Regression tests for same-price depletion/restoration episode boundaries.
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from scripts.analyze_exp0045c_presignal_replenishment import process_groups

def run(ts, old, new, red, add, mid, price, side, eligible):
    n=len(ts)
    return process_groups(np.array(ts,dtype=np.int64),np.array(old,dtype=float),
        np.array(new,dtype=float),np.array(red,dtype=float),np.array(add,dtype=float),
        np.array(mid,dtype=float),np.array(price,dtype=float),np.array(side,dtype=np.int64),
        np.array(eligible,dtype=np.bool_),np.array([0],dtype=np.int64),np.array([n],dtype=np.int64))

def test_same_price_restores_within_one_second_and_stays_near_touch():
    out=run([1000,1500],[100,70],[70,100],[30,0],[0,30],[100,100],[100,100],[1,1],[True,False])
    idx,r1,r5,n1,n5,*_=out
    assert idx==[0] and r1==[True] and r5==[True] and n1==[True] and n5==[True]

def test_same_price_restoration_counts_when_level_moves_outside_near_touch():
    out=run([1000,2500],[100,70],[70,100],[30,0],[0,30],[100,101],[100,100],[1,1],[True,False])
    idx,r1,r5,n1,n5,*_=out
    assert idx==[0] and r1==[False] and r5==[True] and n1==[False] and n5==[False]

def test_reductions_before_restoration_are_one_depletion_episode():
    out=run([1000,1200,2500],[100,70,50],[70,50,100],[30,20,0],[0,0,50],
            [100,100,100],[100,100,100],[1,1,1],[True,False,False])
    idx,r1,r5,n1,n5,*_=out
    assert idx==[0] and r1==[False] and r5==[True]
