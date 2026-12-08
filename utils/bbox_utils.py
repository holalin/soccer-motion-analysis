import numpy as np
import cv2

def get_center_of_bbox(bbox):
    """获取边界框中心点"""
    x1, y1, x2, y2 = bbox
    return int((x1 + x2) / 2), int((y1 + y2) / 2)

def get_bbox_width(bbox):
    """获取边界框宽度"""
    return bbox[2] - bbox[0]

def get_bbox_height(bbox):
    """获取边界框高度"""
    return bbox[3] - bbox[1]

def get_bbox_area(bbox):
    """获取边界框面积"""
    return get_bbox_width(bbox) * get_bbox_height(bbox)

def measure_distance(p1, p2):
    """计算两点间的欧几里得距离"""
    if p1 is None or p2 is None:
        return 0.0
    return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def measure_xy_distance(p1, p2):
    """计算两点间的X和Y方向距离"""
    if p1 is None or p2 is None:
        return 0.0, 0.0
    return p1[0] - p2[0], p1[1] - p2[1]

def get_foot_position(bbox):
    """获取球员脚部位置（边界框底部中心）"""
    x1, y1, x2, y2 = bbox
    return int((x1 + x2) / 2), int(y2)

def get_head_position(bbox):
    """获取球员头部位置（边界框顶部中心）"""
    x1, y1, x2, y2 = bbox
    return int((x1 + x2) / 2), int(y1)

def get_center_of_mass(bbox, confidence=1.0):
    """获取球员重心位置（考虑置信度）"""
    x1, y1, x2, y2 = bbox
    center_x = int((x1 + x2) / 2)
    center_y = int((y1 + y2) / 2)
    
    # 根据置信度调整位置
    if confidence < 0.5:
        # 低置信度时使用脚部位置
        return get_foot_position(bbox)
    else:
        return center_x, center_y

def calculate_bbox_overlap(bbox1, bbox2):
    """计算两个边界框的重叠度"""
    x1_1, y1_1, x2_1, y2_1 = bbox1
    x1_2, y1_2, x2_2, y2_2 = bbox2
    
    # 计算交集
    x1_i = max(x1_1, x1_2)
    y1_i = max(y1_1, y1_2)
    x2_i = min(x2_1, x2_2)
    y2_i = min(y2_1, y2_2)
    
    if x1_i >= x2_i or y1_i >= y2_i:
        return 0.0
    
    intersection = (x2_i - x1_i) * (y2_i - y1_i)
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union = area1 + area2 - intersection
    
    return intersection / union if union > 0 else 0.0

def smooth_trajectory(positions, window_size=5):
    """平滑轨迹数据"""
    if len(positions) < window_size:
        return positions
    
    smoothed = []
    for i in range(len(positions)):
        start_idx = max(0, i - window_size // 2)
        end_idx = min(len(positions), i + window_size // 2 + 1)
        window = positions[start_idx:end_idx]
        
        # 过滤None值
        valid_positions = [pos for pos in window if pos is not None]
        if valid_positions:
            avg_x = np.mean([pos[0] for pos in valid_positions])
            avg_y = np.mean([pos[1] for pos in valid_positions])
            smoothed.append([avg_x, avg_y])
        else:
            smoothed.append(positions[i] if positions[i] is not None else None)
    
    return smoothed

def calculate_velocity_vector(pos1, pos2, time_interval):
    """计算速度向量"""
    if pos1 is None or pos2 is None or time_interval <= 0:
        return 0.0, 0.0
    
    dx = pos2[0] - pos1[0]
    dy = pos2[1] - pos1[1]
    
    velocity_x = dx / time_interval
    velocity_y = dy / time_interval
    
    return velocity_x, velocity_y

def calculate_acceleration_vector(vel1, vel2, time_interval):
    """计算加速度向量"""
    if time_interval <= 0:
        return 0.0, 0.0
    
    accel_x = (vel2[0] - vel1[0]) / time_interval
    accel_y = (vel2[1] - vel1[1]) / time_interval
    
    return accel_x, accel_y

def estimate_player_height_from_bbox(bbox, camera_height=10.0, focal_length=1000.0):
    """从边界框估算球员身高（需要相机参数）"""
    x1, y1, x2, y2 = bbox
    bbox_height = y2 - y1
    
    # 简化的身高估算（需要根据实际相机参数调整）
    # 这里使用一个经验公式
    estimated_height = bbox_height * 0.1  # 假设比例因子
    
    return estimated_height

def calculate_3d_distance(pos1_2d, pos2_2d, height1=1.8, height2=1.8):
    """计算3D距离（考虑高度差异）"""
    if pos1_2d is None or pos2_2d is None:
        return 0.0
    
    # 2D距离
    distance_2d = measure_distance(pos1_2d, pos2_2d)
    
    # 高度差异
    height_diff = abs(height1 - height2)
    
    # 3D距离
    distance_3d = np.sqrt(distance_2d**2 + height_diff**2)
    
    return distance_3d

def validate_bbox(bbox, min_width=10, min_height=20, max_width=200, max_height=400):
    """验证边界框的合理性"""
    if bbox is None:
        return False
    
    x1, y1, x2, y2 = bbox
    
    # 检查坐标顺序
    if x1 >= x2 or y1 >= y2:
        return False
    
    # 检查尺寸
    width = x2 - x1
    height = y2 - y1
    
    if width < min_width or height < min_height:
        return False
    
    if width > max_width or height > max_height:
        return False
    
    return True

def interpolate_missing_positions(positions, max_gap=5):
    """插值缺失的位置"""
    if len(positions) < 2:
        return positions
    
    interpolated = []
    for i, pos in enumerate(positions):
        if pos is not None:
            interpolated.append(pos)
        else:
            # 寻找前后有效位置进行插值
            prev_pos = None
            next_pos = None
            prev_idx = i - 1
            next_idx = i + 1
            
            # 向前查找
            while prev_idx >= 0 and prev_pos is None:
                if positions[prev_idx] is not None:
                    prev_pos = positions[prev_idx]
                prev_idx -= 1
            
            # 向后查找
            while next_idx < len(positions) and next_pos is None:
                if positions[next_idx] is not None:
                    next_pos = positions[next_idx]
                next_idx += 1
            
            # 插值
            if prev_pos is not None and next_pos is not None:
                # 线性插值
                alpha = (i - prev_idx - 1) / (next_idx - prev_idx - 1)
                interp_x = prev_pos[0] + alpha * (next_pos[0] - prev_pos[0])
                interp_y = prev_pos[1] + alpha * (next_pos[1] - prev_pos[1])
                interpolated.append([interp_x, interp_y])
            elif prev_pos is not None:
                interpolated.append(prev_pos)
            elif next_pos is not None:
                interpolated.append(next_pos)
            else:
                interpolated.append(None)
    
    return interpolated