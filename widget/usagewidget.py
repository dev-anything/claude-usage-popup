import ctypes
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QGridLayout, QProgressBar, QWidget, QLabel, QHBoxLayout, QMenu, QLayout
from PySide6.QtGui import QPixmap

import constants
import agent


# 1. Windows 핸들 설정

# user32.dll / 창 관련 함수 불러오기
user32 = ctypes.windll.user32

# 함수 인자 타입과 반환 타입 선언
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND

# GetWindowRect => 창 핸들, RECT 포인터
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]

# SetWindowPos => 창 핸들, 기준 창, x, y, 너비, 높이, 옵션
user32.SetWindowPos.argtypes = [
    wintypes.HWND,  # 창 핸들
    wintypes.HWND,  # 기준 창
    ctypes.c_int,   # x
    ctypes.c_int,   # y
    ctypes.c_int,   # 너비
    ctypes.c_int,   # 높이
    wintypes.UINT,  # 옵션
]

class UsageWidget(QWidget):
    # 생성자
    def __init__(self):
        super().__init__()
        
        self.offset_x = constants.X_COOR  # 작업표시줄 좌측에서의 거리(px)
        self.drag_x = None                # 드래그 중일 때만 값이 있는 이전 마우스 x 좌표
        
        self.setWindowFlags(
            Qt.FramelessWindowHint
        )
        
        self.setWindowFlags(
            Qt.FramelessWindowHint              # 테두리, 제목 줄 없음
                | Qt.WindowStaysOnTopHint       # 항상 위
                | Qt.Tool                       # 작업표시줄 버튼 없음
                | Qt.WindowDoesNotAcceptFocus   # 포커스 받지 않음
        )
        
        self.setAttribute(Qt.WA_TranslucentBackground)  # 창 배경 투명
        self.setAttribute(Qt.WA_ShowWithoutActivating)  # 표시될 때 활성화하지 않음
        #self.setFixedSize(constants.WIDGET_WIDTH, constants.WIDGET_HEIGHT)                      # 창 크기
        
        self.__claude_agent = agent.Agent("claude")
        self.__agy_agent = agent.Agent("agy")
        
        # 1. 1+2행 1열: 클로드 로고
        self.claude_icon = QLabel()
        claude_pix = QPixmap(str(constants.CLAUDE_ICON))
        if not claude_pix.isNull():
            self.claude_icon.setPixmap(
                claude_pix.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        # 2. 1행 2열: 5H
        self.claude_five_hour = QLabel()
        self.claude_five_hour.setStyleSheet(constants.BLACK_TEXT)
        self.claude_five_hour.setAlignment(Qt.AlignCenter)
        
        # 3. 1행 3열: 사용량 막대그래프
        self.claude_five_hour_graph = QProgressBar()
        self.claude_five_hour_graph.setRange(0, 100)
        self.claude_five_hour_graph.setTextVisible(False)
        self.claude_five_hour_graph.setFixedHeight(6)
        self.claude_five_hour_graph.setStyleSheet(constants.CLAUDE_GRAPH_CSS)
        self.claude_five_hour_graph.setFixedWidth(constants.GRAPH_WIDTH)
        #self.claude_five_hour_graph.setValue(70)

        
        
        # 4. 1행 4열: %
        self.claude_five_hour_perc = QLabel()
        self.claude_five_hour_perc.setStyleSheet(constants.BLACK_TEXT)
        self.claude_five_hour_perc.setAlignment(Qt.AlignCenter)
        
        # 5. 2행 2열: 1W
        self.claude_week = QLabel()
        self.claude_week.setStyleSheet(constants.BLACK_TEXT)
        self.claude_week.setAlignment(Qt.AlignCenter)
        
        # 6. 2행 3열: 사용량 막대그래프
        self.claude_week_graph = QProgressBar()
        self.claude_week_graph.setRange(0, 100)
        self.claude_week_graph.setTextVisible(False)
        self.claude_week_graph.setFixedHeight(6)
        self.claude_week_graph.setStyleSheet(constants.CLAUDE_GRAPH_CSS)
        self.claude_week_graph.setFixedWidth(constants.GRAPH_WIDTH)
        #self.claude_week_graph.setValue(50)
        
        # 7. 2행 4열: %
        self.claude_week_perc = QLabel(alignment=Qt.AlignRight)
        self.claude_week_perc.setStyleSheet(constants.BLACK_TEXT)
        self.claude_week_perc.setAlignment(Qt.AlignCenter)
        
        # 8. 1+2행 5열: agy 로고
        self.agy_icon = QLabel()
        agy_pix = QPixmap(str(constants.AGY_ICON))
        if not agy_pix.isNull():
            self.agy_icon.setPixmap(
                agy_pix.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        
        # 9. 1+2행 6열: agy 1W
        self.agy_week = QLabel()
        self.agy_week.setStyleSheet(constants.BLACK_TEXT)
        self.agy_week.setAlignment(Qt.AlignCenter)
        #self.agy_week.setFixedWidth(70)
        
        # 9. 1+2행 7열: agy 주간사용량 그래프
        self.agy_week_graph = QProgressBar()
        self.agy_week_graph.setRange(0, 100)
        self.agy_week_graph.setTextVisible(False)
        self.agy_week_graph.setFixedHeight(6)
        self.agy_week_graph.setStyleSheet(constants.AGY_GRAPH_CSS)
        self.agy_week_graph.setFixedWidth(constants.GRAPH_WIDTH)
        #self.agy_week_graph.setValue(47)
        
        # 10. 1+2행 8열: agy 사용량 %
        self.agy_week_perc = QLabel(alignment=Qt.AlignRight)
        self.agy_week_perc.setStyleSheet(constants.BLACK_TEXT)
        self.agy_week_perc.setAlignment(Qt.AlignCenter)
        
        #self.some_label.setAlignment(Qt.AlignCenter)                     # 가로+세로 가운데
        
        
        # 붙일 박스
        box = QWidget()
        box.setObjectName("box")
        box.setStyleSheet(
            #"#box { background: rgba(32, 32, 32, 210); border-radius: 6px; }"
            "#box { background: transparent; }"
        )
        
        # 전체 그리드
        grid = QGridLayout(box)
        grid.setContentsMargins(0, 0, 6, 0)
        grid.setSpacing(4)
        
        # 요소 추가하기
        grid.addWidget(self.claude_icon, 0, 0, 2, 1, alignment=Qt.AlignCenter)
        grid.addWidget(self.claude_five_hour, 0, 1)
        grid.addWidget(self.claude_five_hour_graph, 0, 2)
        grid.addWidget(self.claude_five_hour_perc, 0, 3)
        grid.addWidget(self.claude_week, 1, 1)
        grid.addWidget(self.claude_week_graph, 1, 2)
        grid.addWidget(self.claude_week_perc, 1, 3)
        grid.addWidget(self.agy_icon, 0, 4, 2, 1, alignment=Qt.AlignCenter)
        grid.addWidget(self.agy_week, 0, 5, 2, 1, alignment=Qt.AlignCenter)
        grid.addWidget(self.agy_week_graph, 0, 6, 2, 1)
        grid.addWidget(self.agy_week_perc, 0, 7, 2, 1)
                
        # self에 붙이기
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSizeConstraint(QLayout.SetFixedSize)
        layout.addWidget(box)

        # 위치 갱신
        self.position_timer = QTimer(self)
        self.position_timer.timeout.connect(self.refresh_position)
        self.position_timer.start(500)
        
        # 사용량 갱신(3분으로 잡자 -> 180000ms)
        self.usage_timer = QTimer(self)
        self.usage_timer.timeout.connect(self.refresh_usage)
        self.usage_timer.start(90000)
        self.refresh_usage()
    
    def refresh_position(self):
        if QApplication.activePopupWidget() is None:
            self.reposition()
    
    def refresh_usage(self):
        claude_five_hour_value, claude_week_value, claude_five_hour_resets_at, claude_week_resets_at = self.__claude_agent.get_usage()
        agy_week_value, agy_resets_at = self.__agy_agent.get_usage()
        
        
        self.claude_five_hour.setText(f"5H•{claude_five_hour_resets_at}")
        self.claude_five_hour_graph.setValue(claude_five_hour_value)
        self.claude_five_hour_perc.setText(f"{claude_five_hour_value}%")
        self.claude_week.setText(f"1W•{claude_week_resets_at}")
        self.claude_week_graph.setValue(claude_week_value)
        self.claude_week_perc.setText(f"{claude_week_value}%")
        self.agy_week.setText(f"1W•{agy_resets_at}")
        self.agy_week_graph.setValue(100 - agy_week_value)
        self.agy_week_perc.setText(f"{100 - agy_week_value}%")
    
    def fetch_detach(self):
        pass
    
    def reposition(self):
        # 작업표시줄 창 클래스명(Shell_TrayWnd)으로 작업표시줄 찾기
        taskbar = user32.FindWindowW("Shell_TrayWnd", None)
        if not taskbar:
            return

        # winId() = 내 위젯의 Windows 창 핸들
        hwnd = int(self.winId())
        bar, me = wintypes.RECT(), wintypes.RECT()
        
        # 작업표시줄의 좌표를 bar에 받기 / byref(n): n에 결과를 채워라
        user32.GetWindowRect(taskbar, ctypes.byref(bar))
        # 내 위젯 좌표를 me에 받기
        user32.GetWindowRect(hwnd, ctypes.byref(me))
        
        x = bar.left + self.offset_x    # x좌표: 작업표시줄 좌측 좌표 + 지정 위치
        y = bar.top + ((bar.bottom - bar.top) - (me.bottom - me.top)) // 2
        
        user32.SetWindowPos(
            hwnd,
            constants.HWND_TOPMOST,
            x,
            y,
            0,
            0,
            constants.SWP_NOSIZE | constants.SWP_NOACTIVATE
        )
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_x = event.globalPosition().x()
    
    def mouseMoveEvent(self, event):
        if self.drag_x is None:
            return
        
        now = event.globalPosition().x()
        self.offset_x += round((now - self.drag_x) * self.devicePixelRatioF())
        self.drag_x = now
        self.reposition()
    
    def mouseReleaseEvent(self, event):
        self.drag_x = None
    
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction("Exit", QApplication.quit)
        menu.exec(event.globalPos())