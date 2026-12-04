
import openpyxl
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from io import BytesIO
from engine import load_model, simulate, matrix_multipliers, DEFAULT_BOOK

st.set_page_config(page_title="IIPS | Industrial Policy Simulator", page_icon="🏭", layout="wide")
st.markdown("""
<style>
html, body, [class*="css"] {font-family: Arial, sans-serif;}
.block-container {padding-top:1.2rem; max-width:1500px;}
.metric-card {background:rgba(100,130,160,.10); border:1px solid rgba(130,150,170,.25); padding:14px; border-radius:12px;}
.rtl {direction:rtl;text-align:right}
.small-note {font-size:0.85rem;opacity:.8}
</style>
""", unsafe_allow_html=True)

if "lang" not in st.session_state: st.session_state.lang="العربية"
lang = st.sidebar.radio("Language / اللغة", ["العربية","English"], horizontal=True,
                        index=0 if st.session_state.lang=="العربية" else 1)
st.session_state.lang=lang
ar = lang=="العربية"
T = {
"app": "منصة محاكاة السياسة الصناعية العراقية" if ar else "Iraq Industrial Policy Simulator",
"subtitle":"منصة تدريبية لتحليل الترابطات القطاعية واختبار سيناريوهات الإنتاج والاستثمار." if ar else "A training platform for sectoral linkages and production and investment scenarios.",
"dashboard":"لوحة المعلومات" if ar else "Dashboard",
"simulate":"محاكاة السيناريوهات" if ar else "Scenario simulation",
"compare":"مقارنة السيناريوهات" if ar else "Scenario comparison",
"sectors":"بيانات القطاعات" if ar else "Sector data",
"tools":"أدوات السياسة الجديدة" if ar else "New policy tools",
"method":"المنهجية والبيانات" if ar else "Methodology & data",
"sector":"القطاع المستهدف" if ar else "Target sector",
"type":"نوع السيناريو" if ar else "Scenario type",
"amount":"قيمة الصدمة (مليون دينار عراقي)" if ar else "Shock value (IQD million)",
"run":"احسب السيناريو" if ar else "Run scenario",
"production":"التغير في الإنتاج" if ar else "Change in output",
"va":"التغير في القيمة المضافة" if ar else "Change in value added",
"jobs":"فرص العمل المقدرة" if ar else "Estimated jobs",
"exports":"التغير في الصادرات" if ar else "Change in exports",
"imports":"التغير في الواردات الوسيطة" if ar else "Change in intermediate imports",
"initial":"الاستثمار الأولي" if ar else "Initial investment",
"induced":"الاستثمار التابع" if ar else "Induced investment",
"source":"مصدر الحسابات: ملف Excel المرجعي المرفق" if ar else "Calculation source: supplied reference Excel workbook"
}
@st.cache_data
def cached_model():
    return load_model()

try:
    model=cached_model()
except Exception as e:
    st.error(f"Could not load the reference workbook: {e}")
    st.stop()

st.title(T["app"])
st.caption(T["subtitle"])
st.sidebar.markdown("---")
page=st.sidebar.radio("القائمة" if ar else "Navigation",
    [T["dashboard"],T["simulate"],T["compare"],T["sectors"],T["tools"],T["method"]])

sector_labels=[f'{c} — {n}' for c,n in zip(model["codes"],model["names"])]
label_to_code=dict(zip(sector_labels,model["codes"]))
def fmt(x):
    return f"{x:,.1f}"
def run_case(code, typ, amount):
    return simulate(model,code,typ,float(amount))

if "cases" not in st.session_state: st.session_state.cases=[]
if "current_case" not in st.session_state: st.session_state.current_case=None

