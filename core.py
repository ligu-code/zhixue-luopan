# -*- coding: utf-8 -*-
"""智学罗盘核心逻辑：可脱离 Streamlit 单独测试。"""
from dataclasses import dataclass
from typing import List, Dict
import random

def priority_score(mastered: float, error_frequency: float, importance: float, urgency: float) -> float:
    """四项输入均为 0~100；掌握程度越高，复习优先级越低。"""
    vals = [mastered, error_frequency, importance, urgency]
    if any(v < 0 or v > 100 for v in vals):
        raise ValueError("输入必须在 0~100 范围内")
    score = 0.40 * (100 - mastered) + 0.25 * error_frequency + 0.20 * importance + 0.15 * urgency
    return round(score, 1)

def classify_priority(score: float) -> str:
    if score >= 70: return "高优先级"
    if score >= 40: return "中优先级"
    return "低优先级"

def diagnose_topics(topics: List[Dict]) -> List[Dict]:
    """为知识点计算优先级并按高到低排序。"""
    out = []
    for t in topics:
        score = priority_score(t["mastered"], t["error_frequency"], t["importance"], t["urgency"])
        item = dict(t)
        item["priority"] = score
        item["level"] = classify_priority(score)
        out.append(item)
    return sorted(out, key=lambda x: x["priority"], reverse=True)

def build_daily_plan(topics: List[Dict], available_minutes: int = 90) -> List[Dict]:
    """依据优先级分配时间；至少保证每个入选知识点有 10 分钟。"""
    if available_minutes < 10:
        raise ValueError("每日学习时间至少为10分钟")
    ranked = diagnose_topics(topics)
    if not ranked: return []
    # 只选优先级最高的知识点，避免任务碎片化
    selected = ranked[:min(4, len(ranked), max(1, available_minutes // 10))]
    weights = [max(1.0, x["priority"]) for x in selected]
    total = sum(weights)
    raw = [available_minutes*w/total for w in weights]
    mins = [max(10, int(x//5)*5) for x in raw]
    # 控制总时长：从最低优先级任务回收超额时间
    while sum(mins) > available_minutes:
        idx = min(range(len(mins)), key=lambda i: selected[i]["priority"])
        if mins[idx] > 10: mins[idx] -= 5
        else: break
    return [{"topic": t["name"], "minutes": mins[i], "priority": t["priority"],
             "reason": f"掌握度{t['mastered']}%，错题频率{t['error_frequency']}%"}
            for i,t in enumerate(selected)]

def update_mastery(old_mastery: float, quiz_accuracy: float, completion_rate: float) -> float:
    """测试成绩与任务完成率共同影响掌握度，使用平滑更新避免剧烈波动。"""
    if any(v < 0 or v > 100 for v in [old_mastery, quiz_accuracy, completion_rate]):
        raise ValueError("输入必须在0~100范围内")
    observed = 0.8 * quiz_accuracy + 0.2 * completion_rate
    return round(0.65 * old_mastery + 0.35 * observed, 1)

def classify_error(question: str, student_answer: str, correct_answer: str) -> str:
    """离线演示规则；在线模式可由大模型进一步分析。"""
    a = (student_answer or "").strip().lower()
    c = (correct_answer or "").strip().lower()
    if not a: return "未作答/知识点遗忘"
    if a == c: return "答案正确，无需归类"
    cues = {
        "概念混淆": ["定义", "概念", "区别", "原理"],
        "公式或步骤错误": ["公式", "计算", "步骤", "推导"],
        "审题不清": ["条件", "题意", "单位", "范围"],
    }
    q = question.lower()
    for label, words in cues.items():
        if any(w in q for w in words): return label
    return "知识理解或应用错误"

def generate_quiz(topic: str, count: int = 5) -> List[Dict]:
    """离线演示题库。正式使用时可接入大模型生成并人工校验。"""
    bank = [
        {"q":"学习诊断系统中，掌握度较低通常意味着什么？","options":["应增加针对性复习","应删除该知识点","无需再测试","直接提高总分"],"answer":0,"explain":"低掌握度意味着需要更多针对性学习与练习。"},
        {"q":"复习优先级算法中，掌握程度越高，其他条件不变时优先级应如何变化？","options":["升高","降低","不变","随机变化"],"answer":1,"explain":"算法使用(100-掌握程度)，掌握程度越高，优先级越低。"},
        {"q":"动态复习规划的主要依据是什么？","options":["固定日期","测试反馈与任务完成情况","随机安排","只看课程名称"],"answer":1,"explain":"动态规划应结合新的测试表现与完成情况。"},
        {"q":"SQLite在本项目中的主要作用是什么？","options":["训练大模型","存储学习记录","绘制图表","生成图片"],"answer":1,"explain":"SQLite用于持久化保存知识点、错题和学习记录。"},
        {"q":"大语言模型输出的题目答案应如何处理？","options":["直接视为绝对正确","无需检查","进行规则或人工校验","不保存题目"],"answer":2,"explain":"模型可能产生错误，题目与答案需要校验。"}
    ]
    return bank[:max(1,min(count,len(bank)))]
