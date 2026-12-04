import pandas as pd
from policy_v3 import *

def sample():
    return Diagnostic('S04',{k:3 for k in CONSTRAINTS},{k:'C' for k in CONSTRAINTS})

def test_diag():
    d=sample(); x=diagnostic_table(d); assert len(x)==len(CONSTRAINTS); assert scenario_evidence_score(d)==60

def test_recommendations():
    x=recommend_instruments(sample()); assert len(x)>0 and x.iloc[:,2].between(0,100).all()

def test_package():
    x=pd.DataFrame([{'instrument':'x','public_cost':100,'private_mobilised':200}]); s=portfolio_summary(x); assert s['total_mobilised']==300 and s['leverage_ratio']==2
