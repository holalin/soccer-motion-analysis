import numpy as np 
import cv2

class ViewTransformer():
    def __init__(self):
        # 标准足球场尺寸（米）
        self.court_width = 68.0  # 球场宽度（远边线到近边线）
        self.court_length = 105.0  # 标准全场长度
        # 当前4个标定顶点实际覆盖区域：中线到右侧禁区线 (52.5 - 16.5 = 36.0 米)
        self.calibrated_length = 36.0
        
        # 透视变换顶点（第0帧像素坐标，顺序：左上、右上、右下、左下）
        self.pixel_vertices = np.array([
            [226, 258],   # 中线 × 远边线
            [613, 243],   # 右禁区线 × 远边线
            [1040, 623],  # 右禁区线 × 近边线
            [147, 693]    # 中线 × 近边线
        ], dtype=np.float32)
        
        # 与像素顶点一一对应的真实球场坐标（米），以中线×远边线为原点(0, 0)
        self.target_vertices = np.array([
            [0.0, 0.0],
            [self.calibrated_length, 0.0],
            [self.calibrated_length, self.court_width],
            [0.0, self.court_width]
        ], dtype=np.float32)

        # 计算透视变换矩阵
        self.perspective_transformer = cv2.getPerspectiveTransform(self.pixel_vertices, self.target_vertices)
        
        # 计算逆变换矩阵（用于验证）
        self.inverse_transformer = cv2.getPerspectiveTransform(self.target_vertices, self.pixel_vertices)
        
        # 边界容差（米）
        self.boundary_tolerance = 15.0
        
    def is_point_inside_field(self, point):
        """检查像素点是否位于球场平面有效区域（允许外推到标定四边形之外）"""
        if point is None:
            return False
        x, y = float(point[0]), float(point[1])
        # 仅排除明显在看台/地平线以上或极端越界的点，避免透视发散
        if y < 180 or y > 1200 or x < -600 or x > 2000:
            return False
        return True
    
    def transform_point(self, point):
        """转换单个点坐标"""
        if point is None:
            return None
            
        point = np.array(point, dtype=np.float32)
        
        # 检查点是否在球场内
        if not self.is_point_inside_field(point):
            return None

        try:
            # 重塑点坐标以符合OpenCV要求
            reshaped_point = point.reshape(-1, 1, 2).astype(np.float32)
            transformed_point = cv2.perspectiveTransform(reshaped_point, self.perspective_transformer)
            
            # 检查转换结果是否有效
            result = transformed_point.reshape(-1, 2)
            if np.any(np.isnan(result)) or np.any(np.isinf(result)):
                return None
                
            return result
        except Exception as e:
            print(f"坐标转换错误: {e}")
            return None
    
    def transform_point_with_interpolation(self, point, confidence=1.0):
        """带插值的坐标转换"""
        if point is None:
            return None
            
        # 主要转换
        main_transform = self.transform_point(point)
        
        if main_transform is not None and confidence > 0.8:
            return main_transform
        
        # 如果置信度低或转换失败，尝试插值
        if confidence < 0.8:
            # 使用历史位置进行插值（这里简化处理）
            return main_transform
        
        return main_transform
    
    def validate_transformation(self, original_point, transformed_point):
        """验证转换结果的合理性"""
        if transformed_point is None:
            return False
            
        # 检查转换后的坐标是否在合理范围内
        x, y = transformed_point[0]
        
        # 检查是否在全场合理范围内（以中线为x=0，左右各约52.5m，加容差）
        half_len = self.court_length / 2.0
        if (x < -half_len - self.boundary_tolerance or
            x > half_len + self.boundary_tolerance or
            y < -self.boundary_tolerance or
            y > self.court_width + self.boundary_tolerance):
            return False
            
        # 检查转换是否合理（通过逆变换验证）
        try:
            inverse_point = cv2.perspectiveTransform(
                transformed_point.reshape(-1, 1, 2).astype(np.float32), 
                self.inverse_transformer
            )
            inverse_point = inverse_point.reshape(-1, 2)
            
            # 计算原始点和逆变换点的距离
            distance = np.sqrt((original_point[0] - inverse_point[0, 0])**2 + 
                             (original_point[1] - inverse_point[0, 1])**2)
            
            # 如果距离太大，说明转换可能有问题
            if distance > 50:  # 50像素阈值
                return False
                
        except Exception:
            return False
            
        return True

    def add_transformed_position_to_tracks(self, tracks):
        """为所有轨迹添加转换后的位置"""
        for object, object_tracks in tracks.items():
            for frame_num, track in enumerate(object_tracks):
                for track_id, track_info in track.items():
                    position = track_info.get('position_adjusted')
                    
                    if position is not None:
                        position = np.array(position)
                        
                        # 转换坐标
                        position_transformed = self.transform_point(position)
                        
                        # 验证转换结果
                        if position_transformed is not None:
                            if self.validate_transformation(position, position_transformed):
                                position_transformed = position_transformed.squeeze().tolist()
                                tracks[object][frame_num][track_id]['position_transformed'] = position_transformed
                            else:
                                tracks[object][frame_num][track_id]['position_transformed'] = None
                        else:
                            tracks[object][frame_num][track_id]['position_transformed'] = None
                    else:
                        tracks[object][frame_num][track_id]['position_transformed'] = None
    
    def get_field_dimensions(self):
        """获取球场尺寸信息"""
        return {
            'width': self.court_width,
            'length': self.court_length,
            'area': self.court_width * self.court_length
        }
    
    def calibrate_from_known_points(self, known_pixel_points, known_real_points):
        """从已知点校准透视变换"""
        if len(known_pixel_points) != 4 or len(known_real_points) != 4:
            print("需要4个已知点进行校准")
            return False
            
        try:
            pixel_points = np.array(known_pixel_points, dtype=np.float32)
            real_points = np.array(known_real_points, dtype=np.float32)
            
            # 重新计算透视变换矩阵
            self.perspective_transformer = cv2.getPerspectiveTransform(pixel_points, real_points)
            self.inverse_transformer = cv2.getPerspectiveTransform(real_points, pixel_points)
            
            # 更新顶点
            self.pixel_vertices = pixel_points
            self.target_vertices = real_points
            
            return True
        except Exception as e:
            print(f"校准失败: {e}")
            return False