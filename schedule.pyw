import os
import re
import tkinter as tk
from tkinter import font as tkfont
from datetime import datetime, time
import json
import subprocess
import threading

class ClassScheduleApp:
    def __init__(self, root):
        self.root = root
        self.root.title("课程表")
        
        # 获取屏幕尺寸
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        
        # 设置窗口属性
        self.setup_window()
        
        # 初始化数据
        self.days = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        self.sections = ["早自习", "上午", "下午", "晚自习", "值日生"]  # 新增值日生栏目
        self.section_classes = [1, 5, 4, 2, 1]  # 值日生栏目占1个课程位置
        
        # 计算字体大小
        self.calculate_font_sizes()
        
        # 加载课程表和时间表
        self.load_data()
        
        # 加载值日生数据
        self.load_duty_student()
        
        # 创建界面
        self.setup_ui()
        
        # 更新显示
        self.update_display()
        
        # 每隔一分钟检查一次时间更新
        self.root.after(60000, self.check_time_update)
        # 每隔一分钟检查一次关机时间
        self.root.after(60000, self.check_shutdown_time)
        
        self.shutdown_timer = None
        self.shutdown_window = None
    
    def calculate_font_sizes(self):
        # 根据屏幕宽度计算基础字体大小
        base_font_size = max(10, int(self.screen_width / 80))
        
        # 设置不同元素的字体大小
        self.title_font_size = base_font_size + 4
        self.section_font_size = base_font_size + 2
        self.class_font_size = base_font_size
    
    def setup_window(self):
        # 计算窗口尺寸和位置
        window_width = int(self.screen_width / 2)
        window_height = int(self.screen_height * 0.1)
        window_x = self.screen_width - window_width
        window_y = 0
        
        # 设置窗口几何属性
        self.root.geometry(f"{window_width}x{window_height}+{window_x}+{window_y}")
        
        # 设置窗口始终置底
        self.root.attributes('-toolwindow', True)
        self.root.attributes('-topmost', False)
        
        # 设置背景和前景颜色
        self.root.configure(bg='blue')
        
        # 移除窗口装饰
        self.root.overrideredirect(True)
    
    def load_duty_student(self):
        """加载值日生数据"""
        # 确保目录存在
        os.makedirs("C:\\zrs", exist_ok=True)
        
        # 加载值日生名单
        zrs_path = "C:\\zrs\\zrs.txt"
        if not os.path.exists(zrs_path):
            # 创建默认值日生名单
            default_zrs = ["张三", "李四", "王五", "赵六", "钱七"]
            with open(zrs_path, 'w', encoding='utf-8') as f:
                for name in default_zrs:
                    f.write(name + "\n")
        
        with open(zrs_path, 'r', encoding='utf-8') as f:
            self.duty_students = [line.strip() for line in f.readlines() if line.strip()]
        
        # 加载当前值日生和最后更新日期
        dqzrs_path = "C:\\zrs\\dqzrs.txt"
        if not os.path.exists(dqzrs_path):
            # 初始化当前值日生和日期
            self.current_duty_student = self.duty_students[0] if self.duty_students else "无"
            self.last_update_date = "2000-01-01"  # 很旧的日期，确保第一次会更新
            self.save_duty_student()
        else:
            with open(dqzrs_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if '|' in content:
                    self.last_update_date, self.current_duty_student = content.split('|', 1)
                else:
                    self.current_duty_student = self.duty_students[0] if self.duty_students else "无"
                    self.last_update_date = "2000-01-01"
                    self.save_duty_student()
        
        # 检查是否需要更新值日生
        self.update_duty_student_if_needed()
    
    def update_duty_student_if_needed(self):
        """检查并更新值日生"""
        now = datetime.now()
        weekday = now.weekday()  # 0=周一, 6=周日
        current_date = now.strftime("%Y-%m-%d")
        
        # 只有在周一到周五且日期变化时才更新
        if weekday < 5 and current_date != self.last_update_date:
            # 找到当前值日生在列表中的位置
            current_index = -1
            if self.current_duty_student in self.duty_students:
                current_index = self.duty_students.index(self.current_duty_student)
            
            # 轮换到上一位
            if current_index >= 0 and len(self.duty_students) > 1:
                next_index = (current_index - 1) % len(self.duty_students)
                self.current_duty_student = self.duty_students[next_index]
            elif self.duty_students:
                self.current_duty_student = self.duty_students[0]
            else:
                self.current_duty_student = "无"
            
            # 更新日期
            self.last_update_date = current_date
            self.save_duty_student()
    
    def save_duty_student(self):
        """保存当前值日生信息"""
        dqzrs_path = "C:\\zrs\\dqzrs.txt"
        with open(dqzrs_path, 'w', encoding='utf-8') as f:
            f.write(f"{self.last_update_date}|{self.current_duty_student}")
    
    def load_data(self):
        # 确保目录存在
        os.makedirs("C:\\classes", exist_ok=True)
        
        # 加载或创建课程表
        classlist_path = "C:\\classes\\classlist.txt"
        if not os.path.exists(classlist_path):
            self.create_default_classlist(classlist_path)
        
        with open(classlist_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # 解析课程表
        self.schedule = {}
        days_data = content.split('**')
        for day_data in days_data:
            if not day_data:
                continue
            parts = day_data.split('|')
            if len(parts) >= 5:  # 确保有足够的部分
                day_name = parts[0]
                self.schedule[day_name] = {
                    "早自习": parts[1],
                    "上午": parts[2],
                    "下午": parts[3],
                    "晚自习": parts[4] if len(parts) > 4 else ""
                }
        
        # 加载或创建时间表
        timetable_path = "C:\\classes\\timetable.txt"
        if not os.path.exists(timetable_path):
            self.create_default_timetable(timetable_path)
        
        with open(timetable_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # 解析时间表
        self.timetable = {}
        time_groups = content.split('**')
        if len(time_groups) >= 3:
            # 星期一到星期五的上午段时间
            mon_fri_morning = time_groups[0].split('|')
            # 星期一到星期四下午段时间
            mon_thu_afternoon = time_groups[1].split('|')
            # 星期五下午段时间
            fri_afternoon = time_groups[2].split('|')
            
            self.timetable = {
                "星期一": mon_fri_morning + mon_thu_afternoon[:4] + mon_thu_afternoon[4:6],
                "星期二": mon_fri_morning + mon_thu_afternoon[:4] + mon_thu_afternoon[4:6],
                "星期三": mon_fri_morning + mon_thu_afternoon[:4] + mon_thu_afternoon[4:6],
                "星期四": mon_fri_morning + mon_thu_afternoon[:4] + mon_thu_afternoon[4:6],
                "星期五": mon_fri_morning + fri_afternoon + ["", ""]  # 星期五没有晚自习，用空字符串填充
            }
    
    def create_default_classlist(self, path):
        default_data = "星期一|无|数数物语英|政化班自|生化**星期二|语|英化物生数|语选选自|语语**星期三|英|数英T语化|体地政自|物政**星期四|语|英语语体音|物史数自|数数**星期五|英|数物地语语|生史英无|自自"
        with open(path, 'w', encoding='utf-8') as f:
            f.write(default_data)
    
    def create_default_timetable(self, path):
        default_data = "7:20-7:50|8:00-8:40|8:50-9:30|10:00-10:40|10:50-11:30|11:40-12:00**14:20-15:00|15:10-15:50|16:00-16:40|16:50-17:20|18:30-19:20|19:30-20:30**14:00-14:40|14:50-15:30|15:40-16:20"
        with open(path, 'w', encoding='utf-8') as f:
            f.write(default_data)
    
    def setup_ui(self):
        # 创建主框架
        main_frame = tk.Frame(self.root, bg='blue')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建课程显示框架
        self.class_frame = tk.Frame(main_frame, bg='blue')
        self.class_frame.pack(fill=tk.BOTH, expand=True)
        
        # 配置网格权重（现在是5列）
        for i in range(5):  # 改为5列
            self.class_frame.columnconfigure(i, weight=1)
        self.class_frame.rowconfigure(0, weight=1)
        self.class_frame.rowconfigure(1, weight=2)
    
    def update_display(self):
        # 清除现有内容
        for widget in self.class_frame.winfo_children():
            widget.destroy()
        
        # 获取当前日期和时间
        now = datetime.now()
        weekday = now.weekday()  # 0=周一, 6=周日
        
        # 确定要显示哪一天的课程
        if weekday == 5:  # 星期六
            self.show_no_class("周六无课表")
            return
        elif weekday == 6:  # 星期日
            display_day = "星期一"
            highlight = False
        else:
            display_day = self.days[weekday]
            highlight = True
        
        # 显示课程表
        self.show_schedule(display_day, highlight)
    
    def show_no_class(self, message):
        # 使用自适应字体大小
        font_size = max(20, int(self.screen_width / 40))
        label = tk.Label(self.class_frame, text=message, 
                        font=("Arial", font_size, "bold"), 
                        fg="white", bg="blue")
        label.pack(expand=True)
    
    def show_schedule(self, day, highlight=True):
        # 获取当天的课程
        day_schedule = self.schedule.get(day, {})
        
        # 获取当前时间
        now = datetime.now()
        current_time = now.time()
        
        # 确定高亮哪节课
        highlight_section = None
        highlight_index = None
        
        if highlight:
            # 获取当天的时间表
            day_timetable = self.timetable.get(day, [])
            
            # 检查当前是否在上课时间内
            current_class = None
            next_class = None
            
            for i, time_range in enumerate(day_timetable):
                if not time_range:  # 跳过空时间段
                    continue
                
                try:
                    start_str, end_str = time_range.split('-')
                    start_time = datetime.strptime(start_str, '%H:%M').time()
                    end_time = datetime.strptime(end_str, '%H:%M').time()
                    
                    if start_time <= current_time <= end_time:
                        current_class = i
                        break
                    elif current_time < start_time:
                        next_class = i
                        break
                except ValueError:
                    # 处理时间格式错误
                    continue
            
            if current_class is not None:
                # 确定当前课程属于哪个分区
                class_count = 0
                for section_idx, num_classes in enumerate(self.section_classes):
                    if current_class < class_count + num_classes:
                        highlight_section = section_idx
                        highlight_index = current_class - class_count
                        break
                    class_count += num_classes
            elif next_class is not None:
                # 确定下一课程属于哪个分区
                class_count = 0
                for section_idx, num_classes in enumerate(self.section_classes):
                    if next_class < class_count + num_classes:
                        highlight_section = section_idx
                        highlight_index = next_class - class_count
                        break
                    class_count += num_classes
        
        # 创建分区显示
        for section_idx, section in enumerate(self.sections):
            # 创建分区容器
            section_container = tk.Frame(self.class_frame, bg='blue')
            section_container.grid(row=0, column=section_idx, sticky="nsew", padx=3, pady=3)
            section_container.columnconfigure(0, weight=1)
            section_container.rowconfigure(0, weight=1)
            section_container.rowconfigure(1, weight=2)
            
            # 分区标题
            title_label = tk.Label(section_container, text=section, 
                                  font=("Arial", self.section_font_size, "bold"), 
                                  fg="white", bg="blue")
            title_label.grid(row=0, column=0, sticky="ew", pady=(0, 2))
            
            # 课程内容（值日生特殊处理）
            if section == "值日生":
                # 显示当前值日生
                class_label = tk.Label(section_container, text=self.current_duty_student, 
                                      font=("Arial", self.class_font_size, "bold"), 
                                      fg="yellow", bg="blue")  # 用黄色突出显示值日生
                class_label.grid(row=1, column=0, sticky="nsew")
            else:
                classes = day_schedule.get(section, "")
                if classes == "无" or not classes:
                    class_label = tk.Label(section_container, text="无", 
                                          font=("Arial", self.class_font_size), 
                                          fg="white", bg="blue")
                    class_label.grid(row=1, column=0, sticky="nsew")
                else:
                    # 创建课程文本框架
                    text_widget = tk.Text(section_container, 
                                         height=2, 
                                         width=len(classes) + 2,  # 根据文本长度调整宽度
                                         font=("Arial", self.class_font_size), 
                                         bg='blue', 
                                         fg='white', 
                                         relief=tk.FLAT, 
                                         wrap=tk.WORD,
                                         padx=3, 
                                         pady=3,
                                         spacing1=2,  # 行间距
                                         spacing2=2,
                                         spacing3=2)
                    text_widget.grid(row=1, column=0, sticky="nsew")
                    
                    # 插入课程文本
                    text_widget.insert(tk.END, classes)
                    
                    # 配置标签以居中文本
                    text_widget.tag_configure("center", justify='center')
                    text_widget.tag_add("center", "1.0", "end")
                    
                    # 如果需要高亮且是这个分区
                    if highlight and highlight_section == section_idx and highlight_index is not None:
                        # 计算高亮位置
                        start_pos = f"1.{highlight_index}"
                        end_pos = f"1.{highlight_index + 1}"
                        
                        # 添加高亮标签
                        text_widget.tag_add("highlight", start_pos, end_pos)
                        text_widget.tag_config("highlight", background="red", foreground="white")
                    
                    # 禁用编辑
                    text_widget.config(state=tk.DISABLED)
    
    def check_time_update(self):
        # 更新显示
        self.update_display()
        
        # 继续检查更新
        self.root.after(60000, self.check_time_update)
    
    def check_shutdown_time(self):
        # 检查是否到了关机时间(20:35)
        now = datetime.now()
        if now.hour == 20 and now.minute == 35 and now.second < 60:
            self.show_shutdown_dialog()
        
        # 继续检查
        self.root.after(60000, self.check_shutdown_time)
    
    def show_shutdown_dialog(self):
        # 创建关机提示对话框
        if self.shutdown_window and self.shutdown_window.winfo_exists():
            return  # 如果对话框已存在，则不重复创建
            
        self.shutdown_window = tk.Toplevel(self.root)
        self.shutdown_window.title("系统关机提示")
        
        # 设置窗口属性
        window_width = 400
        window_height = 150
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.shutdown_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.shutdown_window.configure(bg='blue')
        self.shutdown_window.attributes('-topmost', True)  # 置顶显示
        self.shutdown_window.resizable(False, False)
        
        # 防止用户关闭窗口
        self.shutdown_window.protocol("WM_DELETE_WINDOW", lambda: None)
        
        # 创建提示文本
        label = tk.Label(self.shutdown_window, 
                        text="将在20秒后自动关机\n点击\"取消\"键取消关机", 
                        font=("Arial", 14, "bold"),
                        bg='blue',
                        fg='white')
        label.pack(pady=20)
        
        # 创建取消按钮
        cancel_button = tk.Button(self.shutdown_window, 
                                 text="取消", 
                                 font=("Arial", 12),
                                 command=self.cancel_shutdown,
                                 bg='red',
                                 fg='white')
        cancel_button.pack(pady=10)
        
        # 启动关机倒计时
        self.start_shutdown_countdown(20)
    
    def start_shutdown_countdown(self, seconds):
        def countdown():
            for i in range(seconds, 0, -1):
                if self.shutdown_window and self.shutdown_window.winfo_exists():
                    # 更新倒计时显示
                    try:
                        for widget in self.shutdown_window.winfo_children():
                            if isinstance(widget, tk.Label):
                                widget.config(text=f"将在{i}秒后自动关机\n点击\"取消\"键取消关机")
                                break
                        self.shutdown_window.update()
                        self.root.after(1000)  # 等待1秒
                    except:
                        break
                else:
                    break
            else:
                # 倒计时结束，执行关机
                self.execute_shutdown()
        
        # 在新线程中运行倒计时
        self.shutdown_timer = threading.Thread(target=countdown)
        self.shutdown_timer.daemon = True
        self.shutdown_timer.start()
    
    def cancel_shutdown(self):
        # 取消关机
        if self.shutdown_window and self.shutdown_window.winfo_exists():
            self.shutdown_window.destroy()
        self.shutdown_window = None
    
    def execute_shutdown(self):
        # 执行关机命令
        try:
            # 取消可能存在的关机计划
            subprocess.run(["shutdown", "/a"], capture_output=True)
            # 执行立即关机
            subprocess.run(["shutdown", "/s", "/t", "0"])
        except:
            pass  # 如果关机命令执行失败，忽略错误

def main():
    root = tk.Tk()
    app = ClassScheduleApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
