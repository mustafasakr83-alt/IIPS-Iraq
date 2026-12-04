import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from io import BytesIO
from engine import load_model, simulate_policy, matrix_multipliers

st.set_page_config(page_title="IIPS | Iraq Industrial Policy Simulator",page_icon="🏭",layout="wide")

if "lang" not in st.session_state: st.session_state.lang="العربية"
lang=st.sidebar.radio("Language / اللغة",["العربية","English"],horizontal=True,
                      index=0 if st.session_state.lang=="العربية" else 1)
st.session_state.lang=lang
ar=lang=="العربية"
# RTL/LTR layout is applied to the full app, sidebar, widgets and dataframe containers.
direction="rtl" if ar else "ltr"
st.markdown(f"""
<style>
html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"],
[data-testid="stHeader"], .stApp {{direction:{direction};}}
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
[data-testid="stMetric"], [data-testid="stDataFrame"], [data-testid="stTable"],
[data-testid="stAlert"], .stSelectbox, .stRadio, .stSlider, .stNumberInput {{direction:{direction}; text-align:{'right' if ar else 'left'};}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{text-align:{'right' if ar else 'left'};}}
.block-container {{padding-top:1.2rem;max-width:1550px;}}
.small-note {{font-size:.85rem;opacity:.8;}}
</style>
""",unsafe_allow_html=True)

T={
"app":"منصة محاكاة السياسة الصناعية العراقية" if ar else "Iraq Industrial Policy Simulator",
"subtitle":"منصة تدريبية لتحليل الترابطات القطاعية واختبار أثر أدوات السياسة الصناعية." if ar else "A training platform for sectoral linkages and industrial policy simulation.",
"dashboard":"لوحة المعلومات" if ar else "Dashboard","simulate":"بناء السيناريو" if ar else "Build a scenario",
"compare":"مقارنة السيناريوهات" if ar else "Scenario comparison","sectors":"القطاعات والمصفوفات" if ar else "Sectors & matrices",
"method":"المنهجية والبيانات" if ar else "Methodology & data","sector":"القطاع المستهدف" if ar else "Target sector",
"shock":"نوع الصدمة" if ar else "Shock type","amount":"قيمة الصدمة (مليون دينار عراقي)" if ar else "Shock (IQD million)",
"run":"تشغيل السيناريو" if ar else "Run scenario","save":"حفظ للمقارنة" if ar else "Save for comparison",
"source":"الحسابات الأساسية مستمدة من مصنف Excel المرجعي." if ar else "Core calculations are sourced from the reference Excel workbook."
}
@st.cache_data
def get_model(): return load_model()
try: model=get_model()
except Exception as e:
    st.error(f"Model loading failed: {e}"); st.stop()

if "saved_cases" not in st.session_state: st.session_state.saved_cases=[]
if "last_case" not in st.session_state: st.session_state.last_case=None
pages=[T["dashboard"],T["simulate"],T["compare"],T["sectors"],T["method"]]
page=st.sidebar.radio("القائمة" if ar else "Navigation",pages)
sector_labels=[f'{c} — {n}' for c,n in zip(model["codes"],model["names"])]
label_code=dict(zip(sector_labels,model["codes"]))
fmt=lambda x:f"{x:,.1f}"

def translate_df(df):
    if ar:return df
    return df.rename(columns={
      "رمز القطاع":"Code","القطاع":"Sector","صدمة الطلب النهائي":"Final-demand shock","التغير في الإنتاج":"Output change",
      "الإنتاج غير المقيد":"Unconstrained output change","الإنتاج المقيد":"Constrained output change",
      "التغير في القيمة المضافة":"Value-added change","التغير في الصادرات":"Export change",
      "التغير في الواردات الوسيطة":"Intermediate import change","التغير في العمالة":"Employment change",
      "الاستثمار التابع للتوسع":"Induced investment","الإنتاج الأساسي":"Baseline output",
      "الإنتاج بعد الصدمة":"Output after shock","الاستثمار الأولي المسجل":"Initial investment",
      "الطلب الاستثماري الموزع":"Distributed investment demand","إجمالي الاستثمار المطلوب":"Total investment required"})

