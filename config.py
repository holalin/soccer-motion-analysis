"""
足球运动视频分析配置文件
包含所有算法参数和阈值设置
"""

class Config:
    """主配置类"""
    
    # 视频处理参数
    FRAME_RATE = 30
    VIDEO_QUALITY = 0.8
    
    # 目标跟踪参数
    TRACKING_CONFIDENCE_THRESHOLD = 0.5
    TRACKING_NMS_THRESHOLD = 0.4
    TRACKING_MAX_AGE = 30
    TRACKING_MIN_HITS = 3
    
    # 相机运动估算参数
    CAMERA_MOVEMENT = {
        'minimum_distance': 3,  # 最小运动距离阈值
        'smoothing_window': 5,  # 运动平滑窗口
        'max_corners': 200,  # 最大特征点数量
        'quality_level': 0.2,  # 特征点质量阈值
        'min_distance': 5,  # 特征点最小距离
        'block_size': 9,  # 特征点块大小
        'win_size': (21, 21),  # 光流窗口大小
        'max_level': 3,  # 金字塔层数
        'criteria_iterations': 20,  # 迭代次数
        'outlier_threshold': 15.0,  # 异常值阈值
    }
    
    # 速度和距离估算参数
    SPEED_DISTANCE = {
        'frame_window': 5,  # 时间窗口大小
        'smoothing_window': 7,  # 位置平滑窗口
        'min_speed_threshold': 0.5,  # 最小速度阈值 (km/h)
        'max_speed_threshold': 40.0,  # 最大速度阈值 (km/h)
        'speed_filter_threshold': 10.0,  # 速度滤波阈值
        'interpolation_max_gap': 5,  # 最大插值间隔
    }
    
    # 视图变换参数
    VIEW_TRANSFORM = {
        'court_width': 68,  # 球场宽度 (米)
        'court_length': 105,  # 球场长度 (米)
        'boundary_tolerance': 10,  # 边界容差
        'validation_threshold': 50,  # 验证阈值 (像素)
        'pixel_vertices': [  # 透视变换顶点 (像素坐标)
            [226, 258], 
            [613, 243], 
            [1040, 623], 
            [147, 693]
        ],
    }
    
    # 球队分配参数
    TEAM_ASSIGNMENT = {
        'color_similarity_threshold': 0.8,  # 颜色相似度阈值
        'min_team_size': 3,  # 最小球队大小
        'max_team_size': 15,  # 最大球队大小
    }
    
    # 球权分配参数
    BALL_ASSIGNMENT = {
        'max_distance': 50,  # 最大分配距离 (像素)
        'confidence_threshold': 0.7,  # 置信度阈值
        'time_window': 10,  # 时间窗口 (帧)
    }
    
    # 运动分析参数
    MOTION_ANALYSIS = {
        'sprint_threshold': 20,  # 冲刺速度阈值 (km/h)
        'walk_threshold': 5,  # 行走速度阈值 (km/h)
        'heatmap_resolution': 50,  # 热力图分辨率
        'efficiency_threshold': 0.3,  # 运动效率阈值
    }
    
    # 性能指标参数
    PERFORMANCE_METRICS = {
        'high_intensity_threshold': 20,  # 高强度阈值 (km/h)
        'work_rate_unit': 'm/min',  # 工作率单位
        'metabolic_power_factor': 0.1,  # 代谢功率因子
    }
    
    # 可视化参数
    VISUALIZATION = {
        'speed_bar_length': 50,  # 速度条长度
        'text_scale': 0.4,  # 文字大小
        'text_thickness': 1,  # 文字粗细
        'overlay_alpha': 0.7,  # 覆盖层透明度
        'chart_dpi': 300,  # 图表分辨率
        'chart_figsize': (15, 10),  # 图表尺寸
    }
    
    # 输出参数
    OUTPUT = {
        'video_format': 'avi',  # 视频格式
        'video_codec': 'XVID',  # 视频编码
        'json_indent': 2,  # JSON缩进
        'encoding': 'utf-8',  # 文件编码
    }
    
    # 文件路径
    PATHS = {
        'input_video': 'input_videos/test4.mp4',
        'output_video': 'output_videos/output_video.avi',
        'track_stubs': 'stubs/track_stubs.pkl',
        'camera_movement_stubs': 'stubs/camera_movement_stub.pkl',
        'model_path': 'models/best.pt',
        'statistics_output': 'output_analysis/match_statistics.json',
        'visualization_output': 'output_analysis/performance_analysis.png',
    }
    
    # 调试参数
    DEBUG = {
        'verbose': True,  # 详细输出
        'save_intermediate': False,  # 保存中间结果
        'show_plots': False,  # 显示图表
        'log_level': 'INFO',  # 日志级别
    }
    
    @classmethod
    def get_camera_movement_params(cls):
        """获取相机运动估算参数"""
        return cls.CAMERA_MOVEMENT
    
    @classmethod
    def get_speed_distance_params(cls):
        """获取速度和距离估算参数"""
        return cls.SPEED_DISTANCE
    
    @classmethod
    def get_view_transform_params(cls):
        """获取视图变换参数"""
        return cls.VIEW_TRANSFORM
    
    @classmethod
    def get_motion_analysis_params(cls):
        """获取运动分析参数"""
        return cls.MOTION_ANALYSIS
    
    @classmethod
    def get_visualization_params(cls):
        """获取可视化参数"""
        return cls.VISUALIZATION
    
    @classmethod
    def update_config(cls, **kwargs):
        """更新配置参数"""
        for key, value in kwargs.items():
            if hasattr(cls, key):
                setattr(cls, key, value)
            else:
                print(f"警告: 未知配置项 '{key}'")
    
    @classmethod
    def print_config(cls):
        """打印当前配置"""
        print("=== 当前配置 ===")
        for attr_name in dir(cls):
            if not attr_name.startswith('_') and not callable(getattr(cls, attr_name)):
                attr_value = getattr(cls, attr_name)
                if isinstance(attr_value, dict):
                    print(f"{attr_name}:")
                    for k, v in attr_value.items():
                        print(f"  {k}: {v}")
                else:
                    print(f"{attr_name}: {attr_value}")
        print("================")

