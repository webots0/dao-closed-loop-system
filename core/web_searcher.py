"""
道德经闭环系统 - 互联网搜索模块
多轮搜索互联网数据，用于辅助要素识别
"""

import json
import re
import time
import requests
from typing import List, Dict, Optional
from urllib.parse import quote_plus, urlparse


class WebSearcher:
    """互联网搜索器，支持多轮搜索和自动重试"""

    def __init__(self, timeout: int = 15, max_results_per_query: int = 8, max_retries: int = 2):
        self.timeout = timeout
        self.max_results_per_query = max_results_per_query
        self.max_retries = max_retries
        self.search_history: List[Dict] = []

    def search(self, query: str, num_results: int = None) -> List[Dict]:
        """
        执行单次搜索（带自动重试）
        """
        if num_results is None:
            num_results = self.max_results_per_query

        results = []
        
        # 多次重试DuckDuckGo HTML
        for attempt in range(self.max_retries):
            try:
                ddg_results = self._search_duckduckgo_html(query, num_results)
                results.extend(ddg_results)
                if results:
                    break  # 有结果就不再重试
            except Exception as e:
                if attempt == 0:
                    print(f"DuckDuckGo HTML搜索尝试1失败: {type(e).__name__}")
                # 等待后重试
                time.sleep(1)
        
        # 如果HTML搜索失败，尝试API
        if len(results) < num_results:
            for attempt in range(self.max_retries):
                try:
                    api_results = self._search_duckduckgo_api(query, num_results - len(results))
                    results.extend(api_results)
                    if len(results) >= num_results // 2:  # 至少有半个结果
                        break
                except Exception as e:
                    if attempt == 0:
                        print(f"DuckDuckGo API搜索尝试1失败: {type(e).__name__}")
                    time.sleep(1)

        # 去重
        unique_results = []
        seen_urls = set()
        for r in results:
            url = r.get('url', '')
            if url and url not in seen_urls and '搜索超时' not in url and '网络错误' not in url:
                seen_urls.add(url)
                unique_results.append(r)

        # 记录搜索历史
        self.search_history.append({
            'query': query,
            'results': unique_results[:num_results]
        })

        return unique_results[:num_results]

    def _search_duckduckgo_html(self, query: str, num_results: int) -> List[Dict]:
        """使用HTML抓取方式搜索DuckDuckGo"""
        results = []
        
        url = "https://html.duckduckgo.com/html/"
        params = {'q': query}
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Connection': 'keep-alive',
        }

        # 使用session以保持连接，减少SSL错误
        session = requests.Session()
        try:
            response = session.post(url, data=params, headers=headers, 
                                   timeout=self.timeout, verify=True)
            response.raise_for_status()
            html = response.text
        finally:
            session.close()

        # 解析HTML中的搜索结果
        result_blocks = re.findall(r'class="result[^"]*"[^>]*>(.*?)</div>', html, re.DOTALL)
        
        for block in result_blocks[:num_results]:
            # 提取标题
            title_match = re.search(r'class="result__a[^"]*"[^>]*>(.*?)</a>', block, re.DOTALL)
            title = title_match.group(1).strip() if title_match else ''
            title = re.sub(r'<[^>]+>', '', title)  # 移除HTML标签
            
            # 提取URL
            url_match = re.search(r'href="([^"]+)"[^>]*class="result__url[^"]*"', block)
            if not url_match:
                url_match = re.search(r'class="result__a[^"]*"[^>]*href="([^"]+)"', block)
            result_url = url_match.group(1) if url_match else ''
            
            # DuckDuckGo的URL可能是重定向URL，需要提取实际URL
            if 'uddg=' in result_url:
                actual_url = re.search(r'uddg=([^&]+)', result_url)
                if actual_url:
                    result_url = actual_url.group(1)
            
            # 提取摘要
            snippet_match = re.search(r'class="result__snippet[^"]*"[^>]*>(.*?)</a>', block, re.DOTALL)
            if not snippet_match:
                snippet_match = re.search(r'class="result__snippet[^"]*"[^>]*>(.*?)</span>', block, re.DOTALL)
            snippet = snippet_match.group(1).strip() if snippet_match else ''
            snippet = re.sub(r'<[^>]+>', '', snippet)  # 移除HTML标签
            
            if title and result_url:
                results.append({
                    'title': title[:100],
                    'snippet': snippet[:200],
                    'url': result_url,
                    'source': 'DuckDuckGo'
                })

        return results

    def _search_duckduckgo_api(self, query: str, num_results: int) -> List[Dict]:
        """使用API方式搜索DuckDuckGo（备用）"""
        results = []
        
        url = "https://api.duckduckgo.com/"
        params = {
            'q': query,
            'format': 'json',
            'no_html': 1,
            'skip_disambig': 1,
        }
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        session = requests.Session()
        try:
            response = session.get(url, params=params, headers=headers, 
                                  timeout=self.timeout, verify=True)
            response.raise_for_status()
            data = response.json()
        finally:
            session.close()

        # 提取摘要信息
        abstract = data.get('Abstract', '')
        abstract_url = data.get('AbstractURL', '')
        if abstract and abstract_url:
            results.append({
                'title': data.get('Heading', query),
                'snippet': abstract,
                'url': abstract_url,
                'source': data.get('AbstractSource', 'DuckDuckGo')
            })

        # 提取相关主题
        related_topics = data.get('RelatedTopics', [])
        for topic in related_topics[:num_results - len(results)]:
            if isinstance(topic, dict):
                text = topic.get('Text', '')
                first_url = topic.get('FirstURL', '')
                if text and first_url:
                    results.append({
                        'title': text[:80],
                        'snippet': text,
                        'url': first_url,
                        'source': 'DuckDuckGo'
                    })

        return results

        # 记录搜索历史
        self.search_history.append({
            'query': query,
            'results': results
        })

        return results

    def multi_round_search(self, event_description: str, num_rounds: int = 3,
                           progress_callback=None) -> str:
        """
        多轮搜索互联网数据

        Args:
            event_description: 事件描述
            num_rounds: 搜索轮数，每轮执行多个查询
            progress_callback: 进度回调函数 callback(round, query, results)

        Returns:
            汇总的搜索结果文本
        """
        # 清除之前的搜索历史
        self.search_history = []
        all_results = []

        # 从事件描述中提取关键词
        keywords = self._extract_keywords(event_description)

        # 根据轮数生成不同角度的搜索词
        all_queries = self._generate_all_queries(event_description, num_rounds)

        for round_num, query in enumerate(all_queries, 1):
            if progress_callback:
                progress_callback(round_num, query, None)

            results = self.search(query)

            if progress_callback:
                progress_callback(round_num, query, results)

            all_results.extend(results)

        # 汇总结果
        return self._compile_results(all_results)

    def _generate_all_queries(self, event_description: str, num_rounds: int) -> List[str]:
        """
        根据搜索轮数生成多个不同角度的搜索词

        策略：从不同维度搜索同一事件，轮数越多搜索角度越多
        """
        queries = []
        keywords = self._extract_keywords(event_description)

        # 基础查询模板，从不同角度搜索
        query_templates = [
            # 角度1: 事件本身
            event_description,
            # 角度2: 关键词
            keywords,
            # 角度3: 原因分析
            f'{event_description} 原因 为什么',
            # 角度4: 影响分析
            f'{event_description} 影响 后果',
            # 角度5: 时间线
            f'{event_description} 时间线 发展过程 历史',
            # 角度6: 背景环境
            f'{event_description} 背景 政策 环境',
            # 角度7: 后续趋势
            f'{event_description} 后续 趋势 展望 未来',
            # 角度8: 转折关键
            f'{event_description} 转折点 关键事件 里程碑',
            # 角度9: 对比案例
            f'{event_description} 类似案例 对比',
            # 角度10: 深度分析
            f'{event_description} 深度分析 内幕',
        ]

        # 根据轮数截取查询
        queries = query_templates[:num_rounds]

        # 如果轮数超过模板数量，继续生成更多变体
        if num_rounds > len(query_templates):
            extra_templates = [
                f'{keywords} 新闻 报道',
                f'{keywords} 数据 统计',
                f'{keywords} 专家 观点 分析',
                f'{keywords} 教训 启示 经验',
                f'{event_description} 前因 后果',
                f'{event_description} 利益相关者 影响',
                f'{keywords} 行业 市场 变化',
                f'{keywords} 破局 应对 策略',
                f'{event_description} 社会影响 舆论',
                f'{keywords} 国际 全球 视角',
                f'{event_description} 经济损失 规模',
                f'{keywords} 监管 法律 法规',
                f'{event_description} 利益 分配 冲突',
                f'{keywords} 技术 创新 变革',
                f'{event_description} 周期 循环 规律',
                f'{keywords} 复苏 恢复 重整',
                f'{event_description} 破产 倒闭 危机',
                f'{keywords} 扩张 泡沫 风险',
                f'{event_description} 转型 升级 调整',
                f'{keywords} 竞争 格局 变化',
                f'{event_description} 成功 失败 案例',
                f'{keywords} 预警 信号 征兆',
                f'{event_description} 治理 改革 措施',
                f'{keywords} 舆论 争议 讨论',
                f'{event_description} 生态 系统 反馈',
                f'{keywords} 领导 决策 判断',
                f'{event_description} 文化 价值观 信念',
                f'{keywords} 资源 分配 竞争',
                f'{event_description} 制度 规则 边界',
                f'{keywords} 韧性 适应 恢复力',
            ]
            queries.extend(extra_templates[:num_rounds - len(query_templates)])

        # 去重
        seen = set()
        unique_queries = []
        for q in queries:
            if q and q not in seen:
                seen.add(q)
                unique_queries.append(q)

        return unique_queries

    def _extract_keywords(self, text: str) -> str:
        """从事件描述中提取关键词组合"""
        # 简单的关键词提取策略
        # 去掉常见停用词，取核心词
        stopwords = {'的', '了', '在', '是', '和', '与', '从', '到', '中',
                     '一个', '某', '其', '如何', '怎样', '为什么', '过程'}
        words = []
        for word in text:
            pass  # 逐字处理不合适

        # 按标点分割，取关键短语
        import re
        segments = re.split(r'[，。、；：！？\s,.;:!?\-–—]+', text)
        segments = [s.strip() for s in segments if len(s.strip()) > 1]

        if segments:
            # 取前3个关键短语组合
            return ' '.join(segments[:3])
        return text

    def _generate_detail_queries(self, event_description: str,
                                  existing_results: List[Dict]) -> List[str]:
        """根据已有结果生成细化搜索词"""
        queries = []

        # 从已有结果中提取关键信息
        snippets = [r.get('snippet', '') for r in existing_results if r.get('snippet')]
        combined_text = ' '.join(snippets[:3])

        if combined_text:
            # 生成补充搜索
            queries.append(f'{event_description} 原因 影响')
            queries.append(f'{event_description} 时间线 发展过程')

        return queries[:2]  # 最多2个细化查询

    def _generate_background_queries(self, event_description: str) -> List[str]:
        """生成背景和后续搜索词"""
        queries = []
        queries.append(f'{event_description} 背景 政策 环境')
        queries.append(f'{event_description} 后续 趋势 展望')
        return queries[:2]

    def _compile_results(self, results: List[Dict]) -> str:
        """汇总搜索结果为文本"""
        if not results:
            return "未搜索到相关互联网数据。"

        lines = ["=== 互联网搜索结果汇总 ===\n"]

        # 去重（按URL去重，而非snippet）
        seen_urls = set()
        unique_results = []
        for r in results:
            url = r.get('url', '').strip()
            title = r.get('title', '').strip()
            snippet = r.get('snippet', '').strip()
            # 过滤掉错误提示
            if '搜索超时' in title or '网络错误' in title or '搜索异常' in title:
                continue
            # 至少有标题或snippet才算有效
            if not title and not snippet:
                continue
            # 按URL去重
            key = url if url else title
            if key and key in seen_urls:
                continue
            if key:
                seen_urls.add(key)
            unique_results.append(r)

        for i, result in enumerate(unique_results, 1):
            title = result.get('title', '')
            snippet = result.get('snippet', '')
            url = result.get('url', '')
            source = result.get('source', '')

            lines.append(f"{i}. [{title}]")
            if snippet:
                lines.append(f"   {snippet}")
            if url:
                lines.append(f"   链接: {url}")
            if source and source != 'DuckDuckGo':
                lines.append(f"   来源: {source}")
            lines.append("")

        lines.append(f"共搜索到 {len(unique_results)} 条有效信息。")

        return '\n'.join(lines)

    def clear_history(self):
        """清除搜索历史"""
        self.search_history = []