st.title(T["app"])
st.caption(T["subtitle"])

if page==T["dashboard"]:
    st.subheader(T["dashboard"])
    c=st.columns(4)
    for col,val,label in zip(c,["15","15 × 15","15 × 15","15 × 15"],
        (["القطاعات","مصفوفة A","مصفوفة B","معكوس ليونتيف L"] if ar else ["Sectors","Matrix A","Matrix B","Leontief inverse L"])):
        col.metric(label,val)
    st.info(T["source"])
    st.markdown("### "+("ما الذي يمكن اختباره؟" if ar else "What can be tested?"))
    st.markdown(("- إنشاء مشروع صناعي جديد أو تحديث مشروع قائم.\n- توافر الكهرباء والوقود/الغاز والمياه والمدخلات الأخرى.\n- سقف الاستثمار الحكومي ونسبة مساهمة الحكومة والقطاع الخاص.\n- تغير سعر الصرف وانتقال أثره إلى الواردات والصادرات.\n- مقارنة النتائج المقيدة وغير المقيدة وحفظ السيناريوهات." if ar else
    "- New industrial projects or upgrading existing facilities.\n- Electricity, fuel/gas, water and other input availability.\n- Government investment ceiling and public/private financing shares.\n- Exchange-rate changes and their simplified pass-through to imports and exports.\n- Compare constrained and unconstrained results and save scenarios."))
    mult=matrix_multipliers(model)
    fig=px.bar(mult,x="القطاع",y="مضاعف الإنتاج",title="مضاعف الإنتاج القطاعي" if ar else "Sector output multipliers")
    fig.update_layout(xaxis_tickangle=-35)
    st.plotly_chart(fig,use_container_width=True)
    st.caption("بعض معاملات المصنف استرشادية أو افتراضية؛ النتائج تدريبية وليست توقعات رسمية." if ar else "Some workbook coefficients are indicative or hypothetical; results are for training, not official forecasts.")

