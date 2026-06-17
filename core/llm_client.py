"""
道德经闭环系统 - DeepSeek API调用模块
负责与大模型交互，完成要素识别、演化推理和结论生成
"""

import json
import re
import requests
from typing import Dict, Optional, List


class DeepSeekClient:
    """DeepSeek API客户端"""

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = "deepseek-v4-pro"  # 使用DeepSeek V4 Pro模型

    def chat(self, messages: List[Dict], temperature: float = 0.7,
             max_tokens: int = 4096, enable_thinking: bool = True) -> tuple:
        """
        调用DeepSeek Chat API

        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            enable_thinking: 是否开启思考模式

        Returns:
            (content, thinking) 元组
            - content: 最终回答文本（用于JSON解析）
            - thinking: 思考过程文本（用于展示，可为空字符串）
        """
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # 构建payload
        payload = {
            "model": self.model,  # 使用deepseek-v4-pro
            "messages": messages,
            "max_tokens": max_tokens,
            "stream": False,
        }

        # 开启思考模式（必须同时使用thinking参数，否则content可能为空）
        if enable_thinking:
            payload["reasoning_effort"] = "high"
            payload["thinking"] = {"type": "enabled"}
        else:
            # 非思考模式才设置temperature和强制JSON格式
            payload["temperature"] = temperature
            payload["response_format"] = {"type": "json_object"}

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=180)
            response.raise_for_status()
            result = response.json()

            # 解析返回结果
            choice = result["choices"][0]
            message = choice["message"]

            # 提取思考过程和最终回答
            thinking_content = ""
            if "reasoning_content" in message:
                thinking_content = message["reasoning_content"]

            final_content = message.get("content", "")

            return final_content, thinking_content
        except requests.exceptions.Timeout:
            raise Exception("API调用超时，请检查网络连接")
        except requests.exceptions.ConnectionError:
            raise Exception("无法连接到DeepSeek API，请检查网络")
        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                raise Exception("API Key无效，请检查配置")
            elif response.status_code == 429:
                raise Exception("API调用频率过高，请稍后重试")
            else:
                raise Exception(f"API调用失败: {e}")
        except (KeyError, IndexError, json.JSONDecodeError):
            raise Exception("API返回数据格式异常")


# ==================== 提示词模板 ====================

SYSTEM_PROMPT = """你是一位精通《道德经》哲学和系统动力学分析的专家。你使用"环境—人闭环共生系统"数学模型来分析事件的发展演化过程。

你的分析必须严格基于以下数学模型框架：

## 数学模型

### 变量定义
- Υ_E(t)：环境外显，正值=顺境/滋养，负值=逆境/压力
- I_E(t)：环境内因，黑箱，不可精确预测
- Υ_H(t)：人的外求，[0, C_H]，向外索取、扩张的欲望
- I_H(t)：人的内求，[0, C_H]，向内修持、收敛的力量
- C_H：总能量常数，I_H + Υ_H = C_H
- Θ_E：承载力阈值，判断阴阳转化的临界点
- Λ_+：繁荣临界，极度繁荣边界
- Λ_-：衰败临界，极度萧条边界

### 动力学方程
dΥ_H/dt = k · Υ_E(t) - γ · Υ_H(t)
dI_H/dt = -k · Υ_E(t) + γ · Υ_H(t)
dΥ_E/dt = f(I_E(t)) + m · Y_HE(t) · Υ_H(t)

极性判定：
Y_HE = +1 (阳/建设性), if Υ_H ≤ Θ_E
Y_HE = -1 (阴/破坏性), if Υ_H > Θ_E

灾变机制：
if Υ_E ≥ Λ_+, Υ_E(t+) = -α_+ · Υ_E(t−)  (繁荣→衰退)
if Υ_E ≤ Λ_-, Υ_E(t+) = -α_- · Υ_E(t−)  (萧条→复苏)

### 参数含义
- k：感统系数，人对环境变化的敏感度
- m：环境敏感系数，环境对人行为的响应度
- γ：修持系数，人主动削减外求的意愿
- α_+：繁荣反转系数
- α_-：衰败反转系数

### 六相循环
1. 相I：顺境生欲 — Υ_E>0，外求增加
2. 相II：欲极反阴 — Υ_H越过Θ_E，转为破坏
3. 相III：环境衰损 — 环境恶化
4. 相IV：逼返内求 — Υ_E<0，外求减少
5. 相V：环境喘息 — 破坏停止，环境复苏
6. 相VI：重返顺境 — 闭环重启

### 可知性分类
- 可知：Υ_E(0)、Υ_H(0)、I_H(0)、C_H、k、m、γ
- 部分可知：Θ_E、Λ_+、Λ_-、α_+、α_-
- 黑箱：I_E(t)、f(I_E(t))、灾变精确时机

你的输出必须使用JSON格式，严格按照要求的字段输出，不要添加任何多余的文字。"""


