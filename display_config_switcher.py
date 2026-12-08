#!/usr/bin/env python3
"""
显示配置切换器
允许用户在不同显示模式之间切换
"""

import json
import os
from config import DISPLAY, SPEED_STATUS, COLORS

class DisplayConfigSwitcher:
    def __init__(self):
        self.config_file = "config.py"
        self.backup_file = "config_backup.py"
        
    def show_current_config(self):
        """显示当前配置"""
        print("=== 当前显示配置 ===")
        print(f"紧凑模式: {DISPLAY['compact_mode']}")
        print(f"显示时间: {DISPLAY['show_time']}")
        print(f"显示图例: {DISPLAY['show_legend']}")
        print(f"显示球员ID: {DISPLAY['show_player_id']}")
        print(f"显示状态: {DISPLAY['show_status']}")
        print(f"显示速度条: {DISPLAY['show_speed_bar']}")
        print(f"半透明背景: {DISPLAY['transparent_background']}")
        print(f"最简信息: {DISPLAY['show_minimal_info']}")
        print(f"位置偏移: {DISPLAY['position_offset']} 像素")
        
    def switch_to_compact_mode(self):
        """切换到紧凑模式"""
        print("切换到紧凑模式...")
        self._update_config({
            'compact_mode': True,
            'show_minimal_info': True,
            'info_box_width': 80,
            'info_box_height': 50,
            'position_offset': 25
        })
        print("✓ 已切换到紧凑模式")
        
    def switch_to_full_mode(self):
        """切换到完整模式"""
        print("切换到完整模式...")
        self._update_config({
            'compact_mode': False,
            'show_minimal_info': False,
            'info_box_width': 120,
            'info_box_height': 80,
            'position_offset': 40
        })
        print("✓ 已切换到完整模式")
        
    def switch_to_minimal_mode(self):
        """切换到最简模式"""
        print("切换到最简模式...")
        self._update_config({
            'compact_mode': True,
            'show_minimal_info': True,
            'show_player_id': True,
            'show_status': False,
            'show_speed_bar': False,
            'info_box_width': 60,
            'info_box_height': 40,
            'position_offset': 20
        })
        print("✓ 已切换到最简模式")
        
    def switch_to_professional_mode(self):
        """切换到专业模式"""
        print("切换到专业模式...")
        self._update_config({
            'compact_mode': False,
            'show_minimal_info': False,
            'show_player_id': True,
            'show_status': True,
            'show_speed_bar': True,
            'transparent_background': True,
            'info_box_width': 100,
            'info_box_height': 70,
            'position_offset': 35
        })
        print("✓ 已切换到专业模式")
        
    def toggle_time_display(self):
        """切换时间显示"""
        current = DISPLAY['show_time']
        self._update_config({'show_time': not current})
        print(f"时间显示: {'开启' if not current else '关闭'}")
        
    def toggle_legend_display(self):
        """切换图例显示"""
        current = DISPLAY['show_legend']
        self._update_config({'show_legend': not current})
        print(f"图例显示: {'开启' if not current else '关闭'}")
        
    def toggle_transparency(self):
        """切换半透明背景"""
        current = DISPLAY['transparent_background']
        self._update_config({'transparent_background': not current})
        print(f"半透明背景: {'开启' if not current else '关闭'}")
        
    def adjust_position_offset(self, offset):
        """调整位置偏移"""
        self._update_config({'position_offset': offset})
        print(f"位置偏移调整为: {offset} 像素")
        
    def _update_config(self, updates):
        """更新配置文件"""
        # 读取当前配置
        with open(self.config_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 备份原配置
        with open(self.backup_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 更新DISPLAY配置
        for key, value in updates.items():
            # 查找并替换配置项
            pattern = f"'{key}': [^,}}]+"
            replacement = f"'{key}': {value}"
            
            if isinstance(value, str):
                replacement = f"'{key}': '{value}'"
            elif isinstance(value, bool):
                replacement = f"'{key}': {str(value)}"
            else:
                replacement = f"'{key}': {value}"
                
            import re
            content = re.sub(pattern, replacement, content)
        
        # 写回配置文件
        with open(self.config_file, 'w', encoding='utf-8') as f:
            f.write(content)
            
    def restore_backup(self):
        """恢复备份配置"""
        if os.path.exists(self.backup_file):
            with open(self.backup_file, 'r', encoding='utf-8') as f:
                content = f.read()
            with open(self.config_file, 'w', encoding='utf-8') as f:
                f.write(content)
            print("✓ 已恢复备份配置")
        else:
            print("没有找到备份文件")

def main():
    switcher = DisplayConfigSwitcher()
    
    while True:
        print("\n" + "="*50)
        print("显示配置切换器")
        print("="*50)
        switcher.show_current_config()
        print("\n选择操作:")
        print("1. 紧凑模式 (小标签，简洁信息)")
        print("2. 完整模式 (大信息框，详细信息)")
        print("3. 最简模式 (只显示ID和速度)")
        print("4. 专业模式 (半透明，完整信息)")
        print("5. 切换时间显示")
        print("6. 切换图例显示")
        print("7. 切换半透明背景")
        print("8. 调整位置偏移")
        print("9. 恢复备份配置")
        print("0. 退出")
        
        choice = input("\n请输入选择 (0-9): ").strip()
        
        if choice == '1':
            switcher.switch_to_compact_mode()
        elif choice == '2':
            switcher.switch_to_full_mode()
        elif choice == '3':
            switcher.switch_to_minimal_mode()
        elif choice == '4':
            switcher.switch_to_professional_mode()
        elif choice == '5':
            switcher.toggle_time_display()
        elif choice == '6':
            switcher.toggle_legend_display()
        elif choice == '7':
            switcher.toggle_transparency()
        elif choice == '8':
            try:
                offset = int(input("请输入位置偏移像素 (建议20-50): "))
                switcher.adjust_position_offset(offset)
            except ValueError:
                print("请输入有效数字")
        elif choice == '9':
            switcher.restore_backup()
        elif choice == '0':
            print("退出配置切换器")
            break
        else:
            print("无效选择，请重新输入")
        
        input("\n按回车键继续...")

if __name__ == "__main__":
    main() 