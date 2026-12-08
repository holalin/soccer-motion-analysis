import cv2
import sys 
import numpy as np
from scipy import signal
from collections import deque
sys.path.append('../')
from utils import measure_distance, get_foot_position
from config import SPEED_ESTIMATION, DISPLAY, SPEED_STATUS, COLORS

class SpeedAndDistance_Estimator():
    def __init__(self):
        # 从配置文件加载参数
        self.frame_window = SPEED_ESTIMATION['frame_window']
        self.frame_rate = SPEED_ESTIMATION['frame_rate']
        self.smoothing_window = SPEED_ESTIMATION['smoothing_window']
        self.min_speed_threshold = SPEED_ESTIMATION['min_speed_threshold']
        self.max_speed_threshold = SPEED_ESTIMATION['max_speed_threshold']
        self.speed_filter_threshold = SPEED_ESTIMATION['speed_filter_threshold']
        self.position_history = {}  # 存储位置历史用于平滑
        self.speed_history = {}  # 存储速度历史用于滤波
        
    def smooth_positions(self, positions, window_size=5):
        """使用移动平均平滑位置数据"""
        if len(positions) < window_size:
            return positions
        
        smoothed = []
        for i in range(len(positions)):
            start_idx = max(0, i - window_size // 2)
            end_idx = min(len(positions), i + window_size // 2 + 1)
            window = positions[start_idx:end_idx]
            
            # 过滤掉None值
            valid_positions = [pos for pos in window if pos is not None]
            if valid_positions:
                avg_x = np.mean([pos[0] for pos in valid_positions])
                avg_y = np.mean([pos[1] for pos in valid_positions])
                smoothed.append([avg_x, avg_y])
            else:
                smoothed.append(positions[i] if positions[i] is not None else None)
        
        return smoothed
    
    def interpolate_short_gaps(self, positions, max_gap=5):
        """对短时遮挡造成的缺失位置做线性插值（超过 max_gap 帧不插值）"""
        result = list(positions)
        n = len(result)
        i = 0
        while i < n:
            if result[i] is None:
                start = i - 1
                j = i
                while j < n and result[j] is None:
                    j += 1
                gap_len = j - i
                if start >= 0 and j < n and gap_len <= max_gap:
                    p0 = result[start]
                    p1 = result[j]
                    for k in range(1, gap_len + 1):
                        alpha = k / (gap_len + 1)
                        result[start + k] = [
                            p0[0] + alpha * (p1[0] - p0[0]),
                            p0[1] + alpha * (p1[1] - p0[1])
                        ]
                i = j
            else:
                i += 1
        return result

    def calculate_instantaneous_speed(self, positions, frame_rate):
        """使用多帧中心差分窗口计算瞬时速度，大幅抑制检测框逐帧抖动"""
        n = len(positions)
        if n == 0:
            return [0.0]
        half_w = max(1, self.frame_window // 2)
        speeds = []
        for i in range(n):
            if positions[i] is None:
                speeds.append(0.0)
                continue
            left = max(0, i - half_w)
            right = min(n - 1, i + half_w)
            # 收缩到窗口内两端有效点
            while left < i and positions[left] is None:
                left += 1
            while right > i and positions[right] is None:
                right -= 1
            frame_span = right - left
            if frame_span > 0 and positions[left] is not None and positions[right] is not None:
                distance = measure_distance(positions[right], positions[left])
                time_interval = frame_span / float(frame_rate)
                speed_kmh = (distance / time_interval) * 3.6
                speeds.append(speed_kmh)
            else:
                speeds.append(0.0)
        return speeds
    
    def apply_speed_filter(self, speeds):
        """应用速度滤波器去除异常值"""
        if len(speeds) < 3:
            return speeds
        
        # 使用中值滤波去除异常值
        filtered_speeds = []
        for i in range(len(speeds)):
            start_idx = max(0, i - 1)
            end_idx = min(len(speeds), i + 2)
            window = speeds[start_idx:end_idx]
            median_speed = np.median(window)
            
            # 如果当前速度与中值差异过大，使用中值
            if abs(speeds[i] - median_speed) > self.speed_filter_threshold:  # 使用配置的阈值
                filtered_speeds.append(median_speed)
            else:
                filtered_speeds.append(speeds[i])
        
        return filtered_speeds
    
    def calculate_acceleration(self, speeds, frame_rate):
        """计算加速度"""
        accelerations = [0.0]  # 第一帧加速度为0
        
        for i in range(1, len(speeds)):
            speed_change = speeds[i] - speeds[i-1]
            time_interval = 1.0 / frame_rate
            acceleration = speed_change / time_interval  # km/h/s
            accelerations.append(acceleration)
        
        return accelerations
    
    def calculate_total_distance(self, positions):
        """计算总距离，使用平滑后的位置"""
        total_distance = 0.0
        for i in range(1, len(positions)):
            if positions[i] is not None and positions[i-1] is not None:
                distance = measure_distance(positions[i], positions[i-1])
                total_distance += distance
        return total_distance
    
    def calculate_cumulative_distance(self, positions):
        """计算实时累加距离，过滤超出人类物理极限的单帧异常跳变"""
        cumulative_distances = [0.0]  # 第一帧距离为0
        max_step_m = (self.max_speed_threshold / 3.6) / float(self.frame_rate)
        min_step_m = (self.min_speed_threshold / 3.6) / float(self.frame_rate)
        
        for i in range(1, len(positions)):
            if positions[i] is not None and positions[i-1] is not None:
                distance = measure_distance(positions[i], positions[i-1])
                if min_step_m <= distance <= max_step_m:
                    cumulative_distances.append(cumulative_distances[-1] + distance)
                else:
                    cumulative_distances.append(cumulative_distances[-1])
            else:
                cumulative_distances.append(cumulative_distances[-1])
        
        return cumulative_distances
    
    def add_speed_and_distance_to_tracks(self, tracks):
        total_distance = {}
        
        for object, object_tracks in tracks.items():
            if object == "ball" or object == "referees":
                continue 
            
            number_of_frames = len(object_tracks)
            
            # 为每个球员收集位置历史
            for track_id in set().union(*[set(frame.keys()) for frame in object_tracks]):
                positions = []
                for frame_num in range(number_of_frames):
                    if track_id in object_tracks[frame_num]:
                        # 仅使用转换后的真实世界坐标（米），绝不回退到像素坐标
                        pos = object_tracks[frame_num][track_id].get('position_transformed')
                        positions.append(pos)
                    else:
                        positions.append(None)
                
                # 对短时缺失做线性插值
                positions = self.interpolate_short_gaps(positions, max_gap=5)
                
                # 检查是否有有效的位置数据
                valid_positions = [pos for pos in positions if pos is not None]
                if len(valid_positions) < 2:  # 至少需要2个有效位置才能计算速度
                    # 为所有帧添加默认值
                    for frame_num in range(number_of_frames):
                        if track_id in object_tracks[frame_num]:
                            tracks[object][frame_num][track_id]['speed'] = 0.0
                            tracks[object][frame_num][track_id]['distance'] = 0.0
                            tracks[object][frame_num][track_id]['acceleration'] = 0.0
                    continue
                
                # 平滑位置数据
                smoothed_positions = self.smooth_positions(positions, self.smoothing_window)
                
                # 计算瞬时速度
                speeds = self.calculate_instantaneous_speed(smoothed_positions, self.frame_rate)
                
                # 应用速度滤波器
                filtered_speeds = self.apply_speed_filter(speeds)
                
                # 计算加速度
                accelerations = self.calculate_acceleration(filtered_speeds, self.frame_rate)
                
                # 计算实时累加距离
                cumulative_distances = self.calculate_cumulative_distance(smoothed_positions)
                
                # 更新轨迹数据
                for frame_num in range(number_of_frames):
                    if track_id in object_tracks[frame_num]:
                        if frame_num < len(filtered_speeds):
                            speed = filtered_speeds[frame_num]
                            # 应用速度阈值
                            if speed < self.min_speed_threshold:
                                speed = 0.0
                            elif speed > self.max_speed_threshold:
                                speed = self.max_speed_threshold
                            
                            tracks[object][frame_num][track_id]['speed'] = speed
                            
                            # 使用实时累加距离
                            if frame_num < len(cumulative_distances):
                                tracks[object][frame_num][track_id]['distance'] = cumulative_distances[frame_num]
                            else:
                                tracks[object][frame_num][track_id]['distance'] = 0.0
                            
                            if frame_num < len(accelerations):
                                tracks[object][frame_num][track_id]['acceleration'] = accelerations[frame_num]
                            
                            # 添加平滑后的位置
                            if frame_num < len(smoothed_positions) and smoothed_positions[frame_num] is not None:
                                tracks[object][frame_num][track_id]['position_smoothed'] = smoothed_positions[frame_num]
    
    def draw_speed_and_distance(self, frames, tracks):
        output_frames = []
        
        for frame_num, frame in enumerate(frames):
            # 添加时间显示 - 移到右上角，更不遮挡
            if DISPLAY['show_time']:
                time_seconds = frame_num / self.frame_rate
                minutes = int(time_seconds // 60)
                seconds = int(time_seconds % 60)
                time_text = f"{minutes:02d}:{seconds:02d}"
                
                # 获取帧尺寸
                height, width = frame.shape[:2]
                text_size = cv2.getTextSize(time_text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
                text_x = width - text_size[0] - 20
                text_y = 40
                
                # 绘制时间背景 - 半透明效果
                cv2.rectangle(frame, (text_x - 10, text_y - 25), (text_x + text_size[0] + 10, text_y + 5), 
                             (0, 0, 0), -1)
                cv2.rectangle(frame, (text_x - 10, text_y - 25), (text_x + text_size[0] + 10, text_y + 5), 
                             (255, 255, 255), 1)
                cv2.putText(frame, time_text, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            # 添加简化的图例 - 移到右下角
            if DISPLAY['show_legend']:
                legend_x = 10
                legend_y = frame.shape[0] - 80
                
                # 绘制图例背景
                cv2.rectangle(frame, (legend_x, legend_y - 5), (legend_x + 200, legend_y + 75), (0, 0, 0), -1)
                cv2.rectangle(frame, (legend_x, legend_y - 5), (legend_x + 200, legend_y + 75), (255, 255, 255), 1)
                
                cv2.putText(frame, "Speed:", (legend_x + 5, legend_y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
                cv2.putText(frame, "Green=Sprint", (legend_x + 5, legend_y + 30), cv2.FONT_HERSHEY_SIMPLEX, 0.3, COLORS['sprint'], 1)
                cv2.putText(frame, "Yellow=Jog", (legend_x + 5, legend_y + 45), cv2.FONT_HERSHEY_SIMPLEX, 0.3, COLORS['jog'], 1)
                cv2.putText(frame, "White=Walk", (legend_x + 5, legend_y + 60), cv2.FONT_HERSHEY_SIMPLEX, 0.3, COLORS['walk'], 1)
            
            for object, object_tracks in tracks.items():
                if object == "ball" or object == "referees":
                    continue 
                for track_id, track_info in object_tracks[frame_num].items():
                   # 确保所有球员都显示数据，即使没有speed字段也显示默认值
                   speed = track_info.get('speed', 0.0)
                   distance = track_info.get('distance', 0.0)
                   
                   bbox = track_info['bbox']
                   position = get_foot_position(bbox)
                   position = list(position)
                   position[1] += DISPLAY['position_offset']  # 使用配置的偏移量
                   position = tuple(map(int, position))
                   
                   # 根据速度设置颜色和状态
                   if speed >= SPEED_STATUS['sprint_threshold']:
                       color = COLORS['sprint']
                       speed_status = "S"
                   elif speed >= SPEED_STATUS['jog_threshold']:
                       color = COLORS['jog']
                       speed_status = "J"
                   else:
                       color = COLORS['walk']
                       speed_status = "W"
                   
                   if DISPLAY['compact_mode']:
                       # 紧凑模式 - 只显示关键信息
                       self._draw_compact_info(frame, position, track_id, speed, distance, color, speed_status)
                   else:
                       # 完整模式
                       self._draw_full_info(frame, position, track_id, speed, distance, color, speed_status)
            
            output_frames.append(frame)
        
        return output_frames
    
    def _draw_compact_info(self, frame, position, track_id, speed, distance, color, speed_status):
        """绘制紧凑模式的信息显示 - 美化版"""
        x, y = position
        
        # 创建圆角矩形背景
        bubble_width = 80
        bubble_height = 50
        corner_radius = 8
        
        # 绘制半透明背景
        overlay = frame.copy()
        cv2.rectangle(overlay, (x - 5, y - 5), (x + bubble_width, y + bubble_height), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # 绘制边框
        cv2.rectangle(frame, (x - 5, y - 5), (x + bubble_width, y + bubble_height), color, 2)
        
        # 绘制球员ID - 带阴影效果
        if DISPLAY['show_player_id']:
            id_text = f"{track_id}"
            # 阴影
            cv2.putText(frame, id_text, (x + 1, y + 1), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
            # 主文字
            cv2.putText(frame, id_text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # 绘制速度和距离 - 带图标效果
        if DISPLAY['show_minimal_info']:
            # 速度显示 - 带单位
            speed_text = f"{speed:.0f}km/h"
            # 阴影
            cv2.putText(frame, speed_text, (x + 1, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 2)
            # 主文字
            cv2.putText(frame, speed_text, (x, y + 17), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
            
            # 距离显示 - 简化格式
            if distance >= 100:
                dist_text = f"{distance:.0f}m"
            else:
                dist_text = f"{distance:.1f}m"
            # 阴影
            cv2.putText(frame, dist_text, (x + 1, y + 33), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 2)
            # 主文字
            cv2.putText(frame, dist_text, (x, y + 32), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        # 绘制状态指示器 - 小圆点
        if DISPLAY['show_status']:
            status_x = x + bubble_width - 15
            status_y = y + 15
            # 绘制状态圆点
            cv2.circle(frame, (status_x, status_y), 6, color, -1)
            cv2.circle(frame, (status_x, status_y), 6, (0, 0, 0), 1)
            # 状态文字
            cv2.putText(frame, speed_status, (status_x - 3, status_y + 2), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 1)
    
    def _draw_full_info(self, frame, position, track_id, speed, distance, color, speed_status):
        """绘制完整模式的信息显示 - 美化版"""
        x, y = position
        
        # 绘制半透明背景框
        info_width = DISPLAY['info_box_width']
        info_height = DISPLAY['info_box_height']
        
        if DISPLAY['transparent_background']:
            # 创建半透明效果
            overlay = frame.copy()
            cv2.rectangle(overlay, (x - 5, y - 5), (x + info_width, y + info_height), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
        
        # 绘制圆角边框效果
        cv2.rectangle(frame, (x - 5, y - 5), (x + info_width, y + info_height), color, 2)
        
        # 绘制球员ID - 带阴影
        if DISPLAY['show_player_id']:
            id_text = f"Player {track_id}"
            # 阴影
            cv2.putText(frame, id_text, (x + 1, y + 11), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 2)
            # 主文字
            cv2.putText(frame, id_text, (x, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        # 绘制速度和距离信息 - 带阴影
        speed_text = f"{speed:.1f} km/h"
        # 阴影
        cv2.putText(frame, speed_text, (x + 1, y + 26), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 2)
        # 主文字
        cv2.putText(frame, speed_text, (x, y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        dist_text = f"{distance:.1f} m"
        # 阴影
        cv2.putText(frame, dist_text, (x + 1, y + 41), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 2)
        # 主文字
        cv2.putText(frame, dist_text, (x, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
        
        # 绘制状态 - 带背景圆点
        if DISPLAY['show_status']:
            status_x = x + info_width - 20
            status_y = y + 15
            # 状态背景圆
            cv2.circle(frame, (status_x, status_y), 8, color, -1)
            cv2.circle(frame, (status_x, status_y), 8, (0, 0, 0), 1)
            # 状态文字
            cv2.putText(frame, speed_status, (status_x - 4, status_y + 3), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 0), 1)
        
        # 绘制速度条 - 美化版
        if DISPLAY['show_speed_bar']:
            bar_width = 50
            bar_height = 6
            bar_x = x
            bar_y = y + 50
            
            # 背景条
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), COLORS['speed_bar_bg'], -1)
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (100, 100, 100), 1)
            
            # 速度条
            speed_bar_length = int((speed / self.max_speed_threshold) * bar_width)
            if speed_bar_length > 0:
                cv2.rectangle(frame, (bar_x, bar_y), (bar_x + speed_bar_length, bar_y + bar_height), color, -1)
            
            # 速度百分比
            speed_percent = f"{int((speed / self.max_speed_threshold) * 100)}%"
            cv2.putText(frame, speed_percent, (bar_x + bar_width + 5, bar_y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)