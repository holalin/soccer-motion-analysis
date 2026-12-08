#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试球员数据显示完整性
验证所有检测到的球员是否都能正确显示数据
"""

import pickle
import numpy as np
from speed_and_distance_estimator.speed_and_distance_estimator import SpeedAndDistance_Estimator

def test_player_data_completeness():
    """测试球员数据完整性"""
    print("=== 球员数据显示完整性测试 ===")
    
    # 加载跟踪数据
    try:
        with open('stubs/track_stubs.pkl', 'rb') as f:
            tracks = pickle.load(f)
        print("✓ 成功加载跟踪数据")
    except Exception as e:
        print(f"✗ 加载跟踪数据失败: {e}")
        return
    
    # 初始化速度和距离估算器
    estimator = SpeedAndDistance_Estimator()
    
    # 添加速度和距离数据
    print("正在添加速度和距离数据...")
    estimator.add_speed_and_distance_to_tracks(tracks)
    
    # 统计球员数据
    player_stats = {}
    total_frames = len(tracks['players'])
    
    print(f"\n总帧数: {total_frames}")
    
    # 分析每一帧的球员数据
    for frame_num, frame_players in enumerate(tracks['players']):
        frame_players_with_data = 0
        frame_players_without_data = 0
        
        for player_id, player_info in frame_players.items():
            # 检查是否有速度和距离数据
            has_speed = 'speed' in player_info
            has_distance = 'distance' in player_info
            
            if has_speed and has_distance:
                frame_players_with_data += 1
                if player_id not in player_stats:
                    player_stats[player_id] = {
                        'frames_with_data': 0,
                        'frames_total': 0,
                        'avg_speed': [],
                        'total_distance': 0
                    }
                player_stats[player_id]['frames_with_data'] += 1
                player_stats[player_id]['avg_speed'].append(player_info['speed'])
                player_stats[player_id]['total_distance'] = max(
                    player_stats[player_id]['total_distance'], 
                    player_info['distance']
                )
            else:
                frame_players_without_data += 1
            
            player_stats[player_id]['frames_total'] += 1
        
        # 每10帧打印一次统计
        if frame_num % 10 == 0:
            print(f"帧 {frame_num:3d}: 有数据球员 {frame_players_with_data:2d}, 无数据球员 {frame_players_without_data:2d}")
    
    # 统计结果
    print(f"\n=== 球员数据统计 ===")
    print(f"检测到的球员总数: {len(player_stats)}")
    
    players_with_data = 0
    players_without_data = 0
    
    for player_id, stats in player_stats.items():
        data_coverage = stats['frames_with_data'] / stats['frames_total'] * 100
        avg_speed = np.mean(stats['avg_speed']) if stats['avg_speed'] else 0
        
        print(f"球员 {player_id:2d}: 数据覆盖率 {data_coverage:5.1f}%, "
              f"平均速度 {avg_speed:5.1f} km/h, "
              f"最大距离 {stats['total_distance']:6.1f} m")
        
        if data_coverage > 50:  # 超过50%的帧有数据
            players_with_data += 1
        else:
            players_without_data += 1
    
    print(f"\n=== 总结 ===")
    print(f"有完整数据的球员: {players_with_data}")
    print(f"数据不完整的球员: {players_without_data}")
    
    if players_without_data > 0:
        print(f"\n⚠️  发现 {players_without_data} 个球员数据不完整，可能原因:")
        print("1. 球员在某些帧中没有位置数据")
        print("2. 位置数据质量不佳")
        print("3. 跟踪中断")
    else:
        print("✓ 所有球员都有完整的数据显示")

def test_display_logic():
    """测试显示逻辑"""
    print(f"\n=== 显示逻辑测试 ===")
    
    # 模拟一些球员数据
    test_tracks = {
        'players': [
            {
                1: {'bbox': [100, 100, 120, 140], 'speed': 15.5, 'distance': 25.3},
                2: {'bbox': [200, 200, 220, 240], 'speed': 0.0, 'distance': 0.0},
                3: {'bbox': [300, 300, 320, 340]},  # 没有speed字段
                4: {'bbox': [400, 400, 420, 440], 'speed': 25.8, 'distance': 45.7}
            }
        ]
    }
    
    estimator = SpeedAndDistance_Estimator()
    
    # 测试显示逻辑
    print("测试球员数据:")
    for player_id, player_info in test_tracks['players'][0].items():
        speed = player_info.get('speed', 0.0)
        distance = player_info.get('distance', 0.0)
        print(f"球员 {player_id}: 速度={speed:.1f} km/h, 距离={distance:.1f} m")
    
    print("✓ 显示逻辑测试完成")

if __name__ == '__main__':
    test_player_data_completeness()
    test_display_logic() 