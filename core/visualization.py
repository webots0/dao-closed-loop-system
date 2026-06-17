"""
道德经闭环系统 - 可视化模块
生成演化轨迹图、相空间图和统计分析图
"""

import numpy as np
import matplotlib
matplotlib.use("TkAgg")  # 使用Tkinter后端
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import FancyBboxPatch
from typing import Dict, Optional, List
from core.model import Phase

# 配置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


# 六相循环对应的颜色
PHASE_COLORS = {
    Phase.PHASE_I: '#2ecc71',    # 绿色 - 顺境生欲
    Phase.PHASE_II: '#f39c12',   # 橙色 - 欲极反阴
    Phase.PHASE_III: '#e74c3c',  # 红色 - 环境衰损
    Phase.PHASE_IV: '#9b59b6',   # 紫色 - 逼返内求
    Phase.PHASE_V: '#3498db',    # 蓝色 - 环境喘息
    Phase.PHASE_VI: '#1abc9c',   # 青色 - 重返顺境
}


def plot_evolution_trajectory(trajectory: Dict, params=None, figsize=(10, 8)):
    """
    绘制演化轨迹图

    Args:
        trajectory: 演化轨迹数据
        params: 系统参数
        figsize: 图像大小

    Returns:
        matplotlib Figure对象
    """
    t = trajectory['t']
    Upsilon_E = trajectory['Upsilon_E']
    Upsilon_H = trajectory['Upsilon_H']
    I_H = trajectory['I_H']
    phases = trajectory['phases']

    fig, axes = plt.subplots(3, 1, figsize=figsize, sharex=True)

    # 子图1：环境外显
    ax1 = axes[0]
    ax1.plot(t, Upsilon_E, color='#e74c3c', linewidth=2, label='Υ_E（环境外显）')
    ax1.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    if params:
        ax1.axhline(y=params.Lambda_plus, color='red', linestyle=':', alpha=0.5, label=f'Λ_+={params.Lambda_plus}')
        ax1.axhline(y=params.Lambda_minus, color='blue', linestyle=':', alpha=0.5, label=f'Λ_-={params.Lambda_minus}')
    ax1.set_ylabel('环境外显 Υ_E', fontsize=12)
    ax1.set_title('环境—人闭环系统演化轨迹', fontsize=14, fontweight='bold')
    ax1.legend(loc='upper right', fontsize=9)
    ax1.grid(True, alpha=0.3)

    # 子图2：人的外求和内求
    ax2 = axes[1]
    ax2.plot(t, Upsilon_H, color='#e67e22', linewidth=2, label='Υ_H（外求）')
    ax2.plot(t, I_H, color='#3498db', linewidth=2, label='I_H（内求）')
    ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    if params:
        ax2.axhline(y=params.Theta_E, color='red', linestyle=':', alpha=0.5, label=f'Θ_E={params.Theta_E}')
    ax2.set_ylabel('人的能量分配', fontsize=12)
    ax2.legend(loc='upper right', fontsize=9)
    ax2.grid(True, alpha=0.3)

    # 子图3：相空间位置（颜色编码）
    ax3 = axes[2]
    for phase in Phase:
        mask = [p == phase for p in phases]
        mask_indices = np.where(mask)[0]
        if len(mask_indices) > 0:
            for idx in mask_indices:
                if idx < len(t):
                    ax3.scatter(t[idx], 0.5, color=PHASE_COLORS.get(phase, 'gray'),
                               s=30, alpha=0.7, edgecolors='none')

    ax3.set_yticks([])
    ax3.set_ylabel('相位', fontsize=12)
    ax3.set_xlabel('时间 t', fontsize=12)
    ax3.set_ylim(0, 1)
    ax3.grid(True, alpha=0.3)

    # 添加相位图例
    legend_elements = [plt.Rectangle((0, 0), 1, 1, fc=color, label=phase.value)
                       for phase, color in PHASE_COLORS.items()]
    ax3.legend(handles=legend_elements, loc='center left', bbox_to_anchor=(1.02, 0.5),
              fontsize=8, frameon=True)

    plt.tight_layout()
    return fig


