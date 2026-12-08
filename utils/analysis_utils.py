import numpy as np
import cv2
import matplotlib.pyplot as plt
from collections import defaultdict
import json
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['Arial']
matplotlib.rcParams['axes.unicode_minus'] = False

class MotionAnalyzer:
    """运动分析器，提供详细的运动统计和分析"""
    
    def __init__(self):
        self.frame_rate = 30
        self.field_dimensions = {'width': 68, 'length': 105}  # 标准足球场尺寸
        
    def calculate_player_statistics(self, tracks):
        """计算每个球员的详细统计信息"""
        stats = {}
        
        for object, object_tracks in tracks.items():
            if object == "ball" or object == "referees":
                continue
                
            for track_id in set().union(*[set(frame.keys()) for frame in object_tracks]):
                positions = []
                speeds = []
                accelerations = []
                
                for frame_num, frame_tracks in enumerate(object_tracks):
                    if track_id in frame_tracks:
                        track_info = frame_tracks[track_id]
                        
                        # 收集位置数据
                        if 'position_transformed' in track_info and track_info['position_transformed'] is not None:
                            positions.append(track_info['position_transformed'])
                        else:
                            positions.append(None)
                        
                        # 收集速度数据
                        if 'speed' in track_info:
                            speeds.append(track_info['speed'])
                        else:
                            speeds.append(0.0)
                        
                        # 收集加速度数据
                        if 'acceleration' in track_info:
                            accelerations.append(track_info['acceleration'])
                        else:
                            accelerations.append(0.0)
                
                # 计算统计信息
                player_stats = self._calculate_individual_stats(positions, speeds, accelerations)
                stats[f"{object}_{track_id}"] = player_stats
        
        return stats
    
    def _calculate_individual_stats(self, positions, speeds, accelerations):
        """计算单个球员的统计信息"""
        # 过滤有效数据
        valid_positions = [pos for pos in positions if pos is not None]
        valid_speeds = [s for s in speeds if s > 0]
        valid_accelerations = [a for a in accelerations if abs(a) > 0.1]
        
        stats = {
            'total_distance': 0.0,
            'average_speed': 0.0,
            'max_speed': 0.0,
            'min_speed': 0.0,
            'speed_variance': 0.0,
            'average_acceleration': 0.0,
            'max_acceleration': 0.0,
            'min_acceleration': 0.0,
            'acceleration_variance': 0.0,
            'sprint_count': 0,
            'walk_count': 0,
            'stand_count': 0,
            'movement_efficiency': 0.0,
            'position_heatmap': None
        }
        
        # 计算总距离
        if len(valid_positions) > 1:
            for i in range(1, len(valid_positions)):
                distance = np.sqrt((valid_positions[i][0] - valid_positions[i-1][0])**2 + 
                                 (valid_positions[i][1] - valid_positions[i-1][1])**2)
                stats['total_distance'] += distance
        
        # 速度统计
        if valid_speeds:
            stats['average_speed'] = np.mean(valid_speeds)
            stats['max_speed'] = np.max(valid_speeds)
            stats['min_speed'] = np.min(valid_speeds)
            stats['speed_variance'] = np.var(valid_speeds)
        
        # 加速度统计
        if valid_accelerations:
            stats['average_acceleration'] = np.mean(valid_accelerations)
            stats['max_acceleration'] = np.max(valid_accelerations)
            stats['min_acceleration'] = np.min(valid_accelerations)
            stats['acceleration_variance'] = np.var(valid_accelerations)
        
        # 运动类型统计
        for speed in speeds:
            if speed > 20:  # 冲刺
                stats['sprint_count'] += 1
            elif speed > 5:  # 行走
                stats['walk_count'] += 1
            else:  # 站立
                stats['stand_count'] += 1
        
        # 运动效率（实际距离与直线距离的比值）
        if len(valid_positions) > 1:
            actual_distance = stats['total_distance']
            straight_distance = np.sqrt((valid_positions[-1][0] - valid_positions[0][0])**2 + 
                                      (valid_positions[-1][1] - valid_positions[0][1])**2)
            if straight_distance > 0:
                stats['movement_efficiency'] = straight_distance / actual_distance
        
        return stats
    
    def generate_heatmap(self, positions, field_dimensions, resolution=50):
        """生成位置热力图"""
        if not positions:
            return None
        
        # 创建热力图网格
        x_bins = np.linspace(0, field_dimensions['length'], resolution)
        y_bins = np.linspace(0, field_dimensions['width'], resolution)
        
        heatmap = np.zeros((resolution, resolution))
        
        for pos in positions:
            if pos is not None:
                # 找到对应的网格位置
                x_idx = np.digitize(pos[0], x_bins) - 1
                y_idx = np.digitize(pos[1], y_bins) - 1
                
                # 确保索引在有效范围内
                if 0 <= x_idx < resolution and 0 <= y_idx < resolution:
                    heatmap[y_idx, x_idx] += 1
        
        return heatmap
    
    def calculate_team_statistics(self, tracks, team_assignments):
        """计算球队整体统计信息"""
        team_stats = defaultdict(lambda: {
            'total_distance': 0.0,
            'average_speed': 0.0,
            'player_count': 0,
            'ball_possession': 0,
            'formation': None
        })
        
        # 按球队分组统计
        for frame_num, frame_tracks in enumerate(tracks['players']):
            team_positions = defaultdict(list)
            
            for track_id, track_info in frame_tracks.items():
                if 'team' in track_info and 'position_transformed' in track_info:
                    team = track_info['team']
                    position = track_info['position_transformed']
                    
                    if position is not None:
                        team_positions[team].append(position)
            
            # 计算每队的统计信息
            for team, positions in team_positions.items():
                if positions:
                    # 计算球队平均位置（阵型）
                    avg_x = np.mean([pos[0] for pos in positions])
                    avg_y = np.mean([pos[1] for pos in positions])
                    team_stats[team]['formation'] = (avg_x, avg_y)
                    team_stats[team]['player_count'] = len(positions)
        
        return dict(team_stats)
    
    def analyze_ball_movement(self, ball_tracks):
        """分析球的运动模式"""
        ball_stats = {
            'total_distance': 0.0,
            'average_speed': 0.0,
            'max_speed': 0.0,
            'possession_changes': 0,
            'field_coverage': 0.0
        }
        
        if not ball_tracks:
            return ball_stats
        
        positions = []
        speeds = []
        
        for frame_tracks in ball_tracks:
            if 1 in frame_tracks:  # 假设球的track_id为1
                ball_info = frame_tracks[1]
                if 'position_transformed' in ball_info and ball_info['position_transformed'] is not None:
                    positions.append(ball_info['position_transformed'])
                if 'speed' in ball_info:
                    speeds.append(ball_info['speed'])
        
        # 计算球的运动统计
        if len(positions) > 1:
            for i in range(1, len(positions)):
                distance = np.sqrt((positions[i][0] - positions[i-1][0])**2 + 
                                 (positions[i][1] - positions[i-1][1])**2)
                ball_stats['total_distance'] += distance
        
        if speeds:
            ball_stats['average_speed'] = np.mean(speeds)
            ball_stats['max_speed'] = np.max(speeds)
        
        return ball_stats
    
    def export_statistics(self, stats, filename):
        """导出统计信息到JSON文件"""
        # 转换numpy类型为Python原生类型
        def convert_numpy(obj):
            if hasattr(obj, 'dtype') and obj.dtype in [np.int32, np.int64]:
                return int(obj)
            elif hasattr(obj, 'dtype') and obj.dtype in [np.float32, np.float64]:
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {str(key): convert_numpy(value) for key, value in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy(item) for item in obj]
            elif obj is None:
                return None
            else:
                return obj
        
        try:
            converted_stats = convert_numpy(stats)
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(converted_stats, f, indent=2, ensure_ascii=False)
            
            print(f"统计信息已保存到: {filename}")
        except Exception as e:
            print(f"保存统计信息时出错: {e}")
            # 尝试保存简化版本
            try:
                simplified_stats = {
                    'player_count': len(stats.get('player_statistics', {})),
                    'team_count': len(stats.get('team_statistics', {})),
                    'ball_stats': stats.get('ball_statistics', {}),
                    'error': str(e)
                }
                with open(filename + '.backup', 'w', encoding='utf-8') as f:
                    json.dump(simplified_stats, f, indent=2, ensure_ascii=False)
                print(f"简化统计信息已保存到: {filename}.backup")
            except Exception as e2:
                print(f"保存简化统计信息也失败: {e2}")
    
    def create_visualization(self, stats, output_path):
        """创建可视化图表"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        
        # 速度分布图
        speeds = [player_stats['average_speed'] for player_stats in stats.values()]
        axes[0, 0].hist(speeds, bins=20, alpha=0.7, color='blue')
        axes[0, 0].set_title('Player Average Speed Distribution')
        axes[0, 0].set_xlabel('Speed (km/h)')
        axes[0, 0].set_ylabel('Player Count')
        
        # 距离分布图
        distances = [player_stats['total_distance'] for player_stats in stats.values()]
        axes[0, 1].hist(distances, bins=20, alpha=0.7, color='green')
        axes[0, 1].set_title('Player Total Distance Distribution')
        axes[0, 1].set_xlabel('Distance (m)')
        axes[0, 1].set_ylabel('Player Count')
        
        # 速度vs距离散点图
        axes[1, 0].scatter(distances, speeds, alpha=0.6)
        axes[1, 0].set_title('Speed vs Distance')
        axes[1, 0].set_xlabel('Total Distance (m)')
        axes[1, 0].set_ylabel('Average Speed (km/h)')
        
        # 运动效率分布
        efficiencies = [player_stats['movement_efficiency'] for player_stats in stats.values()]
        axes[1, 1].hist(efficiencies, bins=20, alpha=0.7, color='red')
        axes[1, 1].set_title('Movement Efficiency Distribution')
        axes[1, 1].set_xlabel('Efficiency (Straight Distance/Actual Distance)')
        axes[1, 1].set_ylabel('Player Count')
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

class PerformanceMetrics:
    """性能指标计算器"""
    
    def __init__(self):
        self.metrics = {}
    
    def calculate_work_rate(self, total_distance, total_time):
        """计算工作率（米/分钟）"""
        if total_time > 0:
            return (total_distance / total_time) * 60
        return 0.0
    
    def calculate_sprint_percentage(self, sprint_count, total_frames):
        """计算冲刺时间百分比"""
        if total_frames > 0:
            return (sprint_count / total_frames) * 100
        return 0.0
    
    def calculate_high_intensity_distance(self, speeds, distances, threshold=20):
        """计算高强度跑动距离"""
        high_intensity_distance = 0.0
        for i, speed in enumerate(speeds):
            if speed > threshold and i < len(distances):
                high_intensity_distance += distances[i]
        return high_intensity_distance
    
    def calculate_metabolic_power(self, speeds, accelerations):
        """计算代谢功率（简化版本）"""
        # 这是一个简化的代谢功率计算
        # 实际应用中需要更复杂的公式
        metabolic_power = []
        for speed, accel in zip(speeds, accelerations):
            # 简化的代谢功率公式
            mp = speed * 3.6 + abs(accel) * 0.1  # 转换为W/kg
            metabolic_power.append(mp)
        return np.mean(metabolic_power) if metabolic_power else 0.0 