import ctypes
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QGridLayout, QProgressBar, QWidget, QLabel, QHBoxLayout, QMenu
from PySide6.QtGui import QPixmap, QFont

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
        self.setFixedSize(200, 40)                      # 창 크기
        
        self.__agent = agent.Agent("claude")
        
        # 1. 1+2행 1열: 클로드 로고
        self.icon = QLabel()
        pix = QPixmap(str(constants.CLAUDE_ICON))
        if not pix.isNull():
            self.icon.setPixmap(
                pix.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        # 2. 1행 2열: 5H
        self.five_hour = QLabel("5H", alignment=Qt.AlignCenter)
        self.five_hour.setStyleSheet(constants.BLACK_TEXT)
        
        # 3. 1행 3열: 사용량 막대그래프
        self.five_hour_graph = QProgressBar()
        self.five_hour_graph.setRange(0, 100)
        self.five_hour_graph.setTextVisible(False)
        self.five_hour_graph.setFixedHeight(6)
        self.five_hour_graph.setStyleSheet(constants.GRAPH_CSS)
        self.five_hour_graph.setValue(70)

        
        
        # 4. 1행 4열: %
        self.five_hour_perc = QLabel("TEST%", alignment=Qt.AlignRight)
        self.five_hour_perc.setStyleSheet(constants.BLACK_TEXT)
        
        # 5. 2행 2열: 1W
        self.week = QLabel("1W", alignment=Qt.AlignCenter)
        self.week.setStyleSheet(constants.BLACK_TEXT)
        
        # 6. 2행 3열: 사용량 막대그래프
        self.week_graph = QProgressBar()
        self.week_graph.setRange(0, 100)
        self.week_graph.setTextVisible(False)
        self.week_graph.setFixedHeight(6)
        self.week_graph.setStyleSheet(constants.GRAPH_CSS)
        self.week_graph.setValue(50)
        
        # 7. 2행 4열: %
        self.week_perc = QLabel("TEST%", alignment=Qt.AlignRight)
        self.week_perc.setStyleSheet(constants.BLACK_TEXT)
        
        # 붙일 박스
        box = QWidget()
        box.setObjectName("box")
        box.setStyleSheet(
            #"#box { background: rgba(32, 32, 32, 210); border-radius: 6px; }"
            "#box { background: transparent; }"
        )
        
        # 전체 그리드
        grid = QGridLayout(box)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        
        # 요소 추가하기
        grid.addWidget(self.icon, 0, 0, 2, 1, alignment=Qt.AlignCenter)
        grid.addWidget(self.five_hour, 0, 1)
        grid.addWidget(self.five_hour_graph, 0, 2)
        grid.addWidget(self.five_hour_perc, 0, 3)
        grid.addWidget(self.week, 1, 1)
        grid.addWidget(self.week_graph, 1, 2)
        grid.addWidget(self.week_perc, 1, 3)
        
        # self에 붙이기
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(box)

        # 위치 갱신
        self.position_timer = QTimer(self)
        self.position_timer.timeout.connect(self.refresh_position)
        self.position_timer.start(500)
        
        # 사용량 갱신(3분으로 잡자 -> 180000ms)
        self.usage_timer = QTimer(self)
        self.usage_timer.timeout.connect(self.refresh_usage)
        self.usage_timer.start(180000)
        self.refresh_usage()
    
    def refresh_position(self):
        if QApplication.activePopupWidget() is None:
            self.reposition()
    
    def refresh_usage(self):
        five_hour_value, week_value = self.__agent.get_usage()
        
        if five_hour_value == -1 or week_value == -1:
            pass
        
        
        self.five_hour_graph.setValue(five_hour_value)
        self.five_hour_perc.setText(f"{five_hour_value}%")
        self.week_graph.setValue(week_value)
        self.week_perc.setText(f"{week_value}%")
    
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