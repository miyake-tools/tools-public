# -*- coding: utf-8 -*-
"""
KabuChk のチャート表示モジュール。

KabuChk.pyw から import され、銘柄ごとのチャートウィンドウ（ChartWindow）と
外部サイト（株探／Yahoo!ファイナンス）をブラウザで開く機能を提供する。

matplotlib・mplfinance は読み込みが重い（数百ms〜1秒程度）ため、本モジュールの
冒頭では import せず、チャートを初めて描画するときに _get_mpl() で読み込む。
これにより、KabuChk.pyw 本体の起動速度には影響しない。
"""
import queue
import threading
import tkinter as tk
import webbrowser

# KabuChk.pyw 本体と同じ配色（本体をimportすると本体スクリプトが再実行される
# ため、値を複製して持つ）。
BG = "#1f2235"
PANEL = "#262943"
TEXT = "white"
ACCENT = "#ff5fb2"
UP_COLOR = "#45d483"
DOWN_COLOR = "#ff6b6b"
GRID_COLOR = "#3a3e5c"

JP_FONTS = ["Meiryo", "Yu Gothic", "MS Gothic", "sans-serif"]

# (ボタン表示名, yfinanceのperiod, interval, 移動平均の日数, 日時の表示書式)
PERIODS = (
    ("1日",    "1d",  "5m",  (),           "%H:%M"),
    ("5日",    "5d",  "15m", (),           "%m/%d %H:%M"),
    ("1ヶ月",  "1mo", "1d",  (5, 25),      "%m/%d"),
    ("6ヶ月",  "6mo", "1d",  (5, 25, 75),  "%y/%m/%d"),
    ("1年",    "1y",  "1d",  (5, 25, 75),  "%y/%m/%d"),
    ("5年",    "5y",  "1wk", (13, 26, 52), "%Y/%m"),
    ("10年",   "10y", "1wk", (13, 26, 52), "%Y/%m"),
)
DEFAULT_PERIOD = "10年"
MAV_COLORS = ("#ffd166", "#4cc9f0", "#c77dff")
POLL_MS = 100  # 取得結果キューを確認する間隔（ミリ秒）

# 外部サイト: (メニュー表示名, URLテンプレート)。{code}=銘柄コード（例: 7203）
EXTERNAL_SITES = (
    ("株探", "https://kabutan.jp/stock/chart?code={code}"),
    ("Yahoo!ファイナンス", "https://finance.yahoo.co.jp/quote/{code}.T/chart"),
)

_mpl = None  # 初回使用時に _get_mpl() で読み込む


def _get_mpl():
    """matplotlib 関連を初回使用時にのみ読み込み、以降はキャッシュを返す。"""
    global _mpl
    if _mpl is None:
        import matplotlib
        # pyplotが独自ウィンドウを開かないよう、描画先を持たないAggにする
        # （Tkへの埋め込みは FigureCanvasTkAgg で別途行う）。
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import mplfinance as mpf
        from matplotlib.backends.backend_tkagg import (
            FigureCanvasTkAgg, NavigationToolbar2Tk
        )
        _mpl = {
            "plt": plt,
            "mpf": mpf,
            "Canvas": FigureCanvasTkAgg,
            "Toolbar": NavigationToolbar2Tk,
            "style": _build_style(mpf),
        }
    return _mpl


def _build_style(mpf):
    """本体のダークテーマに合わせた mplfinance のスタイルを作る。"""
    colors = mpf.make_marketcolors(
        up=UP_COLOR, down=DOWN_COLOR,
        edge="inherit", wick="inherit", volume="inherit",
    )
    # 出来高の枠線は既定で青のため、本数が多い長期チャートでは棒が青く
    # 見えてしまう。枠線も上昇／下落の色に揃える（make_marketcolors の
    # 引数では指定できないため、生成後の辞書を差し替える）。
    colors = {**colors, "vcedge": {"up": UP_COLOR, "down": DOWN_COLOR}}
    return mpf.make_mpf_style(
        base_mpf_style="nightclouds",
        marketcolors=colors,
        facecolor=PANEL,
        figcolor=BG,
        edgecolor=GRID_COLOR,
        gridcolor=GRID_COLOR,
        gridstyle=":",
        mavcolors=list(MAV_COLORS),
        rc={
            "font.family": JP_FONTS,
            "axes.labelcolor": TEXT,
            "xtick.color": TEXT,
            "ytick.color": TEXT,
            "axes.unicode_minus": False,
        },
    )


def external_url(site_name, code):
    """外部サイト名と銘柄コードからURLを作る。未知のサイト名なら None。"""
    for name, template in EXTERNAL_SITES:
        if name == site_name:
            return template.format(code=code.strip().upper())
    return None


