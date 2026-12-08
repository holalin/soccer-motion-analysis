from utils import read_video, save_video
from utils.analysis_utils import MotionAnalyzer, PerformanceMetrics
from trackers import Tracker
import cv2
import numpy as np
from team_assigner import TeamAssigner
from player_ball_assigner import PlayerBallAssigner
from camera_movement_estimator import CameraMovementEstimator
from view_transformer import ViewTransformer
from speed_and_distance_estimator import SpeedAndDistance_Estimator
import os

def main():
    print("开始足球运动视频分析...")
    
    # 读取视频
    print("正在读取视频...")
    video_frames = read_video('input_videos/test4.mp4')
    print(f"视频帧数: {len(video_frames)}")

    # 目标跟踪
    print("正在进行目标跟踪...")
    tracker = Tracker('models/best.pt')
    tracks = tracker.get_object_tracks(video_frames,
                                       read_from_stub=True,
                                       stub_path='stubs/track_stubs.pkl')
    
    # 获取目标位置
    tracker.add_position_to_tracks(tracks)
    print("目标跟踪完成")

    # 相机运动估算
    print("正在估算相机运动...")
    camera_movement_estimator = CameraMovementEstimator(video_frames[0])
    camera_movement_per_frame = camera_movement_estimator.get_camera_movement(video_frames,
                                                                                read_from_stub=True,
                                                                                stub_path='stubs/camera_movement_stub.pkl')
    camera_movement_estimator.add_adjust_positions_to_tracks(tracks, camera_movement_per_frame)
    print("相机运动估算完成")

    # 视图变换
    print("正在进行视图变换...")
    view_transformer = ViewTransformer()
    view_transformer.add_transformed_position_to_tracks(tracks)
    print("视图变换完成")

    # 球位置插值
    print("正在插值球的位置...")
    tracks["ball"] = tracker.interpolate_ball_positions(tracks["ball"])

    # 速度和距离估算
    print("正在计算速度和距离...")
    speed_and_distance_estimator = SpeedAndDistance_Estimator()
    speed_and_distance_estimator.add_speed_and_distance_to_tracks(tracks)
    print("速度和距离计算完成")

    # 球队分配（寻找第一帧有足够球员的帧进行球衣聚类）
    print("正在分配球队...")
    team_assigner = TeamAssigner()
    init_frame_idx = next((i for i, p in enumerate(tracks['players']) if len(p) >= 2), 0)
    team_assigner.assign_team_color(video_frames[init_frame_idx], tracks['players'][init_frame_idx])
    
    for frame_num, player_track in enumerate(tracks['players']):
        for player_id, track in player_track.items():
            team = team_assigner.get_player_team(video_frames[frame_num],   
                                                 track['bbox'],
                                                 player_id)
            tracks['players'][frame_num][player_id]['team'] = team 
            tracks['players'][frame_num][player_id]['team_color'] = team_assigner.team_colors[team]
    print("球队分配完成")

    # 球权分配
    print("正在分配球权...")
    player_assigner = PlayerBallAssigner()
    team_ball_control = []
    for frame_num, player_track in enumerate(tracks['players']):
        if 1 in tracks['ball'][frame_num]:  # 检查球是否存在
            ball_bbox = tracks['ball'][frame_num][1]['bbox']
            assigned_player = player_assigner.assign_ball_to_player(player_track, ball_bbox)

            if assigned_player != -1:
                tracks['players'][frame_num][assigned_player]['has_ball'] = True
                team_ball_control.append(tracks['players'][frame_num][assigned_player]['team'])
            else:
                if team_ball_control:  # 确保列表不为空
                    team_ball_control.append(team_ball_control[-1])
                else:
                    team_ball_control.append(0)
        else:
            if team_ball_control:  # 确保列表不为空
                team_ball_control.append(team_ball_control[-1])
            else:
                team_ball_control.append(0)
    
    team_ball_control = np.array(team_ball_control)
    print("球权分配完成")

    # 运动分析
    print("正在进行运动分析...")
    motion_analyzer = MotionAnalyzer()
    performance_metrics = PerformanceMetrics()
    
    # 计算球员统计信息
    player_stats = motion_analyzer.calculate_player_statistics(tracks)
    
    # 计算球队统计信息
    team_stats = motion_analyzer.calculate_team_statistics(tracks, team_ball_control)
    
    # 分析球的运动
    ball_stats = motion_analyzer.analyze_ball_movement(tracks['ball'])
    
    # 导出统计信息
    print("正在导出统计信息...")
    if not os.path.exists('output_analysis'):
        os.makedirs('output_analysis')
    
    # 合并所有统计信息
    all_stats = {
        'player_statistics': player_stats,
        'team_statistics': team_stats,
        'ball_statistics': ball_stats,
        'analysis_parameters': {
            'frame_rate': motion_analyzer.frame_rate,
            'field_dimensions': motion_analyzer.field_dimensions,
            'total_frames': len(video_frames)
        }
    }
    
    motion_analyzer.export_statistics(all_stats, 'output_analysis/match_statistics.json')
    
    # 创建可视化图表
    print("正在生成可视化图表...")
    motion_analyzer.create_visualization(player_stats, 'output_analysis/performance_analysis.png')
    
    # 打印关键统计信息
    print("\n=== 比赛统计摘要 ===")
    print(f"总帧数: {len(video_frames)}")
    print(f"视频时长: {len(video_frames) / 30:.1f} 秒")
    
    if player_stats:
        avg_speeds = [stats['average_speed'] for stats in player_stats.values()]
        avg_distances = [stats['total_distance'] for stats in player_stats.values()]
        
        print(f"球员平均速度: {np.mean(avg_speeds):.1f} km/h")
        print(f"球员平均跑动距离: {np.mean(avg_distances):.1f} m")
        print(f"最高速度: {np.max(avg_speeds):.1f} km/h")
        print(f"最长跑动距离: {np.max(avg_distances):.1f} m")
    
    if ball_stats:
        print(f"球的总移动距离: {ball_stats['total_distance']:.1f} m")
        print(f"球的平均速度: {ball_stats['average_speed']:.1f} km/h")

    # 绘制输出
    print("正在生成输出视频...")
    output_video_frames = tracker.draw_annotations(video_frames, tracks, team_ball_control)

    # 绘制相机运动
    output_video_frames = camera_movement_estimator.draw_camera_movement(output_video_frames, camera_movement_per_frame)
   
    # 绘制速度和距离
    output_video_frames = speed_and_distance_estimator.draw_speed_and_distance(output_video_frames, tracks)
   
    # 保存视频（与输入视频30FPS保持一致）
    print("正在保存输出视频...")
    save_video(output_video_frames, 'output_videos/output_video.avi', fps=30)
    
    print("分析完成！")
    print("输出文件:")
    print("- 视频: output_videos/output_video.avi")
    print("- 统计: output_analysis/match_statistics.json")
    print("- 图表: output_analysis/performance_analysis.png")

if __name__ == '__main__':
    main() 
    