def build_identify_prompt(event_description: str) -> str:
    """构建要素识别提示词"""
    return f"""请分析以下事件，识别并定义数学模型所需的全部要素。

## 事件描述
{event_description}

## 任务
请识别以下要素，并给出数值估计（使用-10到10的范围，其中0为中性，正值为顺境/积极，负值为逆境/消极）。

【重要】你必须输出严格的、完整的、合法的JSON格式。规则：
1. 不要使用省略号(...)，必须输出完整内容
2. 不要在数组或对象末尾添加多余的逗号
3. 所有字符串必须用双引号包裹
4. 确保所有括号正确闭合
5. 输出完整的JSON，不要截断

请严格按照以下JSON格式输出：

{{
    "environment": "环境子系统的具体定义",
    "human": "人的子系统的具体定义",
    "time_range": "分析的时间范围",
    "variables": {{
        "Upsilon_E_0": {{"value": 0, "reason": "判断依据"}},
        "Upsilon_H_0": {{"value": 0, "reason": "判断依据"}},
        "I_H_0": {{"value": 0, "reason": "判断依据"}},
        "C_H": {{"value": 10, "reason": "判断依据"}},
        "Theta_E": {{"value": 5, "reason": "判断依据"}},
        "Lambda_plus": {{"value": 10, "reason": "判断依据"}},
        "Lambda_minus": {{"value": -10, "reason": "判断依据"}}
    }},
    "parameters": {{
        "k": {{"value": 0.3, "reason": "判断依据"}},
        "m": {{"value": 0.2, "reason": "判断依据"}},
        "gamma": {{"value": 0.1, "reason": "判断依据"}},
        "alpha_plus": {{"value": 0.5, "reason": "判断依据"}},
        "alpha_minus": {{"value": 0.5, "reason": "判断依据"}}
    }},
    "knowability": {{
        "knowable": ["列出可知要素及说明"],
        "partially_knowable": ["列出部分可知要素及说明"],
        "black_box": ["列出黑箱要素及说明"]
    }},
    "initial_phase": "判断初始处于六相循环的哪一相",
    "initial_phase_reason": "判断依据"
}}"""


