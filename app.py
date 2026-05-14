import sys
import os
import gradio as gr

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent"))
from agent_loop import run_agent

SAMPLES = [
    "RC-135U activity in East China Sea ADIZ June 2024",
    "unidentified aircraft near Taiwan Strait",
    "US Navy destroyer South China Sea patrol 2024",
]


def analyze(query):
    if not query.strip():
        return "请输入查询词", ""
    try:
        result = run_agent(query.strip())

        status          = result.get("status", "unknown")
        confidence      = result.get("confidence", 0)
        conclusion      = result.get("conclusion", "")
        evidence_str    = result.get("evidence_strength", "")
        confidence_why  = result.get("confidence_why", "")
        uncertainty     = result.get("uncertainty_source", "none")
        action          = result.get("action", "")
        missing         = result.get("missing_info", [])

        icon = "🟢" if status == "confident" else "🟡"
        status_md = (
            f"**{icon} {status.upper()}**　置信度：{confidence:.0%}　证据强度：**{evidence_str}**\n\n"
            f"**结论：** {conclusion}\n\n"
            f"**建议行动：** {action}"
        )

        lines = [f"**置信度推导：** {confidence_why}"]
        if uncertainty and uncertainty != "none":
            lines.append(f"\n**不确定性来源：** {uncertainty}")
        if missing:
            lines.append("\n**缺失信息：**")
            lines += [f"- {m}" for m in missing]
        detail_md = "\n".join(lines)

        return status_md, detail_md

    except Exception as e:
        return f"❌ 运行出错：{e}", ""


with gr.Blocks(title="OSINT Agent", theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        "# 🔍 OSINT 信息采集与分析 Agent\n"
        "输入情报查询词，自动执行：**DuckDuckGo 搜索 → 实体提取 → 历史基线比对 → 置信度评估**。\n"
        "_无需 API Key，完全开源工具链。_"
    )
    with gr.Row():
        with gr.Column(scale=1):
            query = gr.Textbox(
                label="查询词",
                placeholder="e.g. RC-135U activity East China Sea ADIZ 2024",
                lines=3,
            )
            btn = gr.Button("开始分析", variant="primary", size="lg")
            gr.Examples(SAMPLES, inputs=query, label="示例查询")
        with gr.Column(scale=1):
            status_out = gr.Markdown(label="分析结论")
            detail_out = gr.Markdown(label="证据与推导")

    btn.click(analyze, inputs=query, outputs=[status_out, detail_out])

demo.launch()