# 预设配置
class PresetConfigs:
    """预设配置类"""
    
    @staticmethod
    def high_accuracy():
        """高精度配置 - 更精确但更慢"""
        Config.update_config(
            CAMERA_MOVEMENT={
                **Config.CAMERA_MOVEMENT,
                'minimum_distance': 2,
                'smoothing_window': 7,
                'max_corners': 300,
                'quality_level': 0.15,
            },
            SPEED_DISTANCE={
                **Config.SPEED_DISTANCE,
                'frame_window': 3,
                'smoothing_window': 9,
                'speed_filter_threshold': 8.0,
            },
            DEBUG={'verbose': True, 'save_intermediate': True}
        )
    
    @staticmethod
    def fast_processing():
        """快速处理配置 - 更快但精度稍低"""
        Config.update_config(
            CAMERA_MOVEMENT={
                **Config.CAMERA_MOVEMENT,
                'minimum_distance': 5,
                'smoothing_window': 3,
                'max_corners': 100,
                'quality_level': 0.3,
            },
            SPEED_DISTANCE={
                **Config.SPEED_DISTANCE,
                'frame_window': 7,
                'smoothing_window': 5,
                'speed_filter_threshold': 12.0,
            },
            DEBUG={'verbose': False, 'save_intermediate': False}
        )
    
    @staticmethod
    def balanced():
        """平衡配置 - 精度和速度的平衡"""
        # 使用默认配置
        pass

# 视频处理配置文件

# 速度和距离估算参数
SPEED_ESTIMATION = {
    'frame_window': 5,  # 时间窗口大小
    'frame_rate': 30,   # 视频帧率
    'smoothing_window': 7,  # 位置平滑窗口
    'min_speed_threshold': 0.5,  # 最小速度阈值 (km/h)
    'max_speed_threshold': 40.0,  # 最大速度阈值 (km/h)
    'speed_filter_threshold': 10.0,  # 速度滤波阈值 (km/h)
}

# 视频显示参数
DISPLAY = {
    'show_time': True,  # 显示时间
    'show_legend': True,  # 显示图例
    'show_player_id': True,  # 显示球员ID
    'show_speed_bar': True,  # 显示速度条
    'show_status': True,  # 显示运动状态
    'info_box_width': 100,  # 信息框宽度
    'info_box_height': 60,  # 信息框高度
    'compact_mode': True,  # 紧凑模式
    'show_minimal_info': True,  # 显示最简信息
    'transparent_background': True,  # 半透明背景
    'position_offset': 30,  # 位置偏移量
}

# 速度状态分类
SPEED_STATUS = {
    'sprint_threshold': 20.0,  # 冲刺阈值 (km/h)
    'jog_threshold': 10.0,     # 慢跑阈值 (km/h)
    'walk_threshold': 0.5,     # 行走阈值 (km/h)
}

# 颜色配置
COLORS = {
    'sprint': (0, 255, 0),      # 绿色 - 冲刺
    'jog': (0, 255, 255),       # 黄色 - 慢跑
    'walk': (255, 255, 255),    # 白色 - 行走
    'background': (0, 0, 0),    # 黑色背景
    'border': (255, 255, 255),  # 白色边框
    'speed_bar_bg': (100, 100, 100),  # 速度条背景色
    'transparent_bg': (0, 0, 0, 128),  # 半透明背景
    'text_shadow': (0, 0, 0),   # 文字阴影
    'highlight': (255, 255, 0), # 高亮色
}

# 输出配置
OUTPUT = {
    'video_fps': 30,  # 输出视频帧率
    'video_quality': 95,  # 视频质量 (0-100)
    'save_statistics': True,  # 保存统计信息
    'save_heatmap': True,  # 保存热力图
} 