def open_external(site_name, code):
    """外部サイトの銘柄ページを既定のブラウザで開く。"""
    url = external_url(site_name, code)
    if url:
        webbrowser.open(url)


def fetch_history(yf, ticker, period, interval):
    """yfinance から OHLCV を取得する。取得できなければ空のDataFrameを返す。"""
    df = yf.Ticker(ticker).history(
        period=period, interval=interval, auto_adjust=False
    )
    if df is None or df.empty:
        return df
    return df[["Open", "High", "Low", "Close", "Volume"]].dropna()


def summarize(df):
    """情報欄に出す文字列と色（終値・期間騰落・高値・安値）を作る。"""
    first = float(df["Close"].iloc[0])
    last = float(df["Close"].iloc[-1])
    diff = last - first
    pct = diff / first * 100 if first else 0.0
    color = UP_COLOR if diff > 0 else DOWN_COLOR if diff < 0 else TEXT
    text = (
        f"終値 {last:,.1f}   期間騰落 {diff:+,.1f} ({pct:+.2f}%)   "
        f"高値 {float(df['High'].max()):,.1f}   "
        f"安値 {float(df['Low'].min()):,.1f}"
    )
    return text, color


class _HoverTip:
    """チャート上のマウス位置にある足の値（日付・四本値・移動平均・出来高）を
    吹き出しで表示し、その足の位置に縦の線を引く。

    mplfinance の横軸は「何本目の足か」（0, 1, 2, …）なので、マウスの横位置を
    四捨五入すればその足の行番号になる。吹き出しと縦線は animated にして通常の
    描画から外し、背景を保存しておいて重ねるだけにする（マウスを動かすたびに
    チャート全体を描き直すと重いため）。
    """

    OFFSET = 16  # 吹き出しをカーソルから離す距離（ポイント）

    def __init__(self, canvas, fig, ax_price, ax_vol, df, mav, intraday):
        self.canvas = canvas
        self.fig = fig
        self.df = df
        self.axes = tuple(ax for ax in (ax_price, ax_vol) if ax is not None)
        self.date_format = "%Y/%m/%d %H:%M" if intraday else "%Y/%m/%d"
        # mplfinance の移動平均は終値の単純移動平均なので、同じ計算で値を出す
        self.mavs = [(n, df["Close"].rolling(n).mean()) for n in mav]
        self._bg = None

        line_kw = dict(color=TEXT, linewidth=0.8, alpha=0.6, linestyle="--",
                       animated=True, visible=False)
        self.vlines = [ax.axvline(0, **line_kw) for ax in self.axes]
        self.tip = ax_price.annotate(
            "", xy=(0, 0), xycoords="figure pixels",
            xytext=(self.OFFSET, self.OFFSET), textcoords="offset points",
            fontfamily=JP_FONTS, fontsize=10, color=TEXT, multialignment="left",
            bbox=dict(boxstyle="round,pad=0.5", fc=PANEL, ec=GRID_COLOR,
                      alpha=0.95),
            animated=True, visible=False, annotation_clip=False, zorder=100,
        )
        canvas.mpl_connect("draw_event", self._on_draw)
        canvas.mpl_connect("motion_notify_event", self._on_move)
        canvas.mpl_connect("figure_leave_event", lambda e: self._hide())
        canvas.draw_idle()  # 吹き出しなしの背景を保存させるため描き直す

    def _artists(self):
        return [*self.vlines, self.tip]

    def _on_draw(self, event):
        """チャート全体が描き直されたら（リサイズ・拡大など）背景を取り直す。"""
        self._bg = self.canvas.copy_from_bbox(self.fig.bbox)
        self._blit()

    def _blit(self):
        if self._bg is None:
            return
        self.canvas.restore_region(self._bg)
        for artist in self._artists():
            if artist.get_visible():
                self.fig.draw_artist(artist)
        self.canvas.blit(self.fig.bbox)

    def _hide(self):
        if any(a.get_visible() for a in self._artists()):
            for artist in self._artists():
                artist.set_visible(False)
            self._blit()

    def _toolbar_busy(self):
        """ツールバーの移動・拡大モード中は吹き出しを出さない。"""
        mode = getattr(self.canvas.toolbar, "mode", "")
        return bool(getattr(mode, "value", mode))

    def _on_move(self, event):
        if (event.inaxes not in self.axes or event.xdata is None
                or self._toolbar_busy()):
            self._hide()
            return
        i = min(max(int(round(event.xdata)), 0), len(self.df) - 1)
        for line in self.vlines:
            line.set_xdata([i, i])
            line.set_visible(True)

        # カーソルが右半分なら左側に、上半分なら下側に出して、画面からはみ出さないようにする
        right = event.x > self.fig.bbox.width / 2
        top = event.y > self.fig.bbox.height / 2
        self.tip.xy = (event.x, event.y)
        self.tip.xyann = (-self.OFFSET if right else self.OFFSET,
                          -self.OFFSET if top else self.OFFSET)
        self.tip.set_horizontalalignment("right" if right else "left")
        self.tip.set_verticalalignment("top" if top else "bottom")
        self.tip.set_text(self._text(i))
        self.tip.set_visible(True)
        self._blit()

    def _text(self, i):
        row = self.df.iloc[i]
        lines = [
            self.df.index[i].strftime(self.date_format),
            f"始値 {row['Open']:,.1f}   高値 {row['High']:,.1f}",
            f"安値 {row['Low']:,.1f}   終値 {row['Close']:,.1f}",
        ]
        if self.mavs:
            lines.append("   ".join(
                f"MA{n} " + ("—" if s.isna().iloc[i] else f"{s.iloc[i]:,.1f}")
                for n, s in self.mavs
            ))
        lines.append(f"出来高 {int(row['Volume']):,}")
        return "\n".join(lines)


