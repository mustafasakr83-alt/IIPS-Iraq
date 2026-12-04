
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
    # The workbook's 15-sector A and investment-allocation B matrices are the source of truth.
    A = matrix("مصفوفة_A_للنموذج",4,18,2,16)
    B = matrix("مزيج_الاستثمار",4,18,2,16)
    # The workbook stores L as formulas linked to the calculation sheet; recompute it from its A matrix.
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
    # B columns correspond to investing sectors; row order corresponds to supplying sectors.
    b_codes = [str(wb["مزيج_الاستثمار"].cell(3,c).value) for c in range(2,17)]
    b_sums = B.sum(axis=0)
    return {
        "codes": codes, "names": names, "A": A, "B": B, "L": L,
        "va": va, "export": export, "imports": imports, "jobs": jobs,
        "investment": investment, "baseline": baseline,
        "b_codes": b_codes, "b_sums": b_sums,
        "source": Path(path).name
    }

def simulate(model, sector_code, shock_type, amount):
    idx = model["codes"].index(sector_code)
    if amount < 0:
        raise ValueError("Scenario amount must be non-negative.")
    if shock_type == "زيادة الاستثمار":
        col = model["b_codes"].index(sector_code)
        shock = amount * model["B"][:, col]
    elif shock_type == "زيادة الإنتاج المباشر":
        diag = model["L"][idx, idx]
        if abs(diag) < 1e-12:
            raise ValueError("Leontief diagonal element is zero.")
        shock = np.zeros(15)
        shock[idx] = amount / diag
    elif shock_type == "زيادة الطلب النهائي":
        shock = np.zeros(15)
        shock[idx] = amount
    else:
        raise ValueError("Unknown scenario type")
    dx = model["L"] @ shock
    d_va = dx * model["va"]
    d_exp = dx * model["export"]
    d_imp = dx * model["imports"]
    d_jobs = dx / 1000.0 * model["jobs"]
    induced_inv = dx * model["investment"]
    primary_inv = np.zeros(15)
    distributed = np.zeros(15)
    if shock_type == "زيادة الاستثمار":
        primary_inv[idx] = amount
        distributed = shock.copy()
    total_inv_by_sector = primary_inv + induced_inv
    df = pd.DataFrame({
        "رمز القطاع": model["codes"], "القطاع": model["names"],
        "صدمة الطلب النهائي": shock, "التغير في الإنتاج": dx,
        "التغير في القيمة المضافة": d_va, "التغير في الصادرات": d_exp,
        "التغير في الواردات الوسيطة": d_imp, "التغير في العمالة": d_jobs,
        "الاستثمار التابع للتوسع": induced_inv, "الإنتاج الأساسي": model["baseline"],
        "الإنتاج بعد الصدمة": model["baseline"]+dx,
        "نسبة تغير الإنتاج": np.divide(dx,model["baseline"],out=np.zeros_like(dx),where=model["baseline"]!=0),
        "الاستثمار الأولي المسجل": primary_inv,
        "الطلب الاستثماري الموزع": distributed,
        "إجمالي الاستثمار المطلوب": total_inv_by_sector
    })
    totals = {
        "الطلب النهائي": float(shock.sum()), "الإنتاج": float(dx.sum()),
        "القيمة المضافة": float(d_va.sum()), "الصادرات": float(d_exp.sum()),
        "الواردات الوسيطة": float(d_imp.sum()), "العمالة": float(d_jobs.sum()),
        "الاستثمار الأولي": float(primary_inv.sum()),
        "الاستثمار الموزع": float(distributed.sum()),
        "الاستثمار التابع": float(induced_inv.sum()),
        "إجمالي الاستثمار": float(primary_inv.sum()+induced_inv.sum())
    }
    return df, totals, shock

def matrix_multipliers(model):
    L=model["L"]
    return pd.DataFrame({
        "رمز القطاع":model["codes"],"القطاع":model["names"],
        "مضاعف الإنتاج":L.sum(axis=0),
        "مضاعف القيمة المضافة":model["va"] @ L,
        "مضاعف الصادرات":model["export"] @ L,
        "مضاعف الواردات الوسيطة":model["imports"] @ L,
        "مضاعف العمالة (وظيفة/مليون د.ع)":(model["jobs"]/1000) @ L,
        "مضاعف الاستثمار":model["investment"] @ L
    })