if page==T["dashboard"]:
    st.subheader(T["dashboard"])
    m1,m2,m3,m4=st.columns(4)
    m1.metric("القطاعات / Sectors","15")
    m2.metric("مصفوفة A","15 × 15")
    m3.metric("مصفوفة B","15 × 15")
    m4.metric("معكوس ليونتيف L","15 × 15")
    st.info(T["source"])
    st.markdown("### " + ("ابدأ من هنا" if ar else "Getting started"))
    steps=[
      "اختر نوع السيناريو والقطاع وقيمة الصدمة.",
      "شغّل الحساب واحفظ السيناريو للمقارنة.",
      "قارن الإنتاج والقيمة المضافة والعمالة والصادرات والواردات والاستثمار.",
      "استخدم أدوات السياسة الجديدة كتمارين تدريبية منفصلة، مع مراعاة حدود الربط الحالية."
    ] if ar else [
      "Select a scenario type, sector and shock value.",
      "Run the calculation and save the scenario for comparison.",
      "Compare output, value added, employment, exports, imports and investment.",
      "Use the new policy tools as separate training exercises, noting current integration limits."
    ]
    for i,s in enumerate(steps,1): st.markdown(f"**{i}.** {s}")
    st.markdown("### " + ("مؤشرات المضاعفات القطاعية" if ar else "Sector multiplier indicators"))
    mult=matrix_multipliers(model)
    fig=px.bar(mult,x="القطاع",y="مضاعف الإنتاج",title="مضاعف الإنتاج" if ar else "Output multiplier")
    fig.update_layout(xaxis_tickangle=-35)
    st.plotly_chart(fig,use_container_width=True)
    st.caption("البيانات والمعاملات كما هي في المصنف المرجعي؛ بعض المعاملات موسومة في المصنف بأنها معيارية/افتراضية." if ar else "Data and coefficients follow the reference workbook; some coefficients are identified there as benchmark/hypothetical.")