elif page==T["simulate"]:
    st.subheader(T["simulate"])
    with st.form("scenario_form"):
        left,right=st.columns(2)
        with left:
            selected=st.selectbox(T["sector"],sector_labels,index=3)
            code=label_code[selected]
            shock_type=st.selectbox(T["shock"],(["زيادة الاستثمار","زيادة الإنتاج المباشر","زيادة الطلب النهائي"] if ar else
                ["Investment increase","Direct output increase","Final demand increase"]))
            amount=st.number_input(T["amount"],min_value=0.0,value=100000.0,step=1000.0)
            project=st.radio("طبيعة المشروع" if ar else "Project type",
                ["مشروع جديد","تحديث مشروع قائم"] if ar else ["New project","Upgrade existing project"],horizontal=True)
        with right:
            st.markdown("**"+("قيود التمويل والملكية" if ar else "Financing and ownership constraints")+"**")
            gov_share=st.slider("حصة الحكومة من التمويل %" if ar else "Government financing share %",0,100,100)
            use_cap=st.checkbox("تفعيل سقف للاستثمار الحكومي" if ar else "Apply a government investment ceiling",value=False)
            gov_cap=st.number_input("سقف الاستثمار الحكومي (مليون د.ع)" if ar else "Government investment cap (IQD million)",min_value=0.0,value=50000.0,step=5000.0,disabled=not use_cap)
            st.markdown("**"+("قيود توافر المدخلات والموارد" if ar else "Input and resource availability constraints")+"**")
            electricity=st.slider("توافر الكهرباء %" if ar else "Electricity availability %",0,100,100)
            fuel=st.slider("توافر الوقود/الغاز %" if ar else "Fuel/gas availability %",0,100,100)
            water=st.slider("توافر المياه %" if ar else "Water availability %",0,100,100)
            other=st.slider("توافر المدخلات الأخرى %" if ar else "Other intermediate inputs availability %",0,100,100)
        with st.expander("قيود الاقتصاد الكلي وسعر الصرف" if ar else "Macroeconomic constraints and exchange rate",expanded=True):
            fx=st.slider("انخفاض قيمة الدينار مقابل العملة الأجنبية %" if ar else "IQD depreciation against foreign currency %",0,50,0)
            p1,p2=st.columns(2)
            with p1: pass_import=st.slider("انتقال تغير الصرف إلى تكلفة الواردات %" if ar else "FX pass-through to import costs %",0,100,50)/100
            with p2: export_elast=st.slider("استجابة الصادرات لتغير الصرف %" if ar else "Export response to FX change %",0,100,20)/100
        submitted=st.form_submit_button(T["run"],type="primary",use_container_width=True)
    if submitted:
        if not ar:
            shock_type={"Investment increase":"زيادة الاستثمار","Direct output increase":"زيادة الإنتاج المباشر","Final demand increase":"زيادة الطلب النهائي"}[shock_type]
            project={"New project":"مشروع جديد","Upgrade existing project":"تحديث مشروع قائم"}[project]
        try:
            args=dict(project_type=project,government_share=gov_share,government_cap=(gov_cap if use_cap else None),
                electricity=electricity,fuel=fuel,water=water,other_inputs=other,fx_depreciation=fx,
                import_pass_through=pass_import,export_elasticity=export_elast)
            df,totals,shock,controls=simulate_policy(model,code,shock_type,amount,**args)
            st.session_state.last_case={"name":f"{code} | {shock_type} | {project} | {amount:,.0f}","df":df,"totals":totals,"controls":controls,
                "sector":code,"type":shock_type,"amount":amount}
        except Exception as e: st.error(str(e))
    case=st.session_state.last_case
    if case:
        t=case["totals"]
        st.markdown("### "+("نتائج السيناريو بعد تطبيق القيود" if ar else "Scenario results after constraints"))
        a,b,c,d=st.columns(4)
        a.metric("التغير في الإنتاج" if ar else "Output change",fmt(t["الإنتاج"]),delta=f"{fmt(t['الإنتاج']-t['الإنتاج غير المقيد'])} مقابل غير المقيد" if ar else f"{fmt(t['الإنتاج']-t['الإنتاج غير المقيد'])} vs unconstrained")
        b.metric("القيمة المضافة" if ar else "Value added",fmt(t["القيمة المضافة"]))
        c.metric("العمالة المقدرة" if ar else "Estimated employment",fmt(t["العمالة"]))
        d.metric("الصادرات" if ar else "Exports",fmt(t["الصادرات"]))
        e,f,g,h=st.columns(4)
        e.metric("الواردات الوسيطة" if ar else "Intermediate imports",fmt(t["الواردات الوسيطة"]))
        f.metric("الاستثمار الأولي المنفذ" if ar else "Effective initial investment",fmt(t["الاستثمار الأولي"]))
        g.metric("الاستثمار التابع" if ar else "Induced investment",fmt(t["الاستثمار التابع"]))
        h.metric("إجمالي الاستثمار" if ar else "Total investment",fmt(t["إجمالي الاستثمار"]))
        if t["الصدمة المنفذة"]<t["الصدمة المطلوبة"]:
            st.warning((f"تم تخفيض الاستثمار من {fmt(t['الصدمة المطلوبة'])} إلى {fmt(t['الصدمة المنفذة'])} مليون د.ع بسبب سقف التمويل الحكومي." if ar else
                f"Investment was capped from {fmt(t['الصدمة المطلوبة'])} to {fmt(t['الصدمة المنفذة'])} IQD million due to the government ceiling."))
        st.markdown("### "+("أثر قيود الموارد" if ar else "Resource constraint impact"))
        st.write((f"معامل توافر الموارد المشترك: {t['معامل توافر الموارد']:.0%}. الإنتاج غير المقيد: {fmt(t['الإنتاج غير المقيد'])} مليون د.ع، والإنتاج بعد القيود: {fmt(t['الإنتاج'])} مليون د.ع." if ar else
            f"Combined resource availability factor: {t['معامل توافر الموارد']:.0%}. Unconstrained output: {fmt(t['الإنتاج غير المقيد'])} IQD million; constrained output: {fmt(t['الإنتاج'])} IQD million."))
        st.markdown("### "+("مقارنة الإنتاج غير المقيد والمقيد حسب القطاع" if ar else "Unconstrained vs constrained output by sector"))
        chart=case["df"][["القطاع","الإنتاج غير المقيد","الإنتاج المقيد"]].melt(id_vars="القطاع",var_name="الحالة",value_name="الإنتاج")
        fig=px.bar(chart,x="القطاع",y="الإنتاج",color="الحالة",barmode="group")
        fig.update_layout(xaxis_tickangle=-35)
        st.plotly_chart(fig,use_container_width=True)
        st.markdown("### "+("النتائج التفصيلية حسب القطاع" if ar else "Detailed sector results"))
        st.dataframe(translate_df(case["df"]),use_container_width=True,hide_index=True)
        st.markdown("### "+("الافتراضات المستخدمة" if ar else "Applied assumptions"))
        st.json(case["controls"])
        b1,b2=st.columns(2)
        with b1:
            if st.button(T["save"],use_container_width=True):
                st.session_state.saved_cases.append({"name":case["name"],"totals":case["totals"],"controls":case["controls"]})
                st.success("تم حفظ السيناريو للمقارنة." if ar else "Scenario saved for comparison.")
        with b2:
            output=BytesIO()
            with pd.ExcelWriter(output,engine="openpyxl") as writer:
                case["df"].to_excel(writer,index=False,sheet_name="Sector results")
                pd.DataFrame([case["totals"]]).to_excel(writer,index=False,sheet_name="Summary")
                pd.DataFrame([case["controls"]]).to_excel(writer,index=False,sheet_name="Assumptions")
            st.download_button("تنزيل النتائج Excel" if ar else "Download Excel results",output.getvalue(),
                file_name="IIPS_policy_scenario.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)

elif page==T["compare"]:
    st.subheader(T["compare"])
    if not st.session_state.saved_cases: st.info("شغّل السيناريو واحفظه أولاً." if ar else "Run and save scenarios first.")
    else:
        rows=[{"السيناريو":x["name"],**x["totals"]} for x in st.session_state.saved_cases]
        comp=pd.DataFrame(rows)
        st.dataframe(comp,use_container_width=True,hide_index=True)
        metric=st.selectbox("المؤشر" if ar else "Indicator",["الإنتاج","القيمة المضافة","الصادرات","الواردات الوسيطة","العمالة","إجمالي الاستثمار"] if ar else
            ["Output","Value added","Exports","Intermediate imports","Employment","Total investment"])
        if not ar: metric={"Output":"الإنتاج","Value added":"القيمة المضافة","Exports":"الصادرات","Intermediate imports":"الواردات الوسيطة","Employment":"العمالة","Total investment":"إجمالي الاستثمار"}[metric]
        fig=px.bar(comp,x="السيناريو",y=metric,title=metric); fig.update_layout(xaxis_tickangle=-25)
        st.plotly_chart(fig,use_container_width=True)
        if st.button("مسح المقارنات" if ar else "Clear comparisons"): st.session_state.saved_cases=[]; st.rerun()

elif page==T["sectors"]:
    st.subheader(T["sectors"])
    data=pd.DataFrame({"رمز القطاع":model["codes"],"القطاع":model["names"],"الإنتاج الأساسي (مليون د.ع)":model["baseline"],
        "معامل القيمة المضافة":model["va"],"معامل الصادرات":model["export"],"معامل الواردات":model["imports"],
        "العمالة":model["jobs"],"معامل الاستثمار":model["investment"]})
    st.dataframe(translate_df(data),use_container_width=True,hide_index=True)
    for title,matrix in [("مصفوفة المدخلات الوسيطة A",model["A"]),("مصفوفة توزيع الاستثمار B",model["B"]),("معكوس ليونتيف L",model["L"])]:
        st.markdown("### "+(title if ar else {"مصفوفة المدخلات الوسيطة A":"Intermediate input matrix A","مصفوفة توزيع الاستثمار B":"Investment allocation matrix B","معكوس ليونتيف L":"Leontief inverse L"}[title]))
        st.dataframe(pd.DataFrame(matrix,index=model["names"],columns=model["names"]),use_container_width=True)

elif page==T["method"]:
    st.subheader(T["method"])
    st.markdown(r"""
### المعادلات الأساسية | Core equations
\[
a_{ij}=Z_{ij}/X_j,\qquad L=(I-A)^{-1},\qquad \Delta X=L\Delta F
\]
\[
\Delta VA_i=v_i\Delta X_i,\quad \Delta EMP_i=e_i\Delta X_i/1000
\]
\[
\Delta EXP_i=x_i\Delta X_i,\quad \Delta IM_i=m_i\Delta X_i,\quad \Delta I_i=k_i\Delta X_i
\]
""")
    st.markdown("### "+("كيفية ربط أدوات السياسة بالمصفوفة" if ar else "How policy instruments link to the matrix"))
    st.markdown(("- **نوع المشروع:** المشروع الجديد يستخدم عمود B الأصلي. تحديث المشروع القائم يعيد توجيه 20% من حصة الإنشاءات افتراضياً إلى الهندسية والكهربائية والخدمات/الصيانة. هذا افتراض تدريبي قابل للتعديل وليس تقديراً عراقياً مرصوداً.\n- **قيود الموارد:** يحدد توافر الكهرباء والوقود والمياه والمدخلات الأخرى سقفاً للإنتاج الإضافي. يعاد توزيع الإنتاج الممكن عبر علاقة الطلب الوسيط `x = min(capacity, F + A x)` حتى الاستقرار.\n- **سقف الاستثمار الحكومي:** إذا تجاوز التمويل الحكومي المطلوب السقف، يخفض حجم الصدمة الاستثمارية المنفذة.\n- **سعر الصرف:** يغير معاملات الواردات والصادرات وفق مرونات تمرير واستجابة يحددها المستخدم. هذا تحليل حساسية مبسط وليس نموذج توازن عام أو نموذج تسعير كامل." if ar else
    "- **Project type:** New projects use the original B column. Upgrading an existing facility shifts an assumed 20% of construction allocation toward engineering, electrical equipment and maintenance/services. This is a training assumption, not an observed Iraqi estimate.\n- **Resource constraints:** Electricity, fuel, water and other input availability set a ceiling on incremental output. Feasible output is iterated using `x = min(capacity, F + A x)` until convergence.\n- **Government investment ceiling:** If required public financing exceeds the ceiling, the implemented investment shock is reduced.\n- **Exchange rate:** Import and export coefficients are adjusted using user-selected pass-through and export response elasticities. This is a simplified sensitivity analysis, not a full equilibrium or pricing model."))
    st.markdown("### "+("مصادر البيانات وحدودها" if ar else "Data sources and limitations"))
    st.write(("تم تحميل A وB ومعاملات القيمة المضافة والصادرات والواردات والعمالة والاستثمار والإنتاج الأساسي من ملف Excel المرجعي. أعيد حساب L من A مباشرة. بعض المعاملات افتراضية أو استرشادية. جميع تعديلات سعر الصرف ونسب إعادة توجيه الاستثمار وقيود الموارد هي افتراضات تدريبية قابلة للتغيير." if ar else
    "A, B, sector coefficients and baseline output are loaded from the reference Excel workbook. L is recalculated from A. Some coefficients are indicative or hypothetical. FX pass-through, investment reallocation and resource availability controls are transparent training assumptions."))

st.sidebar.markdown("---")
st.sidebar.caption("IIPS v0.3 | Excel-based IO engine" if not ar else "IIPS الإصدار 0.3 | محرك حسابات مستند إلى Excel")
