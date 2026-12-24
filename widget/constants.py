from pathlib import Path
from datetime import datetime, timezone, timedelta

WIDGET_WIDTH = 500
WIDGET_HEIGHT = 40


GRAPH_WIDTH = 40

HWND_TOPMOST = -1           # 다른 창보다 항상 위에 배치
SWP_NOSIZE = 0x0001         # 크기 안바꿈(너비, 높이 인자 무시)
SWP_NOACTIVATE = 0x0010     # 이동하면서 포커스를 가져가지 않음
X_COOR = 1480               # 위젯 가로 좌표

# CSS 설정
BLACK_TEXT = "color: black; font-size: 12px;"
CLAUDE_GRAPH_CSS = """
QProgressBar {
    border: none;
    background: #444;
    border-radius: 2px;
}
QProgressBar::chunk {
    background: #d97757;
    border-radius: 2px;
    margin: 0px;
}
"""

AGY_GRAPH_CSS = """
QProgressBar {
    border: none;
    background: #444;
    border-radius: 2px;
}
QProgressBar::chunk {
    background: #4285F4;
    border-radius: 2px;
    margin: 0px;
}
"""

# Claude configuration
CLAUDE_ICON = Path(__file__).parent / "claude_logo.png"
CLAUDE_GET_USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
CLAUDE_TOKEN_RENEWAL_URL = "https://console.anthropic.com/v1/oauth/token"
CLAUDE_CLIENT_ID = "9d1c250a-e61b-44d9-88ed-5944d1962f5e"

# Antigravity configuration
AGY_ICON = Path(__file__).parent / "antigravity_logo.png"

KST = timezone(timedelta(hours=9))