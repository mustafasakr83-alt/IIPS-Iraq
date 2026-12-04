from dataclasses import dataclass
import numpy as np
import pandas as pd

INDUSTRIAL_CODES = tuple(f'S{i:02d}' for i in range(4, 12))

CONSTRAINTS = {
    'electricity': ('الكهرباء والطاقة', 'Electricity & energy'),
    'gas': ('الغاز والوقود', 'Gas & fuel'),
    'water': ('المياه', 'Water'),
    'labor': ('العمالة والمهارات', 'Labour & skills'),
    'finance': ('التمويل', 'Finance'),
    'technology': ('التكنولوجيا والإنتاجية', 'Technology & productivity'),
    'standards': ('الجودة والمواصفات', 'Standards & quality'),
    'market': ('النفاذ إلى الأسواق', 'Market access'),
    'import_dependence': ('الاعتماد على المدخلات المستوردة', 'Imported-input dependence'),
}

INSTRUMENTS = pd.DataFrame([
    ('ضمانات ائتمانية','Credit guarantees','finance',0.85),
    ('تمويل ميسر','Concessional finance','finance',0.80),
    ('تحديث تكنولوجي بمنح مماثلة','Technology upgrading matching grants','technology',0.90),
    ('تدريب مهني مرتبط بالمنشآت','Firm-linked TVET','labor',0.85),
    ('دعم الاعتماد والمواصفات','Certification and standards support','standards',0.90),
    ('تنمية الموردين المحليين','Local supplier development','import_dependence',0.90),
    ('تمويل وترويج الصادرات','Export finance and promotion','market',0.80),
    ('تحسين الربط الكهربائي/حلول الطاقة الصناعية','Industrial power reliability','electricity',0.95),
    ('تحسين إمدادات الغاز والوقود','Industrial gas/fuel reliability','gas',0.95),
    ('كفاءة وإعادة استخدام المياه','Water efficiency and reuse','water',0.90),
], columns=['instrument_ar','instrument_en','constraint','fit'])

EVIDENCE_WEIGHTS = {'A':1.0,'B':0.8,'C':0.6,'D':0.4,'E':0.2}

@dataclass
class Diagnostic:
    code: str
    scores: dict
    evidence: dict


def validate_diagnostic(d: Diagnostic):
    if d.code not in INDUSTRIAL_CODES:
        raise ValueError('Diagnostic is limited to S04-S11')
    missing = set(CONSTRAINTS) - set(d.scores)
    if missing:
        raise ValueError(f'Missing constraint scores: {sorted(missing)}')
    for k,v in d.scores.items():
        if not np.isfinite(v) or v < 0 or v > 5:
            raise ValueError(f'Invalid score for {k}')
        if d.evidence.get(k,'E') not in EVIDENCE_WEIGHTS:
            raise ValueError(f'Invalid evidence grade for {k}')


def diagnostic_table(d: Diagnostic, ar=True):
    validate_diagnostic(d)
    rows=[]
    for key,(a,e) in CONSTRAINTS.items():
        grade=d.evidence.get(key,'E')
        severity=float(d.scores[key])
        rows.append({
            'constraint': a if ar else e,
            'key': key,
            'severity': severity,
            'evidence_grade': grade,
            'evidence_weight': EVIDENCE_WEIGHTS[grade],
            'priority': severity * EVIDENCE_WEIGHTS[grade],
        })
    return pd.DataFrame(rows).sort_values(['priority','severity'],ascending=False).reset_index(drop=True)


def scenario_evidence_score(d: Diagnostic):
    validate_diagnostic(d)
    weights=np.array([max(float(d.scores[k]),0.25) for k in CONSTRAINTS])
    ev=np.array([EVIDENCE_WEIGHTS[d.evidence.get(k,'E')] for k in CONSTRAINTS])
    return float(np.average(ev,weights=weights)*100)


def recommend_instruments(d: Diagnostic, ar=True, top_n=6):
    diag=diagnostic_table(d, ar=False).set_index('key')
    x=INSTRUMENTS.copy()
    x['constraint_priority']=x['constraint'].map(diag['priority']).fillna(0)
    x['recommendation_score']=100*x['fit']*x['constraint_priority']/5
    x=x.sort_values('recommendation_score',ascending=False).head(int(top_n))
    return pd.DataFrame({
        'الأداة' if ar else 'Instrument': x['instrument_ar'] if ar else x['instrument_en'],
        'الاختناق' if ar else 'Constraint': [CONSTRAINTS[k][0 if ar else 1] for k in x.constraint],
        'درجة الملاءمة' if ar else 'Fit score': x.recommendation_score.round(1),
    })


def portfolio_summary(package: pd.DataFrame):
    required={'instrument','public_cost','private_mobilised'}
    if not required.issubset(package.columns):
        raise ValueError(f'Package must include {sorted(required)}')
    vals=package[['public_cost','private_mobilised']].to_numpy(float)
    if not np.isfinite(vals).all() or (vals<0).any():
        raise ValueError('Package funding must be finite and non-negative')
    public=float(package.public_cost.sum()); private=float(package.private_mobilised.sum())
    return {'public_cost':public,'private_mobilised':private,'total_mobilised':public+private,
            'leverage_ratio': private/public if public>0 else np.nan}
