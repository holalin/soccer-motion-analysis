#!/usr/bin/env python3
"""
显示模式演示脚本
快速展示不同的显示效果
"""

import cv2
import numpy as np
from config import DISPLAY, SPEED_STATUS, COLORS

def create_demo_frame(mode="compact"):
    """创建演示帧"""
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # 添加背景网格
    for i in range(0, 640, 50):
        cv2.line(frame, (i, 0), (i, 480), (50, 50, 50), 1)
    for i in range(0, 480, 50):
        cv2.line(frame, (0, i), (640, i), (50, 50, 50), 1)
    
    # 模拟球员位置
    players = [
        {'id': 8, 'speed': 25.5, 'distance': 163.6, 'pos': (100, 100)},
        {'id': 3, 'speed': 18.2, 'distance': 154.3, 'pos': (200, 150)},
        {'id': 11, 'speed': 12.8, 'distance': 141.6, 'pos': (300, 200)},
        {'id': 5, 'speed': 8.5, 'distance': 108.3, 'pos': (400, 250)},
        {'id': 7, 'speed': 5.2, 'distance': 70.7, 'pos': (150, 300)},
    ]
    
    # 绘制球员和信息
    for player in players:
        x, y = player['pos']
        
        # 绘制球员标记
        cv2.circle(frame, (x, y), 12, (255, 255, 255), -1)
        cv2.circle(frame, (x, y), 12, (0, 0, 0), 2)
        
        # 根据速度设置颜色
        speed = player['speed']
        if speed >= SPEED_STATUS['sprint_threshold']:
            color = COLORS['sprint']
            status = "S"
        elif speed >= SPEED_STATUS['jog_threshold']:
            color = COLORS['jog']
            status = "J"
        else:
            color = COLORS['walk']
            status = "W"
        
        # 根据模式绘制信息
        if mode == "compact":
            draw_compact_info(frame, (x, y + 25), player['id'], speed, player['distance'], color, status)
        elif mode == "minimal":
            draw_minimal_info(frame, (x, y + 25), player['id'], speed, color, status)
        elif mode == "full":
            draw_full_info(frame, (x, y + 25), player['id'], speed, player['distance'], color, status)
        elif mode == "professional":
            draw_professional_info(frame, (x, y + 25), player['id'], speed, player['distance'], color, status)
    
    # 添加标题
    title = f"Display Mode: {mode.upper()}"
    cv2.putText(frame, title, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    # 添加时间
    cv2.putText(frame, "00:15", (550, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    return frame

def draw_compact_info(frame, pos, player_id, speed, distance, color, status):
    """紧凑模式"""
    x, y = pos
    
    # 球员ID
    cv2.rectangle(frame, (x - 2, y - 15), (x + 15, y + 5), (0, 0, 0), -1)
    cv2.rectangle(frame, (x - 2, y - 15), (x + 15, y + 5), color, 1)
    cv2.putText(frame, str(player_id), (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    # 速度
    cv2.putText(frame, f"{speed:.0f}", (x, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    # 距离
    cv2.putText(frame, f"{distance:.0f}m", (x, y + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    # 状态
    cv2.putText(frame, status, (x + 20, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)

def draw_minimal_info(frame, pos, player_id, speed, color, status):
    """最简模式"""
    x, y = pos
    
    # 只显示ID和速度
    cv2.rectangle(frame, (x - 2, y - 10), (x + 20, y + 10), (0, 0, 0), -1)
    cv2.rectangle(frame, (x - 2, y - 10), (x + 20, y + 10), color, 1)
    cv2.putText(frame, f"{player_id}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, f"{speed:.0f}", (x, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

def draw_full_info(frame, pos, player_id, speed, distance, color, status):
    """完整模式"""
    x, y = pos
    
    # 大信息框
    cv2.rectangle(frame, (x - 5, y - 5), (x + 100, y + 70), (0, 0, 0), -1)
    cv2.rectangle(frame, (x - 5, y - 5), (x + 100, y + 70), color, 2)
    
    cv2.putText(frame, f"P{player_id}", (x, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, f"{speed:.1f} km/h", (x, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, f"{distance:.1f} m", (x, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, status, (x, y + 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    # 速度条
    bar_length = int((speed / 40.0) * 40)
    cv2.rectangle(frame, (x, y + 60), (x + 40, y + 65), (100, 100, 100), 1)
    cv2.rectangle(frame, (x, y + 60), (x + bar_length, y + 65), color, -1)

def draw_professional_info(frame, pos, player_id, speed, distance, color, status):
    """专业模式"""
    x, y = pos
    
    # 半透明背景
    overlay = frame.copy()
    cv2.rectangle(overlay, (x - 5, y - 5), (x + 90, y + 65), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
    
    # 边框和信息
    cv2.rectangle(frame, (x - 5, y - 5), (x + 90, y + 65), color, 2)
    
    cv2.putText(frame, f"P{player_id}", (x, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, f"{speed:.1f} km/h", (x, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, f"{distance:.1f} m", (x, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, status, (x, y + 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

def main():
    print("=== 显示模式演示 ===")
    print("生成不同显示模式的预览图片...")
    
    modes = ["compact", "minimal", "full", "professional"]
    
    for mode in modes:
        print(f"生成 {mode} 模式预览...")
        frame = create_demo_frame(mode)
        filename = f"demo_{mode}_mode.png"
        cv2.imwrite(filename, frame)
        print(f"✓ 已保存: {filename}")
    
    print("\n=== 演示完成 ===")
    print("生成的预览文件:")
    for mode in modes:
        print(f"- demo_{mode}_mode.png")
    
    print("\n推荐使用顺序:")
    print("1. 查看 demo_compact_mode.png (推荐)")
    print("2. 查看 demo_minimal_mode.png (最简洁)")
    print("3. 查看 demo_professional_mode.png (专业)")
    print("4. 查看 demo_full_mode.png (详细信息)")
    
    print("\n如果满意某个模式，可以:")
    print("1. 运行 'python main.py' 生成完整视频")
    print("2. 或手动编辑 config.py 调整参数")

if __name__ == "__main__":
    main() 