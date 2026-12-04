from pathlib import Path
import numpy as np
import pandas as pd
import openpyxl

DEFAULT_BOOK = Path(__file__).with_name("Iraq_Industrial_Policy_Simulation_Investment_Reconciled.xlsx")

def load_model(path=DEFAULT_BOOK):
    wb = openpyxl.load_workbook(path, data_only=False, read_only=True)
    def matrix(sheet, min_row, max_row, min_col, max_col):
        ws = wb[sheet]
        return np.array([[float(ws.cell(r,c).value or 0) for c in range(min_col,max_col+1)]
                         for r in range(min_row,max_row+1)], dtype=float)
    A = matrix("مصفوفة_A_للنموذج",4,18,2,16)
    B = matrix("مزيج_الاستثمار",4,18,2,16)
    L = np.linalg.inv(np.eye(15)-A)
    coef_ws = wb["معاملات_ومضاعفات"]
    codes = [str(coef_ws.cell(r,1).value) for r in range(4,19)]
    names = [str(coef_ws.cell(r,2).value) for r in range(4,19)]
    va = np.array([float(coef_ws.cell(r,4).value or 0) for r in range(4,19)])
    export = np.array([float(coef_ws.cell(r,7).value or 0) for r in range(4,19)])
    imports = np.array([float(coef_ws.cell(r,9).value or 0) for r in range(4,19)])
    jobs = np.array([float(coef_ws.cell(r,11).value or 0) for r in range(4,19)])
    investment = np.array([float(coef_ws.cell(r,13).value or 0) for r in range(4,19)])
    base_ws = wb["الخط_الأساسي"]
    baseline = np.array([float(base_ws.cell(r,3).value or 0) for r in range(4,19)])
    b_codes = [str(wb["مزيج_الاستثمار"].cell(3,c).value) for c in range(2,17)]
    return {"codes":codes,"names":names,"A":A,"B":B,"L":L,"va":va,"export":export,
            "imports":imports,"jobs":jobs,"investment":investment,"baseline":baseline,
            "b_codes":b_codes,"b_sums":B.sum(axis=0),"source":Path(path).name}

def make_shock(model, sector_code, shock_type, amount, project_type="مشروع جديد"):
    idx=model["codes"].index(sector_code)
    if amount < 0: raise ValueError("قيمة الصدمة يجب ألا تكون سالبة")
    if shock_type=="زيادة الاستثمار":
        col=model["b_codes"].index(sector_code)
        mix=model["B"][:,col].copy()
        if project_type=="تحديث مشروع قائم":
            # Training assumption: shift 20% of the original construction allocation
            # toward engineering, electrical equipment and maintenance/services.
            construction=model["codes"].index("S13")
            recipients=[model["codes"].index(x) for x in ("S09","S10","S15")]
            shifted=mix[construction]*0.20
            mix[construction]-=shifted
            weights=np.array([0.50,0.30,0.20])
            mix[recipients]+=shifted*weights
        mix=mix/mix.sum()
        shock=amount*mix
    elif shock_type=="زيادة الإنتاج المباشر":
        shock=np.zeros(15); shock[idx]=amount/model["L"][idx,idx]
    elif shock_type=="زيادة الطلب النهائي":
        shock=np.zeros(15); shock[idx]=amount
    else: raise ValueError("نوع السيناريو غير معروف")
    return shock, idx

