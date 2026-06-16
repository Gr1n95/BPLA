import sys
from PyQt6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout,
                             QFormLayout, QSpinBox, QPushButton, QLabel,
                             QMessageBox)
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PyQt6.QtCore import Qt, QPointF, QRectF, pyqtSignal

from algorithm import build_routes


class GridWidget(QWidget):
    cellClicked = pyqtSignal(int, int)          # индексирование (row, col)
    ML, MT, MR, MB = 40, 12, 12, 32             # отступы для меток

    def __init__(self):
        super().__init__()
        self.m, self.n = 5, 5
        self.start = (2, 3)
        self.routes = None
        self.setMinimumSize(420, 320)

    # ---------- state ----------
    def set_grid(self, m, n):
        self.m, self.n, self.routes = m, n, None
        self.update()

    def set_start(self, sr, sc):
        self.start, self.routes = (sr, sc), None
        self.update()

    def set_routes(self, routes):
        self.routes = routes
        self.update()

    # ---------- geometry ----------
    def _cell(self):
        w = (self.width() - self.ML - self.MR) / self.n
        h = (self.height() - self.MT - self.MB) / self.m
        return max(6.0, min(w, h))

    def _origin(self):
        """Top-left pixel of the grid area."""
        return self.ML, self.MT

    def _cell_rect(self, r, c):
        """Pixel rect of cell (r,c); row 1 is drawn at the BOTTOM."""
        s = self._cell()
        x0, y0 = self._origin()
        # row r from bottom: visual row index = m - r (0-based from top)
        return QRectF(x0 + (c - 1) * s, y0 + (self.m - r) * s, s, s)

    def _center(self, r, c):
        rect = self._cell_rect(r, c)
        return QPointF(rect.x() + rect.width() / 2,
                       rect.y() + rect.height() / 2)

    # ---------- interaction ----------
    def mousePressEvent(self, ev):
        s = self._cell()
        x0, y0 = self._origin()
        c = int((ev.position().x() - x0) // s) + 1
        # invert y: top pixel row -> row m, bottom pixel row -> row 1
        vr = int((ev.position().y() - y0) // s)        # 0 = top
        r = self.m - vr
        if 1 <= r <= self.m and 1 <= c <= self.n:
            self.cellClicked.emit(r, c)

    # ---------- painting ----------
    def paintEvent(self, _):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = self._cell()
        x0, y0 = self._origin()
        x1, y1 = x0 + s * self.n, y0 + s * self.m

        qp.fillRect(self.rect(), QColor("white"))

        # start cell highlight
        sr, sc = self.start
        qp.fillRect(self._cell_rect(sr, sc), QColor(150, 230, 150))

        # grid lines
        qp.setPen(QPen(QColor(170, 170, 170), 1))
        for r in range(self.m + 1):
            qp.drawLine(QPointF(x0, y0 + r * s), QPointF(x1, y0 + r * s))
        for c in range(self.n + 1):
            qp.drawLine(QPointF(x0 + c * s, y0), QPointF(x0 + c * s, y1))

        # coordinates
        qp.setPen(QPen(QColor(60, 60, 60)))
        qp.setFont(QFont("Sans", max(7, int(min(s * 0.32, 11)))))
        # row numbers on the left, row 1 at bottom
        for r in range(1, self.m + 1):
            top = y0 + (self.m - r) * s
            qp.drawText(QRectF(0, top, self.ML - 6, s),
                        Qt.AlignmentFlag.AlignRight |
                        Qt.AlignmentFlag.AlignVCenter, str(r))
        # column numbers along the bottom
        for c in range(1, self.n + 1):
            left = x0 + (c - 1) * s
            qp.drawText(QRectF(left, y1 + 2, s, self.MB - 4),
                        Qt.AlignmentFlag.AlignHCenter |
                        Qt.AlignmentFlag.AlignTop, str(c))

        # routes
        if self.routes:
            d = min(4.0, s * 0.10)
            for route, color, off in ((self.routes[0], QColor(210, 40, 40), -d),
                                      (self.routes[1], QColor(40, 70, 220), +d)):
                pts = [self._center(r, c) + QPointF(off, off) for r, c in route]
                qp.setPen(QPen(color, 2))
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    qp.drawLine(a, b)
                qp.setBrush(QBrush(color))
                rad = max(2.5, s * 0.09)
                for p in pts:
                    qp.drawEllipse(p, rad, rad)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Авто-построение маршрута")
        self.grid = GridWidget()

        self.rows = QSpinBox(); self.rows.setRange(2, 60); self.rows.setValue(5)
        self.cols = QSpinBox(); self.cols.setRange(2, 60); self.cols.setValue(5)
        self.srow = QSpinBox(); self.srow.setRange(1, 5);  self.srow.setValue(2)
        self.scol = QSpinBox(); self.scol.setRange(1, 7);  self.scol.setValue(3)

        form = QFormLayout()
        form.addRow("Абсцисса:", self.rows)
        form.addRow("Ордината:", self.cols)
        form.addRow("Старт OX:", self.srow)
        form.addRow("Старт OY:", self.scol)

        self.btn = QPushButton("Построить маршрут")
        hint = QLabel("Нажмите на клетку для выбора точки запуска беспилоников.\n")
        hint.setWordWrap(True)

        side = QVBoxLayout()
        side.addLayout(form)
        side.addWidget(self.btn)
        side.addWidget(hint)
        side.addStretch(1)

        lay = QHBoxLayout(self)
        lay.addLayout(side)
        lay.addWidget(self.grid, stretch=1)

        self.rows.valueChanged.connect(self._grid_changed)
        self.cols.valueChanged.connect(self._grid_changed)
        self.srow.valueChanged.connect(self._start_changed)
        self.scol.valueChanged.connect(self._start_changed)
        self.grid.cellClicked.connect(self._cell_clicked)
        self.btn.clicked.connect(self._build)
        self._grid_changed()

    def _grid_changed(self):
        m, n = self.rows.value(), self.cols.value()
        self.srow.setMaximum(m)
        self.scol.setMaximum(n)
        self.grid.set_grid(m, n)
        self._start_changed()

    def _start_changed(self):
        self.grid.set_start(self.srow.value(), self.scol.value())

    def _cell_clicked(self, r, c):
        self.srow.setValue(r)
        self.scol.setValue(c)

    def _build(self):
        m, n = self.rows.value(), self.cols.value()
        sr, sc = self.srow.value(), self.scol.value()
        try:
            routes = build_routes(m, n, sr, sc)
        except ValueError as e:
            msg = str(e)
            if m == 2 and n == 2:
                msg = "A 2×2 grid has no valid start: every cell is a corner."
            QMessageBox.critical(self, "Cannot build routes", msg)
            return
        self.grid.set_routes(routes)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.resize(900, 600)
    w.show()
    sys.exit(app.exec())