class ChartWindow(tk.Toplevel):
    """1銘柄分のチャートウィンドウ。

    get_yf   : yfinance モジュールを返す関数（本体の _get_yf を渡す）
    log      : ログ出力関数（本体の App._log を渡す）
    on_close : ウィンドウが閉じられたときに code を引数に呼ばれる関数
    """

    def __init__(self, master, code, name, ticker, get_yf, log=None,
                 on_close=None):
        super().__init__(master)
        self.code = code
        self.name = name
        self.ticker = ticker
        self._get_yf = get_yf
        self._log = log or (lambda msg: None)
        self._on_close_cb = on_close
        self._cache = {}          # 期間名 → DataFrame
        self._request_id = 0      # 古い取得結果を捨てるための通し番号
        self._closed = False
        self._results = queue.Queue()  # ワーカー → メインスレッドの受け渡し
        self._polling = False
        self._pending = 0              # 結果待ちのワーカー数
        self._period = DEFAULT_PERIOD
        self._fig = None
        self._canvas = None
        self._toolbar = None
        self._hover = None  # 吹き出し（_HoverTip）
        self._period_buttons = {}

        self.title(f"{code}  {name}  - チャート")
        self.configure(bg=BG)
        self.geometry(
            f"1000x680+{master.winfo_rootx() + 60}+{master.winfo_rooty() + 60}"
        )
        self.minsize(640, 420)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())

        self._build_ui()
        self.show_period(DEFAULT_PERIOD)

    # ---------------- UI ----------------
    def _build_ui(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(side="top", fill="x", padx=10, pady=(10, 4))

        tk.Label(
            bar, text=f"{self.code}  {self.name}", bg=BG, fg=TEXT,
            font=("Meiryo", 13, "bold")
        ).pack(side="left", padx=(0, 16))

        for label, *_ in PERIODS:
            btn = tk.Button(
                bar, text=label, width=6, relief="flat", bd=0,
                bg=PANEL, fg=TEXT, activebackground=ACCENT,
                activeforeground=TEXT, cursor="hand2",
                command=lambda p=label: self.show_period(p),
            )
            btn.pack(side="left", padx=2)
            self._period_buttons[label] = btn

        tk.Button(
            bar, text="更新", width=6, relief="flat", bd=0,
            bg=PANEL, fg=TEXT, activebackground=ACCENT, cursor="hand2",
            command=self.reload,
        ).pack(side="left", padx=(12, 2))

        for site_name, _ in reversed(EXTERNAL_SITES):
            tk.Button(
                bar, text=f"{site_name}で開く", relief="flat", bd=0,
                bg=PANEL, fg=TEXT, activebackground=ACCENT, cursor="hand2",
                padx=8,
                command=lambda s=site_name: open_external(s, self.code),
            ).pack(side="right", padx=2)

        self.info_label = tk.Label(
            self, text="", bg=BG, fg=TEXT, anchor="w", font=("Meiryo", 10)
        )
        self.info_label.pack(side="top", fill="x", padx=12)

        self.chart_frame = tk.Frame(self, bg=BG)
        self.chart_frame.pack(side="top", fill="both", expand=True,
                              padx=6, pady=6)

    def _highlight_period(self):
        for label, btn in self._period_buttons.items():
            btn.configure(bg=ACCENT if label == self._period else PANEL)

    def _set_info(self, text, color=TEXT):
        self.info_label.configure(text=text, fg=color)

    # ---------------- データ取得 ----------------
    def show_period(self, period_label):
        self._period = period_label
        self._highlight_period()
        if period_label in self._cache:
            self._draw(period_label, self._cache[period_label])
            return
        self._fetch(period_label)

    def reload(self):
        self._cache.pop(self._period, None)
        self._fetch(self._period)

    def _fetch(self, period_label):
        _, period, interval, _, _ = self._period_spec(period_label)
        self._request_id += 1
        request_id = self._request_id
        self._set_info(f"{period_label}のデータを取得中…")

        def worker():
            try:
                _get_mpl()  # 描画前に重いimportもバックグラウンドで済ませる
                df = fetch_history(self._get_yf(), self.ticker, period, interval)
                error = None
            except Exception as e:
                df, error = None, f"{type(e).__name__}: {e}"
                self._log(f"チャート取得エラー {self.ticker} {period}: {error}")
            # ワーカースレッドからTkを直接触らず、キュー経由でメインスレッドに渡す
            self._results.put((request_id, period_label, df, error))

        self._pending += 1
        threading.Thread(target=worker, daemon=True).start()
        if not self._polling:
            self._polling = True
            self.after(POLL_MS, self._poll_results)

    def _poll_results(self):
        """取得結果のキューをメインスレッドで定期的に確認する。"""
        if self._closed:
            return
        while True:
            try:
                result = self._results.get_nowait()
            except queue.Empty:
                break
            self._pending -= 1
            self._on_fetched(*result)
        if self._closed or self._pending <= 0:
            self._polling = False
            return
        self.after(POLL_MS, self._poll_results)

    def _on_fetched(self, request_id, period_label, df, error):
        if self._closed or request_id != self._request_id:
            return
        if error:
            self._set_info(f"取得に失敗しました（{error}）", DOWN_COLOR)
            return
        if df is None or df.empty:
            self._set_info("データを取得できませんでした（上場廃止・コード誤り・"
                           "取引時間外の可能性があります）", DOWN_COLOR)
            return
        self._cache[period_label] = df
        if period_label == self._period:
            self._draw(period_label, df)

    @staticmethod
    def _period_spec(period_label):
        for spec in PERIODS:
            if spec[0] == period_label:
                return spec
        raise ValueError(f"unknown period: {period_label}")

    # ---------------- 描画 ----------------
    def _draw(self, period_label, df):
        m = _get_mpl()
        _, _, interval, mav, dt_format = self._period_spec(period_label)
        usable_mav = tuple(n for n in mav if n < len(df))

        plot_kwargs = dict(
            type="candle", volume=True, style=m["style"],
            returnfig=True, datetime_format=dt_format, xrotation=0,
            ylabel="", ylabel_lower="", tight_layout=True,
            figsize=(10, 6), warn_too_much_data=10000,
        )
        if usable_mav:
            plot_kwargs["mav"] = usable_mav

        try:
            fig, axes = m["mpf"].plot(df, **plot_kwargs)
        except Exception as e:
            self._log(f"チャート描画エラー {self.ticker}: {type(e).__name__}: {e}")
            self._set_info(f"描画に失敗しました（{type(e).__name__}）", DOWN_COLOR)
            return

        if usable_mav:
            # 移動平均線は価格軸に最後に追加される Line2D（ローソク足は
            # Collection なので lines には含まれない）
            axes[0].legend(
                axes[0].lines[-len(usable_mav):],
                [f"MA{n}" for n in usable_mav], loc="upper left",
                facecolor=PANEL, edgecolor=GRID_COLOR, labelcolor=TEXT,
                fontsize=9,
            )

        self._replace_canvas(fig)
        # volume=True のとき axes は [価格, 価格(右軸), 出来高, 出来高(右軸)]
        self._hover = _HoverTip(
            self._canvas, fig, axes[0], axes[2] if len(axes) > 2 else None,
            df, usable_mav, intraday=interval.endswith("m"),
        )
        self._set_info(*summarize(df))

    def _replace_canvas(self, fig):
        """古い図を破棄して新しい図を埋め込む（図を閉じないとメモリが溜まる）。"""
        self._dispose_canvas()
        m = _get_mpl()
        self._fig = fig
        self._canvas = m["Canvas"](fig, master=self.chart_frame)
        self._toolbar = m["Toolbar"](self._canvas, self.chart_frame,
                                     pack_toolbar=False)
        self._toolbar.update()
        self._toolbar.pack(side="bottom", fill="x")
        self._canvas.get_tk_widget().pack(side="top", fill="both", expand=True)
        self._canvas.draw()

    def _dispose_canvas(self):
        self._hover = None
        if self._toolbar is not None:
            self._toolbar.destroy()
            self._toolbar = None
        if self._canvas is not None:
            self._canvas.get_tk_widget().destroy()
            self._canvas = None
        if self._fig is not None:
            _get_mpl()["plt"].close(self._fig)
            self._fig = None

    def close(self):
        if self._closed:
            return
        self._closed = True
        self._request_id += 1  # 取得中の結果を無効化する
        self._dispose_canvas()
        if self._on_close_cb:
            self._on_close_cb(self.code)
        self.destroy()
