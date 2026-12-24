# -*- coding: utf-8 -*-
import streamlit as st
import sqlite3, json, os, datetime, uuid
import pandas as pd
import plotly.express as px
from core import diagnose_topics, build_daily_plan, update_mastery, classify_error, generate_quiz
from ai_client import analyze_mistake, configured as ai_configured

st.set_page_config(page_title="智学罗盘", page_icon="🧭", layout="wide")
# 公开演示版：为每个浏览器会话分配独立数据库，避免访客之间共享学习记录。
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
if "demo_session_id" not in st.session_state:
    st.session_state["demo_session_id"] = uuid.uuid4().hex
DB = os.path.join(DATA_DIR, f"demo_{st.session_state['demo_session_id']}.db")

def conn():
    return sqlite3.connect(DB, check_same_thread=False)

def init_db():
    c=conn()
    c.execute("""CREATE TABLE IF NOT EXISTS topics(
      id INTEGER PRIMARY KEY, name TEXT UNIQUE, mastered REAL, error_frequency REAL,
      importance REAL, urgency REAL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS mistakes(
      id INTEGER PRIMARY KEY, question TEXT, student_answer TEXT, correct_answer TEXT,
      topic TEXT, reason TEXT, created_at TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS plans(
      id INTEGER PRIMARY KEY, topic TEXT, minutes INTEGER, priority REAL, plan_date TEXT,
      completed INTEGER DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS quiz_logs(
      id INTEGER PRIMARY KEY, topic TEXT, accuracy REAL, created_at TEXT)""")
    if c.execute("SELECT COUNT(*) FROM topics").fetchone()[0]==0:
        sample=[("逻辑门电路",92,10,80,20),("组合逻辑电路",81,25,85,40),
                ("触发器",64,55,90,65),("时序逻辑电路",43,70,95,80),("计数器",35,80,90,90)]
        c.executemany("INSERT INTO topics(name,mastered,error_frequency,importance,urgency) VALUES(?,?,?,?,?)",sample)
    c.commit(); c.close()

def load_topics():
    c=conn()
    df=pd.read_sql_query("SELECT * FROM topics",c); c.close()
    return df

def save_topic(name, mastered, error, importance, urgency):
    c=conn()
    c.execute("""INSERT INTO topics(name,mastered,error_frequency,importance,urgency)
    VALUES(?,?,?,?,?) ON CONFLICT(name) DO UPDATE SET mastered=excluded.mastered,
    error_frequency=excluded.error_frequency,importance=excluded.importance,urgency=excluded.urgency""",
    (name,mastered,error,importance,urgency))
    c.commit(); c.close()

init_db()
st.sidebar.title("🧭 智学罗盘")
st.sidebar.caption("AI个性化学习诊断与动态复习规划")
page=st.sidebar.radio("功能导航",["学习总览","学习诊断","错题分析","复习规划","智能测试","学习报告","项目说明"])
st.sidebar.divider()
st.sidebar.caption("当前模式：公开体验版 · 离线演示")
st.sidebar.info("每个浏览器会话的数据相互独立。演示数据不保证长期保存，请勿输入个人敏感信息。")
topics_df=load_topics()
topics=topics_df.to_dict("records")

if page=="学习总览":
    st.title("学习总览")
    st.write("把学习数据转化为可执行、可调整的复习行动。以下初始数据为演示样例，可自行修改。")
    ranked=diagnose_topics(topics)
    a,b,c,d=st.columns(4)
    avg=round(topics_df.mastered.mean(),1) if len(topics_df) else 0
    a.metric("综合掌握程度",f"{avg}%")
    b.metric("知识点数量",len(topics_df))
    c.metric("薄弱知识点",int((topics_df.mastered<60).sum()))
    db=conn(); pending=db.execute("SELECT COUNT(*) FROM plans WHERE completed=0").fetchone()[0]; db.close()
    d.metric("待完成任务",pending)
    left,right=st.columns([1.4,1])
    with left:
        st.subheader("知识点掌握程度")
        fig=px.bar(topics_df.sort_values("mastered"),x="mastered",y="name",orientation="h",
                   range_x=[0,100],labels={"mastered":"掌握程度(%)","name":"知识点"})
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("AI诊断摘要")
        weak=[x["name"] for x in ranked if x["mastered"]<60]
        if weak: st.warning("当前优先关注："+ "、".join(weak))
        else: st.success("当前知识点掌握情况较好，建议保持间隔复习。")
        st.info("建议先处理高优先级知识点，再进行专项测试。")
    st.subheader("知识点优先级")
    st.dataframe(pd.DataFrame(ranked)[["name","mastered","priority","level"]],use_container_width=True,hide_index=True)

elif page=="学习诊断":
    st.title("AI学习诊断")
    st.write("输入课程知识点的掌握度、错题频率、考试重要性与复习紧迫程度，系统计算复习优先级。")
    with st.form("topic_form"):
        name=st.text_input("知识点名称", "新知识点")
        x1,x2=st.columns(2)
        mastered=x1.slider("掌握程度(%)",0,100,50)
        error=x2.slider("错题频率(%)",0,100,50)
        importance=x1.slider("考试重要程度(%)",0,100,70)
        urgency=x2.slider("复习紧迫程度(%)",0,100,60)
        submitted=st.form_submit_button("保存并诊断")
    if submitted:
        save_topic(name,mastered,error,importance,urgency)
        score=0.4*(100-mastered)+0.25*error+0.2*importance+0.15*urgency
        st.success(f"已保存。复习优先级：{score:.1f}/100")
    st.subheader("诊断结果")
    st.dataframe(pd.DataFrame(diagnose_topics(load_topics().to_dict("records"))),use_container_width=True)