def build_identify_prompt_with_web(event_description: str, web_info: str) -> str:
    """构建带联网信息的要素识别提示词"""
    return f"""请分析以下事件，识别并定义数学模型所需的全部要素。

## 事件描述
{event_description}

## 互联网搜集信息（可用于辅助判断）
{web_info}

## 任务
请结合互联网搜集信息，识别以下要素，并给出数值估计（使用-10到10的范围，其中0为中性，正值为顺境/积极，负值为逆境/消极）。

【重要】你必须输出严格的、完整的、合法的JSON格式。规则：
1. 不要使用省略号(...)，必须输出完整内容
2. 不要在数组或对象末尾添加多余的逗号
3. 所有字符串必须用双引号包裹
4. 确保所有括号正确闭合
5. 输出完整的JSON，不要截断

请严格按照以下JSON格式输出：

{{
    "environment": "环境子系统的具体定义",
    "human": "人的子系统的具体定义",
    "time_range": "分析的时间范围",
    "variables": {{
        "Upsilon_E_0": {{'value': 0, "reason": "判断依据"}},
        "Upsilon_H_0": {{'value': 0, "reason": "判断依据"}},
        "I_H_0": {{'value': 0, "reason": "判断依据"}},
        "C_H": {{'value': 10, "reason": "判断依据"}},
        "Theta_E": {{'value': 5, "reason": "判断依据"}},
        "Lambda_plus": {{'value': 10, "reason": "判断依据"}},
        "Lambda_minus": {{'value': -10, "reason": "判断依据"}}
    }},
    "parameters": {{
        "k": {{'value': 0.3, "reason": "判断依据"}},
        "m": {{'value': 0.2, "reason": "判断依据"}},
        "gamma": {{'value': 0.1, "reason": "判断依据"}},
        "alpha_plus": {{'value': 0.5, "reason": "判断依据"}},
        "alpha_minus": {{'value': 0.5, "reason": "判断依据"}}
    }},
    "knowability": {{
        "knowable": ["列出可知要素及说明"],
        "partially_knowable": ["列出部分可知要素及说明"],
        "black_box": ["列出黑箱要素及说明"]
    }},
    "initial_phase": "判断初始处于六相循环的哪一相",
    "initial_phase_reason": "判断依据"
}}"""


def build_evolution_prompt(event_description: str, variables: Dict,
                           parameters: Dict, initial_phase: str) -> str:
    """构建演化推理提示词"""
    return f"""基于以下已识别的要素，请对事件进行演化推理。

## 事件描述
{event_description}

## 已识别要素
- 环境外显初始值 Υ_E(0) = {variables.get('Upsilon_E_0', {}).get('value', 0)}
- 人的外求初始值 Υ_H(0) = {variables.get('Upsilon_H_0', {}).get('value', 0)}
- 人的内求初始值 I_H(0) = {variables.get('I_H_0', {}).get('value', 0)}
- 总能量常数 C_H = {variables.get('C_H', {}).get('value', 10)}
- 承载力阈值 Θ_E = {variables.get('Theta_E', {}).get('value', 5)}
- 繁荣临界 Λ_+ = {variables.get('Lambda_plus', {}).get('value', 10)}
- 衰败临界 Λ_- = {variables.get('Lambda_minus', {}).get('value', -10)}

## 系统参数
- 感统系数 k = {parameters.get('k', {}).get('value', 0.3)}
- 环境敏感系数 m = {parameters.get('m', {}).get('value', 0.2)}
- 修持系数 γ = {parameters.get('gamma', {}).get('value', 0.1)}
- 繁荣反转系数 α_+ = {parameters.get('alpha_plus', {}).get('value', 0.5)}
- 衰败反转系数 α_- = {parameters.get('alpha_minus', {}).get('value', 0.5)}

## 初始相位
{initial_phase}

## 任务
请按照六相循环逻辑，推演事件从初始状态开始的演化过程。将事件划分为3-6个阶段，每个阶段对应一个或多个相。

【重要】你必须输出严格的、完整的、合法的JSON格式。规则：
1. 不要使用省略号(...)，必须输出完整内容
2. 不要在数组或对象末尾添加多余的逗号
3. 所有字符串必须用双引号包裹
4. 确保所有括号正确闭合
5. 输出完整的JSON，不要截断

请严格按照以下JSON格式输出：

{{
    "stages": [
        {{
            "stage_name": "阶段名称",
            "time_range": "时间范围",
            "phase": "对应的相（相I/相II/相III/相IV/相V/相VI）",
            "Upsilon_E_trend": "环境外显的变化趋势（上升/下降/稳定）",
            "Upsilon_H_trend": "外求的变化趋势（上升/下降/稳定）",
            "I_H_trend": "内求的变化趋势（上升/下降/稳定）",
            "Y_HE": "人对环境的极性（阳+1/阴-1）",
            "description": "该阶段的详细描述，结合事件具体内容",
            "key_events": ["该阶段的关键事件"]
        }}
    ],
    "turning_points": [
        {{
            "time": "转折时间",
            "type": "转折类型（相变/灾变/阈值穿越）",
            "description": "转折的具体描述"
        }}
    ],
    "black_box_factors": [
        {{
            "factor": "黑箱因素名称",
            "possible_impact": "可能的影响",
            "uncertainty": "不确定性程度（高/中/低）"
        }}
    ]
}}"""


