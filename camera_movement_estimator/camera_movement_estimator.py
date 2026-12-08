import pickle
import cv2
import numpy as np
import os
import sys 
from scipy import signal
from collections import deque
sys.path.append('../')
from utils import measure_distance, measure_xy_distance

class CameraMovementEstimator():
    def __init__(self, frame):
        self.minimum_distance = 0.5  # 允许捕获缓慢平稳的镜头平移
        self.smoothing_window = 5  # 运动平滑窗口
        
        # 优化光流参数
        self.lk_params = dict(
            winSize = (21, 21),  # 增大窗口以获得更稳定的跟踪
            maxLevel = 3,  # 增加金字塔层数
            criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03)  # 增加迭代次数
        )

        first_frame_grayscale = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 特征点掩码仅覆盖静态背景区域（上方广告牌/看台下沿、底部替补席），避开中央草坪球员和右上角记分牌
        h, w = first_frame_grayscale.shape[:2]
        mask_features = np.zeros_like(first_frame_grayscale)
        # 上方静态广告牌与看台区域（避开右上角黑色遮挡块 x > 0.6*w, y < 0.16*h）
        mask_features[int(0.16 * h):int(0.32 * h), :] = 1
        mask_features[0:int(0.16 * h), 0:int(0.58 * w)] = 1
        # 底部静态广告牌/边线外区域
        mask_features[int(0.90 * h):h, :] = 1

        self.features = dict(
            maxCorners = 200,  # 增加特征点数量
            qualityLevel = 0.2,  # 降低质量阈值以获得更多特征点
            minDistance = 5,  # 增加最小距离以避免特征点过于密集
            blockSize = 9,  # 增大块大小
            mask = mask_features
        )
        
        # 运动历史记录
        self.movement_history = deque(maxlen=10)
        
    def smooth_movement(self, movements):
        """平滑相机运动数据"""
        if len(movements) < 3:
            return movements
        
        smoothed = []
        for i in range(len(movements)):
            start_idx = max(0, i - self.smoothing_window // 2)
            end_idx = min(len(movements), i + self.smoothing_window // 2 + 1)
            window = movements[start_idx:end_idx]
            
            # 计算加权平均，最近的帧权重更大
            weights = np.linspace(0.5, 1.0, len(window))
            weights = weights / np.sum(weights)
            
            avg_x = np.average([m[0] for m in window], weights=weights)
            avg_y = np.average([m[1] for m in window], weights=weights)
            smoothed.append([avg_x, avg_y])
        
        return smoothed
    
    def filter_outliers(self, movements, threshold=15.0):
        """过滤异常运动值"""
        if len(movements) < 3:
            return movements
        
        filtered = []
        for i in range(len(movements)):
            if i == 0 or i == len(movements) - 1:
                filtered.append(movements[i])
                continue
            
            # 检查与前后的差异
            prev_diff = measure_distance(movements[i], movements[i-1])
            next_diff = measure_distance(movements[i], movements[i+1])
            
            # 如果当前帧与前后帧差异都很大，可能是异常值
            if prev_diff > threshold and next_diff > threshold:
                # 使用前后帧的平均值
                avg_x = (movements[i-1][0] + movements[i+1][0]) / 2
                avg_y = (movements[i-1][1] + movements[i+1][1]) / 2
                filtered.append([avg_x, avg_y])
            else:
                filtered.append(movements[i])
        
        return filtered

    def add_adjust_positions_to_tracks(self, tracks, camera_movement_per_frame):
        """使用累计相机位移将每帧像素位置对齐回第0帧坐标系"""
        cam_arr = np.array(camera_movement_per_frame, dtype=np.float64)
        if len(cam_arr) > 0:
            # movement_x = old_x - new_x：相机右移为正，静态目标在画面中左移
            # 因此对齐回第0帧坐标需要加上累计位移
            cumulative_movement = np.cumsum(cam_arr, axis=0)
        else:
            cumulative_movement = np.zeros((0, 2), dtype=np.float64)

        for object, object_tracks in tracks.items():
            for frame_num, track in enumerate(object_tracks):
                for track_id, track_info in track.items():
                    position = track_info['position']
                    if frame_num < len(cumulative_movement):
                        cum_x, cum_y = cumulative_movement[frame_num]
                        position_adjusted = (position[0] + cum_x, position[1] + cum_y)
                        tracks[object][frame_num][track_id]['position_adjusted'] = position_adjusted
                    else:
                        tracks[object][frame_num][track_id]['position_adjusted'] = position

    def get_camera_movement(self, frames, read_from_stub=False, stub_path=None):
        # 读取缓存
        if read_from_stub and stub_path is not None and os.path.exists(stub_path):
            try:
                with open(stub_path, 'rb') as f:
                    camera_movement = pickle.load(f)
                print("成功从缓存加载相机运动数据")
                return camera_movement
            except (pickle.UnpicklingError, ModuleNotFoundError, EOFError) as e:
                print(f"相机运动缓存文件损坏或版本不兼容，重新生成: {e}")
                # 删除损坏的缓存文件
                if os.path.exists(stub_path):
                    os.remove(stub_path)

        camera_movement = [[0, 0]] * len(frames)
        
        if len(frames) < 2:
            return camera_movement

        old_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
        old_features = cv2.goodFeaturesToTrack(old_gray, **self.features)
        
        if old_features is None:
            old_features = np.array([]).reshape(0, 1, 2)

        for frame_num in range(1, len(frames)):
            frame_gray = cv2.cvtColor(frames[frame_num], cv2.COLOR_BGR2GRAY)
            
            if len(old_features) > 0:
                new_features, status, error = cv2.calcOpticalFlowPyrLK(
                    old_gray, frame_gray, old_features, None, **self.lk_params
                )
                
                # 过滤掉跟踪失败的特征点
                good_old = old_features[status == 1]
                good_new = new_features[status == 1]
                
                if len(good_old) > 0 and len(good_new) > 0:
                    # 计算所有特征点的运动
                    movements = []
                    for old_pt, new_pt in zip(good_old, good_new):
                        old_point = old_pt.ravel()
                        new_point = new_pt.ravel()
                        
                        distance = measure_distance(new_point, old_point)
                        if distance > self.minimum_distance:
                            movement_x, movement_y = measure_xy_distance(old_point, new_point)
                            movements.append([movement_x, movement_y])
                    
                    if movements:
                        # 使用中值滤波去除异常值
                        movements = np.array(movements)
                        median_movement_x = np.median(movements[:, 0])
                        median_movement_y = np.median(movements[:, 1])
                        
                        # 计算运动的标准差，用于异常值检测
                        std_x = np.std(movements[:, 0])
                        std_y = np.std(movements[:, 1])
                        
                        # 只保留在合理范围内的运动（避免std=0时全部被过滤）
                        tol_x = max(2.0 * std_x, 0.5)
                        tol_y = max(2.0 * std_y, 0.5)
                        valid_movements = []
                        for movement in movements:
                            if (abs(movement[0] - median_movement_x) <= tol_x and 
                                abs(movement[1] - median_movement_y) <= tol_y):
                                valid_movements.append(movement)
                        
                        if valid_movements:
                            valid_movements = np.array(valid_movements)
                            camera_movement[frame_num] = [
                                np.mean(valid_movements[:, 0]),
                                np.mean(valid_movements[:, 1])
                            ]
                
                # 定期补充特征点，避免镜头持续平移导致特征点全部移出画面或老化
                if len(good_new) > 30 and frame_num % 10 != 0:
                    old_features = good_new.reshape(-1, 1, 2)
                else:
                    old_features = cv2.goodFeaturesToTrack(frame_gray, **self.features)
                    if old_features is None:
                        old_features = np.array([]).reshape(0, 1, 2)
            else:
                # 重新检测特征点
                old_features = cv2.goodFeaturesToTrack(frame_gray, **self.features)
                if old_features is None:
                    old_features = np.array([]).reshape(0, 1, 2)
            
            old_gray = frame_gray.copy()
        
        # 平滑和过滤运动数据
        camera_movement = self.smooth_movement(camera_movement)
        camera_movement = self.filter_outliers(camera_movement)
        
        # 保存缓存
        if stub_path is not None:
            with open(stub_path, 'wb') as f:
                pickle.dump(camera_movement, f)

        return camera_movement

    def draw_camera_movement(self, frames, camera_movement_per_frame):
        output_frames = []

        for frame_num, frame in enumerate(frames):
            frame = frame.copy()

            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (500, 120), (255, 255, 255), -1)
            alpha = 0.7
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

            if frame_num < len(camera_movement_per_frame):
                x_movement, y_movement = camera_movement_per_frame[frame_num]
                movement_magnitude = np.sqrt(x_movement**2 + y_movement**2)
                
                # 根据运动幅度设置颜色
                if movement_magnitude > 10:
                    color = (0, 0, 255)  # 红色 - 大运动
                elif movement_magnitude > 5:
                    color = (0, 255, 255)  # 黄色 - 中等运动
                else:
                    color = (0, 255, 0)  # 绿色 - 小运动
                
                cv2.putText(frame, f"相机运动 X: {x_movement:.2f}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                cv2.putText(frame, f"相机运动 Y: {y_movement:.2f}", (10, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                cv2.putText(frame, f"运动幅度: {movement_magnitude:.2f}", (10, 90), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

            output_frames.append(frame)

        return output_frames