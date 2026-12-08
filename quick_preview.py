#!/usr/bin/env python3
"""
快速预览脚本
快速测试不同的显示效果，无需重新处理整个视频
"""

import cv2
import numpy as np
import os
from config import DISPLAY, SPEED_STATUS, COLORS

def create_preview_frame():
    """创建一个预览帧来测试显示效果"""
    # 创建一个测试帧
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # 添加一些模拟的球员位置
    test_players = [
        {'id': 8, 'speed': 25.5, 'distance': 163.6, 'pos': (100, 100)},
        {'id': 3, 'speed': 18.2, 'distance': 154.3, 'pos': (200, 150)},
        {'id': 11, 'speed': 12.8, 'distance': 141.6, 'pos': (300, 200)},
        {'id': 5, 'speed': 8.5, 'distance': 108.3, 'pos': (400, 250)},
        {'id': 7, 'speed': 5.2, 'distance': 70.7, 'pos': (150, 300)},
    ]
    
    # 绘制球员位置标记
    for player in test_players:
        x, y = player['pos']
        # 绘制球员标记
        cv2.circle(frame, (x, y), 15, (255, 255, 255), -1)
        cv2.circle(frame, (x, y), 15, (0, 0, 0), 2)
        
        # 根据速度设置颜色
        speed = player['speed']
        if speed >= SPEED_STATUS['sprint_threshold']:
            color = COLORS['sprint']
            speed_status = "S"
        elif speed >= SPEED_STATUS['jog_threshold']:
            color = COLORS['jog']
            speed_status = "J"
        else:
            color = COLORS['walk']
            speed_status = "W"
        
        # 绘制信息
        if DISPLAY['compact_mode']:
            draw_compact_info(frame, (x, y + 30), player['id'], speed, player['distance'], color, speed_status)
        else:
            draw_full_info(frame, (x, y + 30), player['id'], speed, player['distance'], color, speed_status)
    
    # 添加时间显示
    if DISPLAY['show_time']:
        time_text = "00:15"
        text_size = cv2.getTextSize(time_text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
        text_x = frame.shape[1] - text_size[0] - 20
        text_y = 40
        
        cv2.rectangle(frame, (text_x - 10, text_y - 25), (text_x + text_size[0] + 10, text_y + 5), (0, 0, 0), -1)
        cv2.rectangle(frame, (text_x - 10, text_y - 25), (text_x + text_size[0] + 10, text_y + 5), (255, 255, 255), 1)
        cv2.putText(frame, time_text, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    # 添加图例
    if DISPLAY['show_legend']:
        legend_x = 10
        legend_y = frame.shape[0] - 80
        
        cv2.rectangle(frame, (legend_x, legend_y - 5), (legend_x + 200, legend_y + 75), (0, 0, 0), -1)
        cv2.rectangle(frame, (legend_x, legend_y - 5), (legend_x + 200, legend_y + 75), (255, 255, 255), 1)
        
        cv2.putText(frame, "Speed:", (legend_x + 5, legend_y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        cv2.putText(frame, "Green=Sprint", (legend_x + 5, legend_y + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.3, COLORS['sprint'], 1)
        cv2.putText(frame, "Yellow=Jog", (legend_x + 5, legend_y + 45), cv2.FONT_HERSHEY_SIMPLEX, 0.3, COLORS['jog'], 1)
        cv2.putText(frame, "White=Walk", (legend_x + 5, legend_y + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.3, COLORS['walk'], 1)
    
    return frame

def draw_compact_info(frame, position, track_id, speed, distance, color, speed_status):
    """绘制紧凑模式信息"""
    x, y = position
    
    # 绘制球员ID
    if DISPLAY['show_player_id']:
        id_text = f"{track_id}"
        id_size = cv2.getTextSize(id_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
        
        cv2.rectangle(frame, (x - 2, y - 15), (x + id_size[0] + 2, y + 5), (0, 0, 0), -1)
        cv2.rectangle(frame, (x - 2, y - 15), (x + id_size[0] + 2, y + 5), color, 1)
        cv2.putText(frame, id_text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    
    # 绘制速度和距离
    if DISPLAY['show_minimal_info']:
        speed_text = f"{speed:.0f}"
        cv2.putText(frame, speed_text, (x, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        if distance >= 100:
            dist_text = f"{distance:.0f}m"
        else:
            dist_text = f"{distance:.1f}m"
        cv2.putText(frame, dist_text, (x, y + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    # 绘制状态指示器
    if DISPLAY['show_status']:
        cv2.putText(frame, speed_status, (x + 25, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)

def draw_full_info(frame, position, track_id, speed, distance, color, speed_status):
    """绘制完整模式信息"""
    x, y = position
    
    info_width = DISPLAY['info_box_width']
    info_height = DISPLAY['info_box_height']
    
    if DISPLAY['transparent_background']:
        overlay = frame.copy()
        cv2.rectangle(overlay, (x - 5, y - 5), (x + info_width, y + info_height), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.3, frame, 0.7, 0, frame)
    
    cv2.rectangle(frame, (x - 5, y - 5), (x + info_width, y + info_height), color, 2)
    
    if DISPLAY['show_player_id']:
        cv2.putText(frame, f"P{track_id}", (x, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    cv2.putText(frame, f"{speed:.1f} km/h", (x, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    cv2.putText(frame, f"{distance:.1f} m", (x, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    if DISPLAY['show_status']:
        cv2.putText(frame, speed_status, (x, y + 55), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
    
    if DISPLAY['show_speed_bar']:
        speed_bar_length = int((speed / 40.0) * 40)
        cv2.rectangle(frame, (x, y + 60), (x + 40, y + 65), COLORS['speed_bar_bg'], 1)
        cv2.rectangle(frame, (x, y + 60), (x + speed_bar_length, y + 65), color, -1)

def main():
    print("=== 显示效果快速预览 ===")
    print("当前配置:")
    print(f"- 紧凑模式: {DISPLAY['compact_mode']}")
    print(f"- 显示时间: {DISPLAY['show_time']}")
    print(f"- 显示图例: {DISPLAY['show_legend']}")
    print(f"- 半透明背景: {DISPLAY['transparent_background']}")
    
    # 创建预览帧
    frame = create_preview_frame()
    
    # 保存预览图片
    preview_file = "display_preview.png"
    cv2.imwrite(preview_file, frame)
    print(f"\n预览图片已保存: {preview_file}")
    
    # 显示预览
    print("\n显示预览窗口...")
    print("按任意键关闭窗口")
    
    cv2.imshow("Display Preview", frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    print("\n预览完成！")
    print("如果满意当前效果，可以运行 'python main.py' 生成完整视频")
    print("如果需要调整，可以运行 'python display_config_switcher.py' 切换配置")

if __name__ == "__main__":
    main() 