def build_conclusion_prompt(event_description: str, variables: Dict,
                            parameters: Dict, stages: List[Dict],
                            turning_points: List[Dict],
                            simulation_summary: str) -> str:
    """构建结论生成提示词"""
    stages_text = json.dumps(stages, ensure_ascii=False, indent=2)
    turning_points_text = json.dumps(turning_points, ensure_ascii=False, indent=2)

    return f"""基于以下分析结果，请生成最终的事件演化分析结论。

## 事件描述
{event_description}

## 要素识别结果
- 环境外显初始值: {variables.get('Upsilon_E_0', {}).get('value', 0)}
- 人的外求初始值: {variables.get('Upsilon_H_0', {}).get('value', 0)}
- 承载力阈值: {variables.get('Theta_E', {}).get('value', 5)}
- 修持系数: {parameters.get('gamma', {}).get('value', 0.1)}

## 演化推理结果
{stages_text}

## 转折点
{turning_points_text}

## 数值模拟摘要
{simulation_summary}

## 任务
请生成完整的分析结论，包括：
1. 事件演化的总体描述（用通俗语言描述事件如何发展变化）
2. 关键影响因素分析
3. 基于《道德经》智慧的破局之道
4. 对行动者的具体建议

【重要】你必须输出严格的、完整的、合法的JSON格式。规则：
1. 不要使用省略号(...)，必须输出完整内容
2. 不要在数组或对象末尾添加多余的逗号
3. 所有字符串必须用双引号包裹
4. 确保所有括号正确闭合
5. 输出完整的JSON，不要截断

请严格按照以下JSON格式输出：

{{
    "summary": "事件演化的总体描述，200-500字",
    "key_factors": [
        {{
            "factor": "因素名称",
            "impact": "影响说明",
            "dao_wisdom": "对应的道德经智慧"
        }}
    ],
    "breakthrough": {{
        "title": "破局之道",
        "content": "基于道德经的破局建议，200-300字",
        "mathematical_meaning": "在数学模型中的含义（如：增大γ、降低Υ_H等）"
    }},
    "recommendations": [
        {{
            "action": "建议行动",
            "reason": "理由",
            "expected_effect": "预期效果"
        }}
    ],
    "dao_quote": "与本案例最相关的一句道德经原文"
}}"""


def parse_json_response(response_text: str) -> Dict:
    """
    解析大模型返回的JSON响应
    处理各种格式问题
    """
    text = response_text.strip()

    # 去除markdown代码块包裹
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 尝试提取JSON部分
    start = text.find("{")
    end = text.rfind("}") + 1
    if start >= 0 and end > start:
        json_str = text[start:end]
        
        # 多次尝试修复
        fixes_to_try = [
            # 修复1: 基本清理
            lambda s: s,
            # 修复2: 移除省略号
            lambda s: re.sub(r',?\s*\.\.\.\s*', '', s),
            # 修复3: 移除末尾逗号
            lambda s: re.sub(r',\s*([}\]])', r'\1', s),
            # 修复4: 组合修复
            lambda s: re.sub(r',?\s*\.\.\.\s*', '', re.sub(r',\s*([}\]])', r'\1', s)),
            # 修复5: 更激进的末尾逗号修复（包括对象内的）
            lambda s: re.sub(r',(\s*[}\]])', r'\1', s),
            # 修复6: 修复不完整的数组/对象（尝试补全）
            lambda s: _try_complete_json(s),
        ]
        
        for fix_func in fixes_to_try:
            try:
                fixed = fix_func(json_str)
                result = json.loads(fixed)
                return result
            except (json.JSONDecodeError, Exception):
                continue
    
    # 最后尝试提取数组
    start = text.find("[")
    end = text.rfind("]") + 1
    if start >= 0 and end > start:
        try:
            return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass

    raise ValueError(f"无法解析JSON响应: {text[:300]}...")


