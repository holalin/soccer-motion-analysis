from ultralytics import YOLO
import supervision as sv
import pickle
import os
import sys 
import cv2
import numpy as np
import pandas as pd
sys.path.append('../')
from utils import get_center_of_bbox, get_bbox_width,get_foot_position

class Tracker:
    def __init__(self, model_path, imgsz=960, conf=0.1, iou=0.5, frame_rate=30):
        self.model = YOLO(model_path)
        self.imgsz = imgsz
        self.conf = conf
        self.iou = iou
        # 降低激活阈值以保留远景/半遮挡球员，同时用连续2帧和45帧丢失缓冲抑制误检和ID跳变
        self.tracker = sv.ByteTrack(
            track_activation_threshold=0.15,
            lost_track_buffer=45,
            minimum_matching_threshold=0.85,
            frame_rate=frame_rate,
            minimum_consecutive_frames=2
        )

    def add_position_to_tracks(sekf,tracks):
        for object, object_tracks in tracks.items():
            for frame_num, track in enumerate(object_tracks):
                for track_id, track_info in track.items():
                    bbox = track_info['bbox']
                    if object == 'ball':
                        position= get_center_of_bbox(bbox)
                    else:
                        position = get_foot_position(bbox)
                    tracks[object][frame_num][track_id]['position'] = position





    def interpolate_ball_positions(self,ball_positions):
        ball_positions = [x.get(1,{}).get('bbox',[]) for x in ball_positions]
        df_ball_positions = pd.DataFrame(ball_positions,columns=['x1','y1','x2','y2'])

        # Interpolate missing values
        df_ball_positions = df_ball_positions.interpolate()
        df_ball_positions = df_ball_positions.bfill()

        ball_positions = [{1: {"bbox":x}} for x in df_ball_positions.to_numpy().tolist()]

        return ball_positions
    

    def detect_frames(self, frames):
        batch_size = 16
        detections = []
        total = len(frames)
        for i in range(0, total, batch_size):
            detections_batch = self.model.predict(
                frames[i:i+batch_size],
                conf=self.conf,
                iou=self.iou,
                imgsz=self.imgsz,
                verbose=False
            )
            detections += detections_batch
            done = min(i + batch_size, total)
            if done == total or (i // batch_size) % 5 == 0:
                print(f"  目标检测进度: {done}/{total} 帧")

        return detections

    def get_object_tracks(self, frames,read_from_stub=False, stub_path=None):
        
        if read_from_stub and stub_path is not None and os.path.exists(stub_path):
            try:
                with open(stub_path,'rb') as f:
                    tracks = pickle.load(f)
                print("成功从缓存加载轨迹数据")
                return tracks
            except (pickle.UnpicklingError, ModuleNotFoundError, EOFError) as e:
                print(f"缓存文件损坏或版本不兼容，重新生成: {e}")
                # 删除损坏的缓存文件
                if os.path.exists(stub_path):
                    os.remove(stub_path)
        

        detections = self.detect_frames(frames)

        tracks={
            "players":[],
            "referees":[],
            "ball":[]
        }

        for frame_num, detection in enumerate(detections):
            cls_names = detection.names
            cls_names_inv = {v:k for k,v in cls_names.items()}

            # Covert to supervision Detection format
            detection_supervision = sv.Detections.from_ultralytics(detection)

            for object_ind , class_id in enumerate(detection_supervision.class_id):
                if cls_names[class_id] == "goalkeeper":
                    detection_supervision.class_id[object_ind] = cls_names_inv["player"]

            # 仅把球员和裁判送入 ByteTrack，避免球框干扰或污染跟踪器
            ball_cls_id = cls_names_inv['ball']
            non_ball_mask = detection_supervision.class_id != ball_cls_id
            detection_for_tracking = detection_supervision[non_ball_mask]

            # Track Objects
            detection_with_tracks = self.tracker.update_with_detections(detection_for_tracking)
           
            tracks["players"].append({})
            tracks["referees"].append({})
            tracks["ball"].append({})

            for frame_detection in detection_with_tracks:
                bbox = frame_detection[0].tolist()
                cls_id = frame_detection[3]
                track_id = frame_detection[4]

                if cls_id == cls_names_inv['player']:
                    tracks["players"][frame_num][track_id] = {"bbox":bbox}
                
                if cls_id == cls_names_inv['referee']:
                    tracks["referees"][frame_num][track_id] = {"bbox":bbox}

            # 球类只保留当前帧置信度最高的检测框
            best_ball_conf = -1.0
            best_ball_bbox = None
            for frame_detection in detection_supervision:
                bbox = frame_detection[0].tolist()
                conf_val = float(frame_detection[2]) if frame_detection[2] is not None else 0.0
                cls_id = frame_detection[3]

                if cls_id == ball_cls_id and conf_val > best_ball_conf:
                    best_ball_conf = conf_val
                    best_ball_bbox = bbox

            if best_ball_bbox is not None:
                tracks["ball"][frame_num][1] = {"bbox": best_ball_bbox}

        if stub_path is not None:
            with open(stub_path,'wb') as f:
                pickle.dump(tracks,f)    

        return tracks

    def draw_ellipse(self, frame, bbox, color, track_id=None):
        y2 = int(bbox[3])
        x_center, _ = get_center_of_bbox(bbox)
        width = get_bbox_width(bbox)

        cv2.ellipse(
        frame,
        center=(x_center, y2),
        axes=(int(width), int(0.35 * width)),
        angle=0.0,
        startAngle=-45,
        endAngle=235,
        color=color,
        thickness=1,
        lineType=cv2.LINE_4
    )

    # 修改矩形尺寸为更小（宽度32 高度15）
        rectangle_width = 32
        rectangle_height = 15
        x1_rect = x_center - rectangle_width // 2
        x2_rect = x_center + rectangle_width // 2
        y1_rect = (y2 - rectangle_height // 2) + 15  # 保持垂直位置不变
        y2_rect = (y2 + rectangle_height // 2) + 15

        if track_id is not None:
            cv2.rectangle(frame,
                      (int(x1_rect), int(y1_rect)),
                      (int(x2_rect), int(y2_rect)),
                      color,
                      cv2.FILLED)

            # 动态计算文本位置（自动居中）
            text = f"{track_id}"
            font_scale = 0.5  # 调小字号（原0.6）
            font = cv2.FONT_HERSHEY_SIMPLEX
            thickness = 1

        # 获取文本尺寸以精确居中
            (text_w, text_h), _ = cv2.getTextSize(text, font, font_scale, thickness)
            text_x = x_center - text_w // 2
            text_y = y1_rect + (rectangle_height + text_h) // 2

            cv2.putText(
            frame,
            text,
            (int(text_x), int(text_y)),
            font,
            font_scale,
            (0, 0, 0),
            thickness
        )

        return frame

#绘制球上面的三角形
    def draw_traingle(self,frame,bbox,color):
        y= int(bbox[1])
        x,_ = get_center_of_bbox(bbox)

        triangle_points = np.array([
            [x,y],
            [x-10,y-20],
            [x+10,y-20],
        ])
        cv2.drawContours(frame, [triangle_points],0,color, cv2.FILLED)
        cv2.drawContours(frame, [triangle_points],0,(0,0,20), 2)

        return frame


    def draw_team_ball_control(self,frame,frame_num,team_ball_control):
        # Draw a semi-transparent rectaggle 
        # 根据720p分辨率调整到右下角 (防止越界)
        rect_x1, rect_y1 = 800, 600  # 矩形左上角：更靠近右下角
        rect_x2, rect_y2 = 1280, 720 # 矩形右下角：直接使用分辨率最大值            
            
        # 半透明背景矩形
        overlay = frame.copy()
        cv2.rectangle(overlay, (rect_x1, rect_y1), (rect_x2, rect_y2), (255,255,255), -1 )
        alpha = 0.4
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


          # 计算控球率

        team_ball_control_till_frame = team_ball_control[:frame_num+1]
        team_1_num = int(np.sum(team_ball_control_till_frame == 1))
        team_2_num = int(np.sum(team_ball_control_till_frame == 2))
        total = team_1_num + team_2_num            

        if total != 0:  # 避免除以零
            team_1_percent = (team_1_num / total) * 100
            team_2_percent = (team_2_num / total) * 100
        else:
            team_1_percent = team_2_percent = 0.0

        # 调整文字坐标到矩形内部 (基于新的矩形坐标)
        text_x = rect_x1 + 30  # 向右偏移30像素
        text_y1 = rect_y1 + 50 # 第一行文字位置
        text_y2 = rect_y1 + 100 # 第二行文字位置


         # 渲染文字（颜色更醒目）
        cv2.putText(frame, f"Team 1: {team_1_percent:.1f}%", 
               (text_x, text_y1), cv2.FONT_HERSHEY_SIMPLEX, 
               1, (0, 0, 255), 3)  # 红色文字
        cv2.putText(frame, f"Team 2: {team_2_percent:.1f}%", 
               (text_x, text_y2), cv2.FONT_HERSHEY_SIMPLEX, 
               1, (255, 0, 0), 3)  # 蓝色文字

        return frame



    def draw_annotations(self,video_frames, tracks,team_ball_control):
        output_video_frames= []
        for frame_num, frame in enumerate(video_frames):
            frame = frame.copy()
            
            player_dict = tracks["players"][frame_num]
            ball_dict = tracks["ball"][frame_num]
            referee_dict = tracks["referees"][frame_num]
            
            
            # 绘制球员  球员脚下为蓝色
            for track_id, player in player_dict.items():
                color = player.get("team_color",(0, 0, 255))
                frame = self.draw_ellipse(frame, player["bbox"],color,track_id)

                if player.get('has_ball',False):
                    frame = self.draw_traingle(frame, player["bbox"],(0,0,255))

            # 绘制裁判  裁判脚下为黄色
            for _, referee in referee_dict.items():
                frame = self.draw_ellipse(frame, referee["bbox"],(0,255,255))


             # 绘制球
            for track_id, ball in ball_dict.items():
                frame = self.draw_traingle(frame, ball["bbox"],(0,255,0))    

         # 画团队控球率图
            frame = self.draw_team_ball_control(frame, frame_num, team_ball_control)


            output_video_frames.append(frame)

        return output_video_frames