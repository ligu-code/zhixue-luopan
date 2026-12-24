# -*- coding: utf-8 -*-
"""可选的大语言模型接入层。兼容OpenAI Chat Completions风格接口。"""
import os, json, urllib.request

def configured():
    return bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_BASE_URL") and os.getenv("OPENAI_MODEL"))

def analyze_mistake(question, student_answer, correct_answer, topic=""):
    if not configured():
        return None
    prompt = f"""你是大学课程学习助教。请分析以下错题，并用简体中文回答。
课程知识点：{topic}
题目：{question}
学生答案：{student_answer}
参考答案：{correct_answer}
请给出：错误类型、原因分析、正确思路、下一步复习建议。
如果信息不足，请明确说明，不要编造。"""
    base=os.getenv("OPENAI_BASE_URL").rstrip("/")
    url=base if base.endswith("/chat/completions") else base+"/chat/completions"
    payload={"model":os.getenv("OPENAI_MODEL"),"messages":[{"role":"user","content":prompt}],"temperature":0.2}
    req=urllib.request.Request(url,data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type":"application/json","Authorization":"Bearer "+os.getenv("OPENAI_API_KEY")},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=30) as resp:
            data=json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
    except Exception as exc:
        return f"在线模型调用失败，已保留离线分析结果。错误信息：{exc}"