def _try_complete_json(json_str: str) -> str:
    """尝试补全不完整的JSON"""
    # 计算括号深度，补全缺失的闭合括号
    brace_depth = 0
    bracket_depth = 0
    in_string = False
    escape_next = False
    
    for char in json_str:
        if escape_next:
            escape_next = False
            continue
        if char == '\\':
            escape_next = True
            continue
        if char == '"' and not escape_next:
            in_string = not in_string
            continue
        if in_string:
            continue
        if char == '{':
            brace_depth += 1
        elif char == '}':
            brace_depth -= 1
        elif char == '[':
            bracket_depth += 1
        elif char == ']':
            bracket_depth -= 1
    
    # 补全缺失的闭合括号
    result = json_str
    # 先补全数组
    while bracket_depth > 0:
        result += ']'
        bracket_depth -= 1
    # 再补全对象
    while brace_depth > 0:
        result += '}'
        brace_depth -= 1
    
    # 移除末尾逗号
    result = re.sub(r',(\s*[}\]])', r'\1', result)
    
    return result


class AnalysisEngine:
    """分析引擎：协调大模型调用和数学模拟"""

    def __init__(self, api_key: str):
        self.client = DeepSeekClient(api_key)
        self.event_description = ""
        self.variables = {}
        self.parameters = {}
        self.stages = []
        self.turning_points = []
        self.conclusion = {}
        self.simulation_data = None
        self.web_search_results = ""  # 联网搜索结果

    def identify_elements(self, event_description: str,
                          use_web_search: bool = False,
                          web_search_progress_callback=None,
                          max_retries: int = 3,
                          search_rounds: int = 10) -> Dict:
        """
        第一步：要素识别

        Args:
            event_description: 事件描述
            use_web_search: 是否启用联网搜索
            web_search_progress_callback: 搜索进度回调
            max_retries: 最大重试次数
            search_rounds: 联网搜索轮数（5-50）
        """
        self.event_description = event_description

        # 如果启用联网搜索，先搜集互联网数据
        web_info = ""
        web_urls = []
        if use_web_search:
            from core.web_searcher import WebSearcher
            searcher = WebSearcher()
            # 用户设置的轮数直接传递给搜索器
            web_info = searcher.multi_round_search(
                event_description,
                num_rounds=search_rounds,
                progress_callback=web_search_progress_callback
            )
            self.web_search_results = web_info
            for record in searcher.search_history:
                for r in record.get('results', []):
                    url = r.get('url', '')
                    if url and url not in web_urls:
                        web_urls.append(url)

        # 构建提示词
        if use_web_search and (web_info or web_urls):
            if "共搜索到 0 条有效信息" in web_info and web_urls:
                web_info = f"=== 互联网搜索结果 ===\n找到以下相关链接：\n" + "\n".join(f"- {u}" for u in web_urls)
            prompt = build_identify_prompt_with_web(event_description, web_info)
        else:
            prompt = build_identify_prompt(event_description)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]

        # 多次尝试调用API，直到成功解析JSON
        last_error = None
        for attempt in range(max_retries):
            try:
                content, thinking = self.client.chat(messages, temperature=0.3)
                result = parse_json_response(content)
                
                # 验证结果包含必要字段
                if "variables" in result and "parameters" in result:
                    self.variables = result.get("variables", {})
                    self.parameters = result.get("parameters", {})
                    
                    if use_web_search:
                        result["web_search_results"] = web_info
                        result["web_search_urls"] = web_urls
                    if thinking:
                        result["thinking_process"] = thinking
                    
                    return result
                else:
                    last_error = "返回结果缺少必要字段"
            except Exception as e:
                last_error = str(e)
                print(f"[identify_elements] 第{attempt + 1}次尝试失败: {e}")

        raise Exception(f"要素识别失败，已重试{max_retries}次。最后错误: {last_error}")

    def evolve_reasoning(self, max_retries: int = 3) -> Dict:
        """第二步：演化推理"""
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_evolution_prompt(
                self.event_description,
                self.variables,
                self.parameters,
                self.variables.get("initial_phase", "相I：顺境生欲")
            )}
        ]

        # 多次尝试调用API
        last_error = None
        for attempt in range(max_retries):
            try:
                content, thinking = self.client.chat(messages, temperature=0.5)
                result = parse_json_response(content)
                
                # 验证结果包含必要字段
                if "stages" in result:
                    self.stages = result.get("stages", [])
                    self.turning_points = result.get("turning_points", [])
                    
                    if thinking:
                        result["thinking_process"] = thinking
                    
                    return result
                else:
                    last_error = "返回结果缺少stages字段"
            except Exception as e:
                last_error = str(e)
                print(f"[evolve_reasoning] 第{attempt + 1}次尝试失败: {e}")

        raise Exception(f"演化推理失败，已重试{max_retries}次。最后错误: {last_error}")

    def run_simulation(self) -> Dict:
        """运行数值模拟"""
        from core.model import create_system, SystemParameters

        # 从大模型识别的参数构建系统
        params = SystemParameters(
            C_H=float(self.variables.get("C_H", {}).get("value", 10)),
            Theta_E=float(self.variables.get("Theta_E", {}).get("value", 5)),
            Lambda_plus=float(self.variables.get("Lambda_plus", {}).get("value", 10)),
            Lambda_minus=float(self.variables.get("Lambda_minus", {}).get("value", -10)),
            k=float(self.parameters.get("k", {}).get("value", 0.3)),
            m=float(self.parameters.get("m", {}).get("value", 0.2)),
            gamma=float(self.parameters.get("gamma", {}).get("value", 0.1)),
            alpha_plus=float(self.parameters.get("alpha_plus", {}).get("value", 0.5)),
            alpha_minus=float(self.parameters.get("alpha_minus", {}).get("value", 0.5)),
            T=50.0,
            dt=0.1
        )

        Upsilon_E_0 = float(self.variables.get("Upsilon_E_0", {}).get("value", 5))
        Upsilon_H_0 = float(self.variables.get("Upsilon_H_0", {}).get("value", 3))

        system = create_system(Upsilon_E_0, Upsilon_H_0, params)
        history = system.simulate(random_seed=42)
        trajectory = system.get_trajectory()
        stats = system.get_phase_statistics()
        turning_points = system.find_turning_points()

        self.simulation_data = {
            'trajectory': trajectory,
            'stats': stats,
            'turning_points': turning_points,
            'params': params,
            'system': system
        }

        return self.simulation_data

    def generate_conclusion(self) -> Dict:
        """第三步：生成结论"""
        # 构建模拟摘要
        if self.simulation_data:
            stats = self.simulation_data['stats']
            trajectory = self.simulation_data['trajectory']
            total = len(trajectory['t'])

            sim_summary = f"数值模拟完成，共{total}步。\n"
            sim_summary += "各相分布：\n"
            for phase, count in stats.items():
                sim_summary += f"  {phase.value}: {count}步 ({count/total*100:.1f}%)\n"

            if trajectory['Upsilon_E'].size > 0:
                sim_summary += f"\n环境外显范围: [{trajectory['Upsilon_E'].min():.2f}, {trajectory['Upsilon_E'].max():.2f}]\n"
                sim_summary += f"外求范围: [{trajectory['Upsilon_H'].min():.2f}, {trajectory['Upsilon_H'].max():.2f}]\n"
                sim_summary += f"内求范围: [{trajectory['I_H'].min():.2f}, {trajectory['I_H'].max():.2f}]\n"
        else:
            sim_summary = "未进行数值模拟"

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_conclusion_prompt(
                self.event_description,
                self.variables,
                self.parameters,
                self.stages,
                self.turning_points,
                sim_summary
            )}
        ]

        # 多次尝试调用API
        last_error = None
        for attempt in range(3):
            try:
                content, thinking = self.client.chat(messages, temperature=0.7)
                result = parse_json_response(content)
                
                # 验证结果包含必要字段
                if "summary" in result or "breakthrough" in result:
                    self.conclusion = result
                    if thinking:
                        result["thinking_process"] = thinking
                    return result
                else:
                    last_error = "返回结果缺少必要字段"
            except Exception as e:
                last_error = str(e)
                print(f"[generate_conclusion] 第{attempt + 1}次尝试失败: {e}")

        raise Exception(f"结论生成失败，已重试3次。最后错误: {last_error}")

    def full_analysis(self, event_description: str) -> Dict:
        """执行完整分析流程（含要素识别）"""
        # 第一步：要素识别
        identify_result = self.identify_elements(event_description)

        # 第二步：演化推理
        evolution_result = self.evolve_reasoning()

        # 数值模拟
        simulation_result = self.run_simulation()

        # 第三步：结论生成
        conclusion_result = self.generate_conclusion()

        return {
            "identify": identify_result,
            "evolution": evolution_result,
            "simulation": simulation_result,
            "conclusion": conclusion_result
        }

    def set_custom_params(self, event_description: str,
                          variables: Dict, parameters: Dict):
        """
        设置自定义参数（跳过要素识别步骤）

        Args:
            event_description: 事件描述
            variables: 变量字典，格式如 {"Upsilon_E_0": {"value": 5, "reason": "..."}, ...}
            parameters: 参数字典，格式如 {"k": {"value": 0.3, "reason": "..."}, ...}
        """
        self.event_description = event_description
        self.variables = variables
        self.parameters = parameters
        self.stages = []
        self.turning_points = []
        self.conclusion = {}
        self.simulation_data = None

    def custom_param_analysis(self, event_description: str,
                              variables: Dict, parameters: Dict) -> Dict:
        """
        基于自定义参数执行完整分析（跳过要素识别）

        Args:
            event_description: 事件描述
            variables: 变量字典
            parameters: 参数字典

        Returns:
            完整分析结果
        """
        # 设置自定义参数
        self.set_custom_params(event_description, variables, parameters)

        # 构建一个模拟的identify结果，用于UI展示
        identify_result = {
            "environment": "自定义参数",
            "human": "自定义参数",
            "time_range": "自定义参数",
            "variables": variables,
            "parameters": parameters,
            "knowability": {
                "knowable": ["自定义设置的变量和参数"],
                "partially_knowable": ["临界阈值等"],
                "black_box": ["I_E(t) 环境内因"]
            },
            "initial_phase": "由自定义参数决定",
            "initial_phase_reason": "用户自定义参数"
        }

        # 第二步：演化推理（用自定义参数）
        evolution_result = self.evolve_reasoning()

        # 数值模拟
        simulation_result = self.run_simulation()

        # 第三步：结论生成
        conclusion_result = self.generate_conclusion()

        return {
            "identify": identify_result,
            "evolution": evolution_result,
            "simulation": simulation_result,
            "conclusion": conclusion_result
        }