def plot_phase_space(trajectory: Dict, params=None, figsize=(9, 7)):
    """
    绘制相空间图（Υ_E vs Υ_H）

    Args:
        trajectory: 演化轨迹数据
        params: 系统参数

    Returns:
        matplotlib Figure对象
    """
    Upsilon_E = trajectory['Upsilon_E']
    Upsilon_H = trajectory['Upsilon_H']
    phases = trajectory['phases']

    fig, ax = plt.subplots(figsize=figsize)

    # 绘制轨迹，按相位着色
    for i in range(len(Upsilon_E) - 1):
        phase = phases[i] if i < len(phases) else Phase.PHASE_I
        color = PHASE_COLORS.get(phase, 'gray')
        ax.plot(Upsilon_E[i:i+2], Upsilon_H[i:i+2], color=color,
                linewidth=2, alpha=0.7)

    # 绘制起始点和终止点
    ax.scatter(Upsilon_E[0], Upsilon_H[0], color='green', s=150,
              marker='o', zorder=5, edgecolors='black', linewidth=2, label='起点')
    ax.scatter(Upsilon_E[-1], Upsilon_H[-1], color='red', s=150,
              marker='s', zorder=5, edgecolors='black', linewidth=2, label='终点')

    # 添加箭头表示方向
    n = len(Upsilon_E)
    arrow_indices = [n//4, n//2, 3*n//4]
    for idx in arrow_indices:
        if idx > 0 and idx < n - 1:
            dx = Upsilon_E[idx+1] - Upsilon_E[idx]
            dy = Upsilon_H[idx+1] - Upsilon_H[idx]
            if abs(dx) > 0.01 or abs(dy) > 0.01:
                ax.annotate('', xy=(Upsilon_E[idx+1], Upsilon_H[idx+1]),
                           xytext=(Upsilon_E[idx], Upsilon_H[idx]),
                           arrowprops=dict(arrowstyle='->', color='black', lw=1.5))

    # 绘制参考线
    ax.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    ax.axvline(x=0, color='gray', linestyle='--', alpha=0.5)
    if params:
        ax.axhline(y=params.Theta_E, color='red', linestyle=':', alpha=0.5,
                  label=f'Θ_E = {params.Theta_E}（承载力阈值）')
        ax.axvline(x=params.Lambda_plus, color='orange', linestyle=':', alpha=0.5,
                  label=f'Λ_+ = {params.Lambda_plus}（繁荣临界）')
        ax.axvline(x=params.Lambda_minus, color='purple', linestyle=':', alpha=0.5,
                  label=f'Λ_- = {params.Lambda_minus}（衰败临界）')

    ax.set_xlabel('环境外显 Υ_E', fontsize=13)
    ax.set_ylabel('人的外求 Υ_H', fontsize=13)
    ax.set_title('相空间轨迹图（Υ_E - Υ_H）', fontsize=14, fontweight='bold')
    ax.legend(loc='best', fontsize=9)
    ax.grid(True, alpha=0.3)

    # 添加象限标注
    ax.text(0.97, 0.97, '相I/相II\n（顺境生欲/欲极反阴）',
            transform=ax.transAxes, fontsize=9, va='top', ha='right',
            bbox=dict(boxstyle='round', facecolor='#2ecc71', alpha=0.2))
    ax.text(0.03, 0.97, '相III/相IV\n（环境衰损/逼返内求）',
            transform=ax.transAxes, fontsize=9, va='top', ha='left',
            bbox=dict(boxstyle='round', facecolor='#9b59b6', alpha=0.2))

    plt.tight_layout()
    return fig


def plot_phase_statistics(stats: Dict, figsize=(8, 5)):
    """
    绘制相位统计柱状图

    Args:
        stats: 各相统计数据

    Returns:
        matplotlib Figure对象
    """
    if not stats:
        fig, ax = plt.subplots(figsize=figsize)
        ax.text(0.5, 0.5, '暂无统计数据', ha='center', va='center', fontsize=14)
        return fig

    # 按六相顺序排序
    ordered_phases = [Phase.PHASE_I, Phase.PHASE_II, Phase.PHASE_III,
                      Phase.PHASE_IV, Phase.PHASE_V, Phase.PHASE_VI]
    labels = []
    values = []
    colors = []
    for phase in ordered_phases:
        if phase in stats:
            labels.append(phase.value)
            values.append(stats[phase])
            colors.append(PHASE_COLORS.get(phase, 'gray'))

    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.bar(range(len(labels)), values, color=colors, edgecolor='black', linewidth=0.8)

    # 在柱子上方显示数值
    total = sum(values)
    for bar, value in zip(bars, values):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + total*0.01,
                f'{value}\n({value/total*100:.1f}%)',
                ha='center', va='bottom', fontsize=9)

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
    ax.set_ylabel('持续时间（步数）', fontsize=12)
    ax.set_title('六相循环时间分布统计', fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    return fig


def plot_energy_distribution(trajectory: Dict, params=None, figsize=(9, 6)):
    """
    绘制能量分布堆叠图（外求 + 内求 = 总能量）

    Args:
        trajectory: 演化轨迹数据

    Returns:
        matplotlib Figure对象
    """
    t = trajectory['t']
    Upsilon_H = trajectory['Upsilon_H']
    I_H = trajectory['I_H']

    fig, ax = plt.subplots(figsize=figsize)

    # 堆叠面积图
    ax.fill_between(t, 0, Upsilon_H, alpha=0.7, color='#e67e22', label='Υ_H（外求）')
    ax.fill_between(t, Upsilon_H, Upsilon_H + I_H, alpha=0.7, color='#3498db', label='I_H（内求）')

    # 阈值线
    if params:
        ax.axhline(y=params.Theta_E, color='red', linestyle='--', alpha=0.7,
                  label=f'Θ_E = {params.Theta_E}（承载力阈值）')
        ax.axhline(y=params.C_H, color='green', linestyle=':', alpha=0.7,
                  label=f'C_H = {params.C_H}（总能量）')

    ax.set_xlabel('时间 t', fontsize=12)
    ax.set_ylabel('能量分配', fontsize=12)
    ax.set_title('人的能量分布（外求 + 内求 = 总能量 C_H）', fontsize=14, fontweight='bold')
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    return fig


def create_canvas_figure(parent, fig):
    """将matplotlib figure嵌入到tkinter中"""
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.draw()
    return canvas


def save_figure(fig, filepath: str, dpi: int = 150):
    """保存图片"""
    fig.savefig(filepath, dpi=dpi, bbox_inches='tight')
