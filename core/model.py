"""
道德经闭环系统 - 数学模型核心算法
基于《道德经》"环境—人"闭环共生系统的数学模型
"""

import numpy as np
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
from enum import Enum


class Phase(Enum):
    """六相循环枚举"""
    PHASE_I = "相I：顺境生欲"
    PHASE_II = "相II：欲极反阴"
    PHASE_III = "相III：环境衰损"
    PHASE_IV = "相IV：逼返内求"
    PHASE_V = "相V：环境喘息"
    PHASE_VI = "相VI：重返顺境"


class Polarity(Enum):
    """阴阳极性"""
    YANG = +1  # 阳：生发、建设、顺取、共生
    YIN = -1   # 阴：压抑、破坏、异化、掠夺


@dataclass
class SystemParameters:
    """系统参数"""
    # 能量常数
    C_H: float = 10.0  # 人的总能量常数

    # 阈值
    Theta_E: float = 5.0  # 承载力阈值
    Lambda_plus: float = 10.0  # 繁荣临界
    Lambda_minus: float = -10.0  # 衰败临界

    # 系数
    k: float = 0.3  # 感统系数（人对环境变化的敏感度）
    m: float = 0.2  # 环境敏感系数（环境对人行为的响应度）
    gamma: float = 0.1  # 修持系数（人主动削减外求的意愿）

    # 反转系数
    alpha_plus: float = 0.5  # 繁荣反转系数
    alpha_minus: float = 0.5  # 衰败反转系数

    # 模拟参数
    dt: float = 0.1  # 时间步长
    T: float = 50.0  # 总模拟时间


@dataclass
class SystemState:
    """系统状态"""
    Upsilon_E: float  # 环境外显
    Upsilon_H: float  # 人的外求
    I_H: float  # 人的内求（由约束条件自动计算）
    Y_HE: Polarity  # 人对环境的作用极性
    C_H: float = 10.0  # 总能量常数（用于约束）

    def __post_init__(self):
        """确保内求满足约束条件"""
        self.I_H = max(0, min(self.C_H, self.C_H - self.Upsilon_H))


@dataclass
class EvolutionStep:
    """演化步骤记录"""
    t: float
    phase: Phase
    Upsilon_E: float
    Upsilon_H: float
    I_H: float
    Y_HE: Polarity
    event: str = ""


