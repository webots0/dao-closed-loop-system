# 道德经闭环系统 - 事件演化分析工具

基于《道德经》哲学思想的"环境—人闭环共生系统"数学模型，用于分析事件的发展演化过程。

## 功能特点

- **要素识别**：自动识别事件的变量和参数
- **演化推理**：基于六相循环逻辑推演事件发展
- **数值模拟**：使用微分方程进行精确数值模拟
- **可视化分析**：生成演化轨迹图、相空间图等
- **联网搜索**：可选联网搜索相关数据辅助分析
- **思考模式**：支持DeepSeek V4 Pro思考模式

## 系统要求

- Python 3.8+
- 必要的Python包（见requirements.txt）

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

1. 双击 `启动道德经闭环系统.bat` 启动程序
2. 或运行 `python main.py`

## 配置

首次使用需要配置DeepSeek API Key：

1. 点击"⚙ 配置API"按钮
2. 输入你的DeepSeek API Key
3. Base URL默认为 `https://api.deepseek.com`

## 项目结构

```
dao系统2/
├── main.py                 # 主程序入口
├── core/
│   ├── model.py           # 数学模型
│   ├── llm_client.py      # 大模型API调用
│   ├── web_searcher.py    # 联网搜索模块
│   └── visualization.py   # 可视化模块
├── gui/
│   └── main_window.py     # GUI界面
├── requirements.txt       # 依赖包列表
└── 启动道德经闭环系统.bat  # 快速启动脚本
```

## 数学模型

基于《道德经》哲学思想，将人与环境视为一个闭环共生系统：

- **Υ_E(t)**：环境外显
- **Υ_H(t)**：人的外求
- **I_H(t)**：人的内求
- **六相循环**：顺境生欲 → 欲极反阴 → 环境衰损 → 逼返内求 → 环境喘息 → 重返顺境

## 许可证

MIT License