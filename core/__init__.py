"""
道德经闭环系统 - 核心模块包
"""

from core.model import (
    SystemParameters, SystemState, EvolutionStep, System,
    Phase, Polarity, create_system
)
from core.llm_client import (
    DeepSeekClient, AnalysisEngine, parse_json_response,
    SYSTEM_PROMPT, build_identify_prompt, build_evolution_prompt,
    build_conclusion_prompt
)

__version__ = "1.0.0"
__all__ = [
    'SystemParameters', 'SystemState', 'EvolutionStep', 'System',
    'Phase', 'Polarity', 'create_system',
    'DeepSeekClient', 'AnalysisEngine', 'parse_json_response',
    'SYSTEM_PROMPT', 'build_identify_prompt', 'build_evolution_prompt',
    'build_conclusion_prompt'
]