def simulate_policy(model, sector_code, shock_type, amount, *, project_type="مشروع جديد",
                    government_share=100.0, government_cap=None, electricity=100.0,
                    fuel=100.0, water=100.0, other_inputs=100.0,
                    fx_depreciation=0.0, import_pass_through=0.5, export_elasticity=0.2):
    """Policy scenario: preserves the Excel A/B/L core and applies transparent training constraints.
    Resource rationing is solved as x=min(capacity, f+A@x) on incremental output.
    FX effects adjust trade coefficients only; no price-system or behavioral equilibrium is claimed.
    """
    requested=float(amount)
    gov_share=float(government_share)/100.0
    effective=requested
    if shock_type=="زيادة الاستثمار" and government_cap is not None:
        if gov_share>0:
            effective=min(requested,float(government_cap)/gov_share)
    shock,idx=make_shock(model,sector_code,shock_type,effective,project_type)
    unconstrained=model["L"]@shock
    # Common resource availability acts as a transparent ceiling on incremental output
    # throughout the inter-industry chain, not as a change to the technical A matrix.
    resource_factor=min(electricity,fuel,water,other_inputs)/100.0
    capacity=np.maximum(unconstrained,0)*resource_factor
    x=np.zeros(15)
    for _ in range(10000):
        nxt=np.minimum(capacity, np.maximum(shock + model["A"]@x,0))
        if np.max(np.abs(nxt-x))<1e-8:
            x=nxt; break
        x=nxt
    # If no constraints bind, the fixed point converges to L*f.
    fx=float(fx_depreciation)/100.0
    imp_coeff=model["imports"]*(1+fx*float(import_pass_through))
    exp_coeff=model["export"]*(1+fx*float(export_elasticity))
    # Bound the simple comparative-static trade coefficients to avoid implausible negatives.
    imp_coeff=np.maximum(imp_coeff,0)
    exp_coeff=np.maximum(exp_coeff,0)
    d_va=x*model["va"]
    d_exp=x*exp_coeff
    d_imp=x*imp_coeff
    d_jobs=x/1000.0*model["jobs"]
    induced=x*model["investment"]
    primary=np.zeros(15); distributed=np.zeros(15)
    if shock_type=="زيادة الاستثمار":
        primary[idx]=effective
        distributed=shock.copy()
    total_inv=primary+induced
    df=pd.DataFrame({"رمز القطاع":model["codes"],"القطاع":model["names"],"صدمة الطلب النهائي":shock,
        "التغير في الإنتاج":x,"الإنتاج غير المقيد":unconstrained,"الإنتاج المقيد":x,
        "التغير في القيمة المضافة":d_va,"التغير في الصادرات":d_exp,"التغير في الواردات الوسيطة":d_imp,
        "التغير في العمالة":d_jobs,"الاستثمار التابع للتوسع":induced,"الإنتاج الأساسي":model["baseline"],
        "الإنتاج بعد الصدمة":model["baseline"]+x,"الاستثمار الأولي المسجل":primary,
        "الطلب الاستثماري الموزع":distributed,"إجمالي الاستثمار المطلوب":total_inv})
    totals={"الصدمة المطلوبة":requested,"الصدمة المنفذة":effective,"الطلب النهائي":float(shock.sum()),
        "الإنتاج":float(x.sum()),"الإنتاج غير المقيد":float(unconstrained.sum()),"القيمة المضافة":float(d_va.sum()),
        "الصادرات":float(d_exp.sum()),"الواردات الوسيطة":float(d_imp.sum()),"العمالة":float(d_jobs.sum()),
        "الاستثمار الأولي":float(primary.sum()),"الاستثمار الموزع":float(distributed.sum()),
        "الاستثمار التابع":float(induced.sum()),"إجمالي الاستثمار":float(primary.sum()+induced.sum()),
        "معامل توافر الموارد":resource_factor,"حصة الحكومة":gov_share}
    controls={"نوع المشروع":project_type,"حصة الحكومة %":government_share,"سقف الاستثمار الحكومي":government_cap,
        "توافر الكهرباء %":electricity,"توافر الوقود/الغاز %":fuel,"توافر المياه %":water,
        "توافر المدخلات الأخرى %":other_inputs,"تغير سعر الصرف %":fx_depreciation,
        "تمرير سعر الصرف للواردات":import_pass_through,"استجابة الصادرات لسعر الصرف":export_elasticity}
    return df,totals,shock,controls

def simulate(model, sector_code, shock_type, amount):
    df,totals,shock,_=simulate_policy(model,sector_code,shock_type,amount)
    return df,totals,shock

def matrix_multipliers(model):
    L=model["L"]
    return pd.DataFrame({"رمز القطاع":model["codes"],"القطاع":model["names"],"مضاعف الإنتاج":L.sum(axis=0),
        "مضاعف القيمة المضافة":model["va"]@L,"مضاعف الصادرات":model["export"]@L,
        "مضاعف الواردات الوسيطة":model["imports"]@L,
        "مضاعف العمالة (وظيفة/مليون د.ع)":(model["jobs"]/1000)@L,
        "مضاعف الاستثمار":model["investment"]@L})
