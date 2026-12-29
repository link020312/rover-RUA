# rover-RUA

面向移动机器人的具身智能研究。采用 Robot-Use Agent（RUA）架构，让智能体理解任务、选择工具、检查执行结果，并在条件变化时重新决策。

## 当前进度

| 项目 | 状态 |
| --- | --- |
| 技术路线 | 首阶段采用 RUA，优先验证工具调用与反馈闭环 |
| 首个任务 | 已定义目标搜索、位置记录与返回起点的验收条件 |
| 智能体接口 | 已拟定观测、记忆、决策和执行反馈契约 |
| 模型推理 | 已接入本地 Qwen3-VL-4B-Instruct Q4_K_M，完成合成图和工具调用初测 |
| 运行与验证 | v0.1 已跑通离线规则策略，尚未接入实车或完成模型评测 |

## 运行 v0.1

在仓库根目录使用 Python 3.10+ 和 PowerShell，运行和测试均仅需标准库。

```powershell
$env:PYTHONPATH = "src"
python -m rua
python -m rua --scenario blocked
python -m unittest discover -s tests -v
```

场景包括 normal、not_found、blocked、stale、lost、stop_timeout、return_failed。
输出 JSON 包含运行编号、最终状态、到达标志、目标记录和逐步请求回执。默认写入 rua.sqlite3，每次运行独立。使用 `--db ":memory:"` 可临时运行。

## v0.2 本地模型实验

在上述 PowerShell 环境中启动本机 Ollama，并运行以下命令。

```powershell
ollama pull qwen3-vl:4b-instruct-q4_K_M
python tools/probe_ollama.py
python tools/probe_ollama.py --reverse
python -m rua --policy ollama --db ":memory:"
```

读图测试使用程序生成的 336×336 红蓝图，预期回答 LEFT。模拟任务单独测试模型依据结构化观测选择工具的能力，尚未接收相机画面。模型只选工具名，参数由本地程序绑定，执行器校验请求。状态失效时直接请求停止。推理服务异常或输出无法解析时报告 policy_error，不自动切换规则策略。

首次观测由程序发起。加上 --reverse 后红色区域在右侧，预期回答 RIGHT。

## 从哪里开始

1. 阅读[智能体架构与工具契约](docs/agent.md)，了解模型可见的信息和允许提出的请求。
2. 查看[首个任务样例](examples/find-red-object.json)。这是离线测试夹具，记录模拟事件和期望决策。
3. 按[验证计划](docs/evaluation.md)构建离线评测，先测误报、失败恢复和权限边界。

## 仓库范围

维护任务理解、视觉语义推理、空间记忆、受限工具调用、执行反馈和评测。外部平台只通过抽象接口提供观测与执行结果。本仓库不收录硬件设计、平台源代码、导航工程、实车配置和原始现场记录。

## 研究方向

优先验证本体感知反馈是否能改善任务决策。随后评估动作结果预测能否减少无效重试。VLA 可作为特定技能的候选执行策略，WAM 可用于研究动作与未来状态的联合预测，两者均未接入。

相关资料包括 [OpenRUA](https://arxiv.org/abs/2610.02459)、[NaVILA](https://arxiv.org/abs/2412.04453) 和 [Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct)。