elif page=="错题分析":
    st.title("智能错题分析")
    with st.form("mistake_form"):
        q=st.text_area("错题题目")
        ans=st.text_input("你的答案")
        correct=st.text_input("参考正确答案")
        topic=st.text_input("所属知识点")
        submit=st.form_submit_button("分析并保存")
    if submit:
        reason=classify_error(q,ans,correct)
        c=conn(); c.execute("INSERT INTO mistakes(question,student_answer,correct_answer,topic,reason,created_at) VALUES(?,?,?,?,?,?)",
          (q,ans,correct,topic,reason,datetime.datetime.now().isoformat(timespec="seconds"))); c.commit(); c.close()
        st.success("错题已保存")
        st.info("初步错误类型："+reason)
        st.write("建议：先回顾对应知识点，再完成一道同类变式题。离线模式采用规则分析；接入大模型后可扩展为语义级错因解释。")
    c=conn(); mistakes=pd.read_sql_query("SELECT question,topic,reason,created_at FROM mistakes ORDER BY id DESC",c); c.close()
    st.subheader("历史错题")
    st.dataframe(mistakes,use_container_width=True,hide_index=True)

elif page=="复习规划":
    st.title("个性化复习规划")
    minutes=st.slider("每天可用于复习的时间(分钟)",30,240,90,step=10)
    if st.button("生成今日计划"):
        plan=build_daily_plan(load_topics().to_dict("records"),minutes)
        c=conn()
        today=str(datetime.date.today())
        c.execute("DELETE FROM plans WHERE plan_date=?",(today,))
        c.executemany("INSERT INTO plans(topic,minutes,priority,plan_date) VALUES(?,?,?,?)",
          [(x["topic"],x["minutes"],x["priority"],today) for x in plan])
        c.commit(); c.close()
        st.success("已根据知识点优先级生成计划")
    c=conn(); plan_df=pd.read_sql_query("SELECT id,topic,minutes,priority,completed FROM plans WHERE plan_date=?",(c),params=(str(datetime.date.today()),)); c.close()
    if not plan_df.empty:
        for _,r in plan_df.iterrows():
            done=st.checkbox(f'{r["topic"]} · {int(r["minutes"])}分钟 · 优先级{r["priority"]:.1f}',value=bool(r["completed"]),key=f'p{r["id"]}')
            c=conn(); c.execute("UPDATE plans SET completed=? WHERE id=?",(int(done),int(r["id"]))); c.commit(); c.close()
        st.progress(float(plan_df.completed.mean()))
    else: st.info("尚未生成今日计划。")

elif page=="智能测试":
    st.title("AI个性化测试")
    st.caption("离线演示题库用于验证答题流程；接入大模型后可按薄弱知识点扩展题库。")
    quiz=generate_quiz("学习方法",5)
    if "answers" not in st.session_state: st.session_state.answers={}
    with st.form("quiz"):
        for i,item in enumerate(quiz):
            st.markdown(f"**{i+1}. {item['q']}**")
            st.session_state.answers[i]=st.radio("选择答案",item["options"],key=f"q{i}",index=None)
        submitted=st.form_submit_button("提交并评分")
    if submitted:
        correct=0
        for i,item in enumerate(quiz):
            chosen=st.session_state.answers.get(i)
            idx=item["options"].index(chosen) if chosen in item["options"] else -1
            ok=idx==item["answer"]; correct+=int(ok)
            st.write(("✅ " if ok else "❌ ")+item["explain"])
        accuracy=round(correct/len(quiz)*100,1)
        st.metric("本次正确率",f"{accuracy}%")
        c=conn(); c.execute("INSERT INTO quiz_logs(topic,accuracy,created_at) VALUES(?,?,?)",
          ("综合测试",accuracy,datetime.datetime.now().isoformat(timespec="seconds"))); c.commit(); c.close()
        st.success("测试记录已保存。可在学习报告中查看。")

elif page=="学习报告":
    st.title("学习数据报告")
    c=conn()
    logs=pd.read_sql_query("SELECT accuracy,created_at FROM quiz_logs ORDER BY id",c)
    mistakes=pd.read_sql_query("SELECT topic,reason FROM mistakes",c)
    c.close()
    if not logs.empty:
        logs["测试序次"]=range(1,len(logs)+1)
        st.plotly_chart(px.line(logs,x="测试序次",y="accuracy",markers=True,range_y=[0,100],
                                labels={"accuracy":"正确率(%)"}),use_container_width=True)
    else: st.info("完成智能测试后，这里会显示成绩变化。")
    if not mistakes.empty:
        st.subheader("错因分布")
        st.plotly_chart(px.histogram(mistakes,x="reason"),use_container_width=True)
    st.subheader("导出知识点数据")
    st.download_button("下载知识点CSV",load_topics().to_csv(index=False).encode("utf-8-sig"),
                       file_name="knowledge_topics.csv",mime="text/csv")

else:
    st.title("项目说明")
    st.markdown("""
### 项目定位
智学罗盘面向大学生自主学习与考前复习场景，提供学习诊断、错题归类、复习计划、智能测试、反馈调整和数据可视化。

### 技术路线
Python负责业务逻辑，Streamlit负责交互界面，SQLite负责本地持久化，Pandas负责数据处理，Plotly负责图表展示。核心优先级算法可独立运行与测试。

### 使用边界
当前交付版本提供可运行的离线演示流程。规则式错因分析与内置题库用于验证系统流程，不应冒充大模型语义分析结果。在线大模型接入属于可扩展功能，需配置真实API密钥并对生成内容进行校验。

### 数据说明
首次运行自动创建演示知识点。用户可以修改数据。请勿输入身份证号、密码等敏感信息。
""")