@dataclass
class System:
    """闭环系统"""
    params: SystemParameters
    state: SystemState
    history: List[EvolutionStep] = field(default_factory=list)

    @property
    def C_H(self) -> float:
        return self.params.C_H

    def determine_polarity(self, Upsilon_H: float) -> Polarity:
        """判断人对环境的作用极性"""
        if Upsilon_H <= self.params.Theta_E:
            return Polarity.YANG
        else:
            return Polarity.YIN

    def determine_phase(self, Upsilon_E: float, Upsilon_H: float) -> Phase:
        """判断当前所处的相"""
        Y_HE = self.determine_polarity(Upsilon_H)

        if Upsilon_E > 0:
            if Upsilon_H <= self.params.Theta_E:
                return Phase.PHASE_I  # 顺境生欲
            else:
                return Phase.PHASE_II  # 欲极反阴
        else:
            if Upsilon_H > self.params.Theta_E:
                return Phase.PHASE_III  # 环境衰损
            elif Upsilon_H > 0:
                return Phase.PHASE_IV  # 逼返内求
            else:
                if Upsilon_E <= self.params.Lambda_minus:
                    return Phase.PHASE_V  # 环境喘息
                else:
                    return Phase.PHASE_VI  # 重返顺境

    def step(self, f_I_E: float = 0.0) -> EvolutionStep:
        """执行一步演化"""
        p = self.params
        s = self.state

        # 记录当前状态
        phase = self.determine_phase(s.Upsilon_E, s.Upsilon_H)
        step_record = EvolutionStep(
            t=len(self.history) * p.dt,
            phase=phase,
            Upsilon_E=s.Upsilon_E,
            Upsilon_H=s.Upsilon_H,
            I_H=s.I_H,
            Y_HE=s.Y_HE,
            event=""
        )

        # 计算导数
        dUpsilon_H_dt = p.k * s.Upsilon_E - p.gamma * s.Upsilon_H
        dI_H_dt = -p.k * s.Upsilon_E + p.gamma * s.Upsilon_H

        # 人对环境的冲击
        impact_H_E = p.m * s.Y_HE.value * s.Upsilon_H

        # 环境外显变化（f_I_E为黑箱扰动）
        dUpsilon_E_dt = f_I_E + impact_H_E

        # 欧拉法更新
        new_Upsilon_H = s.Upsilon_H + dUpsilon_H_dt * p.dt
        new_Upsilon_E = s.Upsilon_E + dUpsilon_E_dt * p.dt

        # 边界约束
        new_Upsilon_H = max(0, min(self.C_H, new_Upsilon_H))

        # 检测灾变
        if new_Upsilon_E >= p.Lambda_plus:
            new_Upsilon_E = -p.alpha_plus * new_Upsilon_E
            step_record.event = "灾变：物极必反（繁荣→衰退）"
        elif new_Upsilon_E <= p.Lambda_minus:
            new_Upsilon_E = -p.alpha_minus * new_Upsilon_E
            step_record.event = "灾变：物极必反（萧条→复苏）"

        # 更新状态
        new_Y_HE = self.determine_polarity(new_Upsilon_H)
        new_I_H = self.C_H - new_Upsilon_H

        self.state = SystemState(
            Upsilon_E=new_Upsilon_E,
            Upsilon_H=new_Upsilon_H,
            I_H=new_I_H,
            Y_HE=new_Y_HE,
            C_H=self.C_H
        )

        self.history.append(step_record)
        return step_record

    def simulate(self, f_I_E_func: Optional[callable] = None,
                 random_seed: Optional[int] = None) -> List[EvolutionStep]:
        """
        执行完整模拟

        Args:
            f_I_E_func: 环境内因演化函数，接收时间t，返回扰动值
                       如果为None，使用默认的均值回归过程
            random_seed: 随机种子

        Returns:
            演化历史记录
        """
        if random_seed is not None:
            np.random.seed(random_seed)

        p = self.params
        n_steps = int(p.T / p.dt)

        # 默认的环境内因演化（均值回归 + 随机扰动）
        if f_I_E_func is None:
            def f_I_E_func(t):
                # 均值回归 + 随机扰动
                return -0.05 * self.state.Upsilon_E + 0.1 * np.random.randn()

        for i in range(n_steps):
            t = i * p.dt
            f_I_E = f_I_E_func(t)
            self.step(f_I_E)

        return self.history

    def get_trajectory(self) -> Dict[str, np.ndarray]:
        """获取演化轨迹数据"""
        if not self.history:
            return {}

        t = np.array([step.t for step in self.history])
        Upsilon_E = np.array([step.Upsilon_E for step in self.history])
        Upsilon_H = np.array([step.Upsilon_H for step in self.history])
        I_H = np.array([step.I_H for step in self.history])
        phases = [step.phase for step in self.history]
        events = [step.event for step in self.history if step.event]

        return {
            't': t,
            'Upsilon_E': Upsilon_E,
            'Upsilon_H': Upsilon_H,
            'I_H': I_H,
            'phases': phases,
            'events': events
        }

    def get_phase_statistics(self) -> Dict[Phase, int]:
        """统计各相持续的时间步数"""
        if not self.history:
            return {}

        stats = {}
        for step in self.history:
            phase = step.phase
            stats[phase] = stats.get(phase, 0) + 1

        return stats

    def find_turning_points(self) -> List[Dict]:
        """找到转折点"""
        turning_points = []

        for i, step in enumerate(self.history):
            if step.event:
                turning_points.append({
                    't': step.t,
                    'type': step.event,
                    'Upsilon_E': step.Upsilon_E,
                    'Upsilon_H': step.Upsilon_H,
                    'I_H': step.I_H
                })

            # 检测相变
            if i > 0:
                prev_phase = self.history[i-1].phase
                curr_phase = step.phase
                if prev_phase != curr_phase:
                    turning_points.append({
                        't': step.t,
                        'type': f'相变：{prev_phase.value} → {curr_phase.value}',
                        'Upsilon_E': step.Upsilon_E,
                        'Upsilon_H': step.Upsilon_H,
                        'I_H': step.I_H
                    })

        return turning_points


def create_system(
    Upsilon_E_0: float = 5.0,
    Upsilon_H_0: float = 3.0,
    params: Optional[SystemParameters] = None
) -> System:
    """
    创建闭环系统

    Args:
        Upsilon_E_0: 环境外显初始值
        Upsilon_H_0: 人的外求初始值
        params: 系统参数，如果为None使用默认值

    Returns:
        初始化好的系统
    """
    if params is None:
        params = SystemParameters()

    I_H_0 = params.C_H - Upsilon_H_0
    Y_HE = Polarity.YANG if Upsilon_H_0 <= params.Theta_E else Polarity.YIN

    state = SystemState(
        Upsilon_E=Upsilon_E_0,
        Upsilon_H=Upsilon_H_0,
        I_H=I_H_0,
        Y_HE=Y_HE,
        C_H=params.C_H
    )

    return System(params=params, state=state)


# 测试代码
if __name__ == "__main__":
    # 创建系统
    params = SystemParameters(
        C_H=10.0,
        Theta_E=5.0,
        k=0.3,
        m=0.2,
        gamma=0.05,
        T=30.0
    )

    system = create_system(
        Upsilon_E_0=6.0,
        Upsilon_H_0=3.0,
        params=params
    )

    # 运行模拟
    history = system.simulate(random_seed=42)

    # 输出统计
    print("\n=== 系统演化模拟结果 ===\n")
    print(f"总模拟时间: {params.T}")
    print(f"时间步长: {params.dt}")
    print(f"总步数: {len(history)}")

    print("\n--- 各相统计 ---")
    stats = system.get_phase_statistics()
    for phase, count in stats.items():
        print(f"{phase.value}: {count} 步 ({count/len(history)*100:.1f}%)")

    print("\n--- 转折点 ---")
    turning_points = system.find_turning_points()
    for tp in turning_points[:10]:  # 只显示前10个
        print(f"t={tp['t']:.1f}: {tp['type']}")

    print("\n--- 最终状态 ---")
    final = history[-1]
    print(f"Υ_E = {final.Upsilon_E:.3f}")
    print(f"Υ_H = {final.Upsilon_H:.3f}")
    print(f"I_H = {final.I_H:.3f}")
    print(f"相: {final.phase.value}")
