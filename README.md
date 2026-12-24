# 智学罗盘｜公开体验版

大学生个性化学习诊断与动态复习规划系统。使用 Streamlit 构建，提供学习总览、学习诊断、错题分析、复习规划、智能测试和学习报告。

## 在线演示版说明

- 本仓库用于公开课程演示，不提供账号注册或跨设备同步。
- 每个 Streamlit 浏览器会话使用独立的 SQLite 数据文件，避免不同访客直接读写同一份学习记录。
- 数据仅用于体验；Streamlit Community Cloud 重启、重新部署或会话结束后，本地演示数据不保证保留。
- 请勿输入姓名、学号、密码、联系方式等个人敏感信息。
- 当前错因分析使用离线规则，内置题库为演示题库。虽然项目包含可选的大语言模型接入文件，但当前页面没有调用在线大模型，不应将其描述为已启用的大模型分析。

## 文件结构

```text
zhixue-luopan/
├── app.py
├── core.py
├── ai_client.py
├── requirements.txt
└── README.md
```

## 本地运行

```bash
python -m venv .venv
```

Windows PowerShell：

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

macOS / Linux：

```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## 部署到 Streamlit Community Cloud

1. 将以上文件放入 GitHub 仓库根目录。
2. 打开 https://share.streamlit.io/ 并使用 GitHub 登录。
3. 选择 **Create app**，指定仓库、分支 `main` 和入口文件 `app.py`。
4. 点击 **Deploy**。部署完成后即可分享 `*.streamlit.app` 网址。

## 技术说明

- Streamlit：交互界面与网页应用
- SQLite：会话级演示数据存储
- Pandas：数据处理
- Plotly：图表展示
- 核心复习优先级算法：`core.py`