elif page==T["simulate"]:
    st.subheader(T["simulate"])
    c1,c2=st.columns(2)
    with c1:
        sector_label=st.selectbox(T["sector"],sector_labels,index=3)
        code=label_to_code[sector_label]
        typ=st.selectbox(T["type"],["زيادة الاستثمار","زيادة الإنتاج المباشر","زيادة الطلب النهائي"] if ar else ["Investment increase","Direct output increase","Final demand increase"])
    with c2:
        amount=st.number_input(T["amount"],min_value=0.0,value=100000.0,step=1000.0,format="%.1f")
    type_map={"Investment increase":"زيادة الاستثمار","Direct output increase":"زيادة الإنتاج المباشر","Final demand increase":"زيادة الطلب النهائي"}
    typ_ar=typ if ar else type_map[typ]
    st.caption(("وحدة جميع القيم المالية: مليون دينار عراقي بأسعار مرجعية 2024." if ar else "All financial values are IQD million at 2024 reference prices."))
    if st.button(T["run"],type="primary",use_container_width=True):
        try:
            df,totals,shock=run_case(code,typ_ar,amount)
            st.session_state.current_case={"name":f"{code} | {typ_ar} | {amount:,.0f}","sector":code,"type":typ_ar,"amount":amount,"df":df,"totals":totals}
        except Exception as e: st.error(str(e))
    case=st.session_state.current_case
    if case:
        st.caption(("النتائج المعروضة: " if ar else "Displayed scenario: ")+case["name"])
        t=case["totals"]
        st.markdown("### "+("النتائج الكلية" if ar else "Aggregate results"))
        a,b,c,d=st.columns(4)
        a.metric(T["production"],fmt(t["الإنتاج"]))
        b.metric(T["va"],fmt(t["القيمة المضافة"]))
        c.metric(T["jobs"],fmt(t["العمالة"]))
        d.metric(T["exports"],fmt(t["الصادرات"]))
        e,f,g,h=st.columns(4)
        e.metric(T["imports"],fmt(t["الواردات الوسيطة"]))
        f.metric(T["initial"],fmt(t["الاستثمار الأولي"]))
        g.metric(T["induced"],fmt(t["الاستثمار التابع"]))
        h.metric("إجمالي الاستثمار" if ar else "Total investment",fmt(t["إجمالي الاستثمار"]))
        st.markdown("### "+("توزيع الأثر حسب القطاع" if ar else "Sectoral impact"))
        plotdf=case["df"].sort_values("التغير في الإنتاج",ascending=False)
        fig=px.bar(plotdf,x="القطاع",y="التغير في الإنتاج",title="التغير في الإنتاج حسب القطاع")
        fig.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig,use_container_width=True)
        st.markdown("### "+("تفاصيل القطاعات" if ar else "Sector details"))
        display=case["df"].copy()
        if not ar: display=display.rename(columns={
          "رمز القطاع":"Code","القطاع":"Sector","صدمة الطلب النهائي":"Final demand shock","التغير في الإنتاج":"Output change",
          "التغير في القيمة المضافة":"Value-added change","التغير في الصادرات":"Export change","التغير في الواردات الوسيطة":"Intermediate import change",
          "التغير في العمالة":"Employment change","الاستثمار التابع للتوسع":"Induced investment","الإنتاج الأساسي":"Baseline output",
          "الإنتاج بعد الصدمة":"Output after shock","نسبة تغير الإنتاج":"Output change ratio","الاستثمار الأولي المسجل":"Initial investment recorded",
          "الطلب الاستثماري الموزع":"Distributed investment demand","إجمالي الاستثمار المطلوب":"Total investment required"})
        st.dataframe(display,use_container_width=True,hide_index=True)
        col1,col2=st.columns(2)
        with col1:
            if st.button("حفظ للمقارنة" if ar else "Save for comparison"):
                st.session_state.cases.append({"name":case["name"],"totals":case["totals"],"df":case["df"].copy()})
                st.success("تم حفظ السيناريو." if ar else "Scenario saved.")
        with col2:
            out=BytesIO()
            with pd.ExcelWriter(out,engine="openpyxl") as writer:
                case["df"].to_excel(writer,index=False,sheet_name="Scenario results")
                pd.DataFrame([case["totals"]]).to_excel(writer,index=False,sheet_name="Summary")
            st.download_button("تنزيل النتائج Excel" if ar else "Download results Excel",out.getvalue(),file_name="IIPS_scenario_results.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

elif page==T["compare"]:
    st.subheader(T["compare"])
    if not st.session_state.cases:
        st.info("شغّل سيناريو واحداً على الأقل ثم اضغط حفظ للمقارنة." if ar else "Run at least one scenario and click Save for comparison.")
    else:
        rows=[]
        for x in st.session_state.cases:
            r={"السيناريو":x["name"],**x["totals"]}
            rows.append(r)
        comp=pd.DataFrame(rows)
        st.dataframe(comp,use_container_width=True,hide_index=True)
        metric=st.selectbox("المؤشر للمقارنة" if ar else "Metric to compare",
             ["الإنتاج","القيمة المضافة","الصادرات","الواردات الوسيطة","العمالة","إجمالي الاستثمار"])
        fig=px.bar(comp,x="السيناريو",y=metric,title=f"مقارنة {metric}")
        fig.update_layout(xaxis_tickangle=-25)
        st.plotly_chart(fig,use_container_width=True)
        if st.button("مسح السيناريوهات المحفوظة" if ar else "Clear saved scenarios"):
            st.session_state.cases=[]
            st.rerun()

elif page==T["sectors"]:
    st.subheader(T["sectors"])
    df=pd.DataFrame({"الرمز":model["codes"],"القطاع":model["names"],"الإنتاج الأساسي (مليون د.ع)":model["baseline"],
                     "معامل القيمة المضافة":model["va"],"معامل الصادرات":model["export"],
                     "معامل الواردات الوسيطة":model["imports"],"وظائف/مليار د.ع إنتاج":model["jobs"],
                     "معامل الاستثمار":model["investment"]})
    st.dataframe(df,use_container_width=True,hide_index=True)
    st.markdown("### "+("معاملات المدخلات الوسيطة A" if ar else "Intermediate input coefficients A"))
    st.dataframe(pd.DataFrame(model["A"],index=model["names"],columns=model["names"]),use_container_width=True)
    st.markdown("### "+("مصفوفة توزيع الاستثمار B" if ar else "Investment allocation matrix B"))
    st.dataframe(pd.DataFrame(model["B"],index=model["names"],columns=model["names"]),use_container_width=True)
    st.markdown("### "+("معكوس ليونتيف L المحسوب من A" if ar else "Leontief inverse L calculated from A"))
    st.dataframe(pd.DataFrame(model["L"],index=model["names"],columns=model["names"]),use_container_width=True)

elif page==T["tools"]:
    st.subheader(T["tools"])
    st.warning("هذه الأدوات معروضة كتمارين تدريبية أولية. لا تُدمج نتائجها تلقائياً في حل ليونتيف الأساسي في هذه النسخة." if ar else "These are preliminary training exercises. Their outputs are not automatically integrated into the core Leontief solution in this version.")
    tabnames=["قيود الموارد والطاقة","الحوافز والدعم","إحلال الواردات والصادرات","المفاضلة بين المشروعات","المحاكاة الديناميكية"] if ar else ["Resource and energy constraints","Incentives and support","Import substitution and exports","Project prioritisation","Dynamic simulation"]
    tabs=st.tabs(tabnames)
    with tabs[0]:
        st.markdown("**اختبر توافر الموارد بصورة مستقلة**" if ar else "**Test resource availability independently**")
        power=st.slider("توافر الكهرباء %" if ar else "Electricity availability %",0,100,90)
        water=st.slider("توافر المياه %" if ar else "Water availability %",0,100,95)
        util=st.slider("استغلال الطاقة الإنتاجية %" if ar else "Capacity utilisation %",0,100,75)
        st.metric("معامل القيد المشترك" if ar else "Combined resource factor",f"{min(power,water)/100:.0%}")
        st.metric("استغلال الطاقة بعد القيد" if ar else "Effective utilisation after constraint",f"{util*min(power,water)/100:.1f}%")
    with tabs[1]:
        grant=st.number_input("قيمة الحافز الحكومي (مليون د.ع)" if ar else "Government incentive (IQD million)",0.0,1000000.0,10000.0,1000.0)
        leverage=st.number_input("الاستثمار الخاص المحفز لكل دينار دعم" if ar else "Private investment mobilised per support dinar",0.0,20.0,2.0,0.5)
        st.metric("الاستثمار الخاص المحفز" if ar else "Mobilised private investment",fmt(grant*leverage))
        st.metric("إجمالي التمويل المعبأ" if ar else "Total finance mobilised",fmt(grant*(1+leverage)))
    with tabs[2]:
        sub=st.slider("نسبة إحلال الواردات المستهدفة %" if ar else "Import substitution target %",0,100,10)
        export_share=st.slider("حصة الإنتاج الإضافي الموجهة للتصدير %" if ar else "Share of incremental output for exports %",0,100,15)
        st.write({"نسبة إحلال الواردات":f"{sub}%","حصة التصدير":f"{export_share}%"} if ar else {"Import substitution":f"{sub}%","Export allocation":f"{export_share}%"})
    with tabs[3]:
        st.write("يجب إدخال درجات المشروعات ومعاييرها وأوزانها من ورقة مفاضلة_المشروعات في ملف Excel المرجعي قبل اعتماد ترتيب نهائي." if ar else "Enter project scores, criteria and weights from the workbook's project-prioritisation sheet before using a final ranking.")
        try:
            wb2=openpyxl.load_workbook(DEFAULT_BOOK,data_only=True,read_only=True)
            ws=wb2["مفاضلة_المشروعات"]
            data=list(ws.iter_rows(min_row=1,max_row=min(ws.max_row,12),values_only=True))
            st.dataframe(pd.DataFrame(data),use_container_width=True,hide_index=True)
        except Exception: pass
    with tabs[4]:
        years=st.slider("أفق المحاكاة (سنوات)" if ar else "Simulation horizon (years)",1,10,5)
        inv=st.number_input("استثمار سنوي (مليون د.ع)" if ar else "Annual investment (IQD million)",0.0,1000000.0,10000.0,1000.0)
        dep=st.slider("معدل الإهلاك السنوي %" if ar else "Annual depreciation %",0,30,5)
        capital=0.0
        rows=[]
        for y in range(1,years+1):
            capital=capital*(1-dep/100)+inv
            rows.append({"السنة":2024+y,"رصيد رأس المال":capital})
        st.line_chart(pd.DataFrame(rows).set_index("السنة"))

elif page==T["method"]:
    st.subheader(T["method"])
    st.markdown(r"""
### معادلات النموذج الأساسي
**المعاملات الفنية للمدخلات الوسيطة**
\[
a_{ij}=Z_{ij}/X_j
\]
**معكوس ليونتيف**
\[
L=(I-A)^{-1}
\]
**التغير في الإنتاج**
\[
\Delta X=L\Delta F
\]
**القيمة المضافة والصادرات والواردات**
\[
\Delta VA_i=v_i\Delta X_i,\quad
\Delta EXP_i=x_i\Delta X_i,\quad
\Delta IM_i=m_i\Delta X_i
\]
**العمالة**
\[
\Delta EMP_i=\Delta X_i/1000 \times e_i
\]
**الاستثمار التابع للتوسع**
\[
\Delta I_i=k_i\Delta X_i
\]
""")
    st.markdown("### " + ("منطق السيناريوهات كما في Excel" if ar else "Scenario logic preserved from Excel"))
    st.markdown("""
- زيادة الاستثمار: توزيع قيمة الصدمة على موردي السلع الرأسمالية باستخدام عمود القطاع المستهدف من مصفوفة B، ثم حساب الإنتاج باستخدام L.
- زيادة الإنتاج المباشر: تحويل هدف زيادة الإنتاج في القطاع المختار إلى صدمة طلب نهائي باستخدام العنصر القطري المقابل من L.
- زيادة الطلب النهائي: وضع الصدمة كاملة في القطاع المختار، ثم تطبيق L.
""" if ar else """
- Investment increase: allocate the shock across capital-goods suppliers using the selected sector column of B, then calculate output using L.
- Direct output increase: convert the target output increase into a final-demand shock using the corresponding diagonal element of L.
- Final demand increase: place the full shock in the selected sector and apply L.
""")
    st.markdown("### " + ("مصادر البيانات وحدودها" if ar else "Data sources and limitations"))
    st.write("تم تحميل معاملات A وB، ومعاملات القيمة المضافة والصادرات والواردات والعمالة والاستثمار، والإنتاج الأساسي مباشرة من المصنف المرجعي. معكوس ليونتيف أعيد حسابه رياضياً من مصفوفة A لأن خلاياه في المصنف صيغ مرتبطة بورقة حساب داخلية ولا تتوافر لها قيم مخزنة عند القراءة البرمجية. بعض المعاملات في المصنف موصوفة بأنها معيارية أو افتراضية؛ يجب عدم وصف النتائج بأنها توقعات رسمية." if ar else "A and B, value-added/export/import/employment/investment coefficients, and baseline output are read directly from the reference workbook. The Leontief inverse is recomputed from A because its workbook cells are formulas linked to an internal calculation sheet without cached values. Some coefficients are labelled benchmark or hypothetical in the workbook; results should not be presented as official forecasts.")
    st.caption(T["source"])

st.sidebar.markdown("---")
st.sidebar.caption("IIPS prototype v0.1 | Excel-based calculation